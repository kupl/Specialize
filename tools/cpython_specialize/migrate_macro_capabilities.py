"""One-shot/catalog-maintenance migration to macro semantic capabilities.

The evidence inputs are full-inventory proof-plan reports paired with the
exact CPython trees that produced them.  Each tree is analyzed in a fresh
Python process because CPython's cases-generator modules are revision-local.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from .atomic_contract_catalog import (
    ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION,
    AtomicContractCatalog,
    ReviewedAtomicContractEntry,
    SourcePrimitivePattern,
)
from .reviewed_atomic_catalog import DEFAULT_ATOMIC_CONTRACT_CATALOG
from .templates.semantic_capability import (
    SEMANTIC_CAPABILITY_SCOPE_SCHEMA_VERSION,
    SemanticCapabilityScope,
    semantic_capability_scope_from_payload,
)


def _digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _extract_evidence(root: Path, plan: Path) -> list[dict[str, object]]:
    source = r'''import json, sys
from pathlib import Path
from tools.cpython_specialize.extractor import analyze_cpython, extract_from_session
from tools.cpython_specialize.templates.macro_effect_ir import compose_macro_effect
from tools.cpython_specialize.templates.normalize import normalize_rule
root, plan = Path(sys.argv[1]), Path(sys.argv[2])
plans = json.loads(plan.read_text())["plans"]
session = analyze_cpython(root)
out = []
for item in plans:
    rule = normalize_rule(extract_from_session(session, item["opcode"]))
    result = compose_macro_effect(rule)
    if result.effect is None:
        raise SystemExit(f"{item['opcode']}: {result.diagnostics!r}")
    effect = result.effect
    out.append({
        "opcode": item["opcode"],
        "renderer": item["template_id"],
        "input": effect.input_extent.key(),
        "output": effect.output_extent.key(),
        "realization": effect.realization_kind,
        "cache_read_widths": effect.cache_read_widths,
        "action_exits": sorted(
            (exit.exit_kind, exit.classification)
            for exit in rule.exits
            if exit.role == "action"
        ),
    })
print(json.dumps(out, sort_keys=True))
'''
    completed = subprocess.run(
        [sys.executable, "-c", source, str(root), str(plan)],
        cwd=Path(__file__).resolve().parents[2],
        check=True,
        capture_output=True,
        text=True,
    )
    return list(json.loads(completed.stdout))


def _macro_payloads(
    evidence: list[dict[str, object]],
) -> dict[str, list[dict[str, object]]]:
    grouped: dict[
        str,
        dict[
            tuple[tuple[int, int, int], tuple[int, int, int]],
            set[str],
        ],
    ] = {}
    for item in evidence:
        renderer = str(item["renderer"])
        # Helper-contract and dynamically composed truth terminals do not live
        # in the direct/structural capability catalog.
        if renderer in {
            "pure.exact-compact-int-binary.v1",
            "pure.exact-int-consuming-binary.v1",
            "truthiness.exact-value.v1",
        }:
            continue
        key = (
            tuple(int(value) for value in item["input"]),
            tuple(int(value) for value in item["output"]),
        )
        grouped.setdefault(renderer, {}).setdefault(key, set()).add(
            str(item["realization"])
        )
    # This positive renderer is intentionally shadowed by the current
    # CALL_EX_PY failure witness, but its reviewed capability remains useful.
    grouped.setdefault("call.extended-python-frame-entry.v1", {}).setdefault(
        ((4, 0, 0), (0, 0, 0)), set()
    ).add("expanded-sequence")
    return {
        renderer: [
            {
                "input_extent": list(input_extent),
                "output_extent": list(output_extent),
                "realization_kinds": sorted(realizations),
            }
            for (input_extent, output_extent), realizations in sorted(items.items())
        ]
        for renderer, items in sorted(grouped.items())
    }


def _scope_for_capability(
    capability: dict[str, object],
    *,
    production: str,
    entries: tuple[ReviewedAtomicContractEntry, ...],
    macro_payloads: list[dict[str, object]],
) -> SemanticCapabilityScope:
    renderer = str(capability["renderer_id"])
    semantic_domains = tuple(
        sorted(
            {
                f"{entry.semantic_kind}:{entry.semantic_id}"
                for entry in entries
                if renderer in entry.scopes
                and entry.semantic_kind not in {"action-shape", "stack"}
            }
        )
    )
    if production == "structural":
        operation_domain = tuple(
            f"construction:{item[0]}:{item[1]}"
            for item in capability["construction_operations"]  # type: ignore[union-attr]
        ) + tuple(
            f"selector:{item}"
            for item in capability["selector_operations"]  # type: ignore[union-attr]
        )
        value_domain = str(capability["value_domain"])
    else:
        operation_domain = tuple(
            f"operation:{item[0]}:{item[1]}"
            for item in capability["operation_bindings"]  # type: ignore[union-attr]
        )
        value_domain = "|".join(
            sorted(str(item) for item in capability["model_kinds"])  # type: ignore[union-attr]
        )
    macro_effects = tuple(
        (
            tuple(int(value) for value in item["input_extent"]),
            tuple(int(value) for value in item["output_extent"]),
        )
        for item in macro_payloads
    )
    return SemanticCapabilityScope(
        schema_version=SEMANTIC_CAPABILITY_SCOPE_SCHEMA_VERSION,
        scope_id="",
        production=production,
        profile_kind=str(capability["profile_kind"]),
        claim_kind=str(capability["claim_kind"]),
        value_domain=value_domain,
        operation_domain=operation_domain,
        semantic_domains=semantic_domains,
        macro_effects=macro_effects,
    ).with_identity()


def migrate(path: Path, evidence_specs: list[tuple[Path, Path]]) -> None:
    data = json.loads(path.read_text())
    existing_scopes = {
        scope.scope_id: scope
        for scope in (
            semantic_capability_scope_from_payload(payload)
            for payload in data.get("semantic_capability_scopes", ())
        )
    }
    evidence = [
        item
        for root, plan in evidence_specs
        for item in _extract_evidence(root, plan)
    ]
    macro_by_renderer = _macro_payloads(evidence)
    action_exits_by_renderer: dict[
        str, set[tuple[tuple[str, str], ...]]
    ] = {}
    for item in evidence:
        action_exits_by_renderer.setdefault(
            str(item["renderer"]), set()
        ).add(
            tuple(
                (str(exit_kind), str(classification))
                for exit_kind, classification in item["action_exits"]
            )
        )
    old_entries = DEFAULT_ATOMIC_CONTRACT_CATALOG.entries

    scope_by_renderer: dict[str, SemanticCapabilityScope] = {}
    for collection, production in (
        ("stateful_renderer_capabilities", "structural"),
        ("direct_renderer_capabilities", "direct"),
    ):
        for capability in data[collection]:
            renderer = str(capability["renderer_id"])
            macros = macro_by_renderer.get(renderer)
            if not macros:
                raise ValueError(f"renderer lacks macro evidence: {renderer}")
            old_scope_id = str(capability.get("semantic_scope_id", ""))
            if old_scope_id in existing_scopes:
                scope_by_renderer[renderer] = existing_scopes[old_scope_id]
            else:
                scope_by_renderer[renderer] = _scope_for_capability(
                    capability,
                    production=production,
                    entries=old_entries,
                    macro_payloads=macros,
                )
            capability.pop("action_shapes", None)
            capability["macro_effects"] = macros
            capability["action_exit_signatures"] = [
                [list(item) for item in signature]
                for signature in sorted(
                    action_exits_by_renderer.get(renderer, {()})
                )
            ]
            capability["semantic_scope_id"] = scope_by_renderer[renderer].scope_id
            # Capability hashes are recomputed by the runtime dataclasses after
            # the source migration lands.  Blank values make stale identities
            # impossible to accept accidentally during review.
            capability["capability_id"] = ""
            capability["semantic_sha256"] = ""

    migrated_entries: list[ReviewedAtomicContractEntry] = []
    for entry in old_entries:
        if entry.semantic_kind == "action-shape" or (
            entry.semantic_kind == "stack"
            and entry.semantic_id == "normalized-part-transition"
        ) or (
            entry.semantic_kind == "macro-effect"
            and entry.semantic_id == "canonical-stack-transition"
        ):
            continue
        scopes = tuple(
            scope_by_renderer[scope].scope_id
            if scope in scope_by_renderer
            else scope
            for scope in entry.scopes
        )
        migrated_entries.append(
            replace(entry, scopes=tuple(sorted(set(scopes))), semantic_sha256="")
            .with_identity()
        )

    macro_scopes: dict[
        tuple[
            tuple[int, int, int],
            tuple[int, int, int],
            tuple[int, ...],
        ],
        set[str],
    ] = {}
    for item in evidence:
        scope = scope_by_renderer.get(str(item["renderer"]))
        if scope is None:
            continue
        key = (
            tuple(int(value) for value in item["input"]),
            tuple(int(value) for value in item["output"]),
            tuple(sorted(int(value) for value in item["cache_read_widths"])),
        )
        macro_scopes.setdefault(key, set()).add(scope.scope_id)

    # CALL_EX_PY is a deliberately synthesized positive capability: some
    # reviewed source inventories only contain the negative/refutation shape,
    # while a supported checkout can expose the successful Python-frame
    # entry.  Keep its macro effect in the same catalog as observed effects so
    # the synthesized capability cannot bypass macro-level review.
    extended_python_scope = scope_by_renderer.get(
        "call.extended-python-frame-entry.v1"
    )
    if extended_python_scope is not None:
        macro_scopes.setdefault(((4, 0, 0), (0, 0, 0), ()), set()).add(
            extended_python_scope.scope_id
        )
    for (
        input_extent,
        output_extent,
        cache_read_widths,
    ), scopes in sorted(macro_scopes.items()):
        parameters = tuple(
            (name, str(value))
            for name, value in zip(
                (
                    "input-constant",
                    "input-oparg",
                    "input-oparg-low-bit",
                    "output-constant",
                    "output-oparg",
                    "output-oparg-low-bit",
                ),
                (*input_extent, *output_extent),
                strict=True,
            )
        )
        parameters += (("cache-read-widths", repr(cache_read_widths)),)
        atom_hash = _digest({"parameters": parameters})[:24]
        migrated_entries.append(
            ReviewedAtomicContractEntry(
                schema_version=ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION,
                contract_id=f"common.macro-effect.{atom_hash}.v1",
                semantic_kind="macro-effect",
                semantic_id="canonical-stack-transition",
                parameters=parameters,
                scopes=tuple(sorted(scopes)),
                reviewed_meaning=(
                    "reviewed common semantic atom macro-effect/"
                    "canonical-stack-transition"
                ),
            ).with_identity()
        )

    source_patterns = tuple(
        SourcePrimitivePattern(**item) for item in data.get("source_patterns", ())
    )
    catalog = AtomicContractCatalog(
        schema_version=ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION,
        catalog_id=str(data["catalog_id"]),
        entries=tuple(migrated_entries),
        source_patterns=source_patterns,
    ).with_identity()
    catalog.validate()

    unique_scopes = {
        scope.scope_id: scope for scope in scope_by_renderer.values()
    }
    data["semantic_capability_scopes"] = [
        asdict(scope) for scope in sorted(unique_scopes.values(), key=lambda x: x.scope_id)
    ]
    data["semantic_schemas"] = [asdict(item) for item in catalog.semantic_schemas]
    data["instances"] = [asdict(item) for item in catalog.instances]
    data["semantic_sha256"] = catalog.semantic_sha256
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--catalog",
        type=Path,
        default=Path(__file__).with_name("reviewed_atomic_catalog.json"),
    )
    parser.add_argument(
        "--evidence",
        nargs=2,
        action="append",
        metavar=("CPYTHON_ROOT", "PROOF_PLAN"),
        required=True,
    )
    args = parser.parse_args()
    migrate(
        args.catalog,
        [(Path(root), Path(plan)) for root, plan in args.evidence],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
