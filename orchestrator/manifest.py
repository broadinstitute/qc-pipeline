import os
from dataclasses import dataclass

import yaml

VALID_ON_FAIL = {"block", "flag", "continue"}


@dataclass(frozen=True)
class Step:
    id: int
    script: str
    on_fail: str


@dataclass(frozen=True)
class ResolvedPipeline:
    name: str
    environment: str
    steps: list


def load_yaml(path):
    with open(path) as f:
        return yaml.safe_load(f)


def validate_pipeline(manifest):
    if not isinstance(manifest, dict):
        raise ValueError("pipeline manifest must be a mapping")
    if "name" not in manifest:
        raise ValueError("pipeline manifest missing 'name'")
    steps = manifest.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError("pipeline manifest must have a non-empty 'steps' list")
    seen = set()
    for step in steps:
        for key in ("id", "script", "on_fail"):
            if key not in step:
                raise ValueError(f"step missing '{key}': {step!r}")
        if not isinstance(step["id"], int):
            raise ValueError(f"step id must be an int: {step!r}")
        if step["id"] in seen:
            raise ValueError(f"duplicate step id: {step['id']}")
        seen.add(step["id"])
        if step["on_fail"] not in VALID_ON_FAIL:
            raise ValueError(
                f"invalid on_fail {step['on_fail']!r}; must be one of {sorted(VALID_ON_FAIL)}"
            )


def resolve_pipeline(name, pipelines_dir, _seen=None):
    if _seen is None:
        _seen = set()
    if name in _seen:
        raise ValueError(f"circular extends detected involving pipeline {name!r}")
    _seen = _seen | {name}
    manifest = load_yaml(os.path.join(pipelines_dir, f"{name}.yaml"))
    validate_pipeline(manifest)
    base = None
    steps_by_id = {}
    if manifest.get("extends"):
        base = resolve_pipeline(manifest["extends"], pipelines_dir, _seen)
        steps_by_id = {s.id: s for s in base.steps}
    for step in manifest["steps"]:
        steps_by_id[step["id"]] = Step(step["id"], step["script"], step["on_fail"])
    steps = [steps_by_id[i] for i in sorted(steps_by_id)]
    environment = manifest.get("environment") or (base.environment if base else "default")
    return ResolvedPipeline(manifest["name"], environment, steps)
