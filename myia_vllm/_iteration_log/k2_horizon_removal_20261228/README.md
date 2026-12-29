# K2-Horizon: the three parked copies removed (28 Dec 2026)

- **Decision**: the user's own answer of 28 Dec to « Effacer les modèles K2-Horizon garés depuis
  septembre [...] Deux copies se retéléchargent ; la troisième n'a jamais tourné chez nous »:
  « OK pour tout ». Read at the source (the exported answers document), not from a relay.
- **Removed**, one named folder at a time, from the Hugging Face cache of the Ubuntu VM:
  `IFM/K2-Horizon-MoVA-36B-A4B` (74.92 GB, 3 revisions), `cyankiwi/...-AWQ-INT4` (24.27 GB),
  `urakozz/IFM-...-W4A16-AutoRound-GPTQ` (22.25 GB). Total 121.4 GB.
- **Checked before**: no hard link, no link in or out of the folders, no open file, no container
  mounting them, large blobs unread since 14 Dec.
- **Can they come back?** The first two repositories are still public (their `main` moved since;
  the old revisions are in the manifest). The third answers "not found": it cannot be downloaded again.
- **Kept**: the test checkpoints (`k2-quant-out` and its neighbours, about 21 GB). The question
  named the three copies only.

`MANIFEST.txt`: for each folder its size, revisions, and every file with its blob id (sha256 for the
large files) and size.
