from __future__ import annotations

from pathlib import Path

from workflow.scripts.write_provenance import source_tree_digest


def test_source_tree_digest_is_order_independent_and_content_sensitive(tmp_path):
    (tmp_path / "anneal" / "src").mkdir(parents=True)
    (tmp_path / "workflow").mkdir()
    first = tmp_path / "anneal" / "src" / "lib.rs"
    second = tmp_path / "workflow" / "Snakefile"
    first.write_text("pub fn value() -> u8 { 1 }\n")
    second.write_text("rule all:\n    input: []\n")

    digest_a, files_a = source_tree_digest(
        tmp_path, [Path("workflow"), Path("anneal/src")]
    )
    digest_b, files_b = source_tree_digest(
        tmp_path, [Path("anneal/src"), Path("workflow")]
    )
    first.write_text("pub fn value() -> u8 { 2 }\n")
    digest_c, files_c = source_tree_digest(
        tmp_path, [Path("anneal/src"), Path("workflow")]
    )

    assert digest_a == digest_b
    assert files_a == files_b == files_c == 2
    assert digest_c != digest_a


def test_provenance_does_not_record_a_node_name():
    source = Path(__file__).resolve().parents[1] / "scripts" / "write_provenance.py"
    text = source.read_text(encoding="utf-8")
    assert "platform.platform" not in text
    assert "platform.node" not in text
    assert "uname.nodename" not in text
    assert "kernel=" in text
    assert "machine=" in text


def test_source_tree_digest_ignores_generated_cache_files(tmp_path):
    source = tmp_path / "anneal" / "experiments"
    source.mkdir(parents=True)
    (source / "driver.py").write_text("BUDGET = 8000\n")
    cache = source / "__pycache__"
    cache.mkdir()
    (cache / "driver.pyc").write_bytes(b"first")

    digest_a, files_a = source_tree_digest(tmp_path, [Path("anneal/experiments")])
    (cache / "driver.pyc").write_bytes(b"second")
    digest_b, files_b = source_tree_digest(tmp_path, [Path("anneal/experiments")])

    assert digest_a == digest_b
    assert files_a == files_b == 1
