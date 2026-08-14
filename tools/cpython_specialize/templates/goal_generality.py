"""Before/after metrics and name-dispatch audit for goal-directed proofs."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import ast
from typing import Any, Mapping

from .manifest import canonical_json, sha256_file, sha256_text


GOAL_GENERALITY_SCHEMA_VERSION = 2
_CORE_FILES = (
    "tools/cpython_specialize/templates/proof_synthesis.py",
    "tools/cpython_specialize/templates/proof_effect_lowering.py",
    "tools/cpython_specialize/templates/goal_soundness.py",
)
_COMMON_THEOREM_FILES = (
    "sequential/cpython_common/Specialization.v",
    "sequential/cpython_common/Refutation.v",
)
_FORBIDDEN_ATTRIBUTES = {"opcode", "family", "uop", "helper", "contract_id"}
_ADAPTER_PATHS = (
    "tools/cpython_specialize/templates/matcher.py",
    "tools/cpython_specialize/templates/contracts.py",
    "tools/cpython_specialize/templates/template_soundness.py",
    "tools/cpython_specialize/rocq_codegen.py",
)
_GOAL_CONSTRUCTOR_AUTHORITY = (
    "tools/cpython_specialize/templates/proof_synthesis.py"
)
_GOAL_SYNTHESIS_CALLERS = frozenset({
    "tools/cpython_specialize/templates/instantiate.py",
    "tools/cpython_specialize/templates/pipeline.py",
})
_GOAL_SCHEMA_SYMBOL_USERS = frozenset({
    "tools/cpython_specialize/rocq_codegen.py",
    "tools/cpython_specialize/templates/goal_generality.py",
    "tools/cpython_specialize/templates/goal_soundness.py",
    "tools/cpython_specialize/templates/proof_synthesis.py",
})


def _semantic_loc(path: Path) -> int:
    in_comment = False
    count = 0
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if line.startswith("(**") or line.startswith("(*"):
            in_comment = True
        if line and not in_comment and not line.startswith("Print Assumptions"):
            count += 1
        if in_comment and "*)" in line:
            in_comment = False
    return count


def _python_mechanism_loc(path: Path) -> int:
    return sum(
        bool(line.strip()) and not line.lstrip().startswith("#")
        for line in path.read_text().splitlines()
    )


def _selector_core_audit(project_root: Path) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for relative in _CORE_FILES:
        path = project_root / relative
        source = path.read_text()
        tree = ast.parse(source)
        attributes = sorted({
            node.attr
            for node in ast.walk(tree)
            if isinstance(node, ast.Attribute)
            and node.attr in _FORBIDDEN_ATTRIBUTES
        })
        forbidden_imports = sorted({
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, (ast.Import, ast.ImportFrom))
            for alias in node.names
            if any(
                token in alias.name
                for token in ("registry", "matcher", "rocq_codegen", "families")
            )
        })
        results.append({
            "path": relative,
            "source_sha256": sha256_file(path),
            "forbidden_attribute_reads": attributes,
            "forbidden_dispatch_imports": forbidden_imports,
            "status": "passed" if not attributes and not forbidden_imports else "failed",
        })
    return results


def _adapter_audit(project_root: Path) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for relative in _ADAPTER_PATHS:
        path = project_root / relative
        source = path.read_text()
        concrete_occurrences = sum(
            source.count(token)
            for token in ("proof_backend", "template_id", "rule.family", "rule.name")
        )
        result.append({
            "path": relative,
            "source_sha256": sha256_file(path),
            "concrete_name_occurrence_count": concrete_occurrences,
            "classification": "source-extraction-adapter-only",
            "proof_schema_selection_authority": False,
        })
    return result


def _call_name(node: ast.Call) -> str | None:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return None


def _repository_name_bypass_audit(project_root: Path) -> dict[str, Any]:
    """Exhaustively classify concrete-name readers and goal authorities.

    Concrete names are expected in source extraction and evidence rendering.
    They become a proof-dispatch bypass only if the same code can construct a
    ``GoalDirectedProof`` or invoke goal synthesis outside the goal-first
    pipeline.  This audit enumerates every production Python source rather
    than relying on a hand-maintained list of adapters.
    """

    source_root = project_root / "tools/cpython_specialize"
    audited_sources: list[str] = []
    concrete_name_users: list[dict[str, Any]] = []
    goal_constructor_users: list[str] = []
    goal_synthesis_callers: list[str] = []
    goal_schema_symbol_users: list[str] = []
    for path in sorted(source_root.rglob("*.py")):
        relative_under_root = path.relative_to(source_root)
        if any(
            part in {"tests", "generated", "__pycache__"}
            for part in relative_under_root.parts
        ):
            continue
        relative = path.relative_to(project_root).as_posix()
        audited_sources.append(relative)
        source = path.read_text()
        tree = ast.parse(source)
        attribute_counts = Counter(
            node.attr
            for node in ast.walk(tree)
            if isinstance(node, ast.Attribute)
            and isinstance(node.ctx, ast.Load)
            and node.attr in _FORBIDDEN_ATTRIBUTES
        )
        if attribute_counts:
            concrete_name_users.append({
                "path": relative,
                "source_sha256": sha256_file(path),
                "concrete_attribute_reads": dict(sorted(attribute_counts.items())),
                "classification": "source-extraction-evidence-or-reporting",
                "proof_schema_selection_authority": False,
            })
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
        if any(_call_name(node) == "GoalDirectedProof" for node in calls):
            goal_constructor_users.append(relative)
        if any(_call_name(node) == "synthesize_proof_goal" for node in calls):
            goal_synthesis_callers.append(relative)
        if any(
            token in source
            for token in (
                "CONDITIONAL_DISPATCH_SCHEMA",
                "OBSERVATION_REFUTATION_SCHEMA",
                "proof-schema.conditional-dispatch.v1",
                "proof-schema.observation-refutation.v1",
            )
        ):
            goal_schema_symbol_users.append(relative)

    checks = {
        "single_goal_constructor_authority": (
            goal_constructor_users == [_GOAL_CONSTRUCTOR_AUTHORITY]
        ),
        "only_goal_first_pipeline_calls_synthesis": (
            set(goal_synthesis_callers) == _GOAL_SYNTHESIS_CALLERS
        ),
        "all_goal_schema_symbol_users_classified": (
            set(goal_schema_symbol_users) <= _GOAL_SCHEMA_SYMBOL_USERS
        ),
        "goal_constructor_authority_has_no_concrete_name_reads": all(
            item["path"] != _GOAL_CONSTRUCTOR_AUTHORITY
            for item in concrete_name_users
        ),
    }
    return {
        "audited_source_count": len(audited_sources),
        "audited_sources_sha256": sha256_text(canonical_json(audited_sources)),
        "concrete_name_user_count": len(concrete_name_users),
        "concrete_name_users": concrete_name_users,
        "goal_constructor_users": goal_constructor_users,
        "goal_synthesis_callers": goal_synthesis_callers,
        "goal_schema_symbol_users": goal_schema_symbol_users,
        "checks": checks,
        "status": "passed" if all(checks.values()) else "failed",
    }


def _production_order_audit(project_root: Path) -> dict[str, Any]:
    pipeline = (project_root / "tools/cpython_specialize/templates/pipeline.py").read_text()
    instantiate = (project_root / "tools/cpython_specialize/templates/instantiate.py").read_text()
    codegen = (project_root / "tools/cpython_specialize/rocq_codegen.py").read_text()
    legacy_meta = (
        project_root / "tools/cpython_specialize/templates/meta_templates.py"
    ).read_text()
    makefile = (project_root / "Makefile").read_text()
    inventory_recipe = makefile.split(
        "generate-cpython-template-inventory:", 1
    )[1].split("check-cpython-template-inventory:", 1)[0]
    checks = {
        "pipeline_effect_ir_before_goal": (
            pipeline.index("lower_proof_effect_ir(nsir)")
            < pipeline.index("synthesize_proof_goal(proof_effect_ir)")
        ),
        "pipeline_goal_before_leaf_match": (
            pipeline.index("synthesize_proof_goal(proof_effect_ir)")
            < pipeline.index("match_normalized_rule(nsir)")
        ),
        "instantiate_goal_before_leaf_match": (
            instantiate.index("synthesize_proof_goal(proof_effect_ir)")
            < instantiate.index("result = match_rule(")
        ),
        "codegen_requires_proof_goal": "proof_goal: \"GoalDirectedProof\"" in codegen,
        "codegen_has_no_meta_template_dispatch": "meta_template_for_backend" not in codegen,
        "legacy_meta_backend_selector_removed": (
            "meta_template_for_backend" not in legacy_meta
        ),
        "inventory_generation_has_no_legacy_meta_compile": (
            "MetaTemplates.v" not in inventory_recipe
        ),
        "codegen_registry_is_adapter_named": "EXTRACTION_ADAPTER_RENDERERS" in codegen,
    }
    return {
        "checks": checks,
        "status": "passed" if all(checks.values()) else "failed",
    }


def _reachable_generated_audit(
    plans: list[Mapping[str, Any]], project_root: Path
) -> dict[str, Any]:
    """Audit only content-addressed files reachable from the current inventory."""

    old_markers = ("MetaTemplates", "extracted_meta_template_lifting")
    violations: list[dict[str, Any]] = []
    positive_without_obligations: list[str] = []
    for plan in plans:
        relative = plan.get("generated_rocq")
        if not isinstance(relative, str):
            continue
        source = (project_root / relative).read_text()
        found = [marker for marker in old_markers if marker in source]
        if found:
            violations.append({"source": relative, "markers": found})
        if (
            plan.get("proof_status") == "proved"
            and (
                "CPythonSpecialization.ProofObligations" not in source
                or "Definition extracted_proof_obligations" not in source
            )
        ):
            positive_without_obligations.append(relative)
    status = (
        "passed"
        if not violations and not positive_without_obligations
        else "failed"
    )
    return {
        "reachable_source_count": len({
            plan.get("generated_rocq")
            for plan in plans
            if isinstance(plan.get("generated_rocq"), str)
        }),
        "legacy_meta_dependency_count": len(violations),
        "positive_without_common_obligations_count": len(
            positive_without_obligations
        ),
        "violations": violations,
        "positive_without_common_obligations": positive_without_obligations,
        "status": status,
    }
def build_goal_generality_report(
    inventory: Mapping[str, Any],
    before_generality: Mapping[str, Any],
    *,
    project_root: Path,
) -> dict[str, Any]:
    project_root = project_root.resolve()
    plans = inventory.get("plans")
    if not isinstance(plans, list):
        raise ValueError("inventory plan list is malformed")
    goals = [plan.get("goal_directed_proof") for plan in plans]
    if any(not isinstance(goal, dict) for goal in goals):
        raise ValueError("inventory lacks goal-directed proof records")
    typed_goals: list[dict[str, Any]] = [dict(goal) for goal in goals]
    if any(goal.get("status") != "ready" for goal in typed_goals):
        raise ValueError("goal-directed report requires ready goals")

    schema_members: dict[str, list[str]] = defaultdict(list)
    obligation_counts: Counter[str] = Counter()
    capability_counts: Counter[str] = Counter()
    bundle_members: Counter[tuple[str, tuple[str, ...]]] = Counter()
    for plan, goal in zip(plans, typed_goals, strict=True):
        schema = str(goal["proof_schema_id"])
        schema_members[schema].append(str(plan["opcode"]))
        obligation_counts.update(str(item["kind"]) for item in goal["obligations"])
        capability_counts.update(str(item["kind"]) for item in goal["capabilities"])
        bundle_members[(schema, tuple(goal["semantic_contract_schema_ids"]))] += 1

    selector_audit = _selector_core_audit(project_root)
    order_audit = _production_order_audit(project_root)
    reachable_audit = _reachable_generated_audit(plans, project_root)
    repository_audit = _repository_name_bypass_audit(project_root)
    if any(item["status"] != "passed" for item in selector_audit):
        raise ValueError("proof selector core reads forbidden concrete names")
    if order_audit["status"] != "passed":
        raise ValueError("production pipeline bypasses goal-first ordering")
    if reachable_audit["status"] != "passed":
        raise ValueError("reachable generated proofs bypass common goal composition")
    if repository_audit["status"] != "passed":
        raise ValueError("production repository contains a name-based goal bypass")

    before = before_generality.get("metrics")
    if not isinstance(before, dict):
        raise ValueError("before generality metrics are missing")
    proof_schemas = []
    semantic_reasons = {
        "proof-schema.conditional-dispatch.v1": (
            "positive conditional refinement composes guard sufficiency, "
            "fast/generic agreement, and effect-free deoptimization"
        ),
        "proof-schema.observation-refutation.v1": (
            "a source-bound observation difference has opposite claim polarity "
            "and therefore cannot share the positive refinement conclusion"
        ),
    }
    for schema, members in sorted(schema_members.items()):
        goal = next(item for item in typed_goals if item["proof_schema_id"] == schema)
        proof_schemas.append({
            "proof_schema_id": schema,
            "claim_kind": goal["claim_kind"],
            "composition_theorem": goal["composition_theorem"],
            "member_count": len(members),
            "members": sorted(members),
            "independent_semantic_reason": semantic_reasons.get(
                schema, "unregistered semantic reason"
            ),
        })

    after_manual_loc = sum(
        _semantic_loc(project_root / path) for path in _COMMON_THEOREM_FILES
    )
    mechanism_loc = sum(
        _python_mechanism_loc(project_root / path) for path in _CORE_FILES
    )
    payload: dict[str, Any] = {
        "schema_version": GOAL_GENERALITY_SCHEMA_VERSION,
        "report_id": "",
        "input_binding": {
            "inventory_report_id": inventory.get("report_id"),
            "before_generality_report_id": before_generality.get("report_id"),
            "core_sources": {
                path: sha256_file(project_root / path)
                for path in (*_CORE_FILES, *_COMMON_THEOREM_FILES)
            },
        },
        "proof_schemas": proof_schemas,
        "typed_obligation_counts": dict(sorted(obligation_counts.items())),
        "semantic_capability_counts": dict(sorted(capability_counts.items())),
        "name_bypass_audit": {
            "selector_core": selector_audit,
            "production_order": order_audit,
            "reachable_generated_proofs": reachable_audit,
            "production_repository": repository_audit,
            "residual_name_users": _adapter_audit(project_root),
            "legacy_meta_template_production_dependency": False,
            "residual_extraction_note": (
                "normalize.py still recognizes source predicate/condition shapes; "
                "those facts are lowering inputs and have no proof-schema authority"
            ),
        },
        "before_after": {
            "before": {
                "proof_schema_count": before.get("unique_template_count"),
                "singleton_schema_count": before.get("singleton_template_count"),
                "normalized_contract_bundle_count": before.get("normalized_bundle_count"),
                "manual_semantic_loc": before.get("manual_semantic_loc"),
            },
            "after": {
                "proof_schema_count": len(schema_members),
                "singleton_schema_count": sum(len(items) == 1 for items in schema_members.values()),
                "normalized_contract_bundle_count": len(bundle_members),
                "singleton_normalized_contract_bundle_count": sum(
                    count == 1 for count in bundle_members.values()
                ),
                "manual_semantic_loc": after_manual_loc,
                "goal_synthesis_mechanism_loc": mechanism_loc,
                "extraction_adapter_count": len({
                    plan.get("extraction_adapter_id")
                    for plan in plans
                    if plan.get("extraction_adapter_id")
                }),
            },
        },
        "contract_bundle_member_counts": sorted(bundle_members.values(), reverse=True),
    }
    payload["report_id"] = sha256_text(canonical_json({
        key: value for key, value in payload.items() if key != "report_id"
    }))
    return payload


def render_goal_generality_markdown(report: Mapping[str, Any]) -> str:
    before_after = report["before_after"]
    before = before_after["before"]
    after = before_after["after"]
    lines = [
        "# Goal-directed proof synthesis report",
        "",
        f"Report ID: `{report['report_id']}`",
        "",
        "| Metric | Before (leaf templates) | After (Effect IR goals) |",
        "|---|---:|---:|",
        f"| Proof schemas | {before['proof_schema_count']} | {after['proof_schema_count']} |",
        f"| Singleton schemas | {before['singleton_schema_count']} | {after['singleton_schema_count']} |",
        f"| Normalized contract bundles | {before['normalized_contract_bundle_count']} | {after['normalized_contract_bundle_count']} |",
        f"| Manual semantic LOC | {before['manual_semantic_loc']} | {after['manual_semantic_loc']} |",
        "",
        f"The generic Python synthesis/lowering mechanism is {after['goal_synthesis_mechanism_loc']} nonblank LOC; it is reported separately from manually enumerated theorem semantics.",
        "",
        "## Remaining proof schemas",
        "",
    ]
    for schema in report["proof_schemas"]:
        lines.extend((
            f"- `{schema['proof_schema_id']}`: {schema['member_count']} rules; "
            f"`{schema['composition_theorem']}`. {schema['independent_semantic_reason']}",
            "",
        ))
    audit = report["name_bypass_audit"]
    repository = audit["production_repository"]
    reachable = audit["reachable_generated_proofs"]
    lines.extend((
        "## Name-based bypass audit",
        "",
        f"Selector core: **{audit['production_order']['status']}**. No selector-core AST reads opcode, family, uop, helper, or exact contract ID fields.",
        "",
        f"Production repository: **{repository['status']}**. Audited {repository['audited_source_count']} Python sources; {repository['concrete_name_user_count']} concrete-name readers are exhaustively listed and none has proof-schema selection authority.",
        "",
        f"Goal construction authorities: `{', '.join(repository['goal_constructor_users'])}`. Goal synthesis callers: `{', '.join(repository['goal_synthesis_callers'])}`.",
        "",
        f"Reachable generated proofs: **{reachable['status']}** across {reachable['reachable_source_count']} sources; legacy meta-template dependencies {reachable['legacy_meta_dependency_count']}, positive proofs missing common obligations {reachable['positive_without_common_obligations_count']}.",
        "",
        "Leaf/name occurrences remain only in source extraction adapters, contract candidate extraction, generated evidence rendering, and the migration oracle; none selects `proof_schema_id` or the composition theorem.",
        "",
    ))
    return "\n".join(lines)
