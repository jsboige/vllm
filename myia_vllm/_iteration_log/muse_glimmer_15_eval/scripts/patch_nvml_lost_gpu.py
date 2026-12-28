#!/usr/bin/env python3
"""Patch vLLM pour une carte GPU perdue (incident du 28/12 22:00Z).

Quand une carte tombe du bus PCIe (WHEA 17 + nvlddmkm 153), NVML leve une
erreur sur cette carte : ``pynvml.nvmlDeviceGetHandleByIndex`` echoue. vLLM
appelle NVML au demarrage pour annoncer les GPUs de la machine -- et il
demande le nom de TOUTES les cartes (``nvmlDeviceGetCount()``), donc le nom
de la carte morte : l'exception tue le moteur avant meme le chargement des
poids (mesure : ``NVMLError_OperatingSystem: The operating system has blocked
the request``, dans ``vllm/platforms/cuda.py::_get_physical_device_name``).

Le correctif remplace l'appel par une version qui rend un nom fictif si NVML
refuse la carte. Le reste du moteur n'est pas touche : si une autre partie de
vLLM a besoin de la carte morte, elle echouera comme avant, mais le demarrage
n'est plus tu par un avertissement.

Usage : python3 patch_nvml_lost_gpu.py [chemin/vers/vllm/platforms/cuda.py]
Sortie : 0 = patch applique (ou deja applique), 1 = motif absent.
"""
from __future__ import annotations

import pathlib
import sys

DEFAULT = "/usr/local/lib/python3.14/dist-packages/vllm/platforms/cuda.py"

OLD = """    @classmethod
    def _get_physical_device_name(cls, device_id: int = 0) -> str:
        handle = pynvml.nvmlDeviceGetHandleByIndex(device_id)
        return pynvml.nvmlDeviceGetName(handle)
"""

NEW = """    @classmethod
    def _get_physical_device_name(cls, device_id: int = 0) -> str:
        # myia patch (28/12/2026): a GPU lost off the PCIe bus makes NVML raise
        # here, and vLLM asks for the name of EVERY card at startup -- the
        # exception killed the engine before the weights were loaded.
        try:
            handle = pynvml.nvmlDeviceGetHandleByIndex(device_id)
            return pynvml.nvmlDeviceGetName(handle)
        except Exception:
            return f"unknown-device-{device_id}"
"""


def main() -> int:
    path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else DEFAULT)
    if not path.is_file():
        print(f"PATCH: {path} introuvable")
        return 1
    text = path.read_text(encoding="utf-8")
    if NEW in text:
        print("PATCH: deja applique")
        return 0
    if OLD not in text:
        print(f"PATCH: motif absent dans {path} (version de vLLM differante ?)")
        return 1
    path.write_text(text.replace(OLD, NEW), encoding="utf-8")
    print(f"PATCH: {path} -- _get_physical_device_name tolere NVML en erreur")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
