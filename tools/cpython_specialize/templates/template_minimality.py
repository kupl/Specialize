"""Historical P2 leaf-minimality review plus typed-terminal migration audit."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import asdict
import json
from pathlib import Path
from typing import Any, Mapping

from .manifest import canonical_json, sha256_file, sha256_text
from .renderer_terminal_catalog import registered_renderer_terminals


TEMPLATE_MINIMALITY_SCHEMA_VERSION = 2


class TemplateMinimalityError(ValueError):
    pass


SINGLETON_REASONS = {
    "binary.descriptor-table-dispatch.v1": (
        "ordered reflected/in-place descriptor-table dispatch has selector ordering "
        "and NotImplemented fallback absent from pure binary schemas"
    ),
    "call.cached-init-frame-entry.v1": (
        "allocation plus cached __init__ frame entry has a two-stage object/init "
        "observation and allocation-failure boundary"
    ),
    "call.extended-non-python-direct.v1": (
        "CALL_FUNCTION_EX normalizes tuple/dict operands and uses direct PyObject call "
        "with periodic-check effects rather than vectorcall"
    ),
    "call.keyword-non-python-vectorcall.v1": (
        "keyword vectorcall carries kwnames and has consuming/non-consuming stack and "
        "exception variants"
    ),
    "call.keyword-python-frame-entry.v1": (
        "direct Python keyword binding and guarded frame entry are not a non-Python "
        "vectorcall action"
    ),
    "call.non-python-general-vectorcall.v1": (
        "general non-Python vectorcall has no keyword tuple or extended-call tuple/dict "
        "normalization"
    ),
    "sequence.unpack-exact-list.v1": (
        "list element access requires object lock/unlock and a DEOPT_IF arity boundary"
    ),
    "sequence.unpack-exact-tuple.v1": (
        "dynamic tuple unpack uses reverse-oparg iteration and an EXIT_IF boundary in "
        "this pinned source"
    ),
    "sequence.unpack-exact-two-tuple.v1": (
        "fixed arity two-tuple unpack asserts oparg=2 and uses two direct item reads, "
        "not a dynamic loop"
    ),
    "subscript.python-getitem-frame.v1": (
        "Python __getitem__ specialization crosses descriptor lookup, argument binding, "
        "and direct frame-entry observations"
    ),
    "truthiness.type-version-always-true.v1": (
        "truthiness depends on a cached type version and absence of boolean/length slots, "
        "unlike exact-value truthiness"
    ),
}


def _contract_shape_collisions(generality: Mapping[str, Any]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
    for bundle in generality.get("normalized_bundles", []):
        contracts = tuple(map(str, bundle["contracts"]))
        groups[contracts].append({
            "template_id": str(bundle["template_id"]),
            "member_count": int(bundle["member_count"]),
        })
    return [
        {
            "contract_schema_ids": list(contract_ids),
            "templates": sorted(items, key=lambda item: item["template_id"]),
            "merge_decision": "retain-distinct-structural-template",
            "reason": (
                "contract shape alone is too coarse; identity-erased ExtractionAdapterSpec "
                "control/stack/action shapes differ"
            ),
        }
        for contract_ids, items in sorted(groups.items()) if len(items) > 1
    ]


def build_template_minimality_report(
    *, inventory: Mapping[str, Any], inventory_path: Path,
    generality: Mapping[str, Any], generality_path: Path,
    meta_templates: Mapping[str, Any], meta_path: Path,
    project_root: Path,
) -> dict[str, Any]:
    templates = list(generality.get("templates", []))
    singleton_ids = sorted(
        str(item["template_id"]) for item in templates if item.get("member_count") == 1
    )
    if set(singleton_ids) != set(SINGLETON_REASONS):
        raise TemplateMinimalityError(
            "singleton reason registry drifted: "
            + canonical_json({
                "missing": sorted(set(singleton_ids) - set(SINGLETON_REASONS)),
                "obsolete": sorted(set(SINGLETON_REASONS) - set(singleton_ids)),
            })
        )
    # Leaf templates are no longer production grammar entries.  The compact
    # renderer terminals deliberately may share the same compatibility view:
    # they route an already selected typed production and do not represent
    # distinct proof semantics.  Consequently an identity-erased leaf-registry
    # duplicate check would be a category error after the migration.
    merge_candidates: list[dict[str, Any]] = []
    renderer_terminals = registered_renderer_terminals()
    production_counts = Counter(item.production for item in renderer_terminals)
    singleton_review = [
        {
            "template_id": template_id,
            "decision": "retain-independent-family-template",
            "independent_semantic_reason": SINGLETON_REASONS[template_id],
            "shared_meta_template": next((
                entry["meta_template_id"]
                for entry in meta_templates.get("meta_templates", [])
                for instance in entry.get("instances", [])
                if instance.get("template_id") == template_id
            ), None),
        }
        for template_id in singleton_ids
    ]
    exact_sequence_review = {
        "templates": [
            "sequence.unpack-exact-list.v1",
            "sequence.unpack-exact-tuple.v1",
            "sequence.unpack-exact-two-tuple.v1",
        ],
        "common_schema": "meta.pure-guarded-operation.v1",
        "decision": "share-meta-proof-retain-structural-instances",
        "non_identity_differences": [
            "exact list versus exact tuple value domain",
            "list lock/unlock versus tuple immutable item access",
            "dynamic reverse-oparg loop versus fixed two-item reads",
            "DEOPT_IF versus EXIT_IF failure boundary in the pinned source",
        ],
    }
    call_review = {
        "templates": [
            "call.non-python-general-vectorcall.v1",
            "call.keyword-non-python-vectorcall.v1",
            "call.extended-non-python-direct.v1",
            "call.keyword-python-frame-entry.v1",
            "call.extended-python-frame-entry.v1",
        ],
        "decision": "do-not-collapse-to-one-vectorcall-template",
        "shared_meta_schema": "meta.frame-entry-specialization.v1",
        "non_identity_differences": [
            "positional vectorcall versus keyword kwnames binding",
            "extended tuple/dict normalization and PyObject_Call protocol",
            "non-Python result/periodic-check versus Python direct-frame entry",
            "different stack consumption, exception, recursion and frame-space effects",
        ],
    }
    input_binding = {
        "inventory_report_id": inventory.get("report_id"),
        "inventory_sha256": sha256_file(inventory_path),
        "generality_report_id": generality.get("report_id"),
        "generality_sha256": sha256_file(generality_path),
        "meta_template_report_id": meta_templates.get("report_id"),
        "meta_template_sha256": sha256_file(meta_path),
        "renderer_terminal_catalog_sha256": sha256_text(canonical_json([
            asdict(terminal) for terminal in renderer_terminals
        ])),
    }
    payload: dict[str, Any] = {
        "schema_version": TEMPLATE_MINIMALITY_SCHEMA_VERSION,
        "report_id": "",
        "production_status": "superseded-by-three-production-typed-effect-grammar",
        "input_binding": input_binding,
        "singleton_review": singleton_review,
        "identity_only_merge_candidates": merge_candidates,
        "contract_shape_collisions": _contract_shape_collisions(generality),
        "exact_sequence_review": exact_sequence_review,
        "call_vectorcall_review": call_review,
        "contract_identity_split": {
            "status": "implemented",
            "module": "tools/cpython_specialize/templates/contract_identity.py",
            "exact_provenance_identity_count": generality["metrics"][
                "unique_contract_provenance_identity_count"
            ],
            "semantic_schema_identity_count": generality["metrics"][
                "unique_contract_schema_count"
            ],
        },
        "held_out_merge_comparison": {
            "status": "skipped-by-user-rq3-post-development-experiment",
            "false_acceptance": None,
            "claim": "not-evaluated",
        },
        "metrics": {
            "singleton_template_count": len(singleton_review),
            "singleton_reason_count": len(singleton_review),
            "identity_only_merge_candidate_count": len(merge_candidates),
            "contract_shape_collision_group_count": len(
                _contract_shape_collisions(generality)
            ),
            "meta_template_count": len(meta_templates.get("meta_templates", [])),
            "meta_assigned_template_count": meta_templates["metrics"][
                "assigned_template_count"
            ],
            "typed_effect_production_count": len(production_counts),
            "renderer_terminal_count": len(renderer_terminals),
            "renderer_terminal_counts_by_production": dict(
                sorted(production_counts.items())
            ),
        },
    }
    normalized = json.loads(canonical_json(payload))
    normalized["report_id"] = sha256_text(canonical_json({
        key: value for key, value in normalized.items() if key != "report_id"
    }))
    return normalized


def validate_template_minimality_report(
    report: Mapping[str, Any], **kwargs: Any
) -> None:
    if dict(report) != build_template_minimality_report(**kwargs):
        raise TemplateMinimalityError("template minimality report differs from recomputation")


def render_template_minimality_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# Historical template minimality and typed-terminal migration review",
        "",
        "Production proof selection is superseded by the three-production typed "
        "effect grammar. The 49 catalog entries are renderer-routing terminals, "
        "not extraction profiles or proof templates.",
        "",
        "| Singleton template | Decision | Independent semantic reason | Meta-template |",
        "|---|---|---|---|",
    ]
    for item in report["singleton_review"]:
        lines.append(
            f"| `{item['template_id']}` | retain | "
            f"{item['independent_semantic_reason']} | "
            f"`{item['shared_meta_template'] or 'unassigned'}` |"
        )
    lines.extend((
        "",
        "The singleton table below is retained as a historical P2 review. "
        "Identity-erased duplicate analysis is intentionally not applied to compact "
        "renderer terminals because they have no proof-schema selection authority.",
        "",
        "The exact list/tuple templates share the pure guarded-operation meta-proof but "
        "retain real lock, value-domain, arity-loop, and exit-boundary differences. The "
        "non-Python, keyword, and extended CALL templates retain different vectorcall/"
        "PyObject_Call, binding, stack, exception, and frame-entry protocols.",
        "",
        "Contract provenance identities and provenance-free semantic schema identities "
        "are reported separately. The post-development held-out/RQ3 merge experiment "
        "was skipped by explicit user scope and supports no transfer claim.",
        "",
    ))
    return "\n".join(lines)
