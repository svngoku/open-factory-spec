#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "jsonschema>=4.21",
#   "pyyaml>=6.0",
# ]
# ///
"""Validate one or more Software Factory directories against schemas/ and SPEC.md invariants."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = REPO_ROOT / "schemas"
SCHEMA_BASE_URI = "https://factory-spec.local/schemas/"


def load_yaml_strict(text: str, source: Path) -> Any:
    class UniqueKeyLoader(yaml.SafeLoader):
        pass

    def construct_mapping(loader: yaml.Loader, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        mapping: dict[Any, Any] = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            if key in mapping:
                raise ValueError(f"{source}: duplicate YAML mapping key {key!r}")
            mapping[key] = loader.construct_object(value_node, deep=deep)
        return mapping

    UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct_mapping)
    return yaml.load(text, Loader=UniqueKeyLoader)


def parse_frontmatter(path: Path) -> tuple[dict[str, Any], str]:
    normalized = path.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if not lines or lines[0] != "---":
        raise ValueError(f"{path}: Markdown file must start with an opening '---' frontmatter fence")
    try:
        end_idx = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError(f"{path}: missing closing '---' frontmatter fence") from exc
    fm_raw = "\n".join(lines[1:end_idx])
    body = "\n".join(lines[end_idx + 1 :])
    parsed = load_yaml_strict(fm_raw, path) if fm_raw.strip() else {}
    if not isinstance(parsed, dict):
        raise ValueError(f"{path}: YAML frontmatter must be a mapping")
    return parsed, body


def build_validators() -> dict[str, Draft202012Validator]:
    resources = []
    raw_schemas: dict[str, dict[str, Any]] = {}
    for schema_path in sorted(SCHEMAS_DIR.glob("*.schema.json")):
        doc = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(doc)
        raw_schemas[schema_path.name] = doc
        resources.append((f"{SCHEMA_BASE_URI}{schema_path.name}", Resource.from_contents(doc)))
    registry = Registry().with_resources(resources)
    return {
        name: Draft202012Validator(
            {"$ref": f"{SCHEMA_BASE_URI}{name}"},
            registry=registry,
        )
        for name in raw_schemas
    }


def validate_instance(validator: Draft202012Validator, instance: Any, path: Path, errors: list[str]) -> None:
    for err in sorted(validator.iter_errors(instance), key=lambda e: list(e.absolute_path)):
        loc = ".".join(str(p) for p in err.absolute_path) or "<root>"
        errors.append(f"{path} ({loc}): {err.message}")


def edge_targets(to_value: Any) -> list[str]:
    if isinstance(to_value, str):
        return [to_value]
    if isinstance(to_value, list):
        return [item["stage"] for item in to_value if isinstance(item, dict) and "stage" in item]
    return []


def validate_factory_tree(root: Path, validators: dict[str, Draft202012Validator]) -> list[str]:
    errors: list[str] = []
    factory_file = root / "factory.yaml"
    if not factory_file.is_file():
        return [f"{root}: missing required factory.yaml"]

    factory = load_yaml_strict(factory_file.read_text(encoding="utf-8"), factory_file)
    validate_instance(validators["factory.schema.json"], factory, factory_file, errors)

    workers: dict[str, dict[str, Any]] = {}
    workers_dir = root / "workers"
    if workers_dir.is_dir():
        for worker_md in sorted(workers_dir.glob("*/worker.md")):
            name = worker_md.parent.name
            fm, _ = parse_frontmatter(worker_md)
            validate_instance(validators["worker.schema.json"], fm, worker_md, errors)
            workers[name] = fm

    if not workers:
        errors.append(f"{root}: at least one workers/<name>/worker.md is required")
    foremen = [name for name, fm in workers.items() if fm.get("workerRole") == "foreman"]
    if len(foremen) != 1:
        errors.append(f"{root}: expected exactly 1 foreman worker, found {len(foremen)} ({foremen})")
    foreman_name = foremen[0] if len(foremen) == 1 else None

    runners: set[str] = set()
    runners_dir = root / "runners"
    if runners_dir.is_dir():
        for runner_file in sorted(runners_dir.glob("*.yaml")):
            runners.add(runner_file.stem)
            doc = load_yaml_strict(runner_file.read_text(encoding="utf-8"), runner_file)
            validate_instance(validators["runner.schema.json"], doc, runner_file, errors)

    for label, obj in [
        ("factory.yaml workerDefaults", factory.get("workerDefaults") or {}),
        ("factory.yaml scorerDefaults", factory.get("scorerDefaults") or {}),
        *((f"workers/{n}/worker.md", fm) for n, fm in workers.items()),
    ]:
        r_ref = obj.get("runner")
        if isinstance(r_ref, str) and r_ref not in runners:
            errors.append(f"{root} ({label}): unknown runner {r_ref!r} (expected runners/{r_ref}.yaml)")

    declared_repos = {
        (r.get("owner"), r.get("name"))
        for r in (factory.get("repositories") or [])
        if isinstance(r, dict)
    }
    for n, fm in workers.items():
        for req in fm.get("requiredRepos") or []:
            key = (req.get("owner"), req.get("name"))
            if key not in declared_repos:
                errors.append(f"{root}/workers/{n}/worker.md: requiredRepos entry {key} not declared in factory.yaml")

    webhooks_dir = root / "webhooks"
    if webhooks_dir.is_dir():
        for wh_file in sorted(webhooks_dir.glob("*.yaml")):
            doc = load_yaml_strict(wh_file.read_text(encoding="utf-8"), wh_file)
            validate_instance(validators["webhook.schema.json"], doc, wh_file, errors)

    all_stages: set[str] = set()
    blueprint = factory.get("blueprint")
    if isinstance(blueprint, dict):
        for name, fm in workers.items():
            if "spawnableBy" in fm:
                errors.append(f"{root}/workers/{name}/worker.md: spawnableBy is disallowed when factory.yaml declares a blueprint")
        if foreman_name and blueprint.get("worker") != foreman_name:
            errors.append(f"{factory_file}: blueprint.worker ({blueprint.get('worker')!r}) must name the foreman worker ({foreman_name!r})")

        def check_scope(scope: dict[str, Any], scope_label: str, ancestor_workers: list[str], nested: bool) -> None:
            scope_worker = scope.get("worker")
            if scope_worker not in workers:
                errors.append(f"{factory_file} ({scope_label}): unknown worker {scope_worker!r}")
            if nested and foreman_name and scope_worker == foreman_name:
                errors.append(f"{factory_file} ({scope_label}): root foreman {foreman_name!r} must not be staffed in a nested scope")
            if scope_worker in ancestor_workers:
                errors.append(f"{factory_file} ({scope_label}): cyclic worker containment for {scope_worker!r}")

            stages = scope.get("stages") or {}
            sibling_names = set(stages.keys())
            start_targets = edge_targets((scope.get("start") or {}).get("to"))
            for target in start_targets:
                if target == "end" or target not in sibling_names:
                    errors.append(f"{factory_file} ({scope_label}.start.to): invalid entry target {target!r}")

            adj: dict[str, list[str]] = {"start": start_targets}
            for stage_name, stage in stages.items():
                if stage_name in all_stages:
                    errors.append(f"{factory_file}: duplicate blueprint stage name {stage_name!r}")
                all_stages.add(stage_name)
                st_worker = stage.get("worker")
                if st_worker not in workers:
                    errors.append(f"{factory_file} (stage {stage_name!r}): unknown worker {st_worker!r}")
                if nested and foreman_name and st_worker == foreman_name:
                    errors.append(f"{factory_file} (stage {stage_name!r}): root foreman {foreman_name!r} must not be staffed inside a nested scope")

                prompt = stage.get("prompt")
                if isinstance(prompt, dict) and "file" in prompt:
                    prompt_path = root / prompt["file"]
                    if not prompt_path.is_file():
                        errors.append(f"{factory_file} (stage {stage_name!r}): missing prompt file {prompt['file']!r}")

                targets = edge_targets(stage.get("to"))
                for target in targets:
                    if target != "end" and target not in sibling_names:
                        errors.append(f"{factory_file} (stage {stage_name!r}.to): target {target!r} is neither a sibling stage nor 'end'")
                adj[stage_name] = targets

                if "stages" in stage:
                    check_scope(stage, f"{scope_label}.{stage_name}", [*ancestor_workers, scope_worker], nested=True)

            # Verify 'end' is reachable from 'start'
            seen: set[str] = set()
            stack = ["start"]
            while stack:
                node = stack.pop()
                if node in seen:
                    continue
                seen.add(node)
                for nxt in adj.get(node, []):
                    if nxt not in seen:
                        stack.append(nxt)
            if "end" not in seen:
                errors.append(f"{factory_file} ({scope_label}): 'end' is not reachable from 'start'")

        check_scope(blueprint, "blueprint", [], nested=False)

    automations_dir = root / "automations"
    if automations_dir.is_dir():
        for auto_md in sorted(automations_dir.glob("*/automation.md")):
            fm, _ = parse_frontmatter(auto_md)
            validate_instance(validators["automation.schema.json"], fm, auto_md, errors)
            if "worker" in fm and fm["worker"] not in workers:
                errors.append(f"{auto_md}: unknown worker {fm['worker']!r}")
            if "stage" in fm:
                if not blueprint:
                    errors.append(f"{auto_md}: targeting stage requires a blueprint in factory.yaml")
                elif fm["stage"] not in all_stages:
                    errors.append(f"{auto_md}: unknown blueprint stage {fm['stage']!r}")

    scorer_names: set[str] = set()
    scorers_dir = root / "scorers"
    if scorers_dir.is_dir():
        for scorer_md in sorted(scorers_dir.glob("*/scorer.md")):
            fm, body = parse_frontmatter(scorer_md)
            validate_instance(validators["scorer.schema.json"], fm, scorer_md, errors)
            if not body.strip():
                errors.append(f"{scorer_md}: scorer Markdown rubric body must be non-empty")
            sc_name = fm.get("name")
            if sc_name in scorer_names:
                errors.append(f"{scorer_md}: duplicate scorer name {sc_name!r}")
            if sc_name:
                scorer_names.add(sc_name)
            labels = fm.get("labels") or []
            passing = fm.get("passingScore", 0)
            if labels:
                if not any(l.get("score", -1) >= passing for l in labels):
                    errors.append(f"{scorer_md}: at least one label must have score >= passingScore ({passing})")
                if not any(l.get("score", 2) < passing for l in labels):
                    errors.append(f"{scorer_md}: at least one label must have score < passingScore ({passing})")
            for w in fm.get("workers") or []:
                if w not in workers:
                    errors.append(f"{scorer_md}: unknown worker {w!r}")
            for st in fm.get("stages") or []:
                if st not in all_stages:
                    errors.append(f"{scorer_md}: unknown stage {st!r}")

    suite_names: set[str] = set()
    benchmarks_dir = root / "benchmarks"
    if benchmarks_dir.is_dir():
        for suite_file in sorted(benchmarks_dir.glob("*/suite.yaml")):
            suite_dir = suite_file.parent
            doc = load_yaml_strict(suite_file.read_text(encoding="utf-8"), suite_file)
            validate_instance(validators["benchmark-suite.schema.json"], doc, suite_file, errors)
            s_name = doc.get("name")
            if s_name in suite_names:
                errors.append(f"{suite_file}: duplicate suite name {s_name!r}")
            if s_name:
                suite_names.add(s_name)
            if "worker" in doc and doc["worker"] not in workers:
                errors.append(f"{suite_file}: unknown worker {doc['worker']!r}")
            if "stage" in doc and doc["stage"] not in all_stages:
                errors.append(f"{suite_file}: unknown stage {doc['stage']!r}")
            for cfg in doc.get("configurations") or []:
                for w_ov in cfg.get("workers") or []:
                    if w_ov.get("worker") not in workers:
                        errors.append(f"{suite_file}: unknown worker {w_ov.get('worker')!r} in configuration {cfg.get('name')!r}")
            tasks_dir = suite_dir / "tasks"
            task_files = {p.stem: p for p in sorted(tasks_dir.glob("*.yaml"))} if tasks_dir.is_dir() else {}
            declared_tasks = doc.get("tasks") or []
            if set(declared_tasks) != set(task_files.keys()):
                errors.append(
                    f"{suite_file}: suite tasks {declared_tasks} must match tasks/*.yaml files {sorted(task_files.keys())} 1:1"
                )
            for slug, task_path in task_files.items():
                task_doc = load_yaml_strict(task_path.read_text(encoding="utf-8"), task_path)
                validate_instance(validators["benchmark-task.schema.json"], task_doc, task_path, errors)

    return errors


def main(argv: list[str]) -> int:
    targets = [Path(arg) for arg in argv[1:]] or sorted(
        p.parent for p in (REPO_ROOT / "examples").glob("*/factory.yaml")
    )
    validators = build_validators()
    total_errors = 0
    for target in targets:
        errs = validate_factory_tree(target.resolve(), validators)
        if errs:
            total_errors += len(errs)
            for err in errs:
                print(f"ERROR: {err}", file=sys.stderr)
        else:
            print(f"OK: {target}")
    return 1 if total_errors else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
