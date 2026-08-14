"""Auditable template/contract reuse metrics for a prover inventory."""

from __future__ import annotations

import ast
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .contract_identity import (
    CONTRACT_IDENTITY_SCHEMA_VERSION,
    contract_provenance_identity,
    exact_contract_bundle,
    normalized_contract_bundle,
    semantic_contract_schema_id,
)
from .manifest import canonical_json, sha256_file, sha256_text


GENERALITY_REPORT_SCHEMA_VERSION = 1
NORMALIZATION_ID = "contract-shape-parameter-slots.v1"


class GeneralityError(ValueError):
    pass


def _dict(value: object, label: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise GeneralityError(f"{label} must be an object")
    return value


def _list(value: object, label: str) -> Sequence[object]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise GeneralityError(f"{label} must be an array")
    return value


def _template_call_locations(project_root: Path) -> tuple[dict[str, dict[str, object]], str]:
    family_root = project_root / "tools/cpython_specialize/templates/families"
    locations: dict[str, dict[str, object]] = {}
    source_payload: list[dict[str, str]] = []
    for path in sorted(family_root.glob("*.py")):
        source = path.read_text()
        relative = path.relative_to(project_root).as_posix()
        source_payload.append({"path": relative, "sha256": sha256_file(path)})
        tree = ast.parse(source, filename=str(path))
        lines = source.splitlines()
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            function = node.func
            call_name = (
                function.id
                if isinstance(function, ast.Name)
                else function.attr if isinstance(function, ast.Attribute) else None
            )
            if call_name != "TemplateSpec":
                continue
            keyword = next(
                (item for item in node.keywords if item.arg == "template_id"), None
            )
            if keyword is None or not isinstance(keyword.value, ast.Constant):
                raise GeneralityError(f"non-literal template_id in {relative}:{node.lineno}")
            template_id = keyword.value.value
            if not isinstance(template_id, str):
                raise GeneralityError(f"invalid template_id in {relative}:{node.lineno}")
            if template_id in locations:
                raise GeneralityError(f"duplicate TemplateSpec for {template_id}")
            end_line = getattr(node, "end_lineno", None)
            if not isinstance(end_line, int):
                raise GeneralityError(f"missing AST end line for {template_id}")
            semantic_lines = sum(
                bool(line.strip()) and not line.lstrip().startswith("#")
                for line in lines[node.lineno - 1 : end_line]
            )
            locations[template_id] = {
                "source_file": relative,
                "start_line": node.lineno,
                "end_line": end_line,
                "manual_semantic_loc": semantic_lines,
            }
    return locations, sha256_text(canonical_json(source_payload))


def _rule_identity(plan: Mapping[str, object]) -> str:
    positive = plan.get("positive_proof_binding")
    if isinstance(positive, Mapping):
        semantic = positive.get("nsir_semantic_sha256")
        if isinstance(semantic, str) and semantic:
            return "nsir:" + semantic
    return "rule:" + sha256_text(
        canonical_json(
            {
                "source_commit": plan.get("source_commit"),
                "source_file": plan.get("source_file"),
                "source_line": plan.get("source_line"),
                "nsir_fingerprint": plan.get("nsir_fingerprint"),
            }
        )
    )


def _bundle_records(counter: Counter[tuple[str, tuple[str, ...]]]) -> list[dict[str, object]]:
    return [
        {
            "template_id": template_id,
            "contracts": list(contracts),
            "member_count": count,
        }
        for (template_id, contracts), count in sorted(counter.items())
    ]


def _comparison(
    *,
    current_metrics: Mapping[str, object],
    current_templates: set[str],
    current_rules: set[str],
    current_normalized_bundles: set[str],
    previous: Mapping[str, object] | None,
    previous_path: Path | None,
) -> dict[str, object]:
    if previous is None:
        return {
            "status": "no-previous-run",
            "previous_report": None,
            "previous_report_sha256": None,
            "memorization_risk": "not-assessed",
        }
    previous_metrics = _dict(previous.get("metrics"), "previous metrics")
    previous_templates = set(map(str, _list(previous.get("template_ids"), "previous template_ids")))
    previous_rules = set(map(str, _list(previous.get("rule_semantic_ids"), "previous rule_semantic_ids")))
    previous_bundle_ids = set(
        map(str, _list(previous.get("normalized_bundle_ids"), "previous normalized_bundle_ids"))
    )
    new_templates = sorted(current_templates - previous_templates)
    new_rules = sorted(current_rules - previous_rules)
    new_bundles = sorted(current_normalized_bundles - previous_bundle_ids)
    rule_delta = int(current_metrics["specialization_rule_count"]) - int(
        previous_metrics.get("specialization_rule_count", 0)
    )
    template_delta = int(current_metrics["unique_template_count"]) - int(
        previous_metrics.get("unique_template_count", 0)
    )
    normalized_delta = int(current_metrics["normalized_bundle_count"]) - int(
        previous_metrics.get("normalized_bundle_count", 0)
    )
    # A new reusable schema should cover more than one new semantic rule.  This
    # flag does not prove overfitting; it identifies growth consistent with
    # one-new-schema-per-new-case memorization for manual review.
    memorization = bool(new_rules) and len(new_bundles) >= len(new_rules)
    return {
        "status": "compared",
        "previous_report": None if previous_path is None else previous_path.name,
        "previous_report_sha256": (
            None if previous_path is None else sha256_file(previous_path)
        ),
        "rule_count_delta": rule_delta,
        "template_count_delta": template_delta,
        "normalized_bundle_count_delta": normalized_delta,
        "new_rule_semantic_count": len(new_rules),
        "new_template_count": len(new_templates),
        "new_normalized_bundle_count": len(new_bundles),
        "new_templates": new_templates,
        "new_rule_semantic_ids": new_rules,
        "new_normalized_bundle_ids": new_bundles,
        "new_rules_per_new_template": (
            len(new_rules) / len(new_templates) if new_templates else None
        ),
        "memorization_risk": (
            "new-schema-per-new-rule" if memorization else "reuse-observed-or-no-growth"
        ),
    }


def build_generality_report(
    *,
    inventory: Mapping[str, object],
    inventory_path: Path,
    project_root: Path,
    previous: Mapping[str, object] | None = None,
    previous_path: Path | None = None,
) -> dict[str, object]:
    plans = [
        _dict(item, "plan") for item in _list(inventory.get("plans"), "inventory plans")
    ]
    manifest = _dict(inventory.get("run_manifest"), "inventory run_manifest")
    if manifest.get("selection_mode") != "all-discovered":
        raise GeneralityError("generality input is not an all-discovered inventory")
    discovered = _dict(inventory.get("discovery"), "inventory discovery")
    if discovered.get("source_complete") is not True:
        raise GeneralityError("generality input is not source-complete")
    matched = [plan for plan in plans if isinstance(plan.get("template_id"), str)]
    if len(matched) != len(plans):
        # Unsupported rules remain relevant to coverage, but bundle reuse is
        # defined only for instantiated plans.  Record both rather than hiding
        # the gap.
        instantiated_count = len(matched)
    else:
        instantiated_count = len(plans)

    template_counts = Counter(str(plan["template_id"]) for plan in matched)
    exact_counts: Counter[tuple[str, tuple[str, ...]]] = Counter()
    normalized_counts: Counter[tuple[str, tuple[str, ...]]] = Counter()
    all_contract_ids: set[str] = set()
    all_semantic_ids: set[str] = set()
    all_provenance_ids: set[str] = set()
    contract_selection_count = 0
    by_template_plans: dict[str, list[Mapping[str, object]]] = defaultdict(list)
    for plan in matched:
        template_id = str(plan["template_id"])
        contracts = list(_list(plan.get("contracts"), "plan contracts"))
        exact_counts[exact_contract_bundle(template_id, contracts)] += 1
        normalized_counts[normalized_contract_bundle(template_id, contracts)] += 1
        contract_selection_count += len(contracts)
        for contract in contracts:
            mapping = _dict(contract, "contract")
            all_contract_ids.add(str(mapping["contract_id"]))
            all_semantic_ids.add(semantic_contract_schema_id(mapping))
            all_provenance_ids.add(contract_provenance_identity(mapping))
        by_template_plans[template_id].append(plan)

    locations, family_source_hash = _template_call_locations(project_root)
    missing_locations = sorted(set(template_counts) - set(locations))
    if missing_locations:
        raise GeneralityError(
            "missing TemplateSpec source locations: " + ", ".join(missing_locations)
        )

    histogram = Counter(template_counts.values())
    template_details: list[dict[str, object]] = []
    for template_id, member_count in sorted(template_counts.items()):
        members = by_template_plans[template_id]
        contracts = [
            _dict(contract, "contract")
            for plan in members
            for contract in _list(plan.get("contracts"), "plan contracts")
        ]
        theorem_names = {
            str(value)
            for plan in members
            for value in (
                plan.get("positive_refinement_theorem"),
                plan.get("negative_witness_theorem"),
            )
            if isinstance(value, str) and value
        }
        theorem_instances = sum(
            isinstance(value, str) and bool(value)
            for plan in members
            for value in (
                plan.get("positive_refinement_theorem"),
                plan.get("negative_witness_theorem"),
            )
        )
        detail = dict(locations[template_id])
        detail.update(
            {
                "template_id": template_id,
                "member_count": member_count,
                "members": sorted(str(plan.get("opcode")) for plan in members),
                "contract_selection_count": len(contracts),
                "unique_contract_id_count": len(
                    {str(contract["contract_id"]) for contract in contracts}
                ),
                "unique_contract_schema_count": len(
                    {semantic_contract_schema_id(contract) for contract in contracts}
                ),
                "proof_theorem_instance_count": theorem_instances,
                "unique_proof_theorem_count": len(theorem_names),
                "proof_backends": sorted(
                    {
                        str(plan["rocq_backend"])
                        for plan in members
                        if isinstance(plan.get("rocq_backend"), str)
                    }
                ),
            }
        )
        template_details.append(detail)

    exact_records = _bundle_records(exact_counts)
    normalized_records = _bundle_records(normalized_counts)
    normalized_bundle_ids = {
        sha256_text(canonical_json(record | {"member_count": None}))
        for record in normalized_records
    }
    rule_ids = {_rule_identity(plan) for plan in plans}
    singleton = sum(size == 1 for size in template_counts.values())
    one_or_two = sum(size <= 2 for size in template_counts.values())
    metrics: dict[str, object] = {
        "specialization_rule_count": len(plans),
        "instantiated_rule_count": instantiated_count,
        "unique_template_count": len(template_counts),
        "singleton_template_count": singleton,
        "singleton_template_ratio": singleton / len(template_counts) if template_counts else 0.0,
        "one_or_two_member_template_count": one_or_two,
        "one_or_two_member_template_ratio": one_or_two / len(template_counts) if template_counts else 0.0,
        "rules_per_template": len(plans) / len(template_counts) if template_counts else 0.0,
        "contract_selection_count": contract_selection_count,
        "unique_contract_id_count": len(all_contract_ids),
        "unique_contract_provenance_identity_count": len(all_provenance_ids),
        "unique_contract_schema_count": len(all_semantic_ids),
        "exact_bundle_count": len(exact_counts),
        "singleton_exact_bundle_count": sum(count == 1 for count in exact_counts.values()),
        "normalized_bundle_count": len(normalized_counts),
        "singleton_normalized_bundle_count": sum(
            count == 1 for count in normalized_counts.values()
        ),
        "manual_semantic_loc": sum(
            int(detail["manual_semantic_loc"]) for detail in template_details
        ),
        "proof_theorem_instance_count": sum(
            int(detail["proof_theorem_instance_count"]) for detail in template_details
        ),
        "unique_proof_theorem_count": len(
            {
                str(value)
                for plan in matched
                for value in (
                    plan.get("positive_refinement_theorem"),
                    plan.get("negative_witness_theorem"),
                )
                if isinstance(value, str) and value
            }
        ),
    }
    comparison = _comparison(
        current_metrics=metrics,
        current_templates=set(template_counts),
        current_rules=rule_ids,
        current_normalized_bundles=normalized_bundle_ids,
        previous=previous,
        previous_path=previous_path,
    )
    report: dict[str, object] = {
        "schema_version": GENERALITY_REPORT_SCHEMA_VERSION,
        "report_id": "",
        "normalization": {
            "normalization_id": NORMALIZATION_ID,
            "contract_identity_schema_version": CONTRACT_IDENTITY_SCHEMA_VERSION,
            "kept": [
                "semantic_boundary",
                "ordered precondition subject/relation slots",
                "ordered postcondition subject/relation slots",
                "profile exclusions",
            ],
            "parameterized": ["predicate values"],
            "removed": ["contract_id", "source_contract", "source provenance"],
        },
        "input_binding": {
            "inventory": inventory_path.name,
            "inventory_sha256": sha256_file(inventory_path),
            "inventory_schema_version": inventory.get("schema_version"),
            "run_id": manifest.get("run_id"),
            "source_version": manifest.get("source_version"),
            "source_commit": manifest.get("source_commit"),
            "proof_implementation_sha256": manifest.get("proof_implementation_sha256"),
            "template_registry_sha256": manifest.get("template_registry_sha256"),
            "contract_registry_sha256": manifest.get("contract_registry_sha256"),
            "semantic_backend_sha256": manifest.get("semantic_backend_sha256"),
            "selected_contracts_sha256": manifest.get("selected_contracts_sha256"),
            "template_family_sources_sha256": family_source_hash,
        },
        "metrics": metrics,
        "template_size_histogram": {
            str(size): count for size, count in sorted(histogram.items())
        },
        "template_ids": sorted(template_counts),
        "rule_semantic_ids": sorted(rule_ids),
        "normalized_bundle_ids": sorted(normalized_bundle_ids),
        "templates": template_details,
        "exact_bundles": exact_records,
        "normalized_bundles": normalized_records,
        "comparison": comparison,
    }
    report["report_id"] = sha256_text(canonical_json({k: v for k, v in report.items() if k != "report_id"}))
    return report


def generality_report_errors(
    report: Mapping[str, object],
    *,
    inventory: Mapping[str, object],
    inventory_path: Path,
    project_root: Path,
    previous: Mapping[str, object] | None = None,
    previous_path: Path | None = None,
) -> tuple[str, ...]:
    try:
        expected = build_generality_report(
            inventory=inventory,
            inventory_path=inventory_path,
            project_root=project_root,
            previous=previous,
            previous_path=previous_path,
        )
    except (GeneralityError, KeyError, TypeError, ValueError, OSError) as error:
        return (str(error),)
    if dict(report) != expected:
        return ("generality report differs from recomputed inventory/source metrics",)
    return ()


def render_generality_markdown(report: Mapping[str, object]) -> str:
    metrics = _dict(report.get("metrics"), "metrics")
    binding = _dict(report.get("input_binding"), "input_binding")
    rows = (
        ("Specialization rules", metrics["specialization_rule_count"]),
        ("Unique templates", metrics["unique_template_count"]),
        ("Singleton templates", metrics["singleton_template_count"]),
        ("One/two-member templates", metrics["one_or_two_member_template_count"]),
        ("Rules/templates", f"{float(metrics['rules_per_template']):.2f}"),
        ("Contract selections", metrics["contract_selection_count"]),
        ("Unique exact contract IDs", metrics["unique_contract_id_count"]),
        ("Unique semantic contract schemas", metrics["unique_contract_schema_count"]),
        ("Exact bundles", metrics["exact_bundle_count"]),
        ("Singleton exact bundles", metrics["singleton_exact_bundle_count"]),
        ("Normalized bundles", metrics["normalized_bundle_count"]),
        ("Singleton normalized bundles", metrics["singleton_normalized_bundle_count"]),
        ("Manual semantic LOC", metrics["manual_semantic_loc"]),
        ("Proof theorem instances", metrics["proof_theorem_instance_count"]),
    )
    lines = [
        "# CPython specialization template generality",
        "",
        f"Report ID: `{report['report_id']}`  ",
        f"Inventory run: `{binding.get('run_id')}`  ",
        f"Source: `{binding.get('source_version')}` / `{binding.get('source_commit')}`",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|---|---:|",
        *(f"| {label} | {value} |" for label, value in rows),
        "",
        "Normalization treats predicate values as semantic parameters and removes exact contract IDs, source contracts, and provenance. Predicate subject/relation slots, semantic boundary, ordering, and exclusions remain part of the schema.",
        "",
        "## Template details",
        "",
        "| Template | Rules | Manual semantic LOC | Contract selections | Semantic schemas | Theorem instances |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for item in _list(report.get("templates"), "templates"):
        detail = _dict(item, "template")
        lines.append(
            "| {template_id} | {member_count} | {manual_semantic_loc} | "
            "{contract_selection_count} | {unique_contract_schema_count} | "
            "{proof_theorem_instance_count} |".format(**detail)
        )
    comparison = _dict(report.get("comparison"), "comparison")
    lines.extend(
        [
            "",
            "## Previous-run comparison",
            "",
            f"Status: `{comparison.get('status')}`  ",
            f"Memorization risk: `{comparison.get('memorization_risk')}`",
            "",
            "This diagnostic is evidence of reuse or a review warning; it is not by itself proof that a template was or was not overfit.",
            "",
        ]
    )
    return "\n".join(lines)

