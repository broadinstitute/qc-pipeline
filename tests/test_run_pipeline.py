import json
import os

from orchestrator.run_pipeline import run_pipeline

REPO = os.path.join(os.path.dirname(__file__), "..")
FIXTURES = os.path.join(REPO, "fixtures")


def test_run_default_pipeline_end_to_end(tmp_path):
    out = tmp_path / "out"
    code = run_pipeline(
        input_path=os.path.join(FIXTURES, "sample_gwas.tsv"),
        repo_dir=REPO,
        params_path=os.path.join(FIXTURES, "params.json"),
        pipeline_name="default",
        out_dir=str(out),
    )
    assert code == 0

    filtered = (out / "gwas_filtered.tsv").read_text().strip().splitlines()
    assert len(filtered) == 4  # header + 3 valid rows

    assert (out / "qc_report.html").exists()

    result = json.loads((out / "result.json").read_text())
    assert result["status"] == "completed"
    assert result["overall_verdict"] == "warn"
    assert [s["step"] for s in result["steps"]] == ["row_check.py", "qc_report.py"]
    assert result["outputs"]["qc_report"] == "qc_report.html"


def test_on_fail_block_stops_pipeline(tmp_path):
    # A pipeline whose first step always emits verdict=fail with on_fail=block
    # must stop before the report step and return a non-zero code.
    failing = tmp_path / "repo"
    (failing / "scripts" / "default").mkdir(parents=True)
    (failing / "pipelines").mkdir()
    (failing / "resources").mkdir()

    (failing / "scripts" / "default" / "always_fail.py").write_text(
        "import argparse, json\n"
        "ap = argparse.ArgumentParser()\n"
        "for a in ('--input','--resources','--params','--log'):\n"
        "    ap.add_argument(a, required=True)\n"
        "args, _ = ap.parse_known_args()\n"
        "json.dump({'step':'always_fail.py','verdict':'fail','metrics':{},'messages':['boom'],'artifacts':[]}, open(args.log,'w'))\n"
    )
    (failing / "pipelines" / "blocky.yaml").write_text(
        "name: blocky\nenvironment: default\nsteps:\n"
        "  - id: 1\n    script: default/always_fail.py\n    on_fail: block\n"
        "  - id: 2\n    script: default/qc_report.py\n    on_fail: flag\n"
    )

    import shutil
    shutil.copyfile(
        os.path.join(REPO, "scripts", "default", "qc_report.py"),
        failing / "scripts" / "default" / "qc_report.py",
    )
    shutil.copytree(os.path.join(REPO, "orchestrator"), failing / "orchestrator")

    out = tmp_path / "out"
    code = run_pipeline(
        input_path=os.path.join(FIXTURES, "sample_gwas.tsv"),
        repo_dir=str(failing),
        params_path=os.path.join(FIXTURES, "params.json"),
        pipeline_name="blocky",
        out_dir=str(out),
    )
    assert code == 1
    result = json.loads((out / "result.json").read_text())
    assert result["status"] == "failed"
    assert result["overall_verdict"] == "fail"
    assert [s["step"] for s in result["steps"]] == ["always_fail.py"]  # report never ran
    assert not (out / "qc_report.html").exists()


def test_on_fail_continue_is_ignored_by_overall_verdict(tmp_path):
    # A step whose on_fail=continue emits verdict=fail. Per spec section 5.1,
    # "continue" means the failure is ignored entirely: the pipeline must not
    # stop, and the failure must not drive the overall verdict — even though
    # the step's log is still recorded for transparency.
    continuing = tmp_path / "repo"
    (continuing / "scripts" / "default").mkdir(parents=True)
    (continuing / "pipelines").mkdir()
    (continuing / "resources").mkdir()

    (continuing / "scripts" / "default" / "always_fail.py").write_text(
        "import argparse, json\n"
        "ap = argparse.ArgumentParser()\n"
        "for a in ('--input','--resources','--params','--log'):\n"
        "    ap.add_argument(a, required=True)\n"
        "args, _ = ap.parse_known_args()\n"
        "json.dump({'step':'always_fail.py','verdict':'fail','metrics':{},'messages':['boom'],'artifacts':[]}, open(args.log,'w'))\n"
    )
    (continuing / "pipelines" / "continuey.yaml").write_text(
        "name: continuey\nenvironment: default\nsteps:\n"
        "  - id: 1\n    script: default/always_fail.py\n    on_fail: continue\n"
        "  - id: 2\n    script: default/qc_report.py\n    on_fail: flag\n"
    )

    import shutil
    shutil.copyfile(
        os.path.join(REPO, "scripts", "default", "qc_report.py"),
        continuing / "scripts" / "default" / "qc_report.py",
    )
    shutil.copytree(os.path.join(REPO, "orchestrator"), continuing / "orchestrator")

    out = tmp_path / "out"
    code = run_pipeline(
        input_path=os.path.join(FIXTURES, "sample_gwas.tsv"),
        repo_dir=str(continuing),
        params_path=os.path.join(FIXTURES, "params.json"),
        pipeline_name="continuey",
        out_dir=str(out),
    )
    assert code == 0
    result = json.loads((out / "result.json").read_text())
    assert result["status"] == "completed"
    assert result["overall_verdict"] != "fail"
    assert result["overall_verdict"] == "pass"
    assert [s["step"] for s in result["steps"]] == ["always_fail.py", "qc_report.py"]
    assert (out / "qc_report.html").exists()
