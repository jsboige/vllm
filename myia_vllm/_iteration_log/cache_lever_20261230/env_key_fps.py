"""Print the name and sha256[:12] fingerprint of every API-key variable of the env file.

Values are never written out.
"""
import hashlib
import pathlib

ENV_FILE = pathlib.Path("D:/vllm/myia_vllm/.env")


def fp(v: str) -> str:
    return hashlib.sha256(v.encode("utf-8")).hexdigest()[:12]


def main() -> None:
    n = 0
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        if "KEY" not in s.split("=", 1)[0].upper():
            continue
        name, v = s.split("=", 1)
        v = v.strip().strip('"').strip("'")
        n += 1
        print(f"{name.strip():32s} {fp(v) if v else '(empty)'}")
    print("key variables:", n)


if __name__ == "__main__":
    main()
