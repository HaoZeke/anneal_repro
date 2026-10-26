from pathlib import Path


def test_ci_runs_the_locked_workflow_suite() -> None:
    root = Path(__file__).resolve().parents[2]
    workflow = (root / ".github/workflows/verify.yml").read_text(encoding="utf-8")

    assert "actions/checkout@v6" in workflow
    assert "prefix-dev/setup-pixi@v0.10.0" in workflow
    assert "locked: true" in workflow
    assert "environments: default" in workflow
    assert "pixi run -e default python -m pytest -q workflow/tests" in workflow
    assert "snakefmt --check workflow" in workflow
    assert "snakemake --lint --configfile config/smoke.yaml" in workflow
    assert "snakemake -n --cores 1 everything --configfile config/smoke.yaml" in workflow
    assert "snakemake --cores 1 smoke --configfile config/smoke.yaml" in workflow
    assert "workflow.scripts.validate_config --smoke" in workflow
    assert "workflow.scripts.validate_config" in workflow
