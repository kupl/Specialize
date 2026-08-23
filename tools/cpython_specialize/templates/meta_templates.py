"""Historical meta-template analysis, no longer production dispatch.

The Effect-IR goal synthesis pipeline supersedes these four manually grouped
schemas.  This module remains only to preserve the before-refactor report and
to demonstrate that no generated production proof still consumes it.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Mapping

from .manifest import canonical_json, sha256_file, sha256_text
from .registry import registered_extraction_adapters


META_TEMPLATE_SCHEMA_VERSION = 2
COMMON_LIFTING_SOURCE = "sequential/cpython_common/MetaTemplates.v"


@dataclass(frozen=True)
class MetaTemplateSpec:
    meta_template_id: str
    premise_roles: tuple[str, ...]
    contract_roles: tuple[str, ...]
    conclusion: str
    target_description: str
    rocq_theorem: str

    @property
    def obligation_schema_sha256(self) -> str:
        return sha256_text(canonical_json({
            "premise_roles": self.premise_roles,
            "conclusion": self.conclusion,
        }))

    @property
    def contract_schema_sha256(self) -> str:
        return sha256_text(canonical_json({
            "contract_roles": self.contract_roles,
            "conclusion": self.conclusion,
        }))


PURE_GUARDED_OPERATION = MetaTemplateSpec(
    "meta.pure-guarded-operation.v1",
    (
        "guard-establishes-value-domain",
        "fast-action-agrees-with-generic-on-domain",
        "guard-miss-deopts-without-visible-prefix-effect",
    ),
    ("value-domain", "action-semantics", "deopt-observation"),
    "conditional-specialization-refinement",
    "pure arithmetic/comparison/truthiness/unpack/direct access",
    "PureGuardedOperation.conditional_refinement",
)

VERSIONED_CACHE_SPECIALIZATION = MetaTemplateSpec(
    "meta.versioned-cache-specialization.v1",
    (
        "installer-establishes-minimal-cache-invariant",
        "mutation-preserves-invariant-or-invalidates-version",
        "runtime-guard-observes-invariant-validity",
        "fast-cache-access-agrees-with-generic-lookup",
        "guard-miss-deopts-without-visible-prefix-effect",
    ),
    (
        "installer-provenance",
        "minimal-cache-invariant",
        "invalidation-transition",
        "cached-action-semantics",
    ),
    "conditional-specialization-refinement",
    "versioned attribute/global/call/mutation caches",
    "VersionedCacheSpecialization.conditional_refinement",
)

FRAME_ENTRY_SPECIALIZATION = MetaTemplateSpec(
    "meta.frame-entry-specialization.v1",
    (
        "call-decoding-and-binding-agree",
        "callable-version-is-stable",
        "generic-frame-safety-checks-are-covered",
        "direct-frame-entry-preserves-call-observations",
        "guard-miss-deopts-before-visible-prefix-effect",
    ),
    (
        "binding-semantics",
        "version-stability",
        "counter-frame-space-and-hook-safety",
        "frame-observation",
    ),
    "conditional-specialization-refinement",
    "Python/bound/keyword/extended/property frame entry",
    "FrameEntrySpecialization.conditional_refinement",
)

ORDERED_TAGGED_PROTOCOL = MetaTemplateSpec(
    "meta.ordered-tagged-protocol-dispatch.v1",
    (
        "installer-selector-order-agrees-with-generic-dispatch",
        "runtime-tag-or-marker-selects-same-branch",
        "branch-action-and-failure-protocol-agree",
        "guard-miss-preserves-generic-dispatch",
    ),
    ("selector-order", "tag-marker-semantics", "branch-failure-protocol"),
    "conditional-specialization-refinement",
    "send/get-iter/for-iter/tagged protocol routes",
    "OrderedTaggedProtocolDispatch.conditional_refinement",
)

META_EXTRACTION_ADAPTERS = (
    PURE_GUARDED_OPERATION,
    VERSIONED_CACHE_SPECIALIZATION,
    FRAME_ENTRY_SPECIALIZATION,
    ORDERED_TAGGED_PROTOCOL,
)


_PURE_IDS = frozenset({
    "pure.exact-compact-int-binary.v1",
    "pure.exact-float-binary.v1",
    "pure.exact-int-consuming-binary.v1",
    "pure.exact-float-consuming-binary.v1",
    "sequence.unpack-exact-tuple.v1",
    "sequence.unpack-exact-tuple-action-deopt.v1",
    "sequence.unpack-exact-list.v1",
    "sequence.unpack-exact-two-tuple.v1",
    "sequence.unpack-exact-two-tuple-action-deopt.v1",
    "truthiness.exact-value.v1",
    "comparison.exact-value.v1",
    "comparison.exact-value-consuming.v1",
    "subscript.direct.v1",
    "membership.exact-container-direct.v1",
    "binary.unicode-add-exact.v1",
})

_CACHE_IDS = frozenset({
    "load-global.ordered-cache-lookup.v1",
    "load-attr.versioned-direct-cache.v1",
    "load-attr.versioned-direct-cache-tier1-owner-close.v1",
    "load-attr.method-descriptor-cache.v1",
    "load-attr.class-descriptor-cache.v1",
    "load-attr.class-descriptor-cache-tier1-no-record.v1",
    "load-attr.class-descriptor-cache-tier1-class-first.v1",
    "store-attr.versioned-mutation.v1",
    "truthiness.type-version-always-true.v1",
})

_FRAME_IDS = frozenset({
    "subscript.python-getitem-frame.v1",
    "load-attr.callable-frame-entry.v1",
    "load-attr.callable-frame-entry-tier1.v1",
    "call.python-function-frame-entry.v1",
    "call.keyword-python-frame-entry.v1",
    "call.extended-python-frame-entry.v1",
    "call.frame-entry-missing-recursion-guard.v1",
    "call.cached-init-frame-entry.v1",
})

_ORDERED_IDS = frozenset({
    "send.ordered-dispatch.v1",
    "iterator.get-iter-ordered-marker.v1",
    "iterator.for-iter-tagged-dispatch.v1",
    "binary.descriptor-table-dispatch.v1",
    "load-super-attr.compiler-certified-context.v1",
})


def meta_template_for(template_id: str) -> MetaTemplateSpec | None:
    if template_id in _PURE_IDS:
        return PURE_GUARDED_OPERATION
    if template_id in _CACHE_IDS:
        return VERSIONED_CACHE_SPECIALIZATION
    if template_id in _FRAME_IDS:
        return FRAME_ENTRY_SPECIALIZATION
    if template_id in _ORDERED_IDS:
        return ORDERED_TAGGED_PROTOCOL
    return None


def _proof_consumption(
    plan: Mapping[str, Any], project_root: Path, rocq_theorem: str
) -> dict[str, Any]:
    generated = plan.get("generated_rocq")
    path = project_root / str(generated) if generated else None
    if path is None or not path.is_file():
        return {
            "generated_source": generated,
            "generated_source_sha256": None,
            "direct_common_lifting_consumer": False,
            "status": "not-applicable",
        }
    text = path.read_text()
    consumed = rocq_theorem in text
    return {
        "generated_source": str(generated),
        "generated_source_sha256": sha256_file(path),
        "direct_common_lifting_consumer": consumed,
        "status": "direct" if consumed else "family-specific-lifting-body",
    }


def build_meta_template_report(
    inventory: Mapping[str, Any], *, project_root: Path
) -> dict[str, Any]:
    project_root = project_root.resolve()
    lifting_path = project_root / COMMON_LIFTING_SOURCE
    if not lifting_path.is_file():
        raise ValueError("common conditional-refinement theorem is missing")
    templates = {item.template_id: item for item in registered_extraction_adapters()}
    plans = inventory.get("plans")
    if not isinstance(plans, list):
        raise ValueError("inventory plan list is malformed")
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    exclusions: list[dict[str, str]] = []
    for template_id, template in sorted(templates.items()):
        meta = meta_template_for(template_id)
        if meta is None:
            exclusions.append({
                "template_id": template_id,
                "reason": (
                    "requires a distinct vectorcall/control/mutation/producer "
                    "schema; not forced into the four historical meta-templates"
                ),
            })
            continue
        members = [
            plan for plan in plans if plan.get("template_id") == template_id
        ]
        proof_consumers = [
            _proof_consumption(plan, project_root, meta.rocq_theorem)
            for plan in members
            if plan.get("proof_status") == "proved"
        ]
        contract_schema_ids = sorted({
            sha256_text(canonical_json({
                "semantic_boundary": contract.get("semantic_boundary"),
                "preconditions": contract.get("preconditions", []),
                "postconditions": contract.get("postconditions", []),
                "exclusions": contract.get("exclusions", []),
            }))
            for plan in members
            for contract in plan.get("contracts", [])
        })
        grouped[meta.meta_template_id].append({
            "template_id": template_id,
            "proof_backend": template.proof_backend,
            "member_count": len(members),
            "parameter_bindings": {
                "value_domain": template.value_domain,
                "semantic_boundary": template.semantic_boundary,
                "action_kind": template.action_kind,
                "requires_installation_evidence": (
                    template.requires_installation_evidence
                ),
            },
            "meta_obligation_schema_sha256": meta.obligation_schema_sha256,
            "meta_contract_schema_sha256": meta.contract_schema_sha256,
            "concrete_contract_schema_ids": contract_schema_ids,
            "proof_consumption": proof_consumers,
        })
    meta_entries = []
    for meta in META_EXTRACTION_ADAPTERS:
        instances = grouped.get(meta.meta_template_id, [])
        consumers = [
            proof
            for instance in instances
            for proof in instance["proof_consumption"]
        ]
        meta_entries.append({
            **asdict(meta),
            "obligation_schema_sha256": meta.obligation_schema_sha256,
            "contract_schema_sha256": meta.contract_schema_sha256,
            "shared_proof_body": {
                "source": COMMON_LIFTING_SOURCE,
                "source_sha256": sha256_file(lifting_path),
                "theorem": meta.rocq_theorem,
            },
            "template_instance_count": len(instances),
            "rule_instance_count": sum(item["member_count"] for item in instances),
            "direct_shared_body_consumer_count": sum(
                item["direct_common_lifting_consumer"] for item in consumers
            ),
            "family_specific_lifting_count": sum(
                not item["direct_common_lifting_consumer"] for item in consumers
            ),
            "instances": instances,
        })
    payload: dict[str, Any] = {
        "schema_version": META_TEMPLATE_SCHEMA_VERSION,
        "production_status": "superseded-by-effect-ir-goal-synthesis",
        "report_id": "",
        "input_binding": {
            "inventory_report_id": inventory.get("report_id"),
            "inventory_run_manifest": inventory.get("run_manifest"),
            "registry_template_ids": sorted(templates),
            "common_lifting_source_sha256": sha256_file(lifting_path),
        },
        "meta_templates": meta_entries,
        "excluded_templates": exclusions,
        "metrics": {
            "registered_template_count": len(templates),
            "assigned_template_count": sum(
                item["template_instance_count"] for item in meta_entries
            ),
            "excluded_template_count": len(exclusions),
            "covered_rule_count": sum(
                item["rule_instance_count"] for item in meta_entries
            ),
            "unique_meta_obligation_schema_count": len({
                item["obligation_schema_sha256"] for item in meta_entries
            }),
            "unique_meta_contract_schema_count": len({
                item["contract_schema_sha256"] for item in meta_entries
            }),
            "unique_shared_proof_body_count": len(META_EXTRACTION_ADAPTERS),
            "direct_shared_body_consumer_count": sum(
                item["direct_shared_body_consumer_count"]
                for item in meta_entries
            ),
            "family_specific_lifting_count": sum(
                item["family_specific_lifting_count"] for item in meta_entries
            ),
        },
    }
    normalized = json.loads(canonical_json(payload))
    normalized["report_id"] = sha256_text(canonical_json({
        key: value for key, value in payload.items() if key != "report_id"
    }))
    return normalized


def validate_meta_template_report(
    report: Mapping[str, Any], *, inventory: Mapping[str, Any], project_root: Path
) -> None:
    expected = build_meta_template_report(inventory, project_root=project_root)
    if dict(report) != expected:
        raise ValueError("meta-template report differs from recomputation")


def render_meta_template_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# CPython specialization meta-template report",
        "",
        "| Meta-template | Templates | Rules | Direct shared body | Family-specific body |",
        "|---|---:|---:|---:|---:|",
    ]
    for entry in report["meta_templates"]:
        lines.append(
            f"| `{entry['meta_template_id']}` | "
            f"{entry['template_instance_count']} | {entry['rule_instance_count']} | "
            f"{entry['direct_shared_body_consumer_count']} | "
            f"{entry['family_specific_lifting_count']} |"
        )
    lines.extend((
        "",
        "These four groupings are retained as the pre-refactor baseline. "
        "They are no longer production proof selectors or generated-proof "
        "dependencies; Effect-IR goal synthesis now selects the common theorem.",
        "",
    ))
    return "\n".join(lines)
