"""Validate a merged campaign config and every repro.yaml it names."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

from workflow.scripts.config_stack import default_stack, load_stack
from workflow.scripts.vendor_pin import commit_from_gitrepo


def _schema(root: Path, name: str) -> dict:
    path = root / "workflow" / "schemas" / name
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def validate_config(config: dict, root: Path) -> None:
    pin = commit_from_gitrepo((root / "anneal" / ".gitrepo").read_text(encoding="utf-8"))
    config["anneal_commit"] = pin
    config["anneal_source_commit"] = pin
    Draft202012Validator(_schema(root, "config.schema.yaml")).validate(config)
    repro_schema = _schema(root, "repro.schema.yaml")
    for entry in config["repro_campaigns"]:
        path = root / entry["path"]
        if not path.is_file():
            raise SystemExit(f"repro.yaml is missing: {entry['path']}")
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
        Draft202012Validator(repro_schema).validate(document)
        handoff = root / entry["handoff"]
        if not handoff.is_dir():
            raise SystemExit(f"campaign handoff is missing: {entry['handoff']}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--configfile", type=Path, action="append", default=[])
    args = parser.parse_args()
    root = args.root
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    paths = args.configfile or default_stack(root, args.smoke)
    validate_config(load_stack(paths), root)
    print(f"config ok ({len(paths)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
