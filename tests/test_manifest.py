import os

import pytest

from orchestrator.manifest import (
    Step,
    ResolvedPipeline,
    validate_pipeline,
    resolve_pipeline,
)

PIPELINES_DIR = os.path.join(os.path.dirname(__file__), "..", "pipelines")


def test_validate_pipeline_accepts_good_manifest():
    validate_pipeline(
        {"name": "x", "steps": [{"id": 1, "script": "a.py", "on_fail": "block"}]}
    )


@pytest.mark.parametrize(
    "bad",
    [
        {"steps": [{"id": 1, "script": "a.py", "on_fail": "block"}]},  # no name
        {"name": "x", "steps": []},  # empty steps
        {"name": "x", "steps": [{"id": 1, "script": "a.py"}]},  # missing on_fail
        {"name": "x", "steps": [{"id": 1, "script": "a.py", "on_fail": "nope"}]},
        {
            "name": "x",
            "steps": [
                {"id": 1, "script": "a.py", "on_fail": "block"},
                {"id": 1, "script": "b.py", "on_fail": "block"},
            ],
        },  # duplicate id
    ],
)
def test_validate_pipeline_rejects_bad(bad):
    with pytest.raises(ValueError):
        validate_pipeline(bad)


def test_resolve_default_pipeline():
    pipeline = resolve_pipeline("default", PIPELINES_DIR)
    assert isinstance(pipeline, ResolvedPipeline)
    assert pipeline.name == "default"
    assert pipeline.environment == "default"
    assert pipeline.steps == [
        Step(1, "default/row_check.py", "block"),
        Step(2, "default/qc_report.py", "flag"),
    ]


def test_resolve_extends_overrides_step_and_inherits_rest():
    pipeline = resolve_pipeline("test", PIPELINES_DIR)
    assert pipeline.name == "test"
    # environment inherited from base
    assert pipeline.environment == "default"
    # step 1 overridden (on_fail flag), step 2 inherited from default
    assert pipeline.steps == [
        Step(1, "default/row_check.py", "flag"),
        Step(2, "default/qc_report.py", "flag"),
    ]


def test_resolve_pipeline_rejects_circular_extends(tmp_path):
    (tmp_path / "a.yaml").write_text(
        "name: a\nextends: b\nsteps:\n  - id: 1\n    script: default/x.py\n    on_fail: block\n"
    )
    (tmp_path / "b.yaml").write_text(
        "name: b\nextends: a\nsteps:\n  - id: 2\n    script: default/y.py\n    on_fail: block\n"
    )
    with pytest.raises(ValueError):
        resolve_pipeline("a", str(tmp_path))
