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

Deuxieme correctif (29/12) : CUDA n'enumere que les cartes saines, NVML compte
encore la carte perdue. Avec les cartes 0 et 2 saines, l'indice CUDA 1 est la
carte 2, l'indice NVML 1 est la carte morte : le moteur tombe a l'import
(``get_device_capability`` -> ``NVMLError_OperatingSystem``). On ajoute donc a la
fin de ``vllm/third_party/pynvml.py`` deux fonctions qui renumerotent les cartes
saines : l'indice i designe la i-eme carte que NVML accepte d'ouvrir, dans
l'ordre du bus PCI, comme ``CUDA_DEVICE_ORDER=PCI_BUS_ID``.

Usage : python3 patch_nvml_lost_gpu.py [chemin/vers/vllm/platforms/cuda.py]
Sortie : 0 = patches appliques (ou deja appliques), 1 = motif absent.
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

NVML_MARK = "# myia patch (29/12/2026): healthy cards only"

NVML_TAIL = f'''

{NVML_MARK}
# A GPU lost off the PCIe bus is still counted by NVML while CUDA skips it: the
# two numberings diverge and vLLM opens the dead card. Index i is now the i-th
# card NVML can open, in PCI order.
_myia_count = nvmlDeviceGetCount
_myia_by_index = nvmlDeviceGetHandleByIndex


def _myia_healthy():
    healthy = []
    for i in range(_myia_count()):
        try:
            _myia_by_index(i)
        except NVMLError:
            continue
        healthy.append(i)
    return healthy


def nvmlDeviceGetCount():
    return len(_myia_healthy())


def nvmlDeviceGetHandleByIndex(index):
    healthy = _myia_healthy()
    # Out of range: let NVML raise its own error on an index that cannot exist.
    return _myia_by_index(healthy[index] if 0 <= index < len(healthy) else 10**6)
'''


def patch_pynvml(cuda_py: pathlib.Path) -> int:
    path = cuda_py.parent.parent / "third_party" / "pynvml.py"
    if not path.is_file():
        print(f"PATCH: {path} introuvable")
        return 1
    text = path.read_text(encoding="utf-8")
    if NVML_MARK in text:
        print("PATCH: pynvml deja renumerote")
        return 0
    if "def nvmlDeviceGetHandleByIndex(index):" not in text or "def nvmlDeviceGetCount():" not in text:
        print(f"PATCH: motif absent dans {path}")
        return 1
    path.write_text(text + NVML_TAIL, encoding="utf-8")
    print(f"PATCH: {path} -- indices NVML limites aux cartes saines")
    return 0


def main() -> int:
    path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else DEFAULT)
    if not path.is_file():
        print(f"PATCH: {path} introuvable")
        return 1
    text = path.read_text(encoding="utf-8")
    if NEW in text:
        print("PATCH: deja applique")
        return patch_pynvml(path)
    if OLD not in text:
        print(f"PATCH: motif absent dans {path} (version de vLLM differante ?)")
        return 1
    path.write_text(text.replace(OLD, NEW), encoding="utf-8")
    print(f"PATCH: {path} -- _get_physical_device_name tolere NVML en erreur")
    return patch_pynvml(path)


if __name__ == "__main__":
    raise SystemExit(main())
