"""Split a concatenated XYZ trajectory into one file per frame."""

import sys
from pathlib import Path


def frames(text):
    lines = text.splitlines()
    index = 0
    found = []
    while index < len(lines):
        raw = lines[index].strip()
        if not raw:
            index += 1
            continue
        try:
            count = int(raw)
        except ValueError:
            index += 1
            continue
        block = lines[index : index + 2 + count]
        if len(block) < 2 + count:
            break
        found.append("\n".join(block) + "\n")
        index += 2 + count
    return found


def main():
    source = Path(sys.argv[1])
    out = Path(sys.argv[2])
    count_path = Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    if not source.is_file():
        count_path.write_text("0\n")
        return
    pieces = frames(source.read_text(errors="replace"))
    for number, piece in enumerate(pieces):
        (out / f"f{number:04d}.xyz").write_text(piece)
    count_path.write_text(f"{len(pieces)}\n")


if __name__ == "__main__":
    main()
