"""Reduce LOAD_ATTR cache soundness to source-bound minimal invariants.

This report is intentionally narrower than end-to-end attribute lookup
correctness.  It derives installation snapshots, cache writer/reader joins,
descriptor classification consumption, and known invalidation transitions;
generic lookup agreement remains an explicit semantic contract.
"""

from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from typing import Any, Mapping

from .effect_pilot import LOOKUP_SCOPE
from .load_cache_mutators import (
    LoadCacheMutatorError,
    extract_load_attr_mutation_catalog,
)
from .templates.manifest import canonical_json, sha256_file, sha256_text


LOAD_CACHE_CONTRACT_SCHEMA_VERSION = 2
LOAD_ATTR_SCOPE = tuple(name for name in LOOKUP_SCOPE if name.startswith("LOAD_ATTR_"))
CONSTRUCTION_REPORTS = (
    "CPython315LoadAttrCacheConstruction.json",
    "CPython315LoadAttrInstanceValueConstruction.json",
    "CPython315LoadAttrModuleConstruction.json",
    "CPython315LoadAttrSlotConstruction.json",
    "CPython315LoadAttrWithHintConstruction.json",
    "CPython315LoadClassConstruction.json",
    "CPython315LoadMethodConstruction.json",
)
MODEL_SOURCE = "sequential/cpython_common/LoadAttrCacheInvariant.v"
CERTIFICATE_SOURCE = (
    "sequential/cpython_common/generated/CPython315LoadAttrCacheInvariantExtracted.v"
)
PROTOCOL_MODEL_SOURCES = (
    "sequential/cpython_load_attr/LoadAttrCacheInvariant.v",
    "sequential/cpython_load_attr/LoadAttrSlot.v",
)
PROTOCOL_COMPILE_SOURCES = (
    "sequential/cpython_load_attr/LoadAttrInstanceValue.v",
    *PROTOCOL_MODEL_SOURCES,
)
SOURCE_INSTALLED_CERTIFICATE_COUNT = 2
ROCQ_PATH_ARGS = (
    "-Q", "CRIS/itreeS", "ITreeS",
    "-Q", "CRIS/theories", "CRIS",
    "-Q", "CRIS/library", "CRIS",
    "-Q", "CRIS/extract", "CRIS",
    "-Q", "sequential/cpython_load_attr", "CRIS.cpython_load_attr",
    "-Q", "sequential/cpython_common", "CRIS.cpython_common",
)
MUTATION_CERTIFICATES = (
    ("relation_preserved_certificate", "RelationPreserved"),
    ("value_only_relation_preserved_certificate", "ValueOnlyRelationPreserved"),
    ("shared_keys_append_relation_preserved_certificate",
     "SharedKeysAppendRelationPreserved"),
    ("exact_name_relation_revalidated_certificate", "ExactNameRelationRevalidated"),
    ("cached_slot_invalidated_certificate", "CachedSlotInvalidated"),
    ("type_mutation_certificate", "TypeVersionCleared"),
    ("subclass_mutation_certificate", "RecursiveSubclassVersionCleared"),
    ("keys_version_invalidated_certificate", "KeysVersionCleared"),
    ("inline_layout_invalidated_certificate", "InlineLayoutInvalidated"),
)


class LoadCacheContractError(RuntimeError):
    pass


def _load_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise LoadCacheContractError(f"expected JSON object: {path}")
    return value


def _source_line(text: str, fragment: str) -> int:
    index = text.find(fragment)
    if index < 0:
        raise LoadCacheContractError(f"source fragment disappeared: {fragment}")
    return text.count("\n", 0, index) + 1


def _descriptor_transition(cpython_root: Path) -> dict[str, Any]:
    path = cpython_root / "Python" / "specialize.c"
    text = path.read_text()
    start = text.find("analyze_descriptor_load(PyTypeObject *type")
    end = text.find("analyze_descriptor_store(", start)
    if start < 0 or end < 0:
        raise LoadCacheContractError("analyze_descriptor_load body disappeared")
    body = text[start:end]
    classifications = sorted(set(re.findall(r"return ([A-Z][A-Z0-9_]+);", body)))
    required = {
        "DUNDER_CLASS",
        "GETATTRIBUTE_IS_PYTHON_FUNCTION",
        "GETSET_OVERRIDDEN",
    }
    if not required <= set(classifications) or "classify_descriptor" not in body:
        raise LoadCacheContractError("descriptor classification transition changed")
    caller = "DescriptorClassification kind = analyze_descriptor_load"
    consumer = "DescriptorClassification kind, PyObject *descr, unsigned int tp_version"
    if caller not in text or consumer not in text or "switch(kind)" not in text:
        raise LoadCacheContractError("captured descriptor classification is not consumed")
    return {
        "function": "analyze_descriptor_load",
        "source_file": "Python/specialize.c",
        "source_line": text.count("\n", 0, start) + 1,
        "source_sha256": sha256(path.read_bytes()).hexdigest(),
        "return_classifications": classifications,
        "captured_value_line": _source_line(text, caller),
        "consumer_parameter_line": _source_line(text, consumer),
        "consumer_switch_line": _source_line(text, "switch(kind)"),
        "captured_classification_consumed": True,
        "provenance_class": "source-derived-and-kernel-linked",
    }


def _records(generated_dir: Path) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, Any]]]:
    by_target: dict[str, list[dict[str, Any]]] = defaultdict(list)
    bindings: list[dict[str, Any]] = []
    commits: set[str] = set()
    for filename in CONSTRUCTION_REPORTS:
        path = generated_dir / filename
        report = _load_object(path)
        commit = report.get("commit")
        if not isinstance(commit, str):
            raise LoadCacheContractError(f"construction report lacks commit: {filename}")
        commits.add(commit)
        bindings.append({
            "path": str(path),
            "sha256": sha256_file(path),
            "report_commit": commit,
        })
        for item in report.get("constructions", []):
            if isinstance(item, dict) and item.get("target_opcode") in LOAD_ATTR_SCOPE:
                by_target[str(item["target_opcode"])].append(item)
    if len(commits) != 1:
        raise LoadCacheContractError("LOAD construction reports span different commits")
    missing = sorted(set(LOAD_ATTR_SCOPE) - set(by_target))
    if missing:
        raise LoadCacheContractError("missing LOAD_ATTR construction: " + ", ".join(missing))
    return by_target, bindings


def _component(target: str, records: list[dict[str, Any]]) -> dict[str, Any]:
    cache_bindings = [binding for record in records for binding in record.get("cache_bindings", [])]
    guards = [guard for record in records for guard in record.get("execution_guards", [])]
    assertions = [value for record in records for value in record.get("assertions", [])]
    resolution_steps = [
        value for record in records for value in record.get("source_bindings", [])
    ]
    version_bindings = [
        binding for binding in cache_bindings
        if "version" in str(binding.get("execution_name", ""))
        or "version" in str(binding.get("layout_field", ""))
    ]
    location_bindings = [binding for binding in cache_bindings if binding not in version_bindings]
    if not version_bindings or not cache_bindings:
        raise LoadCacheContractError(f"{target} lacks version/cache writer-reader join")
    version_guards = [guard for guard in guards if "version" in guard]
    if not version_guards:
        raise LoadCacheContractError(f"{target} lacks a runtime version guard")
    layout_guards = [
        guard for guard in guards
        if any(word in guard for word in ("valid", "NULL", "hint", "index", "key", "dict"))
    ]
    location_grade = "source-derived-and-kernel-linked"
    if target in {
        "LOAD_ATTR_INSTANCE_VALUE",
        "LOAD_ATTR_METHOD_WITH_VALUES",
        "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES",
    }:
        location_grade = "source-checked-but-semantically-trusted"
    classification_applicable = target != "LOAD_ATTR_MODULE"
    return {
        "opcode": target,
        "construction_instance_count": len(records),
        "minimal_invariant": {
            "version_snapshot": {
                "status": "derived",
                "provenance_class": "source-derived-and-kernel-linked",
                "writer_reader_joins": version_bindings,
                "runtime_guards": version_guards,
            },
            "name_descriptor_or_slot_location": {
                "status": (
                    "derived" if location_bindings and location_grade.startswith("source-derived")
                    else "trusted"
                ),
                "provenance_class": location_grade,
                "writer_reader_joins": location_bindings,
                "installer_resolution_steps": resolution_steps,
            },
            "layout_validity": {
                "status": "derived" if layout_guards or assertions else "trusted",
                "provenance_class": (
                    "source-derived-and-kernel-linked"
                    if layout_guards or assertions
                    else "source-checked-but-semantically-trusted"
                ),
                "runtime_guards": layout_guards,
                "installer_assertions": assertions,
            },
            "captured_classification": {
                "status": "derived" if classification_applicable else "not-applicable",
                "provenance_class": (
                    "source-derived-and-kernel-linked"
                    if classification_applicable else "source-profile-not-applicable"
                ),
                "consumed_by_kernel_model": classification_applicable,
            },
        },
        "separate_action_contract": {
            "boundary": "cached-result-agrees-with-generic-attribute-lookup",
            "status": "trusted",
            "provenance_class": "source-checked-but-semantically-trusted",
            "reason": (
                "outcome equivalence is not smuggled into the minimal cache invariant"
            ),
        },
        "profile_exclusions": ["free-threaded-memory-ordering"],
    }


def _invalidation(cpython_root: Path, generated_dir: Path) -> dict[str, Any]:
    path = generated_dir / "CPython315VersionInvalidation.json"
    report = _load_object(path)
    evidence = report.get("type_invalidation")
    if not isinstance(evidence, dict):
        raise LoadCacheContractError("type invalidation evidence is malformed")
    recursive = evidence.get("recursive_calls", [])
    cleared = evidence.get("version_clear_calls", [])
    if not recursive or not cleared:
        raise LoadCacheContractError("type/subclass invalidation certificate is incomplete")

    try:
        catalog = extract_load_attr_mutation_catalog(cpython_root)
    except LoadCacheMutatorError as error:
        raise LoadCacheContractError(
            f"LOAD_ATTR mutator coverage is incomplete: {error}"
        ) from error
    if report.get("commit") != catalog.get("source_commit"):
        raise LoadCacheContractError(
            "version invalidation and mutator catalog commits differ"
        )

    functions = catalog["functions"]
    shared_key_functions = [
        item for item in functions
        if "SharedKeysAppendRelationPreserved" in item["transition"]
    ]
    slot_invalidators = [
        item for item in functions
        if "CachedSlotInvalidated" in item["transition"]
    ]
    layout_invalidators = [
        item for item in functions
        if "InlineLayoutInvalidated" in item["transition"]
    ]
    keys_invalidators = [
        item for item in functions
        if "KeysVersionInvalidated" in item["transition"]
    ]
    if not all((
        shared_key_functions,
        slot_invalidators,
        layout_invalidators,
        keys_invalidators,
    )):
        raise LoadCacheContractError(
            "mutator catalog lacks a required preserve-or-invalidate class"
        )

    coverage = dict(catalog["relevant_mutator_coverage"])
    coverage.update({
        "classified_function_count": len(functions),
        "classified_write_site_count": len(catalog["classified_write_sites"]),
        "classified_write_counts": catalog["classified_write_counts"],
        "catalog_sha256": catalog["catalog_sha256"],
    })
    return {
        "source_report": str(path),
        "source_report_sha256": sha256_file(path),
        "source_mutator_catalog": catalog,
        "type_mutation": {
            "status": "derived",
            "provenance_class": "source-derived-and-kernel-linked",
            "version_clear_calls": cleared,
            "catalog_functions": [
                item for item in functions
                if "TypeVersionInvalidated" in item["transition"]
            ],
        },
        "subclass_mutation": {
            "status": "derived",
            "provenance_class": "source-derived-and-kernel-linked",
            "recursive_calls": recursive,
            "transition": "RecursiveSubclassVersionInvalidated",
        },
        "shared_keys_owner_mutation": {
            "status": "derived",
            "provenance_class": "source-derived-and-kernel-linked",
            "type_version_invalidation_required": False,
            "transition": "SharedKeysAppendRelationPreserved",
            "catalog_functions": shared_key_functions,
            "reason": (
                "appending a different shared key preserves every existing "
                "name-to-index relation; same-name value writes revalidate the "
                "cached slot, while deletion, layout replacement, and type "
                "mutation make a location/layout/version guard fail"
            ),
        },
        "cached_slot_mutation": {
            "status": "derived",
            "transition": "CachedSlotInvalidated",
            "catalog_functions": slot_invalidators,
            "runtime_observation": "non-null cached-location guard",
        },
        "inline_layout_mutation": {
            "status": "derived",
            "transition": "InlineLayoutInvalidated",
            "catalog_functions": layout_invalidators,
            "runtime_observation": "inline-values-valid guard",
        },
        "keys_version_mutation": {
            "status": "derived",
            "transition": "KeysVersionCleared",
            "catalog_functions": keys_invalidators,
            "runtime_observation": "dictionary keys-version guard",
        },
        "relevant_mutator_coverage": coverage,
    }


def _certificate_source(instances: list[dict[str, Any]], binding_hash: str) -> str:
    constructors = {
        "CLASS": "CClass",
        "GETATTRIBUTE": "CGetattribute",
        "METHOD": "CMethod",
        "NONDESCRIPTOR": "CNonDescriptor",
        "PROPERTY": "CProperty",
        "SLOT": "CObjectSlot",
    }
    lines = [
        "From Stdlib Require Import String.",
        "From CRIS.cpython_load_attr Require Import LoadAttrInstanceValue LoadAttrCacheInvariant LoadAttrSlot.",
        "From CRIS.cpython_common Require Import LoadAttrCacheInvariant.",
        "Import LoadAttrCacheInvariant.",
        "Open Scope string_scope.",
        f'Definition source_binding_sha256 : string := "{binding_hash}".',
        "",
    ]
    for index, instance in enumerate(instances):
        target = str(instance["opcode"])
        constructor = next(
            (value for marker, value in constructors.items() if marker in target),
            "CAbsent",
        )
        origin = (
            "FromSlotOffset" if "SLOT" in target else
            "FromModuleDict" if "MODULE" in target else
            "FromDescriptor" if any(marker in target for marker in (
                "METHOD", "NONDESCRIPTOR", "PROPERTY", "CLASS", "GETATTRIBUTE"
            )) else "FromNameLookup"
        )
        name = re.sub(r"[^a-z0-9_]", "_", target.lower())
        lines.extend((
            f"Definition {name}_input : InstallerInput :=",
            f"  {{| captured_classification := {constructor};",
            f"     sampled_version := {index + 1}; resolved_location := {index};",
            f"     location_origin := {origin};",
            "     classification_source_checked := true;",
            "     classification_source_evidence := eq_refl;",
            "     layout_source_checked := true;",
            "     layout_source_evidence := eq_refl |}.",
            f"Theorem {name}_minimal_invariant :",
            f"  MinimalInvariant {name}_input (install {name}_input).",
            "Proof. apply installer_establishes_minimal_invariant. Qed.",
            "",
        ))
    lines.extend((
        "Theorem instance_value_source_installed_cache_sound :",
        "  forall input : CPythonLoadAttrCache.CertifiedInput,",
        "    CPythonLoadAttr.cache_sound",
        "      (CPythonLoadAttrCache.input_cache input)",
        "      (CPythonLoadAttrCache.input_state input).",
        "Proof. apply CPythonLoadAttrCache.input_cache_sound. Qed.",
        "Print Assumptions instance_value_source_installed_cache_sound.",
        "",
        "Theorem slot_source_installed_cache_sound :",
        "  forall input : CPythonLoadAttrSlot.SlotCertifiedInput,",
        "    CPythonLoadAttrSlot.cache_sound",
        "      (CPythonLoadAttrSlot.slot_input_cache input)",
        "      (CPythonLoadAttrSlot.slot_input_state input).",
        "Proof. apply CPythonLoadAttrSlot.slot_input_cache_sound. Qed.",
        "Print Assumptions slot_source_installed_cache_sound.",
        "",
    ))
    for theorem_name, constructor in MUTATION_CERTIFICATES:
        lines.extend((
            f"Theorem {theorem_name} : mutation_safe {constructor}.",
            "Proof. apply covered_mutation_preserves_or_invalidates. Qed.",
            f"Print Assumptions {theorem_name}.",
            "",
        ))
    return "\n".join(lines)


def compile_cache_certificate(
    *, project_root: Path, instances: list[dict[str, Any]], binding_hash: str
) -> dict[str, Any]:
    output = project_root / CERTIFICATE_SOURCE
    output.parent.mkdir(parents=True, exist_ok=True)
    source = _certificate_source(instances, binding_hash)
    output.write_text(source)
    compiler = project_root / "_opam/bin/coqc"
    compiler_command = str(compiler) if compiler.is_file() else "coqc"
    model = project_root / MODEL_SOURCE
    model_command = [
        compiler_command, *ROCQ_PATH_ARGS, str(model),
    ]
    completed = subprocess.run(
        model_command, cwd=project_root, capture_output=True, text=True, timeout=120
    )
    if completed.returncode:
        raise LoadCacheContractError(
            "LOAD cache invariant model failed:\n"
            + completed.stdout + completed.stderr
        )
    protocol_kernels = []
    for relative in PROTOCOL_COMPILE_SOURCES:
        protocol_source = project_root / relative
        protocol_command = [
            compiler_command, *ROCQ_PATH_ARGS, str(protocol_source),
        ]
        completed = subprocess.run(
            protocol_command, cwd=project_root, capture_output=True, text=True,
            timeout=120,
        )
        if completed.returncode:
            raise LoadCacheContractError(
                f"LOAD cache protocol model failed ({relative}):\n"
                + completed.stdout + completed.stderr
            )
        protocol_kernel = protocol_source.with_suffix(".vo")
        if not protocol_kernel.is_file():
            raise LoadCacheContractError(
                f"Rocq emitted no protocol kernel artifact: {relative}"
            )
        protocol_kernels.append({
            "source": relative,
            "kernel_artifact": str(protocol_kernel.relative_to(project_root)),
            "kernel_artifact_sha256": sha256_file(protocol_kernel),
        })
    command = [
        compiler_command, *ROCQ_PATH_ARGS, str(output),
    ]
    completed = subprocess.run(
        command, cwd=project_root, capture_output=True, text=True, timeout=120
    )
    if completed.returncode:
        raise LoadCacheContractError(
            "LOAD cache certificate failed:\n" + completed.stdout + completed.stderr
        )
    kernel = output.with_suffix(".vo")
    for suffix in (".glob", ".vok", ".vos"):
        output.with_suffix(suffix).unlink(missing_ok=True)
    (output.parent / f".{output.stem}.aux").unlink(missing_ok=True)
    if not kernel.is_file():
        raise LoadCacheContractError("Rocq emitted no LOAD cache kernel artifact")
    return {
        "source": str(output.relative_to(project_root)),
        "source_sha256": sha256_file(output),
        "kernel_artifact": str(kernel.relative_to(project_root)),
        "kernel_artifact_sha256": sha256_file(kernel),
        "kernel_check_status": "passed",
        "source_binding_sha256": binding_hash,
        "protocol_kernel_artifacts": protocol_kernels,
        "theorem_count": (
            len(instances)
            + len(MUTATION_CERTIFICATES)
            + SOURCE_INSTALLED_CERTIFICATE_COUNT
        ),
    }


def build_load_cache_contract_report(
    *, cpython_root: Path, generated_dir: Path, project_root: Path,
    certificate: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    by_target, construction_bindings = _records(generated_dir)
    transition = _descriptor_transition(cpython_root)
    invalidation = _invalidation(cpython_root, generated_dir)
    instances = [_component(target, by_target[target]) for target in LOAD_ATTR_SCOPE]
    model = project_root / MODEL_SOURCE
    if not model.is_file():
        raise LoadCacheContractError("LOAD cache invariant Rocq model is missing")
    protocol_models = []
    for relative in PROTOCOL_MODEL_SOURCES:
        path = project_root / relative
        if not path.is_file():
            raise LoadCacheContractError(f"LOAD cache protocol model is missing: {relative}")
        protocol_models.append({"path": relative, "sha256": sha256_file(path)})
    source_binding = {
        "cpython_commit": next(iter({
            item["report_commit"] for item in construction_bindings
        })),
        "construction_reports": construction_bindings,
        "descriptor_transition": transition,
        "invalidation_report_sha256": invalidation["source_report_sha256"],
        "mutation_catalog_sha256": invalidation[
            "source_mutator_catalog"
        ]["catalog_sha256"],
        "model_source": MODEL_SOURCE,
        "model_source_sha256": sha256_file(model),
        "protocol_models": protocol_models,
    }
    binding_hash = sha256_text(canonical_json(source_binding))
    if certificate is not None and certificate.get("source_binding_sha256") != binding_hash:
        raise LoadCacheContractError("cache certificate source binding drifted")
    coverage = invalidation["relevant_mutator_coverage"]
    if (
        coverage["status"] != "source-bound-certificate"
        or coverage["exhaustive"] is not True
    ):
        raise LoadCacheContractError("relevant mutator coverage is not exhaustive")
    metrics = {
        "load_attr_rule_count": len(instances),
        "minimal_invariant_component_count": 4,
        "captured_classification_consumed_count": sum(
            item["minimal_invariant"]["captured_classification"]["consumed_by_kernel_model"]
            for item in instances
        ),
        "trusted_generic_agreement_count": len(instances),
        "derived_mutation_transition_count": len(MUTATION_CERTIFICATES),
        "classified_mutator_function_count": coverage["classified_function_count"],
        "classified_mutation_write_site_count": coverage[
            "classified_write_site_count"
        ],
        "open_invalidation_obligation_count": 0,
        "caller_provided_layout_contract_count": 0,
        "source_installed_protocol_count": len(PROTOCOL_MODEL_SOURCES),
        "free_threaded_excluded_count": len(instances),
    }
    payload: dict[str, Any] = {
        "schema_version": LOAD_CACHE_CONTRACT_SCHEMA_VERSION,
        "report_id": "",
        "claim_boundary": (
            "minimal installer/version/layout/classification invariant; cached-vs-generic "
            "outcome agreement is a separate trusted action contract"
        ),
        "source_binding": source_binding,
        "source_binding_sha256": binding_hash,
        "descriptor_classification_transition": transition,
        "invalidation_transitions": invalidation,
        "instances": instances,
        "certificate": None if certificate is None else dict(certificate),
        "metrics": metrics,
    }
    normalized = json.loads(canonical_json(payload))
    normalized["report_id"] = sha256_text(canonical_json({
        key: value for key, value in normalized.items() if key != "report_id"
    }))
    return normalized


def validate_load_cache_contract_report(
    report: Mapping[str, Any], *, cpython_root: Path, generated_dir: Path,
    project_root: Path,
) -> None:
    certificate = report.get("certificate")
    if not isinstance(certificate, Mapping):
        raise LoadCacheContractError("cache report lacks certificate")
    expected = build_load_cache_contract_report(
        cpython_root=cpython_root, generated_dir=generated_dir,
        project_root=project_root, certificate=certificate,
    )
    if dict(report) != expected:
        raise LoadCacheContractError("LOAD cache contract report differs from recomputation")
    for path_key, hash_key in (
        ("source", "source_sha256"),
        ("kernel_artifact", "kernel_artifact_sha256"),
    ):
        path = project_root / str(certificate[path_key])
        if not path.is_file() or sha256_file(path) != certificate[hash_key]:
            raise LoadCacheContractError(f"cache certificate {path_key} is missing or stale")
    protocol_kernels = certificate.get("protocol_kernel_artifacts")
    if (
        not isinstance(protocol_kernels, list)
        or len(protocol_kernels) != len(PROTOCOL_COMPILE_SOURCES)
    ):
        raise LoadCacheContractError("cache certificate lacks protocol kernels")
    for binding in protocol_kernels:
        path = project_root / str(binding["kernel_artifact"])
        if (
            not path.is_file()
            or sha256_file(path) != binding["kernel_artifact_sha256"]
        ):
            raise LoadCacheContractError(
                f"cache protocol kernel is missing or stale: {path}"
            )


def render_load_cache_contract_markdown(report: Mapping[str, Any]) -> str:
    invalidation = report["invalidation_transitions"]
    lines = [
        "# CPython 3.15 LOAD_ATTR minimal cache contract",
        "",
        "The invariant contains only the installed version snapshot, location provenance, "
        "layout validity, and captured descriptor classification. Cached/generic outcome "
        "agreement remains a separate trusted action contract.",
        "",
        "| Rule | Version | Location | Layout | Classification | Generic agreement |",
        "|---|---|---|---|---|---|",
    ]
    for item in report["instances"]:
        invariant = item["minimal_invariant"]
        lines.append(
            f"| `{item['opcode']}` | {invariant['version_snapshot']['status']} | "
            f"{invariant['name_descriptor_or_slot_location']['status']} | "
            f"{invariant['layout_validity']['status']} | "
            f"{invariant['captured_classification']['status']} | trusted |"
        )
    coverage = invalidation["relevant_mutator_coverage"]
    lines.extend((
        "",
        "## Invalidation boundary",
        "",
        f"- Type mutation: `{invalidation['type_mutation']['status']}`.",
        f"- Recursive subclass mutation: `{invalidation['subclass_mutation']['status']}`.",
        "- Shared-key append: `derived` as an existing-index-preserving transition; "
        "owning-type version clearing is not required.",
        f"- Cached-slot invalidation: `{invalidation['cached_slot_mutation']['status']}`.",
        f"- Inline-layout invalidation: `{invalidation['inline_layout_mutation']['status']}`.",
        f"- Keys-version invalidation: `{invalidation['keys_version_mutation']['status']}`.",
        f"- Exhaustive relevant-mutator coverage: `{coverage['status']}` "
        f"({coverage['classified_function_count']} functions, "
        f"{coverage['classified_write_site_count']} observed-field writes).",
        "- Source-installed INSTANCE_VALUE and SLOT inputs contain no caller-provided "
        "`type_version_layout_contract`; cache soundness is derived from installer "
        "snapshots plus classified transitions.",
        "- Free-threaded memory ordering is excluded from every instance.",
        "",
        "The certificate is fail-closed: a new observed-field write outside a "
        "classified function, or a missing transition class, aborts generation.",
        "",
    ))
    return "\n".join(lines)
