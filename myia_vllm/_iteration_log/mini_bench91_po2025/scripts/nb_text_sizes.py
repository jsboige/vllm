#!/usr/bin/env python
"""Text size of a notebook at a pinned commit: markdown and code, outputs excluded. No model call.

Reads the blob through `git show` from a clone of the notebooks repository; the clone's working
tree is not touched.

Usage (from any directory)::

    python -I nb_text_sizes.py <clone> <commit> <folder> <notebook.ipynb> [<notebook.ipynb> ...]

Example: clone D:/dev/CoursIA, commit b19711be..., folder MyIA.AI.Notebooks/Sudoku, four notebooks.
"""

import json
import subprocess
import sys


def main():
    if len(sys.argv) < 5:
        print(__doc__.strip().splitlines()[0], file=sys.stderr)
        return 2
    repo, commit, folder = sys.argv[1:4]
    for name in sys.argv[4:]:
        raw = subprocess.run(["git", "-C", repo, "show", f"{commit}:{folder}/{name}"],
                             capture_output=True, check=True).stdout
        notebook = json.loads(raw.decode("utf-8"))
        cells = notebook["cells"]
        code = [cell for cell in cells if cell["cell_type"] == "code"]
        markdown = [cell for cell in cells if cell["cell_type"] == "markdown"]
        other = len(cells) - len(code) - len(markdown)
        text = "".join("".join(cell["source"]) + "\n" for cell in cells)
        code_text = "".join("".join(cell["source"]) + "\n" for cell in code)
        print(f"{name}: stored {len(raw)} bytes; cells {len(cells)} (code {len(code)}, markdown {len(markdown)}, "
              f"other {other}); text without outputs {len(text)} chars, of which code {len(code_text)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
