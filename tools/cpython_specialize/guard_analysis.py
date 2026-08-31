"""Kernel-backed adequacy and minimality analysis for extracted guards.

The specialization prover answers whether CPython's *original* rule refines
the generic opcode.  This module asks the separate RQ2 question: what happens
when one extracted guard conjunct is deleted or relaxed?  It deliberately
fails closed.  A mutation is called safe or necessary only when a generated
Rocq adapter has been compiled by the kernel; missing adapters remain open
obligations rather than being inferred from a failed proof attempt.
"""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
from typing import Any, Iterable

from .guard_cegis import (
    GuardOracleResult,
    OracleVerdict,
    search_guard_lattice,
)
from .guard_ir import (
    ATOMIC_PREDICATE_CONTRACT_SCHEMA_VERSION,
    GUARD_IR_SCHEMA_VERSION,
    GuardLattice,
    GuardRelaxation,
    build_guard_lattice,
)
from .templates.contracts import PROFILE_EXCLUSIONS
from .templates.manifest import (
    OBSERVATION_BOUNDARY_ID,
    _implementation_hash,
    canonical_json,
    rocq_version,
    sha256_file,
    sha256_text,
)
from .type_finality_contracts import (
    combined_type_finality_contract,
    pycfunction_calling_convention_domain_contract,
    pycfunction_meth_o_domain_contract,
    python_vectorcall_dispatch_contract,
    type_finality_contract,
)


GUARD_ANALYSIS_SCHEMA_VERSION = 13
GUARD_CONJUNCT_SCHEMA_VERSION = 2
GUARD_MUTATION_SCHEMA_VERSION = 2
GUARD_EVIDENCE_SCHEMA_VERSION = 1
GUARD_MODEL_ID = "cpython-specialization-guard-ir-lattice.v2"
GUARD_MUTATION_GRAMMAR_ID = "cpython-specialization-guard-cegis.v5"
GUARD_KERNEL_TIMEOUT_SECONDS = 60

# These deletion classes are intentionally outside the reviewed mutation
# grammar.  Relabelling them as a generic conjunct deletion would analyze the
# same unsafe source edit under a different name, so candidate enumeration
# must fail closed and record the exclusion explicitly.
EXCLUDED_GUARD_CLASSES = frozenset(
    {
        "version-equality",
        "layout-predicate",
        "descriptor-predicate",
    }
)


MUTATION_STATUSES = (
    "safe-relaxation",
    "guard-equivalent",
    "guard-necessary",
    "insufficient-guard",
    "open-obligation",
    "unsupported-mutation",
)

ORIGINAL_GUARD_STATUSES = (
    "guard-sufficient",
    "insufficient-guard",
    "open-obligation",
    "guard-unavailable",
)

RUNTIME_STATUSES = (
    "not-assessed",
    "model-projection-observed",
    "specialized-divergence-observed",
    "not-observed",
)

GUARD_STRENGTHENING_STATUSES = (
    "proved",
    "open-obligation",
)

GUARD_REPAIR_MUTATION_STATUSES = (
    "safe-relaxation",
    "guard-necessary",
    "open-obligation",
)

OPEN_OBLIGATION_REASONS = (
    "kernel-check-not-requested",
    "solver-gap",
    "mutation-template-gap",
    "trusted-contract-gap",
    "model-effect-gap",
    "profile-exclusion-gap",
    "original-guard-insufficient",
    "guard-strengthening-unproved",
    "mutation-grammar-gap",
)


class GuardAnalysisError(RuntimeError):
    pass


def _adapter_conclusion(adapter_kind: str) -> tuple[str, str]:
    if adapter_kind.endswith("safe-relaxation"):
        return "safe-relaxation", "mutated-guard-refinement"
    if adapter_kind.endswith("guard-equivalence"):
        return "guard-equivalent", "mutated-guard-equivalence"
    return "guard-necessary", "mutated-guard-refinement-refutation"


def _adapter_source_contract(
    plan: dict[str, Any], adapter_kind: str
) -> dict[str, Any] | None:
    profile_guard_contracts = {
        "profile-call-list-append-lock-guard-equivalence": (
            "free-threaded-mode",
            "LOCK_OBJECT(self_o)",
        ),
        "profile-store-attr-instance-lock-guard-equivalence": (
            "free-threaded-mode",
            "LOCK_OBJECT(value)",
        ),
        "profile-store-attr-slot-lock-guard-equivalence": (
            "free-threaded-mode",
            "LOCK_OBJECT(owner_o)",
        ),
        "profile-store-attr-hint-lock-guard-equivalence": (
            "free-threaded-mode",
            "LOCK_OBJECT(dict)",
        ),
        "profile-store-subscr-list-lock-guard-equivalence": (
            "free-threaded-mode",
            "LOCK_OBJECT(list)",
        ),
        "profile-unpack-list-lock-guard-equivalence": (
            "free-threaded-mode",
            "LOCK_OBJECT(seq_o)",
        ),
    }
    profile_guard = profile_guard_contracts.get(adapter_kind)
    if profile_guard is not None:
        excluded_feature, source_predicate = profile_guard
        if excluded_feature not in PROFILE_EXCLUSIONS:
            return None
        return {
            "contract_id": (
                "cris.proof-profile.guard-elision."
                f"{adapter_kind.removeprefix('profile-')}.v1"
            ),
            "source_commit": plan.get("source_commit"),
            "profile_exclusion": excluded_feature,
            "profile_exclusions": list(PROFILE_EXCLUSIONS),
            "source_predicate": source_predicate,
            "admissibility_condition": (
                "the excluded guard succeeds for every state admitted by "
                "the declared proof profile"
            ),
            "conclusion": (
                "eliding the guard does not enlarge the profile-admissible "
                "fast-path domain"
            ),
        }
    one_frame_threshold = re.fullmatch(
        r"call-frame-(direct-exact|bound-exact|direct-general|bound-general)-"
        r"recursion-threshold-safe-relaxation",
        adapter_kind,
    ) or adapter_kind == (
        "call-keyword-frame-recursion-threshold-safe-relaxation"
    )
    two_frame_threshold = adapter_kind == (
        "call-alloc-init-direct-recursion-threshold-refutation"
    )
    if one_frame_threshold or two_frame_threshold:
        contract = _recursion_transfer_depth_contract(plan)
        expected_depth = 1 if one_frame_threshold else 2
        if (
            contract is None
            or contract.get("required_frame_transfers") != expected_depth
        ):
            return None
        return contract
    vectorcall_forms = {
        "call-non-python-general-python-function-safe-relaxation": (
            "positional"
        ),
        "call-non-python-general-bound-method-safe-relaxation": (
            "positional"
        ),
        "call-keyword-non-python-python-function-safe-relaxation": (
            "keyword"
        ),
        "call-keyword-non-python-bound-method-safe-relaxation": (
            "keyword"
        ),
        "call-extended-non-python-python-function-safe-relaxation": (
            "extended"
        ),
    }
    call_form = vectorcall_forms.get(adapter_kind)
    if call_form is not None:
        return python_vectorcall_dispatch_contract(
            source_commit=plan.get("source_commit"), call_form=call_form
        )
    if adapter_kind == "call-fixed-builtin-o-meth-o-guard-equivalence":
        return pycfunction_meth_o_domain_contract(
            source_commit=plan.get("source_commit")
        )
    retained_conventions = {
        "call-builtin-fast-exactness-guard-equivalence": "METH_FASTCALL",
        "call-builtin-fast-keywords-exactness-guard-equivalence": (
            "METH_FASTCALL | METH_KEYWORDS"
        ),
    }
    retained = retained_conventions.get(adapter_kind)
    if retained is not None:
        return pycfunction_calling_convention_domain_contract(
            source_commit=plan.get("source_commit"),
            retained_convention=retained,
        )
    symbols = {
        "call-ex-python-function-finality-guard-equivalence": (
            "PyFunction_Type"
        ),
        "for-iter-gen-final-type-guard-equivalence": "PyGen_Type",
        "for-iter-range-final-type-guard-equivalence": "PyRangeIter_Type",
        "send-async-gen-final-type-guard-equivalence": (
            "_PyAsyncGenASend_Type"
        ),
    }
    symbol = symbols.get(adapter_kind)
    if symbol is not None:
        return type_finality_contract(
            source_commit=plan.get("source_commit"), type_symbol=symbol
        )
    if adapter_kind == "send-gen-final-types-guard-equivalence":
        return combined_type_finality_contract(
            source_commit=plan.get("source_commit"),
            type_symbols=("PyGen_Type", "PyCoro_Type"),
        )
    return None


def _digest(value: object) -> str:
    return sha256_text(canonical_json(value))


def _source_rule_sha256(plan: dict[str, Any], binding: dict[str, Any]) -> str:
    direct = binding.get("source_rule_sha256")
    if isinstance(direct, str) and re.fullmatch(r"[0-9a-f]{64}", direct):
        return direct
    failure_bundle = plan.get("failure_evidence_bundle_sha256")
    if isinstance(failure_bundle, str) and re.fullmatch(
        r"[0-9a-f]{64}", failure_bundle
    ):
        return failure_bundle
    return _digest(
        {
            "source_version": plan.get("source_version"),
            "source_commit": plan.get("source_commit"),
            "source_file": plan.get("source_file"),
            "source_line": plan.get("source_line"),
            "nsir_fingerprint": plan.get("nsir_fingerprint"),
            "source_evidence": plan.get("source_evidence", []),
        }
    )


def _recursion_transfer_depth_contract(
    plan: dict[str, Any],
) -> dict[str, Any] | None:
    """Derive recursion consumption from extracted macro and C-uop facts.

    Every direct access to ``py_recursion_remaining`` is recorded by the
    cases-generator extractor.  This consumer accepts only one unconditional
    postfix decrement per transfer uop and rejects missing, duplicate,
    conditional, or otherwise changed writes.
    """

    binding = plan.get("positive_proof_binding") or {}
    # Schema 5 adds predicate-semantic provenance; the recursion-effect fields
    # consumed here are unchanged from schema 3.  Accept both so held-out
    # historical plans remain replayable while current plans carry the catalog.
    if binding.get("schema_version") not in {3, 5}:
        return None
    raw_parts = binding.get("macro_parts")
    raw_facts = binding.get("state_counter_access_facts")
    if not isinstance(raw_parts, list) or not all(
        isinstance(part, str) for part in raw_parts
    ):
        return None
    if not isinstance(raw_facts, list) or not all(
        isinstance(fact, list) and len(fact) == 8 for fact in raw_facts
    ):
        return None
    macro_parts = tuple(raw_parts)
    if macro_parts.count("_CHECK_RECURSION_REMAINING") != 1:
        return None
    bindings = dict(plan.get("template_bindings", []))
    alloc_kind = bindings.get("call_alloc_init_kind")
    is_alloc_init = alloc_kind == "CallAllocAndEnterInit"
    if macro_parts.count("_PUSH_FRAME") != 1:
        return None
    expected_init_frames = 1 if is_alloc_init else 0
    if macro_parts.count("_CREATE_INIT_FRAME") != expected_init_frames:
        return None

    effect_uops = {"_PUSH_FRAME", "_CREATE_INIT_FRAME"}
    facts_by_uop: dict[str, list[list[Any]]] = {}
    for fact in raw_facts:
        (
            uop,
            body_sha256,
            target,
            access_kind,
            delta,
            condition,
            source_line,
            statement_sha256,
        ) = fact
        if not (
            isinstance(uop, str)
            and isinstance(body_sha256, str)
            and isinstance(target, str)
            and isinstance(access_kind, str)
            and isinstance(delta, int)
            and not isinstance(delta, bool)
            and isinstance(condition, str)
            and isinstance(source_line, int)
            and not isinstance(source_line, bool)
            and isinstance(statement_sha256, str)
            and re.fullmatch(r"[0-9a-f]{64}", body_sha256)
            and re.fullmatch(r"[0-9a-f]{64}", statement_sha256)
        ):
            return None
        if uop in effect_uops:
            facts_by_uop.setdefault(uop, []).append(fact)


    expected_effect_uops = {
        part for part in macro_parts if part in effect_uops
    }
    if set(facts_by_uop) != expected_effect_uops:
        return None
    matched_effects: list[dict[str, Any]] = []
    required = 0
    for index, part in enumerate(macro_parts):
        if part not in effect_uops:
            continue
        facts = facts_by_uop.get(part, [])
        if len(facts) != 1:
            return None
        (
            _, body_sha256, target, access_kind, delta, condition,
            source_line, statement_sha256,
        ) = facts[0]
        if (
            target != "tstate->py_recursion_remaining"
            or access_kind != "postfix-decrement"
            or delta != -1
            or condition != ""
        ):
            return None
        units = -delta
        required += units
        matched_effects.append(
            {
                "macro_part_index": index,
                "uop": part,
                "recursion_units_consumed": units,
                "access_kind": access_kind,
                "delta": delta,
                "condition": condition,
                "source_line": source_line,
                "uop_body_sha256": body_sha256,
                "statement_sha256": statement_sha256,
            }
        )
    expected_required = 2 if is_alloc_init else 1
    if required != expected_required:
        return None
    payload = {
        "schema_version": 2,
        "contract_kind": "source-bound-recursion-transfer-depth",
        "derivation_method": (
            "extracted-macro-parts+extracted-uop-counter-accesses"
        ),
        "positive_binding_schema_version": binding["schema_version"],
        "state_counter_access_facts_sha256": _digest(raw_facts),
        "source_commit": plan.get("source_commit"),
        "source_file": plan.get("source_file"),
        "source_rule_sha256": _source_rule_sha256(plan, binding),
        "opcode": plan.get("opcode"),
        "template_id": plan.get("template_id"),
        "macro_parts": list(macro_parts),
        "macro_parts_sha256": _digest(macro_parts),
        "matched_transfer_effects": matched_effects,
        "required_frame_transfers": required,
        "trusted_boundary": (
            "CPython cases-generator tokenization and the fail-closed direct-"
            "counter-access recognizer; no per-uop semantic effect catalog"
        ),
    }
    return {**payload, "contract_id": _digest(payload)}


def _identity(value: dict[str, Any], field: str) -> str:
    payload = dict(value)
    payload.pop(field, None)
    return _digest(payload)


def _source_guard_provenance(plan: dict[str, Any]) -> list[dict[str, Any]]:
    binding = plan.get("positive_proof_binding") or plan.get(
        "failure_witness_binding"
    )
    facts = (binding or {}).get("fact_provenance", [])
    selected = [
        fact
        for fact in facts
        if fact.get("fact_path") in {"rule.guards", "rule.guard_conditions"}
        or "guard" in str(fact.get("fact_path", ""))
    ]
    if selected:
        return selected
    return [
        fact
        for fact in plan.get("fact_provenance", [])
        if "guard" in str(fact.get("fact_path", ""))
    ]


def _positive_guard_rows(plan: dict[str, Any]) -> list[tuple[str, ...]]:
    binding = plan.get("positive_proof_binding")
    if not binding:
        return []
    rows: list[tuple[str, ...]] = []
    for row in binding.get("guard_facts", []):
        if not isinstance(row, list) or len(row) != 6:
            raise GuardAnalysisError(
                f"{plan.get('opcode')} has a malformed typed guard fact"
            )
        rows.append(tuple(str(item) for item in row))
    return rows


def _failure_guard_rows(plan: dict[str, Any]) -> list[tuple[str, ...]]:
    binding = plan.get("failure_witness_binding")
    if not binding:
        return []
    return [
        ("failure-guard", "unknown-exit", "", str(condition), "[]", "[]")
        for condition in binding.get("guard_conditions", [])
    ]


def _guard_rows(plan: dict[str, Any]) -> list[tuple[str, ...]]:
    positive = _positive_guard_rows(plan)
    return positive if positive else _failure_guard_rows(plan)


def _conjuncts(plan: dict[str, Any]) -> list[dict[str, Any]]:
    rows = _guard_rows(plan)
    provenance = _source_guard_provenance(plan)
    binding = plan.get("positive_proof_binding") or plan.get(
        "failure_witness_binding"
    ) or {}
    guard_sha256 = _digest(rows)
    result: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        uop, exit_kind, helper, predicate, offsets, physical_offsets = row
        identity_payload = {
            "source_rule_sha256": _source_rule_sha256(plan, binding),
            "nsir_fingerprint": plan.get("nsir_fingerprint"),
            "guard_sha256": guard_sha256,
            "index": index,
            "uop": uop,
            "exit_kind": exit_kind,
            "predicate_role": "exit-condition",
            "helper": helper,
            "predicate": predicate,
            "offsets": offsets,
            "physical_offsets": physical_offsets,
        }
        result.append(
            {
                "schema_version": GUARD_CONJUNCT_SCHEMA_VERSION,
                "conjunct_id": _digest(identity_payload),
                "index": index,
                "uop": uop,
                "exit_kind": exit_kind,
                "predicate_role": "exit-condition",
                "semantic_helper": helper,
                "predicate": predicate,
                "offsets": offsets,
                "physical_offsets": physical_offsets,
                "original_guard_sha256": guard_sha256,
                "provenance": provenance,
                "provenance_sha256": _digest(provenance),
            }
        )
    return result


def _mutation_kind(conjunct: dict[str, Any]) -> str:
    lattice = build_guard_lattice(conjunct)
    if not lattice.relaxations:
        reason = lattice.excluded_guard_class or lattice.diagnostic or "unknown"
        raise GuardAnalysisError(
            f"guard has no reviewed GuardIR relaxation: {reason}"
        )
    # Compatibility for callers requesting one mutation.  Multi-candidate
    # production analysis uses the full lattice and never relies on this
    # preference.
    preferred = next(
        (
            candidate
            for candidate in lattice.relaxations
            if candidate.mutation_kind == "exact-type-to-subclass"
        ),
        lattice.relaxations[0],
    )
    return preferred.mutation_kind


def _excluded_guard_class(conjunct: dict[str, Any]) -> str | None:
    return build_guard_lattice(conjunct).excluded_guard_class


def _uses_removed_deletion_class(conjunct: dict[str, Any]) -> bool:
    """Whether the conjunct has no remaining reviewed mutation kind.

    More specific retained mutations (routing, capacity, and exact-type
    relaxation) take precedence over the broad source-family classification
    in ``_mutation_kind``.
    """

    return not build_guard_lattice(conjunct).relaxations


def _mutated_predicate(conjunct: dict[str, Any], kind: str) -> str:
    matches = [
        candidate
        for candidate in build_guard_lattice(conjunct).relaxations
        if candidate.mutation_kind == kind
    ]
    if len(matches) != 1:
        raise GuardAnalysisError(
            f"GuardIR mutation kind is unavailable or ambiguous: {kind}"
        )
    return matches[0].exit_predicate


def _guard_atom(exit_predicate: str) -> str:
    """Render the continue-on-fast-path condition of a raw exit predicate."""

    return f"not({exit_predicate})"


def _generalization_candidates(
    conjunct: dict[str, Any],
) -> tuple[tuple[str, str], ...]:
    """Return source-realizable relaxations from the common GuardIR lattice."""

    lattice = build_guard_lattice(conjunct)
    return tuple(
        (candidate.mutation_kind, candidate.exit_predicate)
        for candidate in lattice.relaxations
    )


def _generalization_atoms_removed(mutation_kind: str) -> tuple[str, ...]:
    if mutation_kind == "compactness-deletion":
        return ("compactness",)
    if mutation_kind == "exact-type-to-subclass":
        return ("exactness",)
    if mutation_kind == "exact-and-compact-deletion":
        return ("compactness", "exactness")
    if mutation_kind == "recursion-threshold-relaxation":
        return ("recursion-threshold-one",)
    return (mutation_kind.removesuffix("-deletion"),)


def _obligations(
    plan: dict[str, Any], conjunct: dict[str, Any], mutated: str
) -> tuple[str, str]:
    opcode = plan["opcode"]
    cid = conjunct["conjunct_id"]
    mutated_atom = _guard_atom(mutated)
    positive = (
        f"forall s, mutated_guard[{opcode},{cid}]"
        f"(exit_condition={mutated};guard_atom={mutated_atom},s) -> "
        "contextual_refinement(Specialized_under_mutated_guard(s), Generic(s))"
    )
    negative = (
        f"exists s, mutated_guard[{opcode},{cid}]"
        f"(exit_condition={mutated};guard_atom={mutated_atom},s) /\\ "
        f"~original_guard[{opcode}](s) /\\ "
        "~contextual_refinement(Specialized_under_mutated_guard(s), Generic(s))"
    )
    return positive, negative


def _mutation_identity_payload(
    plan: dict[str, Any], conjunct: dict[str, Any], kind: str, mutated: str
) -> dict[str, Any]:
    binding = plan.get("positive_proof_binding") or plan.get(
        "failure_witness_binding"
    ) or {}
    return {
        "schema_version": GUARD_MUTATION_SCHEMA_VERSION,
        "source_commit": plan.get("source_commit"),
        "source_rule_sha256": _source_rule_sha256(plan, binding),
        "nsir_fingerprint": plan.get("nsir_fingerprint"),
        "opcode": plan.get("opcode"),
        "template_id": plan.get("template_id"),
        "conjunct_id": conjunct["conjunct_id"],
        "mutation_kind": kind,
        "predicate_role": "exit-condition",
        "original_predicate": conjunct["predicate"],
        "mutated_predicate": mutated,
        "original_guard_atom": _guard_atom(str(conjunct["predicate"])),
        "mutated_guard_atom": _guard_atom(mutated),
        "observation_boundary_id": OBSERVATION_BOUNDARY_ID,
        "profile_exclusions": list(PROFILE_EXCLUSIONS),
        "contract_sha256": _digest(plan.get("contracts", [])),
    }


def _adapter_kind(
    plan: dict[str, Any], conjunct: dict[str, Any], mutation_kind: str
) -> str | None:
    # Historical reports may still contain mutations that are no longer in
    # the reviewed grammar.  Keep the adapter boundary fail-closed so loading
    # one of those reports cannot silently reactivate a removed analysis or
    # source-realization path.
    if _uses_removed_deletion_class(conjunct):
        return None

    binding = plan.get("positive_proof_binding") or {}
    template = plan.get("template_id")
    operation = binding.get("fast_action_operation")
    template_bindings = dict(plan.get("template_bindings", []))
    uop = conjunct.get("uop")
    predicate = str(conjunct.get("predicate", ""))

    method_kind_slugs = {
        "MethodWithValues": "method-with-values",
        "MethodNoDict": "method-no-dict",
        "MethodLazyDict": "method-lazy-dict",
        "NondescriptorWithValues": "nondescriptor-with-values",
        "NondescriptorNoDict": "nondescriptor-no-dict",
    }

    sequence_container = template_bindings.get("sequence_container")
    sequence_arity_mode = template_bindings.get("sequence_arity_mode")
    load_attr_class_kind = template_bindings.get("load_attr_class_kind")
    load_global_kind = template_bindings.get("load_global_kind")
    is_load_global = (
        binding.get("family") == "LOAD_GLOBAL"
        and template_bindings.get("generic_operation")
        == "ordered-global-lookup"
        and load_global_kind in {"LoadModule", "LoadBuiltin"}
    )
    is_load_attr_class = (
        binding.get("family") == "LOAD_ATTR"
        and template_bindings.get("value_domain")
        == "class-attribute-lookup-with-metaclass-effects"
        and load_attr_class_kind
        in {"ClassImmutableMetaclass", "ClassWithMetaclassCheck"}
    )
    store_attr_kind = template_bindings.get("store_attr_kind")
    is_store_attr = (
        binding.get("family") == "STORE_ATTR"
        and template_bindings.get("value_domain")
        == "attribute-store-with-descriptor-and-mutation-effects"
        and template_bindings.get("generic_operation")
        == "attribute-store-with-descriptor-and-mutation-effects"
        and store_attr_kind
        in {"ManagedInline", "ObjectSlot", "MaterializedDictHint"}
    )
    is_resume_check = (
        binding.get("family") == "RESUME"
        and template_bindings.get("value_domain")
        == "bytecode-control-state"
        and template_bindings.get("generic_operation")
        == "resume-maintenance-check"
        and template_bindings.get("control_transfer_kind")
        in {"ResumeCheck", "ResumeCheckJit"}
        and uop == "_RESUME_CHECK"
    )
    if (
        is_resume_check
        and mutation_kind == "conjunct-deletion"
        and "_Py_emscripten_signal_clock" in predicate
    ):
        return "profile-resume-check-signal-clock-refutation"
    if (
        is_resume_check
        and mutation_kind == "conjunct-deletion"
        and "tlbc_index" in predicate
    ):
        return "profile-resume-check-tlbc-index-refutation"
    is_store_subscr = (
        binding.get("family") == "STORE_SUBSCR"
        and template_bindings.get("value_domain")
        == "alias-visible-container-mutation"
        and template_bindings.get("generic_operation")
        == "alias-visible-item-assignment"
        and template_bindings.get("store_subscr_kind")
        in {"StoreListInt", "StoreDict"}
    )
    if is_store_subscr:
        store_kind = template_bindings.get("store_subscr_kind")
        if (
            store_kind == "StoreListInt"
            and uop == "_STORE_SUBSCR_LIST_INT"
            and conjunct.get("semantic_helper") == "LOCK_OBJECT"
            and mutation_kind == "conjunct-deletion"
        ):
            return "profile-store-subscr-list-lock-guard-equivalence"
        if (
            store_kind == "StoreDict"
            and mutation_kind == "routing-predicate-deletion"
            and uop == "_GUARD_NOS_DICT_STORE_SUBSCRIPT"
        ):
            if conjunct.get("semantic_helper") == "Py_TYPE":
                return "store-subscr-dict-mapping-presence-refutation"
            if "mp_ass_subscript" in predicate:
                return "store-subscr-dict-mapping-function-refutation"
        if store_kind == "StoreListInt":
            if uop == "_GUARD_TOS_INT":
                if mutation_kind == "exact-type-to-subclass":
                    return "store-subscr-list-index-subclass-safe-relaxation"
                if mutation_kind == "compactness-deletion":
                    return "store-subscr-list-index-noncompact-exact-refutation"
                if mutation_kind == "exact-and-compact-deletion":
                    return "store-subscr-list-index-noncompact-unbounded-refutation"
            if (
                uop == "_GUARD_NOS_LIST"
                and mutation_kind == "exact-type-to-subclass"
            ):
                return "store-subscr-list-container-subclass-refutation"
            if (
                uop == "_STORE_SUBSCR_LIST_INT"
                and mutation_kind == "conjunct-deletion"
                and "index < 0" in predicate
                and "index >= len" in predicate
            ):
                return "store-subscr-list-bounds-refutation"
    is_python_getitem_frame = (
        binding.get("family") == "BINARY_OP"
        and template_bindings.get("value_domain")
        == "heap-type × arbitrary-subscript"
        and template_bindings.get("generic_operation") == "subscript"
        and template_bindings.get("getitem_variant")
        in {"python-getitem-frame", "python-getitem-frame-all-deopt"}
        and template_bindings.get("frame_protocol")
        in {
            "python-frame-entry-two-positional",
            "python-frame-entry-two-positional-all-deopt",
        }
    )
    if is_python_getitem_frame:
        if (
            uop == "_CHECK_PEP_523"
            and conjunct.get("index") == 0
            and mutation_kind == "conjunct-deletion"
        ):
            return "subscript-getitem-pep523-refutation"
        if uop == "_BINARY_OP_SUBSCR_CHECK_FUNC":
            if (
                conjunct.get("index") == 1
                and conjunct.get("semantic_helper") == "PyType_HasFeature"
            ):
                return "subscript-getitem-heap-type-refutation"
            if conjunct.get("index") == 2 and "getitem_o == NULL" in predicate:
                return "subscript-getitem-cached-null-refutation"
            if (
                conjunct.get("index") == 4
                and mutation_kind == "capacity-predicate-deletion"
                and conjunct.get("semantic_helper")
                == "_PyThreadState_HasStackSpace"
            ):
                return "subscript-getitem-stack-space-refutation"
    if (
        binding.get("family") == "UNPACK_SEQUENCE"
        and sequence_container in {"exact-list", "exact-tuple"}
        and sequence_arity_mode in {"dynamic", "fixed"}
    ):
        container_slug = (
            "list" if sequence_container == "exact-list" else "tuple"
        )
        arity_slug = "two" if sequence_arity_mode == "fixed" else "dynamic"
        if (
            sequence_container == "exact-list"
            and conjunct.get("semantic_helper") == "LOCK_OBJECT"
            and mutation_kind == "conjunct-deletion"
        ):
            return "profile-unpack-list-lock-guard-equivalence"
        if mutation_kind == "exact-type-to-subclass":
            return (
                f"unpack-{container_slug}-{arity_slug}-"
                "exactness-refutation"
            )
        if (
            mutation_kind == "conjunct-deletion"
            and "_GET_SIZE" in predicate
        ):
            return (
                f"unpack-{container_slug}-{arity_slug}-arity-refutation"
            )

    if is_load_global:
        variant_slug = (
            "module" if load_global_kind == "LoadModule" else "builtin"
        )
        if (
            mutation_kind == "exact-type-to-subclass"
            and conjunct.get("semantic_helper") == "PyDict_CheckExact"
        ):
            if load_global_kind == "LoadModule":
                return "load-global-module-globals-exactness-refutation"
            if uop == "_GUARD_GLOBALS_VERSION":
                return "load-global-builtin-globals-exactness-refutation"
            if uop == "_LOAD_GLOBAL_BUILTINS":
                return "load-global-builtin-builtins-exactness-refutation"
        if (
            mutation_kind == "conjunct-deletion"
            and "res_o == NULL" in predicate
        ):
            return f"load-global-{variant_slug}-nonnull-refutation"


    if (
        binding.get("family") == "BINARY_OP"
        and template_bindings.get("generic_operation")
        == "descriptor-dispatched-binary-operation"
        and template_bindings.get("binary_extend_kind")
        == "BinaryDescriptorDispatch"
        and mutation_kind == "conjunct-deletion"
        and uop == "_GUARD_BINARY_OP_EXTEND"
    ):
        return "binary-extend-descriptor-match-refutation"

    if is_store_attr:
        if conjunct.get("semantic_helper") == "LOCK_OBJECT":
            profile_lock_adapters = {
                "ManagedInline": (
                    "profile-store-attr-instance-lock-guard-equivalence"
                ),
                "ObjectSlot": (
                    "profile-store-attr-slot-lock-guard-equivalence"
                ),
                "MaterializedDictHint": (
                    "profile-store-attr-hint-lock-guard-equivalence"
                ),
            }
            profile_adapter = profile_lock_adapters.get(store_attr_kind)
            if profile_adapter is not None:
                return profile_adapter

    if (
        binding.get("family") == "GET_ITER"
        and template_bindings.get("value_domain")
        == "iterable-type-slots-and-marker"
        and template_bindings.get("generic_operation")
        == "ordered-get-iter-dispatch"
        and mutation_kind == "conjunct-deletion"
        and conjunct.get("index") == 0
    ):
        iterator_kind = template_bindings.get("iterator_kind")
        if iterator_kind == "IterSelf" and uop == "_GUARD_ITERATOR":
            return "get-iter-self-slot-refutation"
        if iterator_kind == "IterVirtual" and uop == "_GUARD_ITER_VIRTUAL":
            return "get-iter-virtual-slot-refutation"

    if (
        binding.get("family") == "FOR_ITER"
        and template_bindings.get("value_domain")
        == "iterator-marker-index-and-control-state"
        and template_bindings.get("generic_operation")
        == "tagged-marker-iteration-dispatch"
        and template_bindings.get("iterator_kind") in {"IterList", "IterTuple"}
        and mutation_kind == "exact-type-to-subclass"
        and uop
        in {
            "_ITER_CHECK_LIST",
            "_ITER_CHECK_TUPLE",
        }
    ):
        iterator_slug = (
            "list"
            if template_bindings.get("iterator_kind") == "IterList"
            else "tuple"
        )
        return f"for-iter-{iterator_slug}-subclass-marker-refutation"

    if (
        binding.get("family") == "FOR_ITER"
        and template_bindings.get("value_domain")
        == "iterator-marker-index-and-control-state"
        and template_bindings.get("generic_operation")
        == "tagged-marker-iteration-dispatch"
        and mutation_kind == "conjunct-deletion"
    ):
        iterator_kind = template_bindings.get("iterator_kind")
        if iterator_kind == "IterList" and "result < 0" in predicate:
            return "profile-for-iter-list-lock-result-safe-relaxation"
        if (
            iterator_kind == "IterRange"
            and conjunct.get("semantic_helper")
            == "_PyObject_IsUniquelyReferenced"
        ):
            return "profile-for-iter-range-unique-safe-relaxation"

    if (
        binding.get("family") == "FOR_ITER"
        and template_bindings.get("value_domain")
        == "iterator-marker-index-and-control-state"
        and template_bindings.get("generic_operation")
        == "tagged-marker-iteration-dispatch"
        and template_bindings.get("iterator_kind") in {"IterGen", "IterRange"}
        and mutation_kind == "exact-type-to-subclass"
    ):
        iterator_kind = str(template_bindings.get("iterator_kind"))
        adapter_kind = (
            "for-iter-gen-final-type-guard-equivalence"
            if iterator_kind == "IterGen"
            else "for-iter-range-final-type-guard-equivalence"
        )
        if _adapter_source_contract(plan, adapter_kind) is not None:
            return adapter_kind

    if (
        binding.get("family") == "FOR_ITER"
        and template_bindings.get("value_domain")
        == "iterator-marker-index-and-control-state"
        and template_bindings.get("generic_operation")
        == "tagged-marker-iteration-dispatch"
        and template_bindings.get("iterator_kind") == "IterGen"
        and mutation_kind == "conjunct-deletion"
        and uop == "_CHECK_PEP_523"
        and "PEP523" in predicate
    ):
        return "for-iter-gen-pep523-refutation"

    if (
        binding.get("family") == "FOR_ITER"
        and template_bindings.get("value_domain")
        == "iterator-marker-index-and-control-state"
        and template_bindings.get("generic_operation")
        == "tagged-marker-iteration-dispatch"
        and template_bindings.get("iterator_kind") == "IterVirtual"
        and mutation_kind == "conjunct-deletion"
        and uop == "_GUARD_TOS_NOT_NULL"
    ):
        return "for-iter-virtual-marker-refutation"

    if (
        binding.get("family") == "FOR_ITER"
        and template_bindings.get("value_domain")
        == "iterator-marker-index-and-control-state"
        and template_bindings.get("generic_operation")
        == "tagged-marker-iteration-dispatch"
        and template_bindings.get("iterator_kind") == "IterGen"
        and mutation_kind == "conjunct-deletion"
        and uop == "_FOR_ITER_GEN_FRAME"
        and conjunct.get("semantic_helper") == "gen_try_set_executing"
    ):
        return "for-iter-gen-executing-refutation"

    if (
        binding.get("family") == "SEND"
        and template_bindings.get("value_domain")
        == "send-stack-and-resumption-state"
        and template_bindings.get("generic_operation")
        == "ordered-send-dispatch"
        and template_bindings.get("send_kind") == "SendVirtual"
    ):
        if (
            mutation_kind == "singleton-identity-deletion"
            and uop == "_GUARD_TOS_IS_NONE"
        ):
            return "send-virtual-none-value-refutation"
        if (
            mutation_kind == "conjunct-deletion"
            and uop == "_GUARD_NOS_NOT_NULL"
        ):
            return "send-virtual-marker-refutation"

    if (
        binding.get("family") == "SEND"
        and template_bindings.get("value_domain")
        == "send-stack-and-resumption-state"
        and template_bindings.get("generic_operation")
        == "ordered-send-dispatch"
        and template_bindings.get("send_kind") == "SendGen"
        and mutation_kind == "conjunct-deletion"
        and uop == "_SEND_GEN_FRAME"
        and conjunct.get("semantic_helper") == "gen_try_set_executing"
    ):
        return "send-gen-executing-refutation"

    if (
        binding.get("family") == "SEND"
        and template_bindings.get("value_domain")
        == "send-stack-and-resumption-state"
        and template_bindings.get("generic_operation")
        == "ordered-send-dispatch"
        and template_bindings.get("send_kind") == "SendGen"
        and mutation_kind == "conjunct-deletion"
        and uop == "_CHECK_PEP_523"
        and (
            "PEP523" in predicate
            or "eval_frame" in predicate
        )
    ):
        return "send-gen-pep523-refutation"

    is_send_family = (
        binding.get("family") == "SEND"
        and template_bindings.get("value_domain")
        == "send-stack-and-resumption-state"
        and template_bindings.get("generic_operation")
        == "ordered-send-dispatch"
    )
    send_finality_adapter = None
    if (
        is_send_family
        and template_bindings.get("send_kind") == "SendGen"
        and mutation_kind == "exact-type-to-subclass"
        and uop == "_SEND_GEN_FRAME"
        and "PyGen_Type" in predicate
        and "PyCoro_Type" in predicate
    ):
        send_finality_adapter = "send-gen-final-types-guard-equivalence"
    elif (
        is_send_family
        and template_bindings.get("send_kind") == "SendAsyncGen"
        and mutation_kind == "exact-type-to-subclass"
        and uop == "_GUARD_3OS_ASYNC_GEN_ASEND"
        and conjunct.get("semantic_helper") == "PyAsyncGenASend_CheckExact"
    ):
        send_finality_adapter = "send-async-gen-final-type-guard-equivalence"
    if (
        send_finality_adapter is not None
        and _adapter_source_contract(plan, send_finality_adapter) is not None
    ):
        return send_finality_adapter

    if (
        binding.get("family") == "LOAD_SUPER_ATTR"
        and template_bindings.get("value_domain")
        == "super-lookup-result+descriptor/call-events+python-exception"
        and template_bindings.get("generic_operation")
        == "super-attribute-lookup-with-descriptor-and-call-effects"
        and mutation_kind == "conjunct-deletion"
    ):
        super_kind = template_bindings.get("load_super_attr_kind")
        super_slug = {
            "SuperAttrPlain": "plain",
            "SuperAttrMethod": "method",
        }.get(super_kind)
        expected_uop = {
            "SuperAttrPlain": "_LOAD_SUPER_ATTR_ATTR",
            "SuperAttrMethod": "_GUARD_LOAD_SUPER_ATTR_METHOD",
        }.get(super_kind)
        if super_slug is not None and uop == expected_uop:
            if (
                conjunct.get("index") == 0
                and not conjunct.get("semantic_helper")
            ):
                return f"load-super-attr-{super_slug}-global-refutation"
            if (
                conjunct.get("index") == 1
                and conjunct.get("semantic_helper") == "PyType_Check"
            ):
                return f"load-super-attr-{super_slug}-class-refutation"

    int_binary_operation = operation or template_bindings.get("operation")
    int_binary_protocol = (
        template_bindings.get("value_domain"),
        template_bindings.get("semantic_boundary"),
        int_binary_operation,
        template_bindings.get("generic_operation"),
        template_bindings.get("helper"),
    )
    supported_int_binary_protocols = {
        (
            "exact-compact-int",
            "helper-call",
            "add",
            "add",
            "_PyCompactLong_Add",
        ),
        (
            "exact-compact-int",
            "helper-call",
            "multiply",
            "multiply",
            "_PyCompactLong_Multiply",
        ),
        (
            "exact-compact-int",
            "helper-call",
            "subtract",
            "subtract",
            "_PyCompactLong_Subtract",
        ),
        ("exact-int", "helper-call", "add", "add", "_PyLong_Add"),
        (
            "exact-int",
            "helper-call",
            "multiply",
            "multiply",
            "_PyLong_Multiply",
        ),
        (
            "exact-int",
            "helper-call",
            "subtract",
            "subtract",
            "_PyLong_Subtract",
        ),
    }
    if (
        (binding.get("family") or template_bindings.get("family"))
        == "BINARY_OP"
        and int_binary_protocol in supported_int_binary_protocols
        and mutation_kind
        in {
            "exact-type-to-subclass",
            "compactness-deletion",
            "exact-and-compact-deletion",
        }
    ):
        side = (
            "left"
            if uop == "_GUARD_NOS_INT"
            else "right"
            if uop == "_GUARD_TOS_INT"
            else None
        )
        if side is not None:
            if mutation_kind == "compactness-deletion":
                return (
                    f"{int_binary_operation}-int-{side}-"
                    "noncompact-refutation"
                )
            scope = (
                "subclass"
                if mutation_kind == "exact-type-to-subclass"
                else "unbounded-subclass"
            )
            return (
                f"{int_binary_operation}-int-{side}-{scope}-refutation"
            )

    if (
        template
        in {
            "pure.exact-float-binary.v1",
            "pure.exact-float-consuming-binary.v1",
        }
        and operation in {"add", "multiply", "subtract"}
        and mutation_kind == "exact-type-to-subclass"
    ):
        side = (
            "left"
            if uop == "_GUARD_NOS_FLOAT"
            else "right"
            if uop == "_GUARD_TOS_FLOAT"
            else None
        )
        if side is not None:
            return f"{operation}-float-{side}-subclass-refutation"

    comparison_protocol = (
        (binding.get("family") or template_bindings.get("family")),
        template_bindings.get("value_domain"),
        template_bindings.get("semantic_boundary"),
        template_bindings.get("comparison_kind"),
        template_bindings.get("selector_invariant"),
    )
    supported_comparison_protocols = {
        (
            "COMPARE_OP",
            "exact-compact-int",
            "direct-uop",
            "CInt",
            "all-comparisons",
        ),
        (
            "COMPARE_OP",
            "exact-float",
            "direct-uop",
            "CFloat",
            "all-comparisons",
        ),
        (
            "COMPARE_OP",
            "exact-string",
            "direct-uop",
            "CString",
            "comparison-is-eq-or-ne",
        ),
    }
    if comparison_protocol in supported_comparison_protocols:
        comparison_kind = template_bindings.get("comparison_kind")
        comparison_domain = {
            "CInt": "int",
            "CFloat": "float",
            "CString": "string",
        }.get(comparison_kind)
        side = (
            "left"
            if uop
            in {
                "_GUARD_NOS_INT",
                "_GUARD_NOS_FLOAT",
                "_GUARD_NOS_UNICODE",
            }
            else "right"
            if uop
            in {
                "_GUARD_TOS_INT",
                "_GUARD_TOS_FLOAT",
                "_GUARD_TOS_UNICODE",
            }
            else None
        )
        if (
            comparison_kind == "CInt"
            and mutation_kind == "conjunct-deletion"
            and uop == "_COMPARE_OP_INT"
            and conjunct.get("semantic_helper") == "_PyLong_IsCompact"
        ):
            if "left_o" in predicate:
                return "compare-int-left-noncompact-refutation"
            if "right_o" in predicate:
                return "compare-int-right-noncompact-refutation"
        if comparison_domain is not None and side is not None:
            if mutation_kind == "exact-type-to-subclass":
                return (
                    f"compare-{comparison_domain}-{side}-subclass-refutation"
                )
            if (
                comparison_kind == "CInt"
                and mutation_kind == "exact-and-compact-deletion"
            ):
                return f"compare-int-{side}-unbounded-subclass-refutation"
            if (
                comparison_kind == "CInt"
                and mutation_kind == "compactness-deletion"
            ):
                return f"compare-int-{side}-noncompact-refutation"

    if template == "truthiness.exact-value.v1":
        truth_kind = template_bindings.get("truth_kind")
        if (
            truth_kind == "KBool"
            and mutation_kind == "singleton-identity-deletion"
        ):
            return "to-bool-bool-singleton-refutation"
        if (
            truth_kind == "KNone"
            and mutation_kind == "singleton-identity-deletion"
        ):
            return "to-bool-none-singleton-refutation"
        if truth_kind == "KInt":
            if mutation_kind == "compactness-deletion":
                return "to-bool-int-noncompact-safe-relaxation"
            if mutation_kind == "exact-type-to-subclass":
                return "to-bool-int-subclass-refutation"
            if mutation_kind == "exact-and-compact-deletion":
                return "to-bool-int-unbounded-subclass-refutation"
        if (
            truth_kind == "KIntExact"
            and mutation_kind == "exact-type-to-subclass"
        ):
            return "to-bool-int-exact-subclass-refutation"
        if (
            truth_kind == "KList"
            and mutation_kind == "exact-type-to-subclass"
        ):
            return "to-bool-list-subclass-refutation"
        if (
            truth_kind == "KString"
            and mutation_kind == "exact-type-to-subclass"
        ):
            return "to-bool-string-subclass-refutation"

    if (
        template == "membership.exact-container-direct.v1"
        and mutation_kind == "exact-type-to-subclass"
    ):
        contains_kind = template_bindings.get("contains_op_kind")
        contains_domain = {
            "ContainsDict": "dict",
            "ContainsSet": "set",
        }.get(contains_kind)
        if contains_domain is not None:
            return f"contains-{contains_domain}-subclass-refutation"

    if (
        template == "binary.unicode-add-exact.v1"
        and mutation_kind == "exact-type-to-subclass"
    ):
        unicode_kind = {
            "UnicodeAddPlain": "plain",
            "UnicodeAddInplace": "inplace",
        }.get(template_bindings.get("unicode_add_kind"))
        side = (
            "left"
            if uop == "_GUARD_NOS_UNICODE"
            else "right"
            if uop == "_GUARD_TOS_UNICODE"
            else None
        )
        if unicode_kind is not None and side is not None:
            return f"unicode-add-{unicode_kind}-{side}-subclass-refutation"
    if (
        template == "binary.unicode-add-exact.v1"
        and template_bindings.get("unicode_add_kind") == "UnicodeAddInplace"
        and mutation_kind == "conjunct-deletion"
        and uop == "_BINARY_OP_INPLACE_ADD_UNICODE"
        and "target_local" in predicate
    ):
        return "profile-unicode-inplace-alias-safe-relaxation"

    if template == "subscript.direct.v1":
        subscript_kind = template_bindings.get("subscript_kind")
        subscript_slug = {
            "KListInt": "list-int",
            "KTupleInt": "tuple-int",
            "KStrInt": "str-int",
            "KUstrInt": "ustr-int",
            "KListSlice": "list-slice",
            "KListNonnegativeInt": "list-nonnegative-int",
            "KUnicodeInt": "unicode-int",
            "KExactDict": "exact-dict",
        }.get(subscript_kind)
        integer_kinds = {
            "KListInt",
            "KTupleInt",
            "KStrInt",
            "KUstrInt",
            "KListNonnegativeInt",
            "KUnicodeInt",
        }
        if (
            subscript_kind == "KListInt"
            and mutation_kind == "conjunct-deletion"
            and uop == "_BINARY_OP_SUBSCR_LIST_INT"
            and predicate == "res_o == NULL"
        ):
            return "profile-subscript-list-result-safe-relaxation"
        if (
            subscript_kind == "KDict"
            and mutation_kind == "routing-predicate-deletion"
            and uop == "_GUARD_NOS_DICT_SUBSCRIPT"
        ):
            if conjunct.get("semantic_helper") == "Py_TYPE":
                return "subscript-dict-mapping-presence-refutation"
            if "mp_subscript != _PyDict_Subscript" in predicate:
                return "subscript-dict-mapping-function-refutation"
        if (
            subscript_slug is not None
            and subscript_kind in integer_kinds
            and uop == "_GUARD_TOS_INT"
        ):
            if mutation_kind == "exact-type-to-subclass":
                return (
                    f"subscript-{subscript_slug}-index-"
                    "subclass-safe-relaxation"
                )
            if mutation_kind == "compactness-deletion":
                return (
                    f"subscript-{subscript_slug}-index-"
                    "noncompact-exact-refutation"
                )
            if mutation_kind == "exact-and-compact-deletion":
                return (
                    f"subscript-{subscript_slug}-index-"
                    "noncompact-unbounded-refutation"
                )
        if (
            subscript_slug is not None
            and mutation_kind == "exact-type-to-subclass"
            and uop != "_GUARD_TOS_INT"
        ):
            return (
                f"subscript-{subscript_slug}-container-"
                "subclass-refutation"
            )
        if subscript_slug is not None and mutation_kind == "conjunct-deletion":
            semantic_helper = conjunct.get("semantic_helper")
            if (
                subscript_kind == "KListSlice"
                and uop == "_GUARD_TOS_SLICE"
                and semantic_helper == "PySlice_Check"
            ):
                return "subscript-list-slice-input-type-refutation"
            if (
                subscript_kind == "KStrInt"
                and uop == "_GUARD_NOS_COMPACT_ASCII"
                and semantic_helper == "PyUnicode_IS_COMPACT_ASCII"
            ):
                return "subscript-str-int-ascii-layout-refutation"
            if semantic_helper == "_PyLong_IsNonNegativeCompact":
                return (
                    f"subscript-{subscript_slug}-negative-index-refutation"
                )
            if any(
                marker in predicate
                for marker in (
                    "PyList_GET_SIZE",
                    "PyTuple_GET_SIZE",
                    "PyUnicode_GET_LENGTH",
                )
            ):
                return f"subscript-{subscript_slug}-bounds-refutation"
            if "_Py_SINGLETON ( strings ) . ascii" in predicate:
                return (
                    f"subscript-{subscript_slug}-ascii-singleton-"
                    "bounds-refutation"
                )

    if (
        is_load_attr_class
        and mutation_kind == "conjunct-deletion"
        and uop == "_CHECK_ATTR_CLASS"
        and conjunct.get("semantic_helper") == "PyType_Check"
    ):
        return "load-attr-class-owner-type-refutation"

    if template == "load-attr.method-descriptor-cache.v1":
        method_kind = template_bindings.get("load_attr_method_kind")
        method_slug = method_kind_slugs.get(method_kind)
        if method_slug is not None:
            if (
                method_kind == "MethodLazyDict"
                and mutation_kind == "conjunct-deletion"
                and uop == "_CHECK_ATTR_METHOD_LAZY_DICT"
                and "dict != NULL" in predicate
            ):
                return f"load-attr-{method_slug}-dict-absence-refutation"

    callable_kind = template_bindings.get("load_attr_callable_kind")
    callable_protocol = (
        template_bindings.get("load_attr_callable_variant"),
        callable_kind,
        template_bindings.get("installation_invariant"),
        template_bindings.get("cache_protocol"),
        template_bindings.get("stability_protocol"),
        template_bindings.get("execution_protocol"),
        template_bindings.get("part_protocol"),
    )
    supported_callable_protocols = {
        (
            "property-frame",
            "KProperty",
            "python-property-fget+arity-one+non-method",
            "type-version+function-version+python-function-pointer",
            "recursive-type-version+function-version-invalidation",
            "python-frame-entry-property-call-one-positional",
            "type+function-version-guarded-property-frame-entry",
        ),
        (
            "getattribute-frame",
            "KGetAttribute",
            "python-getattribute+arity-two+non-method",
            "type-version+function-version+python-function-pointer",
            "recursive-type-version+function-version-invalidation",
            "python-frame-entry-getattribute-call-two-positional",
            "type+function-version-guarded-getattribute-frame-entry",
        ),
        (
            "getattribute-monolithic-tier1",
            "KGetAttribute",
            "python-getattribute+arity-two+non-method+eval-frame-null",
            "type-version+function-version+python-function-pointer",
            "recursive-type-version+function-version-invalidation",
            "python-frame-entry-getattribute-monolithic-tier1",
            "monolithic-function-version-getattribute-frame-entry+tier1",
        ),
        (
            "property-live-code-shape-tier1",
            "KPropertyCodeShape",
            "python-property-fget+arity-one+non-method+eval-frame-null",
            "type-version+python-function-pointer+live-code-shape",
            "recursive-type-version+live-function-pointer-and-code-shape-checks",
            "python-frame-entry-property-live-code-shape-tier1",
            "type+live-code-shape-property-frame-entry+tier1",
        ),
    }
    is_load_attr_callable = (
        (binding.get("family") or template_bindings.get("family"))
        == "LOAD_ATTR"
        and template_bindings.get("value_domain")
        == "attribute-lookup-with-observable-python-call"
        and template_bindings.get("generic_operation")
        == "attribute-lookup-with-observable-python-call"
        and callable_protocol in supported_callable_protocols
    )
    if is_load_attr_callable:
        callable_slug = {
            "KProperty": "property",
            "KGetAttribute": "getattribute",
            "KPropertyCodeShape": "property-code-shape",
        }[callable_kind]
        if (
            mutation_kind == "capacity-predicate-deletion"
            and conjunct.get("semantic_helper")
            == "_PyThreadState_HasStackSpace"
        ):
            return f"load-attr-{callable_slug}-stack-space-refutation"
        if (
            mutation_kind == "conjunct-deletion"
            and (uop == "_CHECK_PEP_523" or "eval_frame" in predicate)
        ):
            return f"load-attr-{callable_slug}-pep523-refutation"

    direct_cache_variant = template_bindings.get("load_attr_variant")
    direct_cache_protocol = (
        direct_cache_variant,
        template_bindings.get("load_attr_kind"),
        template_bindings.get("installation_invariant"),
        template_bindings.get("cache_protocol"),
        template_bindings.get("stability_protocol"),
        template_bindings.get("execution_protocol"),
        template_bindings.get("part_protocol"),
    )
    supported_direct_cache_protocols = {
        (
            "inline-values",
            "InlineValues",
            "descriptor-routed-inline-values+exact-name-index",
            "type-version+inline-byte-offset",
            "recursive-type-version-invalidation+shared-keys-contract",
            "attribute-lookup-preserving-descriptor-user-code-effects",
            "type-version+inline-valid+byte-offset-read",
        ),
        (
            "inline-values",
            "InlineValues",
            "descriptor-routed-inline-values+exact-name-index",
            "type-version+inline-byte-offset",
            "recursive-type-version-invalidation+shared-keys-contract",
            "attribute-lookup-preserving-descriptor-user-code-effects",
            "type-version+inline-valid+byte-offset-read+tier1-owner-close",
        ),
        (
            "module-dict",
            "ModuleDict",
            "default-module-getattro+unicode-dict-entry",
            "dict-keys-version+entry-index",
            "dict-keys-version-index-contract",
            "attribute-lookup-preserving-descriptor-user-code-effects",
            "module-getattro+dict-version+entry-index-read",
        ),
        (
            "module-dict-getattr-absence",
            "ModuleDict",
            "default-module-getattro+module-getattr-absence+unicode-dict-entry",
            "dict-keys-version+entry-index",
            "dict-keys-version-index-contract",
            "attribute-lookup-preserving-descriptor-user-code-effects",
            "module-getattro+dict-version+entry-index-read+tier1-owner-close",
        ),
        (
            "object-slot",
            "ObjectSlot",
            "descriptor-routed-object-slot",
            "type-version+object-byte-offset",
            "recursive-type-version-invalidation+slot-layout-contract",
            "attribute-lookup-preserving-descriptor-user-code-effects",
            "type-version+slot-byte-offset-read",
        ),
        (
            "object-slot-audit-only",
            "ObjectSlot",
            "descriptor-routed-object-slot+audit-only-layout",
            "type-version+object-byte-offset",
            "recursive-type-version-invalidation+slot-layout-contract",
            "attribute-lookup-preserving-descriptor-user-code-effects",
            "type-version+slot-byte-offset-read+tier1-owner-close",
        ),
        (
            "materialized-dict-hint",
            "MaterializedDictHint",
            "descriptor-routed-materialized-dict",
            "type-version+dict-entry-hint",
            "recursive-type-version-invalidation+dict-hint-revalidation",
            "attribute-lookup-preserving-descriptor-user-code-effects",
            "type-version+materialized-dict-hint-read",
        ),
        (
            "materialized-dict-hint",
            "MaterializedDictHint",
            "descriptor-routed-materialized-dict",
            "type-version+dict-entry-hint",
            "recursive-type-version-invalidation+dict-hint-revalidation",
            "attribute-lookup-preserving-descriptor-user-code-effects",
            "type-version+materialized-dict-hint-read+tier1-owner-close",
        ),
    }
    is_load_attr_direct_cache = (
        (binding.get("family") or template_bindings.get("family"))
        == "LOAD_ATTR"
        and template_bindings.get("value_domain")
        == "attribute-lookup-with-user-code-fallback"
        and template_bindings.get("generic_operation")
        == "attribute-lookup-with-descriptor-user-code"
        and direct_cache_protocol in supported_direct_cache_protocols
    )
    if is_load_attr_direct_cache:
        variant = {
            "module-dict-getattr-absence": "module-dict",
            "object-slot-audit-only": "object-slot",
        }.get(direct_cache_variant, direct_cache_variant)
        if (
            variant == "module-dict"
            and mutation_kind == "routing-predicate-deletion"
            and uop == "_LOAD_ATTR_MODULE"
        ):
            return "load-attr-module-routing-refutation"
        if (
            variant == "module-dict"
            and mutation_kind == "conjunct-deletion"
            and uop == "_LOAD_ATTR_MODULE"
            and "attr_o == NULL" in predicate
        ):
            return "load-attr-module-nonnull-refutation"
        if (
            variant == "inline-values"
            and mutation_kind == "conjunct-deletion"
            and uop == "_LOAD_ATTR_INSTANCE_VALUE"
        ):
            return "load-attr-instance-nonnull-refutation"

    raw_call_frame_variant = template_bindings.get("call_frame_variant")
    call_frame_variant = (
        raw_call_frame_variant.removesuffix("-implicit-stack")
        if isinstance(raw_call_frame_variant, str)
        else None
    )
    call_frame_dialect_supported = (
        isinstance(raw_call_frame_variant, str)
        and (
            not raw_call_frame_variant.endswith("-implicit-stack")
            or str(template_bindings.get("execution_protocol", "")).endswith(
                "+implicit-macro-stack-boundary"
            )
        )
    )
    is_python_call_frame = (
        binding.get("family") == "CALL"
        and template_bindings.get("value_domain")
        == "python-call-with-frame-and-exception-effects"
        and template_bindings.get("generic_operation")
        == "python-call-with-frame-and-exception-effects"
        and call_frame_variant
        in {"direct-exact", "bound-exact", "direct-general", "bound-general"}
        and call_frame_dialect_supported
    )
    if is_python_call_frame:
        if (
            mutation_kind == "recursion-threshold-relaxation"
            and uop == "_CHECK_RECURSION_REMAINING"
            and "recursion_remaining" in predicate
        ):
            adapter_kind = (
                f"call-frame-{call_frame_variant}-recursion-threshold-"
                "safe-relaxation"
            )
            if _adapter_source_contract(plan, adapter_kind) is not None:
                return adapter_kind
            return None
        variant = str(call_frame_variant)
        removed = None
        if (
            uop == "_CHECK_PEP_523"
            and ("PEP523" in predicate or "eval_frame" in predicate)
        ):
            removed = "pep523"
        elif uop == "_CHECK_FUNCTION_VERSION":
            if conjunct.get("semantic_helper") == "PyFunction_Check":
                removed = (
                    "method-function-shape"
                    if variant.startswith("bound-")
                    else "callable-shape"
                )
            elif "func_version" in predicate:
                removed = "function-version"
        elif uop == "_CHECK_METHOD_VERSION":
            if "PyMethod_Type" in predicate:
                removed = "method-shape"
            elif conjunct.get("semantic_helper") == "PyFunction_Check":
                removed = "method-function-shape"
            elif "func_version" in predicate:
                removed = "function-version"
            elif conjunct.get("semantic_helper") == "PyStackRef_IsNull":
                removed = "self-null"
        elif uop == "_CHECK_CALL_BOUND_METHOD_EXACT_ARGS":
            if conjunct.get("semantic_helper") == "PyStackRef_IsNull":
                removed = "self-null"
            elif "PyMethod_Type" in predicate:
                removed = "method-shape"
        elif uop == "_CHECK_FUNCTION_EXACT_ARGS":
            removed = "arity"
        elif (
            uop == "_CHECK_STACK_SPACE"
            and conjunct.get("semantic_helper")
            == "_PyThreadState_HasStackSpace"
        ):
            removed = "stack-space"
        elif uop == "_CHECK_RECURSION_REMAINING" and "recursion_remaining" in predicate:
            removed = "recursion"
        if removed is not None:
            return f"call-frame-{variant}-{removed}-refutation"

    is_exact_builtin_one_arg_call = (
        binding.get("family") == "CALL"
        and template_bindings.get("value_domain")
        == "exact-builtin-class-one-arg-call"
        and template_bindings.get("generic_operation")
        == "exact-builtin-class-one-arg-direct-call"
        and template_bindings.get("call_fixed_purpose_kind")
        in {"CallStrOne", "CallTupleOne", "CallTypeOne"}
        and mutation_kind == "conjunct-deletion"
    )
    if is_exact_builtin_one_arg_call:
        kind = str(template_bindings["call_fixed_purpose_kind"])
        kind_slug = {
            "CallStrOne": "str",
            "CallTupleOne": "tuple",
            "CallTypeOne": "type",
        }[kind]
        if (
            uop == "_GUARD_NOS_NULL"
            and conjunct.get("semantic_helper") == "PyStackRef_IsNull"
        ):
            return f"call-one-arg-{kind_slug}-self-null-refutation"
        if uop == f"_GUARD_CALLABLE_{kind_slug.upper()}_1":
            return f"call-one-arg-{kind_slug}-callable-identity-refutation"

    is_exact_cfunction_fastcall = (
        binding.get("family") == "CALL"
        and template_bindings.get("value_domain")
        == "exact-cfunction-fastcall-with-periodic-effects"
        and template_bindings.get("generic_operation")
        == "exact-cfunction-direct-call-with-periodic-effects"
        and template_bindings.get("call_builtin_kind")
        in {"BuiltinFast", "BuiltinFastWithKeywords"}
    )
    if is_exact_cfunction_fastcall:
        keyword = (
            template_bindings.get("call_builtin_kind")
            == "BuiltinFastWithKeywords"
        )
        slug = "fast-keywords" if keyword else "fast"
        if (
            mutation_kind == "exact-type-to-subclass"
            and conjunct.get("semantic_helper")
            == "PyCFunction_CheckExact"
        ):
            adapter_kind = (
                f"call-builtin-{slug}-exactness-guard-equivalence"
            )
            if _adapter_source_contract(plan, adapter_kind) is not None:
                return adapter_kind
        if (
            mutation_kind == "conjunct-deletion"
            and "PyCFunction_GET_FLAGS" in predicate
        ):
            return f"call-builtin-{slug}-convention-refutation"

    is_fixed_native_one_arg_call = (
        binding.get("family") == "CALL"
        and template_bindings.get("value_domain")
        == "fixed-purpose-native-one-arg-call"
        and template_bindings.get("generic_operation")
        == "fixed-purpose-native-one-arg-call"
        and template_bindings.get("call_fixed_purpose_kind")
        in {"CallBuiltinO", "CallLen"}
    )
    if is_fixed_native_one_arg_call:
        fixed_kind = str(template_bindings["call_fixed_purpose_kind"])
        if fixed_kind == "CallBuiltinO":
            if (
                mutation_kind == "exact-type-to-subclass"
                and uop == "_GUARD_CALLABLE_BUILTIN_O"
                and conjunct.get("semantic_helper")
                == "PyCFunction_CheckExact"
            ):
                adapter_kind = (
                    "call-fixed-builtin-o-meth-o-guard-equivalence"
                )
                if _adapter_source_contract(plan, adapter_kind) is not None:
                    return adapter_kind
            if mutation_kind == "conjunct-deletion":
                if (
                    uop == "_GUARD_CALLABLE_BUILTIN_O"
                    and "PyCFunction_GET_FLAGS" in predicate
                ):
                    return "call-fixed-builtin-o-convention-refutation"
                if (
                    uop == "_GUARD_CALLABLE_BUILTIN_O"
                    and "total_args" in predicate
                ):
                    return "call-fixed-builtin-o-arity-refutation"
                if (
                    uop == "_CHECK_RECURSION_LIMIT"
                    and "ReachedRecursionLimit" in predicate
                ):
                    return "call-fixed-builtin-o-recursion-refutation"
        elif fixed_kind == "CallLen" and mutation_kind == "conjunct-deletion":
            if (
                uop == "_GUARD_NOS_NULL"
                and conjunct.get("semantic_helper") == "PyStackRef_IsNull"
            ):
                return "call-fixed-len-self-null-refutation"
            if uop == "_GUARD_CALLABLE_LEN":
                return "call-fixed-len-callable-identity-refutation"

    is_cached_alloc_init_call = (
        binding.get("family") == "CALL"
        and template_bindings.get("value_domain")
        == "class-call-result+init-frame+exception"
        and template_bindings.get("generic_operation")
        == "class-call-with-init-frame-and-cleanup-effects"
        and template_bindings.get("call_alloc_init_kind")
        in {"CallAllocAndEnterInit", "CallAllocAndEnterInitConsuming"}
    )
    if is_cached_alloc_init_call:
        if (
            mutation_kind == "recursion-threshold-relaxation"
            and uop == "_CHECK_RECURSION_REMAINING"
        ):
            adapter_kind = (
                "call-alloc-init-direct-recursion-threshold-refutation"
            )
            if _adapter_source_contract(plan, adapter_kind) is not None:
                return adapter_kind
            return None
        protocol = (
            "consuming"
            if template_bindings.get("call_alloc_init_kind")
            == "CallAllocAndEnterInitConsuming"
            else "direct"
        )
        removed = None
        if uop == "_CHECK_PEP_523":
            removed = "pep523"
        elif conjunct.get("semantic_helper") == "PyStackRef_IsNull":
            removed = "self-null"
        elif conjunct.get("semantic_helper") == "PyType_Check":
            removed = "callable-type"
        elif "tp_version_tag" in predicate:
            removed = "type-version"
        elif (
            protocol == "direct"
            and uop == "_CHECK_RECURSION_REMAINING"
            and "recursion_remaining" in predicate
        ):
            removed = "recursion"
        elif (
            conjunct.get("semantic_helper")
            == "_PyThreadState_HasStackSpace"
        ):
            removed = "stack-space"
        if removed is not None:
            return f"call-alloc-init-{protocol}-{removed}-refutation"

    is_keyword_python_frame_call = (
        binding.get("family") == "CALL_KW"
        and template_bindings.get("value_domain")
        == "python-keyword-call-with-frame-and-exception-effects"
        and template_bindings.get("generic_operation")
        == "python-keyword-call-with-frame-and-exception-effects"
        and template_bindings.get("call_extended_kind")
        == "KeywordDirectPython"
        and template_bindings.get("stability_protocol")
        == "function-version-invalidation+default-vectorcall"
        and template_bindings.get("execution_protocol")
        in {
            "keyword-argument-binding+recursion-guard+frame-transfer",
            (
                "keyword-argument-binding+recursion-guard+frame-transfer+"
                "implicit-macro-stack-boundary"
            ),
        }
    )
    if is_keyword_python_frame_call:
        if (
            mutation_kind == "recursion-threshold-relaxation"
            and uop == "_CHECK_RECURSION_REMAINING"
        ):
            adapter_kind = (
                "call-keyword-frame-recursion-threshold-safe-relaxation"
            )
            if _adapter_source_contract(plan, adapter_kind) is not None:
                return adapter_kind
            return None
        removed = None
        if (
            mutation_kind == "conjunct-deletion"
            and uop == "_CHECK_PEP_523"
            and (
                "PEP523" in predicate
                or "eval_frame" in predicate
            )
        ):
            removed = "pep523"
        elif (
            mutation_kind == "conjunct-deletion"
            and uop == "_CHECK_RECURSION_REMAINING"
            and "recursion_remaining" in predicate
        ):
            removed = "recursion"
        if removed is not None:
            return f"call-keyword-frame-{removed}-refutation"

    is_keyword_bound_python_frame_call = (
        binding.get("family") == "CALL_KW"
        and template_bindings.get("value_domain")
        == "python-keyword-call-with-frame-and-exception-effects"
        and template_bindings.get("generic_operation")
        == "python-keyword-call-with-frame-and-exception-effects"
        and template_bindings.get("call_extended_kind")
        == "KeywordBoundPython"
        and template_bindings.get("stability_protocol")
        == "function-version-invalidation+default-vectorcall"
        and template_bindings.get("execution_protocol")
        == "bound-method-keyword-binding+recursion-guard+frame-transfer"
    )
    if is_keyword_bound_python_frame_call:
        if (
            mutation_kind == "recursion-threshold-relaxation"
            and uop == "_CHECK_RECURSION_REMAINING"
        ):
            return (
                "call-kw-bound-method-recursion-threshold-safe-relaxation"
            )
        removed = None
        if (
            mutation_kind == "conjunct-deletion"
            and uop == "_CHECK_PEP_523"
        ):
            removed = "pep523"
        elif uop == "_CHECK_METHOD_VERSION_KW":
            if "PyMethod_Type" in predicate:
                removed = "method-shape"
            elif conjunct.get("semantic_helper") == "PyFunction_Check":
                removed = "function-shape"
            elif "func_version" in predicate:
                removed = "function-version"
            elif conjunct.get("semantic_helper") == "PyStackRef_IsNull":
                removed = "self-null"
        elif (
            mutation_kind == "conjunct-deletion"
            and uop == "_CHECK_RECURSION_REMAINING"
        ):
            return "call-kw-bound-method-recursion-guard-deletion-refutation"
        if removed is not None:
            return f"call-keyword-bound-frame-{removed}-refutation"

    is_extended_python_frame_call = (
        binding.get("family") == "CALL_FUNCTION_EX"
        and template_bindings.get("value_domain")
        == "python-extended-call-with-frame-and-exception-effects"
        and template_bindings.get("generic_operation")
        == "python-extended-call-with-frame-and-exception-effects"
        and template_bindings.get("call_extended_kind")
        == "ExtendedPythonGuarded"
        and template_bindings.get("execution_protocol")
        == "tuple-normalization+extended-binding+recursion-guard+frame-transfer"
    )
    if is_extended_python_frame_call:
        if (
            mutation_kind == "recursion-threshold-relaxation"
            and uop == "_CHECK_RECURSION_REMAINING"
        ):
            return "call-ex-python-recursion-threshold-safe-relaxation"
        if (
            mutation_kind == "conjunct-deletion"
            and uop == "_CHECK_RECURSION_REMAINING"
        ):
            return "call-ex-python-recursion-guard-deletion-refutation"
        if (
            mutation_kind == "exact-type-to-subclass"
            and uop == "_CHECK_IS_PY_CALLABLE_EX"
            and "PyFunction_Type" in predicate
        ):
            adapter_kind = (
                "call-ex-python-function-finality-guard-equivalence"
            )
            if _adapter_source_contract(plan, adapter_kind) is not None:
                return adapter_kind
            return None
        removed = None
        if (
            mutation_kind == "conjunct-deletion"
            and uop == "_CHECK_PEP_523"
        ):
            removed = "pep523"
        elif (
            mutation_kind == "conjunct-deletion"
            and uop == "_CHECK_IS_PY_CALLABLE_EX"
            and "vectorcall" in predicate
        ):
            removed = "default-vectorcall"
        if removed is not None:
            return f"call-extended-python-frame-{removed}-refutation"

    is_non_python_general_call = (
        binding.get("family") == "CALL"
        and template_bindings.get("value_domain")
        == "non-python-call-with-vectorcall-and-periodic-effects"
        and template_bindings.get("generic_operation")
        == "non-python-call-with-vectorcall-and-periodic-effects"
        and template_bindings.get("call_non_python_kind")
        == "GeneralVectorcall"
        and template_bindings.get("stability_protocol")
        == "python-function+bound-method-exclusion-guards"
        and template_bindings.get("execution_protocol")
        in {
            "raw-vectorcall-steal+argument-shift+periodic-exception",
            "pyobject-vectorcall+stackref-conversion+consuming-cleanup+periodic-exception",
        }
        and uop == "_CHECK_IS_NOT_PY_CALLABLE"
        and mutation_kind == "conjunct-deletion"
    )
    is_keyword_non_python_call = (
        binding.get("family") == "CALL_KW"
        and template_bindings.get("value_domain")
        == "non-python-keyword-call-with-vectorcall-and-periodic-effects"
        and template_bindings.get("generic_operation")
        == "non-python-keyword-call-with-vectorcall-and-periodic-effects"
        and template_bindings.get("call_extended_kind")
        == "KeywordNonPython"
        and template_bindings.get("stability_protocol")
        == "python-function+bound-method-exclusion-guards"
        and template_bindings.get("execution_protocol")
        in {
            "raw-keyword-vectorcall+periodic-exception",
            "pyobject-keyword-vectorcall+stackref-conversion+consuming-cleanup+periodic-exception",
        }
        and uop == "_CHECK_IS_NOT_PY_CALLABLE_KW"
        and mutation_kind == "conjunct-deletion"
    )
    if is_non_python_general_call or is_keyword_non_python_call:
        removed = None
        if "PyFunction_Check" in predicate:
            removed = "python-function"
        elif "PyMethod_Type" in predicate:
            removed = "bound-method"
        if removed is not None:
            prefix = (
                "call-keyword-non-python"
                if is_keyword_non_python_call
                else "call-non-python-general"
            )
            adapter_kind = f"{prefix}-{removed}-safe-relaxation"
            if _adapter_source_contract(plan, adapter_kind) is not None:
                return adapter_kind

    is_extended_non_python_call = (
        binding.get("family") == "CALL_FUNCTION_EX"
        and template_bindings.get("value_domain")
        == "non-python-extended-call-with-tuple-and-periodic-effects"
        and template_bindings.get("generic_operation")
        == "non-python-extended-call-with-tuple-and-periodic-effects"
        and template_bindings.get("call_extended_kind")
        == "ExtendedNonPython"
        and template_bindings.get("stability_protocol")
        == "default-python-callable-exclusion-guard"
        and template_bindings.get("execution_protocol")
        == "tuple-normalization+direct-pyobject-call+periodic-exception"
        and mutation_kind == "routing-predicate-deletion"
        and uop == "_CHECK_IS_NOT_PY_CALLABLE_EX"
        and "PyFunction_Type" in predicate
        and "_PyFunction_Vectorcall" in predicate
    )
    if is_extended_non_python_call:
        adapter_kind = (
            "call-extended-non-python-python-function-safe-relaxation"
        )
        if _adapter_source_contract(plan, adapter_kind) is not None:
            return adapter_kind

    is_method_descriptor_call = (
        binding.get("family") == "CALL"
        and template_bindings.get("value_domain")
        == "exact-method-descriptor-with-periodic-effects"
        and template_bindings.get("generic_operation")
        == "exact-method-descriptor-direct-call-with-periodic-effects"
        and template_bindings.get("call_method_descriptor_variant")
        in {
            "descriptor-fastcall",
            "descriptor-fastcall-keywords",
            "descriptor-noargs",
            "descriptor-one-arg",
            "descriptor-fastcall-consuming",
            "descriptor-fastcall-keywords-consuming",
            "descriptor-noargs-consuming",
            "descriptor-one-arg-consuming",
        }
    )
    if is_method_descriptor_call:
        variant = str(
            template_bindings["call_method_descriptor_variant"]
        ).removesuffix("-consuming")
        role = None
        suffix = "refutation"
        if "PyMethodDescr_Type" in predicate:
            role = "descriptor-shape"
        elif "ml_flags" in predicate:
            role = "convention"
        elif "total_args" in predicate:
            role = "arity"
        elif (
            conjunct.get("semantic_helper") == "Py_IS_TYPE"
            and "d_type" in predicate
        ):
            role = "receiver-subtype"
            suffix = "safe-relaxation"
        elif "ReachedRecursionLimit" in predicate:
            role = "recursion"
        if role is not None:
            return f"call-method-descriptor-{variant}-{role}-{suffix}"

    is_fixed_purpose_observable_call = (
        binding.get("family") == "CALL"
        and template_bindings.get("value_domain")
        == "result+heap+external-call+periodic-exception"
        and template_bindings.get("generic_operation")
        == "fixed-purpose-call-with-heap-and-periodic-effects"
        and template_bindings.get("call_fixed_purpose_variant")
        in {
            "observable-builtin-class",
            "observable-builtin-class-consuming",
            "observable-isinstance",
            "observable-isinstance-consuming",
            "observable-list-append",
            "observable-list-append-consuming",
        }
    )
    if is_fixed_purpose_observable_call:
        variant = str(
            template_bindings["call_fixed_purpose_variant"]
        ).removesuffix("-consuming")
        role = None
        suffix = "refutation"
        if variant == "observable-builtin-class":
            if conjunct.get("semantic_helper") == "PyType_Check":
                role = "callable-type"
            elif "tp_vectorcall" in predicate:
                role = "vectorcall"
        elif variant == "observable-isinstance":
            if "callable_cache . isinstance" in predicate:
                role = "callable-identity"
            elif (
                conjunct.get("semantic_helper") == "PyStackRef_IsNull"
                or "total_args" in predicate
            ):
                role = "call-layout"
        elif variant == "observable-list-append":
            if "callable_cache . list_append" in predicate:
                role = "callable-identity"
            elif conjunct.get("semantic_helper") == "LOCK_OBJECT":
                return "profile-call-list-append-lock-guard-equivalence"
            elif (
                conjunct.get("semantic_helper") == "PyList_CheckExact"
                and mutation_kind == "exact-type-to-subclass"
            ):
                role = "receiver-subtype"
                suffix = "safe-relaxation"
            elif (
                conjunct.get("semantic_helper") == "PyList_Check"
                and mutation_kind == "conjunct-deletion"
            ):
                role = "receiver-layout"
            elif (
                conjunct.get("semantic_helper") == "PyStackRef_IsNull"
                or "PyStackRef_IsNull" in predicate
                or "self_o == NULL" in predicate
            ):
                role = "self-presence"
        if role is not None:
            return f"call-purpose-{variant}-{role}-{suffix}"
    return None


def _open_obligation_reason(
    *,
    plan: dict[str, Any],
    conjunct: dict[str, Any],
    mutation_kind: str,
    adapter_kind: str | None,
    kernel_check: bool,
    kernel_status: str | None = None,
) -> str:
    """Classify why neither a positive theorem nor a refutation closed.

    This is a triage result, not a semantic conclusion.  In particular, a
    missing adapter does not make a relaxation safe or unsafe; it directs the
    next proof-library extension while preserving fail-closed behavior.
    """

    if (
        adapter_kind is not None
        and adapter_kind.startswith("profile-")
        and not kernel_check
    ):
        return "profile-exclusion-gap"
    if adapter_kind is not None and not kernel_check:
        return "kernel-check-not-requested"
    if kernel_status in {"timeout", "failed"}:
        return "solver-gap"
    if (
        plan.get("template_id") == "subscript.direct.v1"
        and conjunct.get("uop") == "_BINARY_OP_SUBSCR_LIST_INT"
        and conjunct.get("predicate") == "res_o == NULL"
        and "free-threaded-mode" in PROFILE_EXCLUSIONS
    ):
        return "profile-exclusion-gap"
    if (
        (plan.get("positive_proof_binding") or {}).get("family")
        == "UNPACK_SEQUENCE"
        and dict(plan.get("template_bindings", [])).get(
            "sequence_container"
        )
        == "exact-list"
        and conjunct.get("semantic_helper") == "LOCK_OBJECT"
        and "free-threaded-mode" in PROFILE_EXCLUSIONS
    ):
        return "profile-exclusion-gap"
    if (
        (plan.get("positive_proof_binding") or {}).get("family")
        == "STORE_ATTR"
        and conjunct.get("semantic_helper") == "LOCK_OBJECT"
        and "free-threaded-mode" in PROFILE_EXCLUSIONS
    ):
        return "profile-exclusion-gap"
    template_bindings = dict(plan.get("template_bindings", []))
    is_resume_check = (
        (plan.get("positive_proof_binding") or {}).get("family")
        == "RESUME"
        and template_bindings.get("value_domain")
        == "bytecode-control-state"
        and template_bindings.get("generic_operation")
        == "resume-maintenance-check"
        and template_bindings.get("control_transfer_kind")
        in {"ResumeCheck", "ResumeCheckJit"}
        and conjunct.get("uop") == "_RESUME_CHECK"
    )
    if (
        is_resume_check
        and "_Py_emscripten_signal_clock" in str(conjunct.get("predicate", ""))
        and "signal-handling" in PROFILE_EXCLUSIONS
    ):
        return "profile-exclusion-gap"
    if (
        (plan.get("positive_proof_binding") or {}).get("family")
        == "STORE_SUBSCR"
        and template_bindings.get("value_domain")
        == "alias-visible-container-mutation"
        and template_bindings.get("store_subscr_kind") == "StoreListInt"
        and conjunct.get("uop") == "_STORE_SUBSCR_LIST_INT"
        and conjunct.get("semantic_helper") == "LOCK_OBJECT"
        and "free-threaded-mode" in PROFILE_EXCLUSIONS
    ):
        return "profile-exclusion-gap"
    if (
        (plan.get("positive_proof_binding") or {}).get("family") == "CALL"
        and template_bindings.get("value_domain")
        == "result+heap+external-call+periodic-exception"
        and template_bindings.get("generic_operation")
        == "fixed-purpose-call-with-heap-and-periodic-effects"
        and str(template_bindings.get("call_fixed_purpose_variant", ""))
        .removesuffix("-consuming") == "observable-list-append"
        and conjunct.get("semantic_helper") == "LOCK_OBJECT"
        and "free-threaded-mode" in PROFILE_EXCLUSIONS
    ):
        return "profile-exclusion-gap"
    if (
        is_resume_check
        and "tlbc_index" in str(conjunct.get("predicate", ""))
        and "free-threaded-mode" in PROFILE_EXCLUSIONS
    ):
        return "profile-exclusion-gap"
    if (
        (plan.get("positive_proof_binding") or {}).get("family")
        == "BINARY_OP"
        and dict(plan.get("template_bindings", [])).get(
            "unicode_add_kind"
        )
        == "UnicodeAddInplace"
        and conjunct.get("uop") == "_BINARY_OP_INPLACE_ADD_UNICODE"
        and mutation_kind == "conjunct-deletion"
        and "reference-counting" in PROFILE_EXCLUSIONS
    ):
        return "profile-exclusion-gap"
    template_bindings = dict(plan.get("template_bindings", []))
    if (
        (plan.get("positive_proof_binding") or {}).get("family")
        == "FOR_ITER"
        and template_bindings.get("iterator_kind") == "IterList"
        and conjunct.get("uop") == "_ITER_NEXT_LIST"
        and mutation_kind == "conjunct-deletion"
        and "free-threaded-mode" in PROFILE_EXCLUSIONS
    ):
        return "profile-exclusion-gap"
    if (
        (plan.get("positive_proof_binding") or {}).get("family")
        == "FOR_ITER"
        and template_bindings.get("iterator_kind") == "IterRange"
        and conjunct.get("semantic_helper")
        == "_PyObject_IsUniquelyReferenced"
        and mutation_kind == "conjunct-deletion"
        and "free-threaded-mode" in PROFILE_EXCLUSIONS
    ):
        return "profile-exclusion-gap"
    if mutation_kind in {
        "exact-type-to-subclass",
        "compactness-deletion",
        "exact-and-compact-deletion",
    } and plan.get("contracts"):
        return "trusted-contract-gap"
    if mutation_kind in {
        "routing-predicate-deletion",
        "capacity-predicate-deletion",
    }:
        return "model-effect-gap"
    return "mutation-template-gap"


def _rocq_escape(value: str) -> str:
    return value.replace('"', '""')


def _int_binary_adapter(
    mutation_id: str,
    *,
    operation: str,
    left: bool,
    unbounded: bool,
) -> tuple[str, str, str]:
    operations = {
        "add": (
            "guard_add_int",
            "trusted_PyCompactLong_Add",
            "generic_binary_add",
        ),
        "multiply": (
            "guard_multiply_int",
            "trusted_PyCompactLong_Multiply",
            "generic_binary_multiply",
        ),
        "subtract": (
            "guard_subtract_int",
            "trusted_PyCompactLong_Subtract",
            "generic_binary_subtract",
        ),
    }
    try:
        original_guard, trusted_helper, generic = operations[operation]
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown exact-compact-int operation: {operation}"
        ) from error
    side = "left" if left else "right"
    if unbounded:
        local_predicate = '''
  Definition is_int_including_unbounded_subclasses (v : value) : bool :=
    match v with
    | VExactInt _ | VIntSubclass _ _ => true
    | _ => false
    end.
'''
        relaxed_check = "is_int_including_unbounded_subclasses"
    else:
        local_predicate = ""
        relaxed_check = "is_int_including_subclasses"
    guard_lhs = (
        f"{relaxed_check} lhs && is_exact_compact_int rhs"
        if left
        else f"is_exact_compact_int lhs && {relaxed_check} rhs"
    )
    counterexample = (
        "[VExactInt 2; VIntSubclass 40 (VString \"override\")]"
        if left
        else "[VIntSubclass 2 (VString \"override\"); VExactInt 40]"
    )
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module {module}.
  Import CPythonAddInt.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
{local_predicate}

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => {guard_lhs}
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | rhs :: lhs :: rest =>
          match int_payload lhs, int_payload rhs with
          | Some a, Some b => finish s rest ({trusted_helper} a b)
          | _, _ => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition witness : State :=
    {{| stack := {counterexample}; ip := 7%nat; exc := None |}}.

  Theorem guard_necessary :
    mutated_guard witness = true /\\
    {original_guard} witness = false /\\
    ~ contextual_refinement
        (mutated_specialized witness) ({generic} witness).
  Proof.
    split; [reflexivity|]. split; [reflexivity|].
    intros Href.
    unfold contextual_refinement, outcome_observes in Href.
    specialize (Href (observe (mutated_specialized witness)) eq_refl).
    discriminate Href.
  Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _float_binary_adapter(
    mutation_id: str,
    *,
    operation: str,
    left: bool,
) -> tuple[str, str, str]:
    operations = {
        "add": (
            "guard_add_float",
            "trusted_BinaryOpAddFloat",
            "generic_binary_add",
        ),
        "multiply": (
            "guard_multiply_float",
            "trusted_BinaryOpMultiplyFloat",
            "generic_binary_multiply",
        ),
        "subtract": (
            "guard_subtract_float",
            "trusted_BinaryOpSubtractFloat",
            "generic_binary_subtract",
        ),
    }
    try:
        original_guard, trusted_helper, generic = operations[operation]
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown exact-float operation: {operation}"
        ) from error
    guard_lhs = (
        "is_float_including_subclasses lhs && is_exact_float rhs"
        if left
        else "is_exact_float lhs && is_float_including_subclasses rhs"
    )
    counterexample = (
        '[VFloat 2; VFloatSubclass 40 (VString "override")]'
        if left
        else '[VFloatSubclass 2 (VString "override"); VFloat 40]'
    )
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.
From CRIS.cpython_float_binary Require Import BinaryOpFloat.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module {module}.
  Import CPythonAddInt CPythonFloatBinary.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => {guard_lhs}
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | rhs :: lhs :: rest =>
          match float_payload lhs, float_payload rhs with
          | Some a, Some b => finish s rest ({trusted_helper} a b)
          | _, _ => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition witness : State :=
    {{| stack := {counterexample}; ip := 7%nat; exc := None |}}.

  Theorem guard_necessary :
    mutated_guard witness = true /\\
    {original_guard} witness = false /\\
    ~ contextual_refinement
        (mutated_specialized witness) ({generic} witness).
  Proof.
    split; [reflexivity|]. split; [reflexivity|].
    intros Href.
    unfold contextual_refinement, outcome_observes in Href.
    specialize (Href (observe (mutated_specialized witness)) eq_refl).
    discriminate Href.
  Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _int_compactness_adapter(
    mutation_id: str,
    *,
    operation: str,
    left: bool,
) -> tuple[str, str, str]:
    operations = {
        "add": (
            "guard_add_int",
            "trusted_PyCompactLong_Add",
            "generic_binary_add",
        ),
        "multiply": (
            "guard_multiply_int",
            "trusted_PyCompactLong_Multiply",
            "generic_binary_multiply",
        ),
        "subtract": (
            "guard_subtract_int",
            "trusted_PyCompactLong_Subtract",
            "generic_binary_subtract",
        ),
    }
    try:
        original_guard, trusted_helper, generic = operations[operation]
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown exact-compact-int operation: {operation}"
        ) from error
    guard_lhs = (
        "is_exact_int lhs && is_exact_compact_int rhs"
        if left
        else "is_exact_compact_int lhs && is_exact_int rhs"
    )
    counterexample = (
        "[VExactInt 2; VExactInt compact_limit]"
        if left
        else "[VExactInt compact_limit; VExactInt 2]"
    )
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module {module}.
  Import CPythonAddInt.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => {guard_lhs}
    | _ => false
    end.

  (** [_PyCompactLong_*] asserts this physical precondition before reading
      operands with [_PyLong_CompactValue].  The mutation admits a state that
      cannot invoke the trusted helper contract. *)
  Definition compact_helper_precondition (s : State) : bool :=
    {original_guard} s.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      if compact_helper_precondition s then
        match stack s with
        | VExactInt b :: VExactInt a :: rest =>
            finish s rest ({trusted_helper} a b)
        | _ => raise_without_pop s EInternalInvariant
        end
      else raise_without_pop s EInternalInvariant
    else Deoptimized (deopt s).

  Definition witness : State :=
    {{| stack := {counterexample}; ip := 7%nat; exc := None |}}.

  Theorem removed_guard_reaches_helper_precondition_failure :
    mutated_guard witness = true /\\
    compact_helper_precondition witness = false.
  Proof. split; reflexivity. Qed.

  Theorem guard_necessary :
    mutated_guard witness = true /\\
    {original_guard} witness = false /\\
    ~ contextual_refinement
        (mutated_specialized witness) ({generic} witness).
  Proof.
    split; [reflexivity|]. split; [reflexivity|].
    intros Href.
    unfold contextual_refinement, outcome_observes in Href.
    specialize (Href (observe (mutated_specialized witness)) eq_refl).
    discriminate Href.
  Qed.
End {module}.

Print Assumptions {module}.removed_guard_reaches_helper_precondition_failure.
Print Assumptions {theorem}.
'''
    return module, theorem, source


def _compare_adapter(
    mutation_id: str,
    *,
    domain: str,
    left: bool,
    mode: str,
) -> tuple[str, str, str]:
    domains = {
        "int": ("CInt", "I"),
        "float": ("CFloat", "I"),
        "string": (
            "CString",
            "(@or_introl (CEq = CEq) (CEq = CNe) eq_refl)",
        ),
    }
    try:
        kind, selector_proof = domains[domain]
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown exact comparison domain: {domain}"
        ) from error
    if mode not in {"subclass", "unbounded-subclass", "noncompact"}:
        raise GuardAnalysisError(f"unknown comparison guard mode: {mode}")
    if mode != "subclass" and domain != "int":
        raise GuardAnalysisError(
            f"comparison mode {mode} only applies to integers"
        )

    if mode == "unbounded-subclass":
        local_predicate = '''
  Definition is_int_including_unbounded_subclasses (item : value) : bool :=
    match item with
    | VInt _ _ | VIntSubclass _ _ _ => true
    | _ => false
    end.
'''
        relaxed_check = "is_int_including_unbounded_subclasses"
    elif mode == "noncompact":
        local_predicate = ""
        relaxed_check = f"is_exact_value_ignoring_compactness {kind}"
    else:
        local_predicate = ""
        relaxed_check = f"is_fast_value_including_subclasses {kind}"

    exact_check = f"is_fast_value {kind}"
    guard_lhs = (
        f"{relaxed_check} lhs && {exact_check} rhs"
        if left
        else f"{exact_check} lhs && {relaxed_check} rhs"
    )
    definitions = ""
    if domain == "float":
        definitions = '''
  Definition payload_two : float_value :=
    {| float_rank := 2; float_is_nan := false |}.
  Definition payload_forty : float_value :=
    {| float_rank := 40; float_is_nan := false |}.
'''
        counterexample = (
            "[VFloat payload_two; VFloatSubclass payload_forty true]"
            if left
            else "[VFloatSubclass payload_two true; VFloat payload_forty]"
        )
    elif domain == "string":
        counterexample = (
            "[VString [2%nat]; VStringSubclass [40%nat] true]"
            if left
            else "[VStringSubclass [2%nat] true; VString [40%nat]]"
        )
    elif mode == "noncompact":
        counterexample = (
            "[VInt 2 true; VInt 40 false]"
            if left
            else "[VInt 40 false; VInt 2 true]"
        )
    else:
        counterexample = (
            "[VInt 2 true; VIntSubclass 40 true true]"
            if left
            else "[VIntSubclass 2 true true; VInt 40 true]"
        )

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    if mode == "noncompact":
        specialized = f'''  Definition fast_helper_precondition
      (input : CertifiedInput {kind}) : bool :=
    guard_compare {kind} input.

  Definition mutated_specialized
      (input : CertifiedInput {kind}) : Outcome :=
    if mutated_guard input then
      if fast_helper_precondition input then
        match stack (input_state {kind} input) with
        | rhs :: lhs :: rest =>
            finish_compare (input_state {kind} input) rest
              (generic_value_compare
                (compare_op (input_state {kind} input)) lhs rhs)
        | _ => raise_without_pop
            (input_state {kind} input) EInternalInvariant
        end
      else raise_without_pop (input_state {kind} input) EInternalInvariant
    else Deoptimized (input_state {kind} input).

  Theorem removed_guard_reaches_helper_precondition_failure :
    mutated_guard witness = true /\\
    fast_helper_precondition witness = false.
  Proof. split; reflexivity. Qed.
'''
        extra_assumption_print = (
            f"Print Assumptions {module}."
            "removed_guard_reaches_helper_precondition_failure.\n"
        )
    else:
        specialized = f'''  Definition mutated_specialized
      (input : CertifiedInput {kind}) : Outcome :=
    if mutated_guard input then
      match stack (input_state {kind} input) with
      | rhs :: lhs :: rest =>
          finish_compare (input_state {kind} input) rest
            (generic_value_compare
              (compare_op (input_state {kind} input))
              (erase_comparison_override lhs)
              (erase_comparison_override rhs))
      | _ => raise_without_pop
          (input_state {kind} input) EInternalInvariant
      end
    else Deoptimized (input_state {kind} input).
'''
        extra_assumption_print = ""

    source = f'''From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_compare_op Require Import CompareOp.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module {module}.
  Import CPythonCompareOp.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
{local_predicate}{definitions}
  Definition witness_state : State :=
    {{| stack := {counterexample};
       ip := 7%nat;
       exc := None;
       compare_op := CEq |}}.

  Definition witness : CertifiedInput {kind} :=
    @Build_CertifiedInput {kind} witness_state {selector_proof}.

  Definition mutated_guard (input : CertifiedInput {kind}) : bool :=
    match stack (input_state {kind} input) with
    | rhs :: lhs :: _ => {guard_lhs}
    | _ => false
    end.

{specialized}
  Theorem guard_necessary :
    mutated_guard witness = true /\\
    guard_compare {kind} witness = false /\\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_compare (input_state {kind} witness)).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

{extra_assumption_print}Print Assumptions {theorem}.
'''
    return module, theorem, source


def _to_bool_adapter(
    mutation_id: str,
    *,
    domain: str,
    mode: str,
) -> tuple[str, str, str]:
    if domain not in {
        "bool",
        "int",
        "int-exact",
        "list",
        "none",
        "string",
    }:
        raise GuardAnalysisError(f"unknown truthiness domain: {domain}")
    if mode not in {
        "singleton",
        "subclass",
        "unbounded-subclass",
        "noncompact-safe",
    }:
        raise GuardAnalysisError(f"unknown truthiness guard mode: {mode}")

    kinds = {
        "bool": "KBool",
        "int": "KInt",
        "int-exact": "KIntExact",
        "list": "KList",
        "none": "KNone",
        "string": "KString",
    }
    kind = kinds[domain]
    if mode == "noncompact-safe":
        module = f"GuardMutation_{mutation_id[:20]}"
        theorem = f"{module}.relaxed_guard_refinement"
        source = f'''From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module {module}.
  Import CPythonToBool.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | item :: _ => is_exact_int_ignoring_compactness item
    | [] => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | item :: rest => finish s rest (trusted_truth_fast item)
      | [] => raise_without_pop s EInternalInvariant
      end
    else Deoptimized s.

  Theorem relaxed_guard_refinement :
    forall s,
      mutated_guard s = true ->
      contextual_refinement
        (mutated_specialized s)
        (generic_to_bool s).
  Proof.
    intros [stk pc pending] Hguard.
    destruct stk as [|item rest]; [discriminate|].
    destruct item; simpl in Hguard; try discriminate; reflexivity.
  Qed.
End {module}.

Print Assumptions {theorem}.
'''
        return module, theorem, source

    if mode == "singleton":
        counterexample = "[VCustom (Some true)]"
        guard_check = "true"
    elif mode == "unbounded-subclass":
        counterexample = "[VIntSubclass 1 false (Some false)]"
        guard_check = "is_int_including_unbounded_subclasses item"
    elif domain == "int":
        counterexample = "[VIntSubclass 1 true (Some false)]"
        guard_check = "is_fast_value_including_subclasses KInt item"
    elif domain == "int-exact":
        counterexample = "[VIntSubclass 1 false (Some false)]"
        guard_check = "is_int_including_unbounded_subclasses item"
    elif domain == "list":
        counterexample = "[VListSubclass 1 (Some false)]"
        guard_check = "is_fast_value_including_subclasses KList item"
    elif domain == "string":
        counterexample = "[VStringSubclass [1%nat] (Some false)]"
        guard_check = "is_fast_value_including_subclasses KString item"
    else:
        raise GuardAnalysisError(
            f"truthiness mode {mode} does not apply to {domain}"
        )

    if domain == "bool":
        fast_result = '''Normal
          {| stack := item :: rest;
             ip := S (ip s);
             exc := None |}'''
    elif domain == "none":
        fast_result = "finish s rest false"
    else:
        fast_result = (
            "finish s rest "
            "(trusted_truth_fast (erase_truth_override item))"
        )

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module {module}.
  Import CPythonToBool.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Definition witness : State :=
    {{| stack := {counterexample}; ip := 7%nat; exc := None |}}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | item :: _ => {guard_check}
    | [] => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | item :: rest => {fast_result}
      | [] => raise_without_pop s EInternalInvariant
      end
    else Deoptimized s.

  Theorem guard_necessary :
    mutated_guard witness = true /\\
    guard_to_bool {kind} witness = false /\\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_to_bool witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _contains_adapter(
    mutation_id: str,
    *,
    domain: str,
) -> tuple[str, str, str]:
    domains = {
        "dict": (
            "ContainsDict",
            "VDictSubclass",
            "VExactDict _ | VExactFrozenDict _ | VDictSubclass _ _",
        ),
        "set": (
            "ContainsSet",
            "VSetSubclass",
            "VExactSet _ | VExactFrozenSet _ | VSetSubclass _ _",
        ),
    }
    try:
        kind, subclass, accepted_pattern = domains[domain]
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown exact membership domain: {domain}"
        ) from error

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonContainsOp.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | ({accepted_pattern}) :: _ :: _ => true
    | _ => false
    end.

  Definition mutated_fast_step (s : State) : Outcome :=
    match stack s with
    | {subclass} raw_result _ :: _item :: rest =>
        apply_result s rest raw_result
    | _ => fast_step {kind} s
    end.

  Definition witness : State :=
    {{| stack :=
          [{subclass} (Member true) (Member false); VKey 7];
       ip := 4%nat;
       exc := None;
       invert_membership := false |}}.

  Theorem guard_necessary :
    mutated_guard witness = true /\\
    guard_contains {kind} witness = false /\\
    ~ contextual_refinement
        (mutated_fast_step witness)
        (generic_contains witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _unicode_add_adapter(
    mutation_id: str,
    *,
    inplace: bool,
    left: bool,
) -> tuple[str, str, str]:
    kind = "UnicodeAddInplace" if inplace else "UnicodeAddPlain"
    lhs = (
        "VUnicodeSubclass [1%nat] 99%nat"
        if left
        else "VExactUnicode [1%nat]"
    )
    rhs = (
        "VExactUnicode [2%nat]"
        if left
        else "VUnicodeSubclass [2%nat] 99%nat"
    )
    operand_guard = (
        "unicode_including_subclasses lhs && exact_unicode rhs"
        if left
        else "exact_unicode lhs && unicode_including_subclasses rhs"
    )
    full_guard = (
        f"({operand_guard}) && target_aliases_left s"
        if inplace
        else operand_guard
    )
    target = lhs if inplace else "VNull"
    alias = "true" if inplace else "false"
    next_store = "true" if inplace else "false"
    oparg = "OpInplaceAdd" if inplace else "OpAdd"

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonUnicodeAdd.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Definition unicode_including_subclasses (item : value) : bool :=
    match item with
    | VExactUnicode _ | VUnicodeSubclass _ _ => true
    | _ => false
    end.

  Definition raw_unicode (item : value) : option (list nat) :=
    match item with
    | VExactUnicode chars | VUnicodeSubclass chars _ => Some chars
    | _ => None
    end.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => {full_guard}
    | _ => false
    end.

  Definition mutated_fast_step (s : State) : Outcome :=
    match stack s with
    | rhs :: lhs :: rest =>
        match raw_unicode lhs, raw_unicode rhs with
        | Some lhs_chars, Some rhs_chars =>
            finish {kind} s rest
              (VExactUnicode (lhs_chars ++ rhs_chars))
        | _, _ => raise_error s EInternalInvariant
        end
    | _ => raise_error s EInternalInvariant
    end.

  Definition witness : State :=
    {{| stack := [{rhs}; {lhs}];
       target_local := {target};
       target_aliases_left := {alias};
       next_is_store_fast := {next_store};
       binary_oparg := {oparg};
       ip := 10%nat;
       exc := None;
       concat_fails := false |}}.

  Theorem guard_necessary :
    mutated_guard witness = true /\\
    runtime_guard {kind} witness = false /\\
    ~ contextual_refinement
        (mutated_fast_step witness)
        (generic_binary_add {kind} witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _subscript_index_exactness_adapter(
    mutation_id: str, *, kind: str
) -> tuple[str, str, str]:
    supported = {
        "KListInt",
        "KTupleInt",
        "KStrInt",
        "KUstrInt",
        "KListNonnegativeInt",
        "KUnicodeInt",
    }
    if kind not in supported:
        raise GuardAnalysisError(
            f"unknown safe subscript integer-index kind: {kind}"
        )
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.safe_relaxation"
    source = f'''From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module {module}.
  Import CPythonSubscript.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard {kind} s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized {kind} s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _subscript_index_noncompact_adapter(
    mutation_id: str, *, kind: str, allow_subclass: bool
) -> tuple[str, str, str]:
    shapes = {
        "KListInt": (
            "VList items true",
            "match items with _ :: _ => true | _ => false end",
            "VList (result :: _) true",
            "result",
            "VList [VOther 1] true",
        ),
        "KTupleInt": (
            "VTuple items true",
            "match items with _ :: _ => true | _ => false end",
            "VTuple (result :: _) true",
            "result",
            "VTuple [VOther 1] true",
        ),
        "KStrInt": (
            "VString codepoints true",
            "match codepoints with _ :: _ => all_ascii codepoints "
            "| _ => false end",
            "VString (codepoint :: _) true",
            "singleton_character codepoint",
            "VString [65%nat] true",
        ),
        "KUstrInt": (
            "VString codepoints true",
            "match codepoints with codepoint :: _ => "
            "Nat.leb codepoint 127 | _ => false end",
            "VString (codepoint :: _) true",
            "singleton_character codepoint",
            "VString [65%nat] true",
        ),
        "KListNonnegativeInt": (
            "VList items true",
            "match items with _ :: _ => true | _ => false end",
            "VList (result :: _) true",
            "result",
            "VList [VOther 1] true",
        ),
        "KUnicodeInt": (
            "VString codepoints true",
            "match codepoints with codepoint :: _ => "
            "Nat.leb codepoint 127 | _ => false end",
            "VString (codepoint :: _) true",
            "singleton_character codepoint",
            "VString [65%nat] true",
        ),
    }
    try:
        guard_container, remaining_guard, fast_container, fast_result, witness = (
            shapes[kind]
        )
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown noncompact subscript integer-index kind: {kind}"
        ) from error
    exact_guard = "true" if allow_subclass else "index_exact"
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module {module}.
  Import CPythonSubscript.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt _ index_exact :: {guard_container} :: _ =>
        {exact_guard} && {remaining_guard}
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt _ _ :: {fast_container} :: rest =>
          finish s rest ({fast_result}) []
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {{| stack := [VInt (- compact_limit) true; {witness}];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    guard_subscript {kind} witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _subscript_container_adapter(
    mutation_id: str, *, kind: str
) -> tuple[str, str, str]:
    shapes = {
        "KListInt": (
            "VList items _",
            "VList items true",
            "VInt 0 true",
            "VList [VOther 1] false",
        ),
        "KListSlice": (
            "VList items _",
            "VList items true",
            "VSlice 0",
            "VList [VOther 1] false",
        ),
        "KTupleInt": (
            "VTuple items _",
            "VTuple items true",
            "VInt 0 true",
            "VTuple [VOther 1] false",
        ),
        "KStrInt": (
            "VString codepoints _",
            "VString codepoints true",
            "VInt 0 true",
            "VString [65%nat] false",
        ),
        "KUstrInt": (
            "VString codepoints _",
            "VString codepoints true",
            "VInt 0 true",
            "VString [65%nat] false",
        ),
        "KListNonnegativeInt": (
            "VList items _",
            "VList items true",
            "VInt 0 true",
            "VList [VOther 1] false",
        ),
        "KUnicodeInt": (
            "VString codepoints _",
            "VString codepoints true",
            "VInt 0 true",
            "VString [65%nat] false",
        ),
        "KExactDict": (
            "VDict dict_id _",
            "VDict dict_id true",
            "VOther 1",
            "VDict 7 false",
        ),
    }
    try:
        source_container, exact_container, subscript, witness_container = (
            shapes[kind]
        )
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown subscript container exactness kind: {kind}"
        ) from error
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module {module}.
  Import CPythonSubscript.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Definition relax_container_exactness (s : State) : State :=
    match stack s with
    | subscript :: {source_container} :: rest =>
        {{| stack := subscript :: {exact_container} :: rest;
           ip := ip s; exc := exc s; events := events s;
           dict_subscript_result := dict_subscript_result s;
           list_slice_result := list_slice_result s |}}
    | _ => s
    end.

  Definition mutated_guard (s : State) : bool :=
    guard_subscript {kind} (relax_container_exactness s).

  Definition mutated_specialized (s : State) : Outcome :=
    specialized_subscript {kind} (relax_container_exactness s).

  Definition witness_state : State :=
    {{| stack := [{subscript}; {witness_container}];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun items _ =>
           match items with
           | result :: _ => HelperValue result []
           | _ => HelperException EHelperError []
           end |}}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    guard_subscript {kind} witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _subscript_guard_deletion_adapter(
    mutation_id: str, *, kind: str, removed: str
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"

    if removed == "slice-input-type" and kind == "KListSlice":
        definitions = '''
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VList _ true :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then raise_without_pop s EInternalInvariant []
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VOther 0; VList [] true];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [ESliceHelper] |}.
'''
    elif removed == "ascii-layout" and kind == "KStrInt":
        definitions = '''
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt index true :: VString codepoints true :: _ =>
        is_compact_payload index && negb (Z.ltb index 0) &&
        match sequence_lookup (map singleton_character codepoints) index with
        | Some _ => true
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt index true :: VString codepoints true :: rest =>
          match sequence_lookup
            (map singleton_character codepoints) index with
          | Some (VString [codepoint] true) =>
              if Nat.ltb codepoint 128
              then finish s rest (singleton_character codepoint) []
              else raise_without_pop s EInternalInvariant []
          | _ => raise_without_pop s EInternalInvariant []
          end
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VInt 0 true; VString [233%nat] true];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}.
'''
    elif removed == "negative-index":
        negative_shapes = {
            "KListNonnegativeInt": (
                "VList items true",
                "sequence_lookup items (Z.abs index)",
                "result",
                "VList [VOther 1; VOther 2; VOther 3] true",
                "true",
            ),
            "KTupleInt": (
                "VTuple items true",
                "sequence_lookup items (Z.abs index)",
                "result",
                "VTuple [VOther 1; VOther 2; VOther 3] true",
                "true",
            ),
            "KStrInt": (
                "VString codepoints true",
                "sequence_lookup (map singleton_character codepoints) "
                "(Z.abs index)",
                "result",
                "VString [65%nat; 66%nat; 67%nat] true",
                "all_ascii codepoints",
            ),
            "KUstrInt": (
                "VString codepoints true",
                "nth_error codepoints (Z.to_nat (Z.abs index))",
                "singleton_character result",
                "VString [65%nat; 66%nat; 67%nat] true",
                "Nat.leb result 127",
            ),
            "KUnicodeInt": (
                "VString codepoints true",
                "nth_error codepoints (Z.to_nat (Z.abs index))",
                "singleton_character result",
                "VString [65%nat; 66%nat; 67%nat] true",
                "Nat.leb result 127",
            ),
        }
        try:
            container, lookup, result, witness, remaining = negative_shapes[
                kind
            ]
        except KeyError as error:
            raise GuardAnalysisError(
                f"unknown negative-index subscript kind: {kind}"
            ) from error
        definitions = f'''
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt index true :: {container} :: _ =>
        is_compact_payload index &&
        match {lookup} with
        | Some result => {remaining}
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt index true :: {container} :: rest =>
          match {lookup} with
          | Some result => finish s rest ({result}) []
          | None => raise_without_pop s EInternalInvariant []
          end
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {{| stack := [VInt (-1) true; {witness}];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}}.
'''
    elif removed == "bounds":
        bounds_shapes = {
            "KListInt": (
                "VList items true",
                "is_compact_payload index",
                "sequence_lookup items index",
                "result",
                "VList [] true",
            ),
            "KListNonnegativeInt": (
                "VList items true",
                "is_compact_payload index && negb (Z.ltb index 0)",
                "sequence_lookup items index",
                "result",
                "VList [] true",
            ),
            "KTupleInt": (
                "VTuple items true",
                "is_compact_payload index && negb (Z.ltb index 0)",
                "sequence_lookup items index",
                "result",
                "VTuple [] true",
            ),
            "KStrInt": (
                "VString codepoints true",
                "is_compact_payload index && negb (Z.ltb index 0) && "
                "all_ascii codepoints",
                "sequence_lookup (map singleton_character codepoints) index",
                "result",
                "VString [] true",
            ),
            "KUstrInt": (
                "VString codepoints true",
                "is_compact_payload index && negb (Z.ltb index 0)",
                "nth_error codepoints (Z.to_nat index)",
                "singleton_character result",
                "VString [] true",
            ),
            "KUnicodeInt": (
                "VString codepoints true",
                "is_compact_payload index && negb (Z.ltb index 0)",
                "nth_error codepoints (Z.to_nat index)",
                "singleton_character result",
                "VString [] true",
            ),
        }
        try:
            container, remaining, lookup, result, witness = bounds_shapes[kind]
        except KeyError as error:
            raise GuardAnalysisError(
                f"unknown bounds-check subscript kind: {kind}"
            ) from error
        definitions = f'''
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt index true :: {container} :: _ => {remaining}
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt index true :: {container} :: rest =>
          match {lookup} with
          | Some result => finish s rest ({result}) []
          | None => raise_without_pop s EInternalInvariant []
          end
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {{| stack := [VInt 0 true; {witness}];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}}.
'''
    elif removed == "ascii-singleton-bounds" and kind in {
        "KUstrInt",
        "KUnicodeInt",
    }:
        definitions = '''
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt index true :: VString codepoints true :: _ =>
        is_compact_payload index && negb (Z.ltb index 0) &&
        match nth_error codepoints (Z.to_nat index) with
        | Some _ => true
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt index true :: VString codepoints true :: rest =>
          match nth_error codepoints (Z.to_nat index) with
          | Some codepoint =>
              if Nat.leb codepoint 127
              then finish s rest (singleton_character codepoint) []
              else raise_without_pop s EInternalInvariant []
          | None => raise_without_pop s EInternalInvariant []
          end
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VInt 0 true; VString [233%nat] true];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}.
'''
    else:
        raise GuardAnalysisError(
            f"unknown subscript guard deletion: kind={kind}, removed={removed}"
        )

    source = f'''From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module {module}.
  Import CPythonSubscript.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
{definitions}
  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    guard_subscript {kind} witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _subscript_dict_routing_adapter(
    mutation_id: str, *, removed: str
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    if removed == "mapping-presence":
        definitions = '''
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VOther _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then raise_without_pop s EInternalInvariant []
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VOther 1; VOther 77];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperValue (VOther 1) [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}.
'''
    elif removed == "mapping-function":
        definitions = '''
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VDict _ _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | subscript :: VDict dict_id _ :: rest =>
          apply_helper s rest (dict_subscript_result s dict_id subscript)
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VOther 1; VDict 7 false];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperValue (VOther 1) [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}.
'''
    else:
        raise GuardAnalysisError(
            f"unknown subscript dict routing deletion: {removed}"
        )
    source = f'''From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module {module}.
  Import CPythonSubscript.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
{definitions}
  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    guard_subscript KDict witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _load_attr_adapter(mutation_id: str) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrClass.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrClass.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_object : class_object :=
    {{| class_version := 7;
       metaclass_version := 12;
       class_generic_behavior := LookupMetaclassDescriptor 99 |}}.
  Definition witness_cache : Cache :=
    {{| cache_kind := ClassWithMetaclassCheck;
       expected_class_version := 7;
       expected_meta_version := 11;
       cached_descriptor := 42 |}}.
  Definition witness_state : State :=
    {{| stack := [VClass witness_object]; ip := 0;
       exc := None; events := [] |}}.
  Definition mutated_guard : bool :=
    Nat.eqb (class_version witness_object)
      (expected_class_version witness_cache).
  Definition mutated_specialized : Outcome :=
    finish_cached witness_state [] (cached_descriptor witness_cache).

  Theorem guard_necessary :
    mutated_guard = true /\\
    guard witness_cache witness_state = false /\\
    ~ contextual_refinement mutated_specialized
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _load_attr_class_version_adapter(
    mutation_id: str, *, cache_kind: str
) -> tuple[str, str, str]:
    if cache_kind not in {
        "ClassImmutableMetaclass",
        "ClassWithMetaclassCheck",
    }:
        raise GuardAnalysisError(
            f"unknown LOAD_ATTR_CLASS cache kind: {cache_kind}"
        )

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrClass.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrClass.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_object : class_object :=
    {{| class_version := 8;
       metaclass_version := 11;
       class_generic_behavior := LookupClassDynamic 99 |}}.
  Definition witness_cache : Cache :=
    {{| cache_kind := {cache_kind};
       expected_class_version := 7;
       expected_meta_version := 11;
       cached_descriptor := 42 |}}.
  Definition witness_state : State :=
    {{| stack := [VClass witness_object]; ip := 0;
       exc := None; events := [] |}}.

  (** Removing only the class-version equality leaves the exact-class check
      and, for the versioned-metaclass variant, the metaclass-version check. *)
  Definition mutated_guard : bool :=
    metaclass_guard witness_cache witness_object.
  Definition mutated_specialized : Outcome :=
    finish_cached witness_state [] (cached_descriptor witness_cache).

  Theorem guard_necessary :
    mutated_guard = true /\\
    guard witness_cache witness_state = false /\\
    ~ contextual_refinement mutated_specialized
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _load_attr_class_owner_type_adapter(
    mutation_id: str,
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrClass.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrClass.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_cache : Cache :=
    {{| cache_kind := ClassImmutableMetaclass;
       expected_class_version := 7;
       expected_meta_version := 11;
       cached_descriptor := 42 |}}.
  Definition witness_state : State :=
    {{| stack := [VOther]; ip := 0; exc := None; events := [] |}}.

  (** Once [PyType_Check(owner)] is deleted, the following cache operations
      are outside their [PyTypeObject] physical precondition.  We expose that
      unchecked projection as an internal-invariant outcome rather than
      executing an invalid C cast. *)
  Definition mutated_guard : bool := true.
  Definition mutated_specialized : Outcome :=
    raise_without_pop witness_state EInternalInvariant.

  Theorem guard_necessary :
    mutated_guard = true /\\
    guard witness_cache witness_state = false /\\
    ~ contextual_refinement mutated_specialized
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _load_attr_module_adapter(
    mutation_id: str, *, removed: str
) -> tuple[str, str, str]:
    if removed == "routing":
        module_getattro = "false"
        dict_version = 7
        expected_version = 7
        entries = "[(1, Some 42)]"
        generic_behavior = "LookupUserGetattro 99"
        queried_name = 1
        mutated_guard = """match owner_dict object with
        | Some dict =>
            Nat.eqb (dict_keys_version dict)
              (expected_keys_version cache) &&
            indexed_present cache dict
        | None => false
        end"""
    elif removed == "keys-version":
        module_getattro = "true"
        dict_version = 8
        expected_version = 7
        entries = "[(1, Some 42); (2, Some 99)]"
        generic_behavior = "LookupModuleDict"
        queried_name = 2
        mutated_guard = (
            "owner_module_getattro object && indexed_present cache dict"
        )
    elif removed == "nonnull":
        module_getattro = "true"
        dict_version = 7
        expected_version = 7
        entries = "[(1, None)]"
        generic_behavior = "LookupModuleGetattr 99"
        queried_name = 1
        mutated_guard = """owner_module_getattro object &&
        Nat.eqb (dict_keys_version dict) (expected_keys_version cache)"""
    else:
        raise GuardAnalysisError(
            f"unknown LOAD_ATTR_MODULE guard removal: {removed}"
        )

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrModule.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrModule.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_dict : module_dict :=
    {{| dict_keys_version := {dict_version};
       dict_entries := {entries} |}}.
  Definition witness_owner : owner :=
    {{| owner_module_getattro := {module_getattro};
       owner_dict := Some witness_dict;
       owner_generic_behavior := {generic_behavior} |}}.
  Definition witness_cache : Cache :=
    {{| expected_keys_version := {expected_version}; cached_index := 0 |}}.
  Definition witness_state : State :=
    {{| stack := [VOwner witness_owner]; ip := 0; exc := None; events := [];
       queried_name := {queried_name} |}}.

  Definition indexed_present (cache : Cache) (dict : module_dict) : bool :=
    match indexed_result (cached_index cache) (dict_entries dict) with
    | Some _ => true
    | None => false
    end.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        match owner_dict object with
        | Some dict => {mutated_guard}
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest =>
          match owner_dict object with
          | Some dict =>
              match indexed_result (cached_index cache) (dict_entries dict) with
              | Some (_, result) => finish s rest result
              | None => raise_without_pop s EInternalInvariant
              end
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\\
    guard witness_cache witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _load_attr_with_hint_adapter(
    mutation_id: str, *, removed: str
) -> tuple[str, str, str]:
    dict_keys_unicode = "true"
    mutated_none_guard = "false"
    if removed == "version":
        owner_version = 8
        expected_version = 7
        entries = "[(1, Some 42)]"
        generic_behavior = "LookupDescriptor 99"
        queried_name = 1
        mutated_lookup = """hint_result (queried_name s)
              (cached_hint cache) entries"""
        mutated_guard = """Nat.ltb (cached_hint cache) (List.length entries) &&
        (owner_dict_keys_unicode object &&
         match mutated_lookup cache s object entries with
         | Some _ => true
         | None => false
         end)"""
    elif removed == "key-identity":
        owner_version = 7
        expected_version = 7
        entries = "[(2, Some 42); (1, Some 99)]"
        generic_behavior = "LookupInstanceDict"
        queried_name = 1
        mutated_lookup = """match nth_error entries (cached_hint cache) with
    | Some (_, Some result) => Some result
    | _ => None
    end"""
        mutated_guard = """Nat.eqb (owner_type_version object)
          (expected_type_version cache) &&
        (Nat.ltb (cached_hint cache) (List.length entries) &&
         (owner_dict_keys_unicode object &&
          match mutated_lookup cache s object entries with
          | Some _ => true
          | None => false
          end))"""
    elif removed == "nonnull":
        owner_version = 7
        expected_version = 7
        entries = "[(1, None)]"
        generic_behavior = "LookupUserCode 99"
        queried_name = 1
        mutated_lookup = """match nth_error entries (cached_hint cache) with
    | Some (_, Some result) => Some result
    | _ => None
    end"""
        mutated_guard = """Nat.eqb (owner_type_version object)
          (expected_type_version cache) &&
        (Nat.ltb (cached_hint cache) (List.length entries) &&
         (owner_dict_keys_unicode object &&
          match nth_error entries (cached_hint cache) with
          | Some (key, _) => Nat.eqb key (queried_name s)
          | None => false
          end))"""
    elif removed == "dict-null":
        owner_version = 7
        expected_version = 7
        entries = "[]"
        generic_behavior = "LookupUserCode 99"
        queried_name = 1
        mutated_lookup = """hint_result (queried_name s)
              (cached_hint cache) entries"""
        mutated_guard = "false"
        mutated_none_guard = """Nat.eqb (owner_type_version object)
          (expected_type_version cache)"""
    elif removed == "bounds":
        owner_version = 7
        expected_version = 7
        entries = "[]"
        generic_behavior = "LookupMissing"
        queried_name = 1
        mutated_lookup = """match nth_error entries (cached_hint cache) with
    | Some (key, Some result) =>
        if Nat.eqb key (queried_name s) then Some result else None
    | _ => Some 42
    end"""
        mutated_guard = """Nat.eqb (owner_type_version object)
          (expected_type_version cache) &&
        (owner_dict_keys_unicode object &&
         match mutated_lookup cache s object entries with
         | Some _ => true
         | None => false
         end)"""
    elif removed == "unicode-kind":
        owner_version = 7
        expected_version = 7
        entries = "[(1, Some 99)]"
        generic_behavior = "LookupInstanceDict"
        queried_name = 1
        dict_keys_unicode = "false"
        mutated_lookup = """if owner_dict_keys_unicode object then
      hint_result (queried_name s) (cached_hint cache) entries
    else Some 42"""
        mutated_guard = """Nat.eqb (owner_type_version object)
          (expected_type_version cache) &&
        (Nat.ltb (cached_hint cache) (List.length entries) &&
         match mutated_lookup cache s object entries with
         | Some _ => true
         | None => false
         end)"""
    else:
        raise GuardAnalysisError(
            f"unknown LOAD_ATTR_WITH_HINT guard removal: {removed}"
        )

    managed_dict = "None" if removed == "dict-null" else f"Some {entries}"

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrWithHint.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrWithHint.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_owner : owner :=
    {{| owner_type_version := {owner_version};
       owner_managed_dict := {managed_dict};
       owner_dict_keys_unicode := {dict_keys_unicode};
       owner_generic_behavior := {generic_behavior} |}}.
  Definition witness_cache : Cache :=
    {{| expected_type_version := {expected_version}; cached_hint := 0 |}}.
  Definition witness_state : State :=
    {{| stack := [VOwner witness_owner]; ip := 0; exc := None; events := [];
       queried_name := {queried_name} |}}.

  Definition mutated_lookup
      (cache : Cache) (s : State) (object : owner)
      (entries : list dict_entry) : option nat :=
    {mutated_lookup}.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        match owner_managed_dict object with
        | Some entries => {mutated_guard}
        | None => {mutated_none_guard}
        end
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest =>
          match owner_managed_dict object with
          | Some entries =>
              match mutated_lookup cache s object entries with
              | Some result => finish s rest result
              | None => raise_without_pop s EInternalInvariant
              end
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\\
    guard witness_cache witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _load_attr_method_adapter(
    mutation_id: str, *, cache_kind: str, removed: str
) -> tuple[str, str, str]:
    supported_kinds = {
        "MethodWithValues",
        "MethodNoDict",
        "MethodLazyDict",
        "NondescriptorWithValues",
        "NondescriptorNoDict",
    }
    if cache_kind not in supported_kinds:
        raise GuardAnalysisError(
            f"unknown LOAD_ATTR method cache kind: {cache_kind}"
        )

    if removed == "type-version":
        owner_version = 8
        expected_version = 7
        inline_valid = "true"
        owner_keys_version = 7
        expected_keys_version = 7
        dict_present_at = "fun _ => false"
        generic_behavior = "LookupDescriptor 99"
        mutated_guard = "profile_guard cache object"
    elif removed == "inline-valid":
        owner_version = 7
        expected_version = 7
        inline_valid = "false"
        owner_keys_version = 7
        expected_keys_version = 7
        dict_present_at = "fun _ => false"
        generic_behavior = "LookupInstance 99"
        mutated_guard = """Nat.eqb (owner_type_version object)
          (expected_type_version cache) &&
        Nat.eqb (owner_keys_version object) (expected_keys_version cache)"""
    elif removed == "keys-version":
        owner_version = 7
        expected_version = 7
        inline_valid = "true"
        owner_keys_version = 8
        expected_keys_version = 7
        dict_present_at = "fun _ => false"
        generic_behavior = "LookupInstance 99"
        mutated_guard = """Nat.eqb (owner_type_version object)
          (expected_type_version cache) && owner_inline_values_valid object"""
    elif removed == "dict-absence":
        owner_version = 7
        expected_version = 7
        inline_valid = "true"
        owner_keys_version = 7
        expected_keys_version = 7
        dict_present_at = "fun offset => Nat.eqb offset 3"
        generic_behavior = "LookupInstance 99"
        mutated_guard = """Nat.eqb (owner_type_version object)
          (expected_type_version cache)"""
    else:
        raise GuardAnalysisError(
            f"unknown LOAD_ATTR method guard removal: {removed}"
        )

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrMethod.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrMethod.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_owner : owner :=
    {{| owner_type_version := {owner_version};
       owner_inline_values_valid := {inline_valid};
       owner_keys_version := {owner_keys_version};
       owner_dict_present_at := {dict_present_at};
       owner_generic_behavior := {generic_behavior} |}}.
  Definition witness_cache : Cache :=
    {{| cache_kind := {cache_kind};
       expected_type_version := {expected_version};
       expected_keys_version := {expected_keys_version};
       cached_dict_offset := 3;
       cached_descriptor := 42 |}}.
  Definition witness_state : State :=
    {{| stack := [VOwner witness_owner]; ip := 0;
       exc := None; events := [] |}}.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ => {mutated_guard}
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest =>
          finish_cached (cache_kind cache) s object rest
            (trusted_cached_descriptor cache)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\\
    guard witness_cache witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_load_attr (cache_kind witness_cache) witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _load_attr_callable_adapter(
    mutation_id: str, *, call_kind: str, removed: str
) -> tuple[str, str, str]:
    if call_kind == "KProperty":
        generic_constructor = "LookupProperty"
        arity = 1
    elif call_kind == "KGetAttribute":
        generic_constructor = "LookupGetAttribute"
        arity = 2
    else:
        raise GuardAnalysisError(
            f"unknown LOAD_ATTR callable kind: {call_kind}"
        )

    cached_function_version = 7
    cached_function_arity = arity

    if removed == "type-version":
        owner_version = 8
        expected_version = 7
        generic_function = (
            f"{{| function_id := 99; function_version := 8; "
            f"function_arity := {arity}; function_result := 99 |}}"
        )
        owner_behavior = f"{generic_constructor} generic_function"
        pep_hooked = "false"
        stack_space = "true"
        mutated_guard = """negb (pep523_hooked s) &&
        (Nat.eqb (function_version (cached_function cache))
          (cached_func_version cache) && frame_stack_space s)"""
        fast_body = "trusted_callable_fast kind cache s rest object"
    elif removed == "stack-space":
        owner_version = 7
        expected_version = 7
        generic_function = "cached_function_value"
        owner_behavior = f"{generic_constructor} generic_function"
        pep_hooked = "false"
        stack_space = "false"
        mutated_guard = """Nat.eqb (owner_type_version object)
          (cached_type_version cache) &&
        (negb (pep523_hooked s) &&
         Nat.eqb (function_version (cached_function cache))
           (cached_func_version cache))"""
        fast_body = """if frame_stack_space s then
            trusted_callable_fast kind cache s rest object
          else raise_without_pop s EInternalInvariant"""
    elif removed == "pep523":
        owner_version = 7
        expected_version = 7
        generic_function = "cached_function_value"
        owner_behavior = f"{generic_constructor} generic_function"
        pep_hooked = "true"
        stack_space = "true"
        mutated_guard = """Nat.eqb (owner_type_version object)
          (cached_type_version cache) &&
        (Nat.eqb (function_version (cached_function cache))
           (cached_func_version cache) && frame_stack_space s)"""
        fast_body = "trusted_callable_fast kind cache s rest object"
    elif removed == "function-version":
        owner_version = 7
        expected_version = 7
        cached_function_version = 8
        cached_function_arity = 2 if arity == 1 else 1
        generic_function = "cached_function_value"
        owner_behavior = f"{generic_constructor} generic_function"
        pep_hooked = "false"
        stack_space = "true"
        mutated_guard = """Nat.eqb (owner_type_version object)
          (cached_type_version cache) &&
        (negb (pep523_hooked s) && frame_stack_space s)"""
        fast_body = "trusted_callable_fast kind cache s rest object"
    else:
        raise GuardAnalysisError(
            f"unknown LOAD_ATTR callable guard removal: {removed}"
        )

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrCallable.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition kind : call_kind := {call_kind}.
  Definition cached_function_value : py_function :=
    {{| function_id := 42; function_version := {cached_function_version};
       function_arity := {cached_function_arity}; function_result := 42 |}}.
  Definition generic_function : py_function := {generic_function}.
  Definition witness_owner : owner :=
    {{| owner_id := 5; owner_type_version := {owner_version};
       owner_lookup_behavior := {owner_behavior} |}}.
  Definition witness_cache : Cache :=
    {{| cached_type_version := {expected_version}; cached_func_version := 7;
       cached_function := cached_function_value |}}.
  Definition witness_state : State :=
    {{| stack := [VOwner witness_owner]; ip := 0; exc := None; events := [];
       pep523_hooked := {pep_hooked}; frame_stack_space := {stack_space};
       attribute_name := 3; property_code_flags_valid := true;
       property_kwonly_zero := true |}}.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ => {mutated_guard}
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest => {fast_body}
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\\
    guard_callable witness_cache witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _load_attr_property_code_shape_adapter(
    mutation_id: str, *, removed: str
) -> tuple[str, str, str]:
    """Refute one CPython 3.14 live property-code-shape guard removal.

    This is intentionally separate from [_load_attr_callable_adapter]: the
    3.14 property route has no function-version cache guard and instead
    checks live code flags, keyword-only arity, and positional arity before
    entering the frame.
    """

    owner_version = 7
    expected_version = 7
    pep_hooked = "false"
    code_flags_valid = "true"
    kwonly_zero = "true"
    stack_space = "true"
    cached_arity = 1
    owner_behavior = "LookupProperty cached_function_value"
    fast_body = (
        "trusted_property_code_shape_fast cache s rest object"
    )

    type_guard = """Nat.eqb (owner_type_version object)
          (property_cached_type_version cache)"""
    pep_guard = "negb (pep523_hooked s)"
    flags_guard = "property_code_flags_valid s"
    kwonly_guard = "property_kwonly_zero s"
    arity_guard = (
        "property_frame_shape (property_cached_function cache)"
    )
    stack_guard = "frame_stack_space s"

    guards = [
        ("type-version", type_guard),
        ("pep523", pep_guard),
        ("code-flags", flags_guard),
        ("kwonly-arity", kwonly_guard),
        ("positional-arity", arity_guard),
        ("stack-space", stack_guard),
    ]

    if removed == "type-version":
        owner_version = 8
        owner_behavior = "LookupProperty generic_function"
    elif removed == "pep523":
        pep_hooked = "true"
    elif removed == "code-flags":
        code_flags_valid = "false"
        fast_body = """if property_code_flags_valid s then
            trusted_property_code_shape_fast cache s rest object
          else raise_without_pop s EInternalInvariant"""
    elif removed == "kwonly-arity":
        kwonly_zero = "false"
        fast_body = """if property_kwonly_zero s then
            trusted_property_code_shape_fast cache s rest object
          else raise_without_pop s EInternalInvariant"""
    elif removed == "positional-arity":
        cached_arity = 2
        fast_body = """if property_frame_shape
              (property_cached_function cache) then
            trusted_property_code_shape_fast cache s rest object
          else raise_without_pop s EInternalInvariant"""
    elif removed == "stack-space":
        stack_space = "false"
        fast_body = """if frame_stack_space s then
            trusted_property_code_shape_fast cache s rest object
          else raise_without_pop s EInternalInvariant"""
    else:
        raise GuardAnalysisError(
            "unknown LOAD_ATTR property code-shape guard removal: "
            f"{removed}"
        )

    remaining_guards = [guard for role, guard in guards if role != removed]
    mutated_guard = remaining_guards[-1]
    for guard in reversed(remaining_guards[:-1]):
        mutated_guard = f"{guard} &&\n        ({mutated_guard})"

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrCallable.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition cached_function_value : py_function :=
    {{| function_id := 42; function_version := 7;
       function_arity := {cached_arity}; function_result := 42 |}}.
  Definition generic_function : py_function :=
    {{| function_id := 99; function_version := 8;
       function_arity := 1; function_result := 99 |}}.
  Definition witness_owner : owner :=
    {{| owner_id := 5; owner_type_version := {owner_version};
       owner_lookup_behavior := {owner_behavior} |}}.
  Definition witness_cache : PropertyCodeShapeCache :=
    {{| property_cached_type_version := {expected_version};
       property_cached_function := cached_function_value |}}.
  Definition witness_state : State :=
    {{| stack := [VOwner witness_owner]; ip := 0; exc := None; events := [];
       pep523_hooked := {pep_hooked}; frame_stack_space := {stack_space};
       attribute_name := 3;
       property_code_flags_valid := {code_flags_valid};
       property_kwonly_zero := {kwonly_zero} |}}.

  Definition mutated_guard
      (cache : PropertyCodeShapeCache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ => {mutated_guard}
    | _ => false
    end.

  Definition mutated_specialized
      (cache : PropertyCodeShapeCache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest => {fast_body}
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\\
    guard_property_code_shape witness_cache witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _load_attr_instance_adapter(
    mutation_id: str, *, removed: str
) -> tuple[str, str, str]:
    if removed == "version":
        mutated_guard = """owner_inline_values_valid object &&
        slot_present (owner_slot object (cached_offset cache))"""
        owner_version = 8
        expected_version = 7
        inline_valid = "true"
        slot_result = "Some 11"
        generic_behavior = "LookupDescriptor 29"
    elif removed == "inline-valid":
        mutated_guard = """Nat.eqb (owner_type_version object)
          (expected_type_version cache) &&
        slot_present (owner_slot object (cached_offset cache))"""
        owner_version = 7
        expected_version = 7
        inline_valid = "false"
        slot_result = "Some 11"
        generic_behavior = "LookupDescriptor 29"
    elif removed == "nonnull":
        mutated_guard = """Nat.eqb (owner_type_version object)
          (expected_type_version cache) &&
        owner_inline_values_valid object"""
        owner_version = 7
        expected_version = 7
        inline_valid = "true"
        slot_result = "None"
        generic_behavior = "LookupMissing"
    else:
        raise GuardAnalysisError(
            f"unknown LOAD_ATTR_INSTANCE_VALUE guard removal: {removed}"
        )

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrInstanceValue.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttr.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_owner : owner :=
    {{| owner_type_version := {owner_version};
       owner_inline_values_valid := {inline_valid};
       owner_slot := fun offset =>
         if Nat.eqb offset 3 then {slot_result} else None;
       owner_generic_behavior := {generic_behavior} |}}.
  Definition witness_cache : Cache :=
    {{| expected_type_version := {expected_version}; cached_offset := 3 |}}.
  Definition witness_state : State :=
    {{| stack := [VOwner witness_owner]; ip := 0;
       exc := None; events := [] |}}.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        {mutated_guard}
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest =>
          match trusted_load_instance_value cache object with
          | Some result => finish s rest result
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\\
    guard_load_attr witness_cache witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _load_attr_slot_adapter(
    mutation_id: str, *, removed: str
) -> tuple[str, str, str]:
    if removed == "version":
        mutated_guard = (
            "present (owner_memory object (cached_offset cache))"
        )
        owner_version = 8
        expected_version = 7
        memory_result = "Some 11"
        generic_behavior = "LookupDescriptor 29"
    elif removed == "nonnull":
        mutated_guard = """Nat.eqb (owner_type_version object)
          (expected_type_version cache)"""
        owner_version = 7
        expected_version = 7
        memory_result = "None"
        generic_behavior = "LookupMissing"
    else:
        raise GuardAnalysisError(
            f"unknown LOAD_ATTR_SLOT guard removal: {removed}"
        )

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrSlot.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrSlot.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_owner : owner :=
    {{| owner_type_version := {owner_version};
       owner_memory := fun offset =>
         if Nat.eqb offset 3 then {memory_result} else None;
       owner_generic_behavior := {generic_behavior} |}}.
  Definition witness_cache : Cache :=
    {{| expected_type_version := {expected_version}; cached_offset := 3 |}}.
  Definition witness_state : State :=
    {{| stack := [VOwner witness_owner]; ip := 0;
       exc := None; events := [] |}}.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ => {mutated_guard}
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest =>
          match trusted_slot_read cache object with
          | Some result => finish s rest result
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\\
    guard witness_cache witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _call_frame_adapter(
    mutation_id: str, *, variant: str, removed: str
) -> tuple[str, str, str]:
    variants = {
        "direct-exact": {
            "bound": False,
            "exact": True,
            "guard": "guard_call_py_exact_args",
            "roles": {
                "pep523",
                "callable-shape",
                "function-version",
                "arity",
                "stack-space",
                "recursion",
            },
        },
        "bound-exact": {
            "bound": True,
            "exact": True,
            "guard": "guard_call_bound_method_exact_args",
            "roles": {
                "pep523",
                "self-null",
                "method-shape",
                "method-function-shape",
                "function-version",
                "arity",
                "stack-space",
                "recursion",
            },
        },
        "direct-general": {
            "bound": False,
            "exact": False,
            "guard": "guard_call_py_general",
            "roles": {
                "pep523",
                "callable-shape",
                "function-version",
                "recursion",
            },
        },
        "bound-general": {
            "bound": True,
            "exact": False,
            "guard": "guard_call_bound_method_general",
            "roles": {
                "pep523",
                "self-null",
                "method-shape",
                "method-function-shape",
                "function-version",
                "recursion",
            },
        },
    }
    if variant not in variants:
        raise GuardAnalysisError(f"unknown CALL frame variant: {variant}")
    config = variants[variant]
    if removed not in config["roles"]:
        raise GuardAnalysisError(
            f"unsupported {variant} CALL frame guard removal: {removed}"
        )

    bound = bool(config["bound"])
    exact = bool(config["exact"])
    original_guard = str(config["guard"])
    function_exact = "false" if removed == "method-function-shape" else "true"
    function_version = 8 if removed == "function-version" else 7
    cached_version = 7
    expected_arity = 2 if bound else 1
    function_arity = expected_arity + 1 if removed == "arity" else expected_arity
    frame_result = 20 if removed == "function-version" else 10
    pep523_hooked = "true" if removed == "pep523" else "false"
    frame_stack_space = "false" if removed == "stack-space" else "true"
    recursion_remaining = 0 if removed == "recursion" else 2
    witness_self = "VArgument 88" if removed == "self-null" else "VNull"
    if removed in {"callable-shape", "method-shape"}:
        witness_callable = "VOther 99"
    elif bound:
        witness_callable = "VExactBoundMethod witness_function 23"
    else:
        witness_callable = "VExactFunction witness_function"

    def retained(role: str, expression: str) -> str:
        return "true" if removed == role else expression

    pep_condition = retained("pep523", "negb (pep523_hooked s)")
    version_condition = retained(
        "function-version",
        "Nat.eqb (function_version function) (cached_function_version s)",
    )
    recursion_condition = retained(
        "recursion", "Nat.ltb 1 (recursion_remaining s)"
    )

    if bound:
        raw_projection = '''
  Definition raw_callable_projection (callable : value)
      : option (py_function * nat) :=
    match callable with
    | VExactBoundMethod function receiver_payload =>
        Some (function, receiver_payload)
    | VOther 99 => Some (witness_function, 23)
    | _ => None
    end.
'''
        conditions = [
            retained("self-null", "is_null (view_self view)"),
            pep_condition,
            retained("method-function-shape", "function_exact function"),
            version_condition,
        ]
        if exact:
            conditions.extend(
                [
                    retained(
                        "arity",
                        "Nat.eqb (function_arity function) (oparg s + 1)",
                    ),
                    retained("stack-space", "frame_stack_space s"),
                ]
            )
        conditions.append(recursion_condition)
        condition = " &&\n              ".join(f"({item})" for item in conditions)
        mutated_guard = f'''match decode_call s with
    | Some view =>
        match raw_callable_projection (view_callable view) with
        | Some (function, _) =>
            {condition}
        | None => false
        end
    | None => false
    end'''
        frame_call = (
            "trusted_exact_args_frame"
            if exact
            else "trusted_general_frame"
        )
        physical_conditions = [
            "function_exact function",
        ]
        if exact:
            physical_conditions.extend(
                [
                    "Nat.eqb (function_arity function) (oparg s + 1)",
                    "frame_stack_space s",
                ]
            )
        physical_condition = " && ".join(
            f"({item})" for item in physical_conditions
        )
        fast_projection = f'''match decode_call s with
    | Some view =>
        match view_self view, view_callable view with
        | VNull, VExactBoundMethod function receiver_payload =>
            if {physical_condition} then
              {frame_call} s
                (expand_bound_method_view view function receiver_payload)
                function
            else raise_without_pop s EInternalInvariant
        | _, _ => raise_without_pop s EInternalInvariant
        end
    | None => raise_without_pop s EInternalInvariant
    end'''
    else:
        raw_projection = '''
  Definition raw_callable_projection (callable : value)
      : option py_function :=
    match callable with
    | VExactFunction function => Some function
    | VOther 99 => Some witness_function
    | _ => None
    end.
'''
        conditions = [pep_condition, version_condition]
        if exact:
            conditions.extend(
                [
                    retained(
                        "arity",
                        "Nat.eqb (function_arity function)\n"
                        "                  (oparg s + has_self (view_self view))",
                    ),
                    retained("stack-space", "frame_stack_space s"),
                ]
            )
        conditions.append(recursion_condition)
        condition = " &&\n              ".join(f"({item})" for item in conditions)
        mutated_guard = f'''match decode_call s with
    | Some view =>
        match raw_callable_projection (view_callable view) with
        | Some function =>
            {condition}
        | None => false
        end
    | None => false
    end'''
        frame_call = (
            "trusted_exact_args_frame"
            if exact
            else "trusted_general_frame"
        )
        if exact:
            physical_condition = (
                "(Nat.eqb (function_arity function)\n"
                "               (oparg s + has_self (view_self view))) &&\n"
                "             (frame_stack_space s)"
            )
            projected_result = f'''if {physical_condition} then
              {frame_call} s view function
            else raise_without_pop s EInternalInvariant'''
        else:
            projected_result = f"{frame_call} s view function"
        fast_projection = f'''match decode_call s with
    | Some view =>
        match view_callable view with
        | VExactFunction function =>
            {projected_result}
        | _ => raise_without_pop s EInternalInvariant
        end
    | None => raise_without_pop s EInternalInvariant
    end'''

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import CallPyExactArgs.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonCallPyExactArgs.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Definition witness_function : py_function :=
    {{| function_id := 17;
       function_exact := {function_exact};
       function_version := {function_version};
       function_arity := {function_arity};
       function_generic_completion := CallReturned 10;
       function_frame_completion := CallReturned {frame_result};
       function_default_vectorcall := true |}}.

  Definition witness_state : State :=
    {{| stack := [VArgument 5; {witness_self}; {witness_callable}];
       ip := 3;
       exc := None;
       events := [];
       oparg := 1;
       cached_function_version := {cached_version};
       pep523_hooked := {pep523_hooked};
       frame_stack_space := {frame_stack_space};
       recursion_remaining := {recursion_remaining} |}}.

  Definition is_null (value : value) : bool :=
    match value with VNull => true | _ => false end.
{raw_projection}

  Definition mutated_guard (s : State) : bool :=
    {mutated_guard}.

  Definition fast_projection (s : State) : Outcome :=
    {fast_projection}.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      fast_projection s
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    {original_guard} witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_call witness_state).
  Proof.
    split; [reflexivity|]. split; [reflexivity|]. discriminate.
  Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _call_method_descriptor_adapter(
    mutation_id: str, *, variant: str, removed: str
) -> tuple[str, str, str]:
    variants = {
        "descriptor-fastcall": {
            "kind": "MethodDescriptorFast",
            "convention": "DescriptorFastcall",
            "default_stack": "[VOther 8; VNull; VOther 7]",
            "default_oparg": 1,
            "bad_arity_stack": "[VNull; VOther 7]",
            "bad_arity_oparg": 0,
            "roles": {
                "descriptor-shape",
                "convention",
                "arity",
                "receiver-subtype",
            },
        },
        "descriptor-fastcall-keywords": {
            "kind": "MethodDescriptorFastWithKeywords",
            "convention": "DescriptorFastcallKeywords",
            "default_stack": "[VOther 8; VNull; VOther 7]",
            "default_oparg": 1,
            "bad_arity_stack": "[VNull; VOther 7]",
            "bad_arity_oparg": 0,
            "roles": {
                "descriptor-shape",
                "convention",
                "arity",
                "receiver-subtype",
            },
        },
        "descriptor-noargs": {
            "kind": "MethodDescriptorNoArgs",
            "convention": "DescriptorNoArgs",
            "default_stack": "[VOther 8; VNull; VOther 7]",
            "default_oparg": 1,
            "bad_arity_stack": (
                "[VOther 8; VArgument 9; VNull; VOther 7]"
            ),
            "bad_arity_oparg": 2,
            "roles": {
                "descriptor-shape",
                "convention",
                "arity",
                "receiver-subtype",
                "recursion",
            },
        },
        "descriptor-one-arg": {
            "kind": "MethodDescriptorO",
            "convention": "DescriptorOneArg",
            "default_stack": (
                "[VOther 8; VArgument 9; VNull; VOther 7]"
            ),
            "default_oparg": 2,
            "bad_arity_stack": "[VOther 8; VNull; VOther 7]",
            "bad_arity_oparg": 1,
            "roles": {
                "descriptor-shape",
                "convention",
                "arity",
                "receiver-subtype",
                "recursion",
            },
        },
    }
    if variant not in variants:
        raise GuardAnalysisError(
            f"unknown method-descriptor CALL variant: {variant}"
        )
    config = variants[variant]
    if removed not in config["roles"]:
        raise GuardAnalysisError(
            f"unsupported {variant} method-descriptor guard removal: {removed}"
        )

    module = f"GuardMutation_{mutation_id[:20]}"
    if removed == "receiver-subtype":
        theorem = f"{module}.safe_relaxation"
        source = f'''From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Open Scope string_scope.

Module {module}.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem safe_relaxation : forall input,
    method_descriptor_direct_contract input ->
    descriptor_receiver_subtype_guard {config["kind"]} input = true ->
    contextual_refinement
      (specialized_method_descriptor_receiver_subtype
        {config["kind"]} input)
      (generic_method_descriptor_call input).
  Proof. exact (descriptor_receiver_subtype_refinement {config["kind"]}). Qed.
End {module}.

Print Assumptions {theorem}.
'''
        return module, theorem, source

    theorem = f"{module}.guard_necessary"
    stack = (
        str(config["bad_arity_stack"])
        if removed == "arity"
        else str(config["default_stack"])
    )
    oparg = (
        int(config["bad_arity_oparg"])
        if removed == "arity"
        else int(config["default_oparg"])
    )
    exact = "false" if removed == "descriptor-shape" else "true"
    convention = (
        "DescriptorOther" if removed == "convention" else config["convention"]
    )
    recursion_ok = "false" if removed == "recursion" else "true"

    def retained(role: str, expression: str) -> str:
        return "true" if removed == role else expression

    conditions = [
        "Nat.eqb callable_tag (descriptor_callable_tag input)",
        retained("descriptor-shape", "descriptor_exact_type input"),
        retained(
            "convention",
            "descriptor_convention_eqb (descriptor_convention input)\n"
            "                (expected_descriptor_convention "
            f"{config['kind']})",
        ),
        retained(
            "arity",
            f"descriptor_arity_guard {config['kind']}\n"
            "                (oparg (descriptor_machine_state input) +\n"
            "                 has_self (view_self view))",
        ),
        "Nat.eqb receiver_tag (descriptor_receiver_tag input)",
        "descriptor_receiver_exact_type input",
        (
            f"if descriptor_requires_recursion_guard {config['kind']} then\n"
            f"                 {retained('recursion', 'descriptor_recursion_ok input')}\n"
            "               else true"
        ),
    ]
    condition = " &&\n              ".join(f"({item})" for item in conditions)
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Definition witness_machine_state : State :=
    {{| stack := {stack};
       ip := 3;
       exc := None;
       events := [];
       oparg := {oparg};
       cached_function_version := 0;
       pep523_hooked := false;
       frame_stack_space := true;
       recursion_remaining := 2 |}}.

  Definition witness : MethodDescriptorState :=
    {{| descriptor_non_py_state :=
         {{| machine_state := witness_machine_state;
            generic_vectorcall_completion := CallReturned 10;
            raw_vectorcall_completion := CallReturned 10;
            periodic_exception := None |}};
       descriptor_callable_tag := 7;
       descriptor_exact_type := {exact};
       descriptor_convention := {convention};
       descriptor_receiver_tag := 8;
       descriptor_receiver_exact_type := true;
       descriptor_receiver_compatible_type := true;
       descriptor_recursion_ok := {recursion_ok};
       descriptor_direct_completion := CallReturned 20 |}}.

  Definition raw_receiver_tag
      (input : MethodDescriptorState) (view : call_view) : option nat :=
    match effective_arguments view with
    | VOther receiver_tag :: _ => Some receiver_tag
    | [] => Some (descriptor_receiver_tag input)
    | _ => None
    end.

  Definition mutated_guard (input : MethodDescriptorState) : bool :=
    match decode_call (descriptor_machine_state input) with
    | Some view =>
        match view_callable view, raw_receiver_tag input view with
        | VOther callable_tag, Some receiver_tag =>
            {condition}
        | _, _ => false
        end
    | None => false
    end.

  Definition mutated_fast (input : MethodDescriptorState) : Outcome :=
    match decode_call (descriptor_machine_state input) with
    | Some view =>
        match effective_arguments view with
        | _ :: _ =>
            apply_periodic
              (periodic_exception (descriptor_non_py_state input))
              (complete_external_call (descriptor_machine_state input) view
                (descriptor_direct_completion input))
        | [] =>
            raise_without_pop
              (descriptor_machine_state input) EInternalInvariant
        end
    | None =>
        raise_without_pop (descriptor_machine_state input) EInternalInvariant
    end.

  Definition mutated_specialized (input : MethodDescriptorState) : Outcome :=
    if mutated_guard input then mutated_fast input
    else Deoptimized (descriptor_machine_state input).

  Theorem guard_necessary :
    mutated_guard witness = true /\\
    descriptor_guard {config["kind"]} witness = false /\\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_method_descriptor_call witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _call_one_arg_adapter(
    mutation_id: str, *, kind: str, removed: str
) -> tuple[str, str, str]:
    configs = {
        "str": ("CallStrOne", 2),
        "tuple": ("CallTupleOne", 3),
        "type": ("CallTypeOne", 1),
    }
    if kind not in configs:
        raise GuardAnalysisError(f"unknown one-arg builtin class: {kind}")
    if removed not in {"self-null", "callable-identity"}:
        raise GuardAnalysisError(
            f"unsupported one-arg builtin guard removal: {removed}"
        )
    one_arg_kind, expected_tag = configs[kind]
    callable_tag = 99 if removed == "callable-identity" else expected_tag
    self_value = "VArgument 6" if removed == "self-null" else "VNull"
    generic_completion = (
        "CallRaised ETypeError"
        if removed == "self-null"
        else "CallReturned 10"
    )
    retained_condition = (
        f"Nat.eqb tag {expected_tag}"
        if removed == "self-null"
        else "match view_self view with VNull => true | _ => false end"
    )

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallOneArg.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallOneArg.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Definition witness_machine_state : State :=
    {{| stack := [VArgument 5; {self_value}; VOther {callable_tag}];
       ip := 3;
       exc := None;
       events := [];
       oparg := 1;
       cached_function_version := 0;
       pep523_hooked := false;
       frame_stack_space := true;
       recursion_remaining := 2 |}}.

  Definition witness : OneArgState :=
    {{| one_arg_non_py_state :=
         {{| machine_state := witness_machine_state;
            generic_vectorcall_completion := {generic_completion};
            raw_vectorcall_completion := {generic_completion};
            periodic_exception := None |}};
       one_arg_direct_completion := CallReturned 20 |}}.

  Definition mutated_guard (input : OneArgState) : bool :=
    match decode_call (one_arg_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther tag => {retained_condition}
        | _ => false
        end
    | None => false
    end.

  Definition mutated_specialized (input : OneArgState) : Outcome :=
    if mutated_guard input then
      match decode_call (one_arg_machine_state input) with
      | Some view => complete_one_arg_direct {one_arg_kind} input view
      | None => raise_without_pop
          (one_arg_machine_state input) EInternalInvariant
      end
    else Deoptimized (one_arg_machine_state input).

  Theorem guard_necessary :
    mutated_guard witness = true /\\
    guard_one_arg {one_arg_kind} witness = false /\\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_one_arg_call witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _call_fixed_purpose_adapter(
    mutation_id: str, *, variant: str, removed: str
) -> tuple[str, str, str]:
    if variant == "builtin-o" and removed == "exactness-equivalence":
        module = f"GuardMutation_{mutation_id[:20]}"
        theorem = f"{module}.guard_equivalent"
        source = f'''From Stdlib Require Import String Bool.

Open Scope string_scope.

Module {module}.
  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition source_contract_id : string :=
    "cpython.guard-domain.PyCFunction_Type.METH_O.632721a7.v1".

  Inductive CandidateCFunctionType : Type :=
  | ExactPyCFunction
  | PyCMethodSubtype.

  Inductive CallingConvention : Type :=
  | MethO
  | MethMethodFastKeywords.

  (** Logical image of the reviewed constructor/type-layout contract.  The
      sole source-reachable proper subtype uses [METH_METHOD | METH_FASTCALL |
      METH_KEYWORDS], so it cannot inhabit the retained [METH_O] region. *)
  Definition source_admissible
      (candidate : CandidateCFunctionType)
      (convention : CallingConvention) : Prop :=
    match candidate, convention with
    | ExactPyCFunction, _ => True
    | PyCMethodSubtype, MethMethodFastKeywords => True
    | PyCMethodSubtype, MethO => False
    end.

  Definition exact_guard (candidate : CandidateCFunctionType) : bool :=
    match candidate with
    | ExactPyCFunction => true
    | PyCMethodSubtype => false
    end.

  Definition compatible_guard (_ : CandidateCFunctionType) : bool := true.

  Definition meth_o_guard (convention : CallingConvention) : bool :=
    match convention with MethO => true | _ => false end.

  Definition original_guard candidate convention :=
    exact_guard candidate && meth_o_guard convention.

  Definition relaxed_guard candidate convention :=
    compatible_guard candidate && meth_o_guard convention.

  Theorem guard_equivalent : forall candidate convention,
    source_admissible candidate convention ->
    original_guard candidate convention = relaxed_guard candidate convention.
  Proof.
    intros [] [] Hadmissible; try reflexivity; contradiction.
  Qed.
End {module}.

Print Assumptions {theorem}.
'''
        return module, theorem, source

    supported = {
        ("builtin-o", "convention"),
        ("builtin-o", "arity"),
        ("builtin-o", "recursion"),
        ("len", "self-null"),
        ("len", "callable-identity"),
    }
    if (variant, removed) not in supported:
        raise GuardAnalysisError(
            f"unsupported fixed-purpose one-arg guard removal: "
            f"{(variant, removed)}"
        )

    if variant == "builtin-o":
        kind = "CallBuiltinO"
        stack = (
            "[VArgument 6; VArgument 5; VNull; VOther 7]"
            if removed == "arity"
            else "[VArgument 5; VNull; VOther 7]"
        )
        oparg = 2 if removed == "arity" else 1
        exact = "true"
        meth_o = "false" if removed == "convention" else "true"
        recursion = "false" if removed == "recursion" else "true"
        generic_completion = {
            "arity": "CallRaised ETypeError",
            "recursion": "CallRaised ERecursionError",
        }.get(removed, "CallReturned 10")
        exact_condition = "fixed_exact_cfunction input"
        meth_condition = (
            "true" if removed == "convention" else "fixed_meth_o input"
        )
        arity_condition = (
            "true"
            if removed == "arity"
            else "Nat.eqb (oparg (fixed_machine_state input) + "
            "has_self (view_self view)) 1"
        )
        recursion_condition = (
            "true"
            if removed == "recursion"
            else "fixed_recursion_ok input"
        )
        mutated_guard = f'''match decode_call (fixed_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther tag =>
            Nat.eqb tag (fixed_callable_tag input) &&
            ({exact_condition} &&
             ({meth_condition} &&
              ({arity_condition} && {recursion_condition})))
        | _ => false
        end
    | None => false
    end'''
        decoded = "decode_call (fixed_machine_state input)"
    else:
        kind = "CallLen"
        stack = (
            "[VArgument 5; VArgument 6; VOther 7]"
            if removed == "self-null"
            else "[VArgument 5; VNull; VOther 99]"
        )
        oparg = 1
        exact = "true"
        meth_o = "true"
        recursion = "true"
        generic_completion = (
            "CallRaised ETypeError"
            if removed == "self-null"
            else "CallReturned 10"
        )
        null_condition = (
            "true"
            if removed == "self-null"
            else "match view_self view with VNull => true | _ => false end"
        )
        identity_condition = (
            "true"
            if removed == "callable-identity"
            else "Nat.eqb tag (fixed_callable_tag input)"
        )
        mutated_guard = f'''match decode_physical_one_arg
      (fixed_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther tag => ({null_condition}) && ({identity_condition})
        | _ => false
        end
    | None => false
    end'''
        decoded = "decode_physical_one_arg (fixed_machine_state input)"

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallFixedPurpose.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallFixedPurpose.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Definition witness_machine_state : State :=
    {{| stack := {stack};
       ip := 3; exc := None; events := []; oparg := {oparg};
       cached_function_version := 0; pep523_hooked := false;
       frame_stack_space := true; recursion_remaining := 2 |}}.

  Definition witness : FixedPurposeState :=
    {{| fixed_non_py_state :=
         {{| machine_state := witness_machine_state;
            generic_vectorcall_completion := {generic_completion};
            raw_vectorcall_completion := {generic_completion};
            periodic_exception := None |}};
       fixed_callable_tag := 7;
       fixed_exact_cfunction := {exact};
       fixed_meth_o := {meth_o};
       fixed_cfunction_nonnull := true;
       fixed_recursion_ok := {recursion};
       fixed_direct_completion := CallReturned 20;
       fixed_len_cache_adequate := true;
       fixed_len_generic_recursion_entry := true;
       fixed_len_result_validation_preserves := true |}}.

  Definition mutated_guard (input : FixedPurposeState) : bool :=
    {mutated_guard}.

  Definition mutated_specialized (input : FixedPurposeState) : Outcome :=
    if mutated_guard input then
      match {decoded} with
      | Some view => complete_fixed_direct {kind} input view
      | None => raise_without_pop
          (fixed_machine_state input) EInternalInvariant
      end
    else Deoptimized (fixed_machine_state input).

  Theorem guard_necessary :
    mutated_guard witness = true /\\
    guard_fixed_purpose {kind} witness = false /\\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_fixed_call witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _call_alloc_init_adapter(
    mutation_id: str, *, protocol: str, removed: str
) -> tuple[str, str, str]:
    components = {
        "pep523": ("GuardPep523", "pep523_guard_necessary"),
        "self-null": ("GuardSelfNull", "self_null_guard_necessary"),
        "callable-type": (
            "GuardCallableType",
            "callable_type_guard_necessary",
        ),
        "type-version": (
            "GuardTypeVersion",
            "type_version_guard_necessary",
        ),
        "recursion": ("GuardRecursion", "recursion_guard_necessary"),
        "stack-space": (
            "GuardStackSpace",
            "stack_space_guard_necessary",
        ),
    }
    try:
        component, base_theorem = components[removed]
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown alloc/init guard removal: {removed}"
        ) from error
    if protocol not in {"direct", "consuming"}:
        raise GuardAnalysisError(
            f"unknown alloc/init guard protocol: {protocol}"
        )
    if protocol == "consuming" and removed == "recursion":
        raise GuardAnalysisError(
            "consuming alloc/init protocol has no recursion guard"
        )
    if protocol == "direct":
        statement = f"direct_guard_necessary {component}"
    else:
        statement = f"consuming_guard_necessary {component}"
        base_theorem += "_consuming"

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module {module}.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem guard_necessary : {statement}.
  Proof. exact {base_theorem}. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _call_recursion_threshold_adapter(
    mutation_id: str, *, required_frames: int, safe: bool
) -> tuple[str, str, str]:
    if required_frames not in {1, 2}:
        raise GuardAnalysisError(
            f"unknown recursion transfer depth: {required_frames}"
        )
    if safe != (required_frames == 1):
        raise GuardAnalysisError(
            "recursion threshold conclusion/depth mismatch"
        )
    module = f"GuardMutation_{mutation_id[:20]}"
    if safe:
        theorem = f"{module}.safe_relaxation"
        source = f'''From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module {module}.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition required_frame_transfers : nat := 1.

  Theorem safe_relaxation :
    forall remaining,
      relaxed_guard remaining = true ->
      contextual_refinement
        (specialized_transfer required_frame_transfers remaining)
        (generic_transfer required_frame_transfers remaining).
  Proof. exact one_frame_relaxed_refinement. Qed.

  Theorem relaxation_strictly_extends_original_guard :
    relaxed_guard 1 = true /\\ original_guard 1 = false.
  Proof. exact CPythonCallRecursionThreshold.relaxation_strictly_extends_original_guard. Qed.
End {module}.

Print Assumptions {theorem}.
Print Assumptions
  {module}.relaxation_strictly_extends_original_guard.
'''
    else:
        theorem = f"{module}.guard_necessary"
        source = f'''From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module {module}.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition required_frame_transfers : nat := 2.

  Theorem guard_necessary :
    relaxed_guard 1 = true /\\
    original_guard 1 = false /\\
    ~ contextual_refinement
        (specialized_transfer required_frame_transfers 1)
        (generic_transfer required_frame_transfers 1).
  Proof. exact two_frame_relaxation_refuted. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _call_builtin_fast_guard_adapter(
    mutation_id: str, *, keyword: bool, equivalent: bool
) -> tuple[str, str, str]:
    slug = "METH_FASTCALL_KEYWORDS" if keyword else "METH_FASTCALL"
    if equivalent:
        module = f"GuardMutation_{mutation_id[:20]}"
        theorem = f"{module}.guard_equivalent"
        source = f'''From Stdlib Require Import String Bool.

Open Scope string_scope.

Module {module}.
  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition source_contract_id : string :=
    "cpython.guard-domain.PyCFunction_Type.{slug}.632721a7.v1".

  Inductive CandidateCFunctionType : Type :=
  | ExactPyCFunction
  | PyCMethodSubtype.

  Inductive CandidateConvention : Type :=
  | RetainedConvention
  | MethMethodFastKeywords
  | OtherConvention.

  Definition source_admissible
      (candidate : CandidateCFunctionType)
      (convention : CandidateConvention) : Prop :=
    match candidate, convention with
    | ExactPyCFunction, _ => True
    | PyCMethodSubtype, MethMethodFastKeywords => True
    | PyCMethodSubtype, _ => False
    end.

  Definition exact_guard (candidate : CandidateCFunctionType) : bool :=
    match candidate with ExactPyCFunction => true | _ => false end.
  Definition compatible_guard (_ : CandidateCFunctionType) : bool := true.
  Definition convention_guard (convention : CandidateConvention) : bool :=
    match convention with RetainedConvention => true | _ => false end.
  Definition original_guard candidate convention :=
    exact_guard candidate && convention_guard convention.
  Definition relaxed_guard candidate convention :=
    compatible_guard candidate && convention_guard convention.

  Theorem guard_equivalent : forall candidate convention,
    source_admissible candidate convention ->
    original_guard candidate convention = relaxed_guard candidate convention.
  Proof. intros [] [] Hadmissible; try reflexivity; contradiction. Qed.
End {module}.

Print Assumptions {theorem}.
'''
        return module, theorem, source

    kind = "BuiltinFastWithKeywords" if keyword else "BuiltinFast"
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallBuiltinFast.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallBuiltinFast.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_machine_state : State :=
    {{| stack := [VArgument 5; VNull; VOther 7];
       ip := 3; exc := None; events := []; oparg := 1;
       cached_function_version := 0; pep523_hooked := false;
       frame_stack_space := true; recursion_remaining := 2 |}}.
  Definition witness : BuiltinState :=
    {{| builtin_non_py_state :=
         {{| machine_state := witness_machine_state;
            generic_vectorcall_completion := CallReturned 10;
            raw_vectorcall_completion := CallReturned 10;
            periodic_exception := None |}};
       builtin_callable_tag := 7;
       builtin_exact_cfunction := true;
       builtin_convention := MethOther;
       builtin_native_completion := fun convention =>
         match convention with
         | MethOther => CallReturned 10
         | _ => CallReturned 20
         end;
       builtin_generic_recursion_entry := true;
       builtin_result_validation_preserves := true |}}.

  Definition mutated_guard (input : BuiltinState) : bool :=
    match decode_call (builtin_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther tag =>
            Nat.eqb tag (builtin_callable_tag input) &&
            builtin_exact_cfunction input
        | _ => false
        end
    | None => false
    end.

  Definition mutated_specialized (input : BuiltinState) : Outcome :=
    if mutated_guard input then
      match decode_call (builtin_machine_state input) with
      | Some view =>
          apply_periodic
            (periodic_exception (builtin_non_py_state input))
            (complete_external_call (builtin_machine_state input) view
              (builtin_native_completion input
                (expected_convention {kind})))
      | None => raise_without_pop
          (builtin_machine_state input) EInternalInvariant
      end
    else Deoptimized (builtin_machine_state input).

  Theorem guard_necessary :
    mutated_guard witness = true /\\
    guard_builtin {kind} witness = false /\\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_builtin_call witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _call_purpose_adapter(
    mutation_id: str, *, variant: str, removed: str
) -> tuple[str, str, str]:
    variants = {
        "observable-builtin-class": {
            "kind": "CallBuiltinClass",
            "roles": {"callable-type", "vectorcall"},
        },
        "observable-isinstance": {
            "kind": "CallIsInstance",
            "roles": {"call-layout", "callable-identity"},
        },
        "observable-list-append": {
            "kind": "CallListAppend",
            "roles": {
                "callable-identity",
                "self-presence",
                "receiver-layout",
                "receiver-subtype",
            },
        },
    }
    if variant not in variants:
        raise GuardAnalysisError(
            f"unknown fixed-purpose CALL variant: {variant}"
        )
    if removed not in variants[variant]["roles"]:
        raise GuardAnalysisError(
            f"unsupported {variant} fixed-purpose guard removal: {removed}"
        )

    module = f"GuardMutation_{mutation_id[:20]}"
    if removed == "receiver-subtype":
        theorem = f"{module}.safe_relaxation"
        source = f'''From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallPurpose.

Open Scope string_scope.

Module {module}.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallPurpose.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem safe_relaxation : forall input,
    list_append_subtype_contract input ->
    guard_list_append_subtype input = true ->
    contextual_refinement
      (specialized_list_append_subtype input)
      (generic_purpose_call CallListAppend
        (list_append_purpose_input input)).
  Proof. exact list_append_subtype_refinement. Qed.
End {module}.

Print Assumptions {theorem}.
'''
        return module, theorem, source

    theorem = f"{module}.guard_necessary"
    if variant == "observable-builtin-class":
        callable_is_type = "false" if removed == "callable-type" else "true"
        vectorcall = "false" if removed == "vectorcall" else "true"
        mutated_condition = (
            "purpose_type_vectorcall input"
            if removed == "callable-type"
            else "purpose_callable_is_type input"
        )
        source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallPurpose.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallPurpose.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_state : State :=
    {{| stack := [VArgument 1; VNull; VOther 9];
       ip := 3; exc := None; events := []; oparg := 1;
       cached_function_version := 0; pep523_hooked := false;
       frame_stack_space := true; recursion_remaining := 2 |}}.
  Definition witness : PurposeState :=
    {{| purpose_machine_state := witness_state;
       purpose_callable_cache_tag := 9;
       purpose_callable_is_type := {callable_is_type};
       purpose_type_vectorcall := {vectorcall};
       purpose_type_immutable := true;
       purpose_self_list_compatible := false;
       purpose_lock_acquired := true;
       purpose_heap := [];
       purpose_generic_completion := PurposeReturned 10 [];
       purpose_fast_completion := PurposeReturned 10 [];
       purpose_periodic_exception := None |}}.

  Definition mutated_guard (input : PurposeState) : bool :=
    match decode_call (purpose_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther _ => {mutated_condition}
        | _ => false
        end
    | None => false
    end.

  Definition raw_fast (input : PurposeState) : PurposeOutcome :=
    if purpose_callable_is_type input && purpose_type_vectorcall input then
      match decode_call (purpose_machine_state input) with
      | Some view =>
          apply_purpose_periodic (purpose_periodic_exception input)
            (complete_purpose (purpose_machine_state input) view
              (purpose_fast_completion input))
      | None => malformed_purpose input
      end
    else malformed_purpose input.

  Definition mutated_specialized (input : PurposeState) : PurposeOutcome :=
    if mutated_guard input then raw_fast input
    else PurposeDeoptimized (purpose_machine_state input) (purpose_heap input).

  Theorem guard_necessary :
    mutated_guard witness = true /\\
    guard_purpose CallBuiltinClass witness = false /\\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_purpose_call CallBuiltinClass witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
        return module, theorem, source

    if variant == "observable-isinstance":
        bad_layout = removed == "call-layout"
        stack = (
            "[VArgument 2; VArgument 1; VOther 88; VOther 9]"
            if bad_layout
            else "[VArgument 2; VArgument 1; VNull; VOther 99]"
        )
        fast_completion = 10 if bad_layout else 20
        layout_condition = (
            "true" if bad_layout else "is_null_value marker"
        )
        identity_condition = (
            "true"
            if removed == "callable-identity"
            else "Nat.eqb callable_tag (purpose_callable_cache_tag input)"
        )
        source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallPurpose.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallPurpose.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition is_null_value (value : value) : bool :=
    match value with VNull => true | _ => false end.
  Definition witness_state : State :=
    {{| stack := {stack};
       ip := 3; exc := None; events := []; oparg := 2;
       cached_function_version := 0; pep523_hooked := false;
       frame_stack_space := true; recursion_remaining := 2 |}}.
  Definition witness : PurposeState :=
    {{| purpose_machine_state := witness_state;
       purpose_callable_cache_tag := 9;
       purpose_callable_is_type := false;
       purpose_type_vectorcall := false;
       purpose_type_immutable := false;
       purpose_self_list_compatible := false;
       purpose_lock_acquired := true;
       purpose_heap := [];
       purpose_generic_completion := PurposeReturned 10 [];
       purpose_fast_completion := PurposeReturned {fast_completion} [];
       purpose_periodic_exception := None |}}.

  Definition raw_isinstance_view (s : State) : option call_view :=
    match stack s with
    | cls :: instance :: _ :: callable :: rest =>
        Some {{| view_args := [cls; instance]; view_self := VNull;
                view_callable := callable; view_rest := rest |}}
    | _ => None
    end.

  Definition mutated_guard (input : PurposeState) : bool :=
    match stack (purpose_machine_state input) with
    | _ :: _ :: marker :: VOther callable_tag :: _ =>
        ({layout_condition}) && ({identity_condition})
    | _ => false
    end.

  Definition mutated_specialized (input : PurposeState) : PurposeOutcome :=
    if mutated_guard input then
      match raw_isinstance_view (purpose_machine_state input) with
      | Some view =>
          complete_purpose (purpose_machine_state input) view
            (purpose_fast_completion input)
      | None => malformed_purpose input
      end
    else PurposeDeoptimized (purpose_machine_state input) (purpose_heap input).

  Theorem guard_necessary :
    mutated_guard witness = true /\\
    guard_purpose CallIsInstance witness = false /\\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_purpose_call CallIsInstance witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
        return module, theorem, source

    if variant != "observable-list-append":
        raise GuardAnalysisError(
            f"missing fixed-purpose adapter implementation: {variant}"
        )
    if removed == "callable-identity":
        stack = "[VArgument 1; VOther 4; VOther 99]"
        compatible = "true"
        fast_completion = 20
        callable_condition = "true"
        self_condition = "is_other (view_self view)"
        compatible_condition = "purpose_self_list_compatible input"
    elif removed == "self-presence":
        stack = "[VArgument 1; VNull; VOther 9]"
        compatible = "true"
        fast_completion = 10
        callable_condition = (
            "Nat.eqb callable_tag (purpose_callable_cache_tag input)"
        )
        self_condition = "true"
        compatible_condition = "purpose_self_list_compatible input"
    elif removed == "receiver-layout":
        stack = "[VArgument 1; VOther 4; VOther 9]"
        compatible = "false"
        fast_completion = 10
        callable_condition = (
            "Nat.eqb callable_tag (purpose_callable_cache_tag input)"
        )
        self_condition = "is_other (view_self view)"
        compatible_condition = "true"
    else:
        raise GuardAnalysisError(
            f"unknown list-append guard removal: {removed}"
        )
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallPurpose.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallPurpose.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition is_other (value : value) : bool :=
    match value with VOther _ => true | _ => false end.
  Definition witness_state : State :=
    {{| stack := {stack};
       ip := 3; exc := None; events := []; oparg := 1;
       cached_function_version := 0; pep523_hooked := false;
       frame_stack_space := true; recursion_remaining := 2 |}}.
  Definition witness : PurposeState :=
    {{| purpose_machine_state := witness_state;
       purpose_callable_cache_tag := 9;
       purpose_callable_is_type := false;
       purpose_type_vectorcall := false;
       purpose_type_immutable := false;
       purpose_self_list_compatible := {compatible};
       purpose_lock_acquired := true;
       purpose_heap := [];
       purpose_generic_completion := PurposeReturned 10 [];
       purpose_fast_completion := PurposeReturned {fast_completion} [];
       purpose_periodic_exception := None |}}.

  Definition mutated_guard (input : PurposeState) : bool :=
    match physical_list_append_view (purpose_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther callable_tag =>
            ({callable_condition}) &&
            (({self_condition}) &&
             (({compatible_condition}) && purpose_lock_acquired input))
        | _ => false
        end
    | None => false
    end.

  Definition raw_fast (input : PurposeState) : PurposeOutcome :=
    match physical_list_append_view (purpose_machine_state input) with
    | Some view =>
        if is_other (view_self view) &&
           (purpose_self_list_compatible input &&
            purpose_lock_acquired input) then
          complete_purpose (purpose_machine_state input) view
            (purpose_fast_completion input)
        else malformed_purpose input
    | None => malformed_purpose input
    end.

  Definition mutated_specialized (input : PurposeState) : PurposeOutcome :=
    if mutated_guard input then raw_fast input
    else PurposeDeoptimized (purpose_machine_state input) (purpose_heap input).

  Theorem guard_necessary :
    mutated_guard witness = true /\\
    guard_purpose CallListAppend witness = false /\\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_purpose_call CallListAppend witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _call_non_python_guard_adapter(
    mutation_id: str, *, keyword: bool, removed: str
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.safe_relaxation"
    if keyword:
        import_module = "CallKw"
        model_module = "CPythonCallKw"
        state_type = "KwState"
        component = {
            "python-function": "ExcludeKwPyFunction",
            "bound-method": "ExcludeKwBoundMethod",
        }[removed]
        contract = "kw_external_vectorcall_contract"
        guard = "guard_call_kw_non_py_without"
        specialized = "specialized_call_kw_non_py_without"
        generic = "generic_call_kw"
        base_theorem = "call_kw_non_py_without_refinement"
    else:
        import_module = "CallPyExactArgs CallNonPyGeneral"
        model_module = (
            "CPythonCallPyExactArgs CPythonCallNonPyGeneral"
        )
        state_type = "NonPyState"
        component = {
            "python-function": "ExcludePyFunction",
            "bound-method": "ExcludeBoundMethod",
        }[removed]
        contract = "external_vectorcall_contract"
        guard = "guard_call_non_py_general_without"
        specialized = "specialized_call_non_py_general_without"
        generic = "generic_non_py_call"
        base_theorem = "call_non_py_general_without_refinement"
    source = f'''From Stdlib Require Import String.
From CRIS.cpython_call Require Import {import_module}.

Open Scope string_scope.

Module {module}.
  Import {model_module}.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem safe_relaxation :
    forall input : {state_type},
      {contract} input ->
      {guard} {component} input = true ->
      contextual_refinement
        ({specialized} {component} input)
        ({generic} input).
  Proof. intros input. exact ({base_theorem} input {component}). Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _call_keyword_frame_adapter(
    mutation_id: str, *, removed: str
) -> tuple[str, str, str]:
    component = {
        "pep523": "KwPyPep523",
        "callable-shape": "KwPyCallableShape",
        "function-version": "KwPyFunctionVersion",
        "recursion": "KwPyRecursion",
    }.get(removed)
    if component is None:
        raise GuardAnalysisError(
            f"unsupported keyword Python frame guard removal: {removed}"
        )
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module {module}.
  Import CPythonCallKw.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem guard_necessary :
    guard_call_kw_py_without {component} (kw_py_guard_witness {component}) = true /\\
    guard_call_kw_py (kw_py_guard_witness {component}) = false /\\
    ~ contextual_refinement
        (specialized_call_kw_py_without {component}
          (kw_py_guard_witness {component}))
        (generic_call_kw (kw_py_guard_witness {component})).
  Proof. exact (call_kw_py_guard_necessary {component}). Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _call_extended_python_frame_adapter(
    mutation_id: str, *, removed: str
) -> tuple[str, str, str]:
    component = {
        "pep523": "ExPyPep523",
        "callable-shape": "ExPyCallableShape",
        "default-vectorcall": "ExPyDefaultVectorcall",
        "recursion": "ExPyRecursion",
    }.get(removed)
    if component is None:
        raise GuardAnalysisError(
            f"unsupported extended Python frame guard removal: {removed}"
        )
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module {module}.
  Import CPythonCallEx.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem guard_necessary :
    guard_call_ex_py_guarded_without {component}
      (ex_py_guard_witness {component}) = true /\\
    guard_call_ex_py_guarded (ex_py_guard_witness {component}) = false /\\
    ~ contextual_refinement
        (specialized_call_ex_py_guarded_without {component}
          (ex_py_guard_witness {component}))
        (generic_call_ex (ex_py_guard_witness {component})).
  Proof. exact (call_ex_py_guard_necessary {component}). Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _call_keyword_bound_frame_adapter(
    mutation_id: str, *, removed: str
) -> tuple[str, str, str]:
    component = {
        "pep523": "KwBoundPep523",
        "method-shape": "KwBoundMethodShape",
        "function-shape": "KwBoundFunctionShape",
        "function-version": "KwBoundFunctionVersion",
        "self-null": "KwBoundSelfNull",
        "recursion": "KwBoundRecursion",
    }.get(removed)
    if component is None:
        raise GuardAnalysisError(
            f"unsupported bound keyword frame guard removal: {removed}"
        )
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module {module}.
  Import CPythonCallKw.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem guard_necessary :
    guard_kw_bound_candidate_without {component}
      (kw_bound_guard_witness {component}) = true /\\
    guard_kw_bound_candidate (kw_bound_guard_witness {component}) = false /\\
    ~ contextual_refinement
        (specialized_kw_bound_candidate_without {component}
          (kw_bound_guard_witness {component}))
        (generic_kw_bound_candidate (kw_bound_guard_witness {component})).
  Proof. exact (call_kw_bound_guard_necessary {component}). Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _call_ex_function_finality_adapter(
    mutation_id: str,
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_equivalent"
    source = f'''From Stdlib Require Import String Bool.

Open Scope string_scope.

Module {module}.
  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition source_type_symbol : string := "PyFunction_Type".
  Definition source_contract_id : string :=
    "cpython.type-finality.PyFunction_Type.d2fa8fb0.v1".

  Inductive CandidateFunctionType : Type :=
  | ExactFunctionType
  | ProperFunctionSubtype.

  Definition source_admissible (candidate : CandidateFunctionType) : Prop :=
    match candidate with
    | ExactFunctionType => True
    | ProperFunctionSubtype => False
    end.

  Definition original_guard (candidate : CandidateFunctionType) : bool :=
    match candidate with
    | ExactFunctionType => true
    | ProperFunctionSubtype => false
    end.

  Definition relaxed_guard (_ : CandidateFunctionType) : bool := true.

  Theorem guard_equivalent : forall candidate,
    source_admissible candidate ->
    original_guard candidate = relaxed_guard candidate.
  Proof. intros [] Hadmissible; [reflexivity|contradiction]. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _call_extended_non_python_guard_adapter(
    mutation_id: str,
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.safe_relaxation"
    source = f'''From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module {module}.
  Import CPythonCallEx.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem safe_relaxation :
    forall input : ExState,
      ex_external_call_contract input ->
      guard_call_ex_non_py_without_python_exclusion input = true ->
      contextual_refinement
        (specialized_call_ex_non_py_without_python_exclusion input)
        (generic_call_ex input).
  Proof.
    intros input. exact
      (call_ex_non_py_without_python_exclusion_refinement input).
  Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _unpack_adapter(
    mutation_id: str, *, container: str, arity_mode: str, removed: str
) -> tuple[str, str, str]:
    if container not in {"list", "tuple"}:
        raise GuardAnalysisError(f"unknown unpack container: {container}")
    if arity_mode not in {"dynamic", "two"}:
        raise GuardAnalysisError(f"unknown unpack arity mode: {arity_mode}")
    if removed not in {"exactness", "arity"}:
        raise GuardAnalysisError(f"unknown unpack guard removal: {removed}")

    statements = {
        ("list", "dynamic", "exactness"): '''
    guard_list_weakened 1 list_subclass_counterexample = true /\\
    guard_unpack_list 1 list_subclass_counterexample = false /\\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample)''',
        ("tuple", "dynamic", "exactness"): '''
    guard_tuple_weakened 1 subclass_counterexample = true /\\
    guard_unpack_tuple 1 subclass_counterexample = false /\\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample)''',
        ("tuple", "two", "exactness"): '''
    guard_two_tuple_weakened two_tuple_subclass_counterexample = true /\\
    guard_unpack_two_tuple two_tuple_subclass_counterexample = false /\\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_weakened
           two_tuple_subclass_counterexample)
        (generic_unpack 2 two_tuple_subclass_counterexample)''',
        ("list", "dynamic", "arity"): '''
    guard_list_without_arity list_arity_counterexample = true /\\
    guard_unpack_list 1 list_arity_counterexample = false /\\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample)''',
        ("tuple", "dynamic", "arity"): '''
    guard_tuple_without_arity tuple_arity_counterexample = true /\\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample)''',
        ("tuple", "two", "arity"): '''
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample)''',
    }
    base_theorems = {
        ("list", "dynamic", "exactness"): "weakened_list_guard_is_unsound",
        ("tuple", "dynamic", "exactness"): "weakened_tuple_guard_is_unsound",
        ("tuple", "two", "exactness"): "weakened_two_tuple_guard_is_unsound",
        ("list", "dynamic", "arity"): "list_arity_guard_is_necessary",
        ("tuple", "dynamic", "arity"): "tuple_arity_guard_is_necessary",
        ("tuple", "two", "arity"): "two_tuple_arity_guard_is_necessary",
    }
    key = (container, arity_mode, removed)
    if key not in statements:
        raise GuardAnalysisError(f"unsupported unpack guard adapter: {key}")

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    statement = statements[key]
    base_theorem = base_theorems[key]
    source = f'''From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem guard_necessary :{statement}.
  Proof. exact {base_theorem}. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _load_global_adapter(
    mutation_id: str, *, kind: str, removed: str
) -> tuple[str, str, str]:
    configurations = {
        ("LoadModule", "globals-exactness"): (
            "RemoveGlobalsExactness",
            "module_subclass_cache",
            "module_subclass_state",
            "module_exactness_guard_is_necessary",
        ),
        ("LoadBuiltin", "globals-exactness"): (
            "RemoveGlobalsExactness",
            "builtin_globals_subclass_cache",
            "builtin_globals_subclass_state",
            "builtin_globals_exactness_guard_is_necessary",
        ),
        ("LoadBuiltin", "builtins-exactness"): (
            "RemoveBuiltinsExactness",
            "builtin_builtins_subclass_cache",
            "builtin_builtins_subclass_state",
            "builtin_builtins_exactness_guard_is_necessary",
        ),
        ("LoadModule", "globals-version"): (
            "RemoveGlobalsVersion",
            "module_stale_version_cache",
            "module_stale_version_state",
            "module_version_guard_is_necessary",
        ),
        ("LoadBuiltin", "globals-version"): (
            "RemoveGlobalsVersion",
            "builtin_stale_globals_cache",
            "builtin_stale_globals_state",
            "builtin_globals_version_guard_is_necessary",
        ),
        ("LoadBuiltin", "builtins-version"): (
            "RemoveBuiltinsVersion",
            "builtin_stale_builtins_cache",
            "builtin_stale_builtins_state",
            "builtin_builtins_version_guard_is_necessary",
        ),
        ("LoadModule", "nonnull"): (
            "RemoveIndexedNonNull",
            "module_null_cache",
            "module_null_state",
            "module_nonnull_guard_is_necessary",
        ),
        ("LoadBuiltin", "nonnull"): (
            "RemoveIndexedNonNull",
            "builtin_null_cache",
            "builtin_null_state",
            "builtin_nonnull_guard_is_necessary",
        ),
    }
    configuration = configurations.get((kind, removed))
    if configuration is None:
        raise GuardAnalysisError(
            f"unsupported LOAD_GLOBAL guard adapter: {(kind, removed)}"
        )
    removal, cache, state, base_theorem = configuration
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem guard_necessary :
    guard_load_global_weakened {removal} {kind} {cache} {state} = true /\\
    guard_load_global {kind} {cache} {state} = false /\\
    ~ contextual_refinement
        (specialized_load_global_weakened {removal} {kind} {cache} {state})
        (generic_load_global {state}).
  Proof.
    pose proof {base_theorem} as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _to_bool_always_true_adapter(
    mutation_id: str,
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonToBool.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem guard_necessary :
    guard_always_true_without_version stale_truth_state = true /\\
    guard_always_true stale_truth_cache stale_truth_state = false /\\
    ~ contextual_refinement
        (specialized_always_true_without_version stale_truth_state)
        (generic_to_bool stale_truth_state).
  Proof.
    pose proof always_true_version_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _binary_extend_adapter(
    mutation_id: str,
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonBinaryOpExtend.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem guard_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\\
    guard_extend descriptor_mismatch_state = false /\\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. exact descriptor_match_guard_is_necessary. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _store_attr_adapter(
    mutation_id: str, *, variant: str, removed: str
) -> tuple[str, str, str]:
    owner_version = 7
    expected_version = 7
    owner_behavior = "StoreDescriptor"
    owner_memory = (
        "fun offset => if Nat.eqb offset 3 "
        "then Some (VData 1) else None"
    )
    dict_materialized = "false"
    inline_valid = "true"
    hint_usable = "fun _ => true"
    hint_name_matches = "fun _ => true"
    fast_body: str

    if variant == "ManagedInline":
        original_guard = "guard_instance_value"
        fast_body = """trusted_instance_value_write
                cache s rest owner_id object new_value"""
        if removed == "version":
            owner_version = 8
            mutated_guard = """owner_lock_available object &&
            (negb (owner_dict_materialized object) &&
             owner_inline_values_valid object)"""
        elif removed == "layout":
            dict_materialized = "true"
            owner_behavior = "StoreManagedDict 4"
            mutated_guard = """owner_lock_available object &&
            Nat.eqb (owner_type_version object)
              (expected_type_version cache)"""
        else:
            raise GuardAnalysisError(
                f"unknown managed-inline STORE_ATTR removal: {removed}"
            )
    elif variant == "ObjectSlot":
        if removed != "version":
            raise GuardAnalysisError(
                f"unknown object-slot STORE_ATTR removal: {removed}"
            )
        original_guard = "guard"
        owner_version = 8
        mutated_guard = "owner_lock_available object"
        fast_body = """trusted_slot_write
                cache s rest owner_id object new_value"""
    elif variant == "MaterializedDictHint":
        original_guard = "guard_with_hint"
        dict_materialized = "true"
        fast_body = """trusted_with_hint_write
                cache s rest owner_id object new_value"""
        if removed == "version":
            owner_version = 8
            mutated_guard = """owner_dict_materialized object &&
            (owner_dict_lock_available object &&
             (owner_hint_usable object (cached_offset cache) &&
              (owner_hint_name_matches object (cached_offset cache) &&
               cached_dict_value_present cache object)))"""
        elif removed == "dict":
            dict_materialized = "false"
            owner_behavior = "StoreManagedInline 4"
            mutated_guard = """Nat.eqb (owner_type_version object)
              (expected_type_version cache) &&
            (owner_dict_lock_available object &&
             (owner_hint_usable object (cached_offset cache) &&
              (owner_hint_name_matches object (cached_offset cache) &&
               cached_dict_value_present cache object)))"""
        elif removed == "layout":
            hint_usable = "fun _ => false"
            mutated_guard = """Nat.eqb (owner_type_version object)
              (expected_type_version cache) &&
            (owner_dict_materialized object &&
             (owner_dict_lock_available object &&
              (owner_hint_name_matches object (cached_offset cache) &&
               cached_dict_value_present cache object)))"""
        elif removed == "key-identity":
            owner_behavior = "StoreDescriptor"
            hint_name_matches = "fun _ => false"
            mutated_guard = """Nat.eqb (owner_type_version object)
              (expected_type_version cache) &&
            (owner_dict_materialized object &&
             (owner_dict_lock_available object &&
              (owner_hint_usable object (cached_offset cache) &&
               cached_dict_value_present cache object)))"""
        elif removed == "nonnull":
            owner_behavior = "StoreManagedDict 3"
            owner_memory = "fun _ => None"
            mutated_guard = """Nat.eqb (owner_type_version object)
              (expected_type_version cache) &&
            (owner_dict_materialized object &&
             (owner_dict_lock_available object &&
              (owner_hint_usable object (cached_offset cache) &&
               owner_hint_name_matches object (cached_offset cache))))"""
            fast_body = """match owner_memory object (cached_offset cache) with
              | Some _ => trusted_with_hint_write
                  cache s rest owner_id object new_value
              | None => raise_without_pop s EInternalInvariant
              end"""
        else:
            raise GuardAnalysisError(
                f"unknown dict-hint STORE_ATTR removal: {removed}"
            )
    else:
        raise GuardAnalysisError(f"unknown STORE_ATTR variant: {variant}")

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_store_attr Require Import StoreAttr.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonStoreAttr.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_owner : owner :=
    {{| owner_type_version := {owner_version};
       owner_memory := {owner_memory};
       owner_store_behavior := {owner_behavior};
       owner_lock_available := true;
       owner_dict_materialized := {dict_materialized};
       owner_inline_values_valid := {inline_valid};
       owner_dict_lock_available := true;
       owner_hint_usable := {hint_usable};
       owner_hint_name_matches := {hint_name_matches} |}}.
  Definition witness_cache : Cache :=
    {{| expected_type_version := {expected_version}; cached_offset := 3 |}}.
  Definition witness_state : State :=
    {{| stack := [VOwnerRef 1; VData 42]; ip := 0; exc := None;
       heap := fun owner_id =>
         if Nat.eqb owner_id 1 then Some witness_owner else None;
       events := [] |}}.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwnerRef owner_id :: _ :: _ =>
        match heap s owner_id with
        | Some object => {mutated_guard}
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwnerRef owner_id :: new_value :: rest =>
          match heap s owner_id with
          | Some object => {fast_body}
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\\
    {original_guard} witness_cache witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_store_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _store_subscr_index_exactness_adapter(
    mutation_id: str,
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.safe_relaxation"
    source = f'''From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Open Scope string_scope.

Module {module}.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem safe_relaxation : forall s,
    weakened_list_guard s = true ->
    contextual_refinement
      (specialized_store_list_weakened s)
      (generic_store_subscr s).
  Proof. exact weakened_list_refinement. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _store_subscr_adapter(
    mutation_id: str, *, variant: str, removed: str
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"

    if variant == "StoreDict" and removed == "mapping-presence":
        definitions = '''
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VOther _ :: _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then raised s (stack s) EInternalInvariant
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VDictKey 1; VOther 7; VData 99];
       ip := 4; exc := None; lock_available := true |}.
'''
        original_kind = "StoreDict"
    elif variant == "StoreDict" and removed == "mapping-function":
        definitions = '''
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VMapping _ _ :: _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then raised s (stack s) EInternalInvariant
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VDictKey 1; VMapping 7 (MappingStores 42); VData 99];
       ip := 4; exc := None; lock_available := true |}.
'''
        original_kind = "StoreDict"
    elif variant == "StoreListInt" and removed in {
        "noncompact-exact",
        "noncompact-unbounded",
    }:
        index_pattern = (
            "VExactInt index _"
            if removed == "noncompact-exact"
            else "(VExactInt index _ | VIntSubclass index)"
        )
        definitions = f'''
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | {index_pattern} :: VList _ items :: _ :: _ =>
        lock_available s &&
        match normalized_index index (List.length items) with
        | Some _ => true
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VExactInt index compact :: VList identity items :: assigned :: rest =>
          if compact
          then list_store s rest identity items index assigned
          else raised s (stack s) EInternalInvariant
      | VIntSubclass _ :: _ => raised s (stack s) EInternalInvariant
      | _ => raised s (stack s) EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {{| stack := [VExactInt 0 false; VList 7 [10]; VData 99];
       ip := 4; exc := None; lock_available := true |}}.
'''
        original_kind = "StoreListInt"
    elif variant == "StoreListInt" and removed == "container-subclass":
        definitions = '''
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VExactInt index true :: VListSubclass _ items _ :: _ :: _ =>
        lock_available s &&
        match normalized_index index (List.length items) with
        | Some _ => true
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VExactInt index true ::
          VListSubclass identity items behavior :: assigned :: rest =>
          match normalized_index index (List.length items) with
          | Some physical =>
              stored s rest
                (VListSubclass identity
                  (replace_nth items physical (value_payload assigned))
                  behavior)
          | None => raised s (stack s) EInternalInvariant
          end
      | _ => raised s (stack s) EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack :=
         [VExactInt 0 true;
          VListSubclass 7 [10] (MappingStores 42);
          VData 99];
       ip := 4; exc := None; lock_available := true |}.
'''
        original_kind = "StoreListInt"
    elif variant == "StoreListInt" and removed == "bounds":
        definitions = '''
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VExactInt _ true :: VList _ _ :: _ :: _ => lock_available s
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VExactInt index true :: VList identity items :: assigned :: rest =>
          match normalized_index index (List.length items) with
          | Some _ => list_store s rest identity items index assigned
          | None => raised s (stack s) EInternalInvariant
          end
      | _ => raised s (stack s) EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VExactInt 0 true; VList 7 []; VData 99];
       ip := 4; exc := None; lock_available := true |}.
'''
        original_kind = "StoreListInt"
    else:
        raise GuardAnalysisError(
            f"unknown STORE_SUBSCR adapter: variant={variant}, removed={removed}"
        )

    source = f'''From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module {module}.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
{definitions}
  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    guard_store_subscr {original_kind} witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_store_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _subscript_getitem_adapter(
    mutation_id: str, *, removed: str
) -> tuple[str, str, str]:
    cached_version = 7
    cached_arity = 2
    cached_result = 42
    generic_version = 7
    generic_result = 42
    heap_is_heap = "true"
    cached_getitem = "Some cached_function"
    pep_hooked = "false"
    stack_space = "true"
    fast_body = "trusted_getitem_frame_fast s rest container subscript getitem"

    if removed == "pep523":
        pep_hooked = "true"
        mutated_guard = """heap_type_is_heap (object_type container) &&
        match heap_cached_getitem (object_type container) with
        | Some getitem =>
            Nat.eqb (function_version getitem)
              (heap_cached_getitem_version (object_type container)) &&
            frame_stack_space s
        | None => false
        end"""
    elif removed == "heap-type":
        heap_is_heap = "false"
        mutated_guard = """negb (pep523_hooked s) &&
        match heap_cached_getitem (object_type container) with
        | Some getitem =>
            Nat.eqb (function_version getitem)
              (heap_cached_getitem_version (object_type container)) &&
            frame_stack_space s
        | None => false
        end"""
        fast_body = """if heap_type_is_heap (object_type container)
          then trusted_getitem_frame_fast s rest container subscript getitem
          else raise_without_pop s EInternalInvariant"""
    elif removed == "cached-null":
        cached_getitem = "None"
        mutated_guard = """negb (pep523_hooked s) &&
        (heap_type_is_heap (object_type container) && frame_stack_space s)"""
    elif removed == "function-version":
        cached_version = 8
        generic_result = 99
        mutated_guard = """negb (pep523_hooked s) &&
        (heap_type_is_heap (object_type container) &&
         match heap_cached_getitem (object_type container) with
         | Some _ => frame_stack_space s
         | None => false
         end)"""
    elif removed == "stack-space":
        stack_space = "false"
        mutated_guard = """negb (pep523_hooked s) &&
        (heap_type_is_heap (object_type container) &&
         match heap_cached_getitem (object_type container) with
         | Some getitem =>
             Nat.eqb (function_version getitem)
               (heap_cached_getitem_version (object_type container))
         | None => false
         end)"""
        fast_body = """if frame_stack_space s
          then trusted_getitem_frame_fast s rest container subscript getitem
          else raise_without_pop s EInternalInvariant"""
    else:
        raise GuardAnalysisError(
            f"unknown BINARY_OP_SUBSCR_GETITEM guard removal: {removed}"
        )

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_subscr Require Import SubscriptGetitem.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonSubscriptGetitem.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition cached_function : py_function :=
    {{| function_id := 42; function_version := {cached_version};
       function_arity := {cached_arity}; function_result := {cached_result} |}}.
  Definition generic_function : py_function :=
    {{| function_id := 99; function_version := {generic_version};
       function_arity := 2; function_result := {generic_result} |}}.
  Definition witness_type : heap_type_snapshot :=
    {{| heap_type_id := 7;
       heap_type_is_heap := {heap_is_heap};
       heap_lookup_getitem := Some generic_function;
       heap_cached_getitem := {cached_getitem};
       heap_cached_getitem_version := 7 |}}.
  Definition witness_object : object :=
    {{| object_id := 5; object_type := witness_type |}}.
  Definition witness_state : State :=
    {{| stack := [VIndex 3; VObject witness_object];
       ip := 4; exc := None; events := [];
       pep523_hooked := {pep_hooked};
       frame_stack_space := {stack_space} |}}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VObject container :: _ => {mutated_guard}
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | subscript :: VObject container :: rest =>
          match heap_cached_getitem (object_type container) with
          | Some getitem => {fast_body}
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    guard_getitem witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr_getitem witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _get_iter_adapter(
    mutation_id: str, *, kind: str
) -> tuple[str, str, str]:
    if kind == "IterSelf":
        has_virtual = "false"
        has_self_iter = "false"
        marker = "VNull"
    elif kind == "IterVirtual":
        has_virtual = "false"
        has_self_iter = "true"
        marker = "(VTaggedIndex 0)"
    else:
        raise GuardAnalysisError(f"unknown GET_ITER kind: {kind}")

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool.
From CRIS.cpython_get_iter Require Import GetIter.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonGetIter.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_state : State :=
    {{| stack := [VIterable 7 {has_virtual} {has_self_iter}];
       ip := 4; exc := None |}}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VIterable _ _ _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VIterable tag has_virtual self_iter :: rest =>
          finish s rest (VIterable tag has_virtual self_iter) {marker}
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    guard_get_iter {kind} witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_get_iter witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _for_iter_virtual_adapter(
    mutation_id: str,
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module {module}.
  Import CPythonForIter.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_state : State :=
    {{| stack := [VNull; VVirtual 7 [11] None];
       ip := 4; exc := None; oparg := 2; pep523_hooked := false |}}.

  Definition mutated_guard (_ : State) : bool := true.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then fast_step IterVirtual s
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    guard_for_iter IterVirtual witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_for_iter witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _for_iter_gen_executing_adapter(
    mutation_id: str,
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module {module}.
  Import CPythonForIter.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_state : State :=
    {{| stack := [VNull; VGenerator 7 [11] false];
       ip := 4; exc := None; oparg := 2; pep523_hooked := false |}}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VGenerator _ _ _ :: _ => negb (pep523_hooked s)
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VNull :: VGenerator tag items _ :: rest =>
          generator_step s rest tag items true
      | _ => raised s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    guard_for_iter IterGen witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_for_iter witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _for_iter_subclass_marker_adapter(
    mutation_id: str, *, kind: str
) -> tuple[str, str, str]:
    if kind == "IterList":
        subtype = "VListSubclass"
    elif kind == "IterTuple":
        subtype = "VTupleSubclass"
    else:
        raise GuardAnalysisError(f"unknown FOR_ITER subtype kind: {kind}")

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module {module}.
  Import CPythonForIter.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_state : State :=
    {{| stack := [VNull; {subtype} 7 [11]];
       ip := 4; exc := None; oparg := 2; pep523_hooked := false |}}.

  (** The relaxed type check accepts the layout-compatible subtype, but its
      ordinary self-iterator producer supplies NULL rather than the tagged
      index required by the exact-builtin fast path. *)
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: {subtype} _ _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then fast_step {kind} s
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    guard_for_iter {kind} witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_for_iter witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _for_iter_gen_pep523_adapter(
    mutation_id: str,
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module {module}.
  Import CPythonForIter.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_state : State :=
    {{| stack := [VNull; VGenerator 7 [11] true];
       ip := 4; exc := None; oparg := 2; pep523_hooked := true |}}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VGenerator _ _ ready :: _ => ready
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then fast_step IterGen s
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    guard_for_iter IterGen witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_for_iter witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _for_iter_final_type_adapter(
    mutation_id: str, *, kind: str
) -> tuple[str, str, str]:
    configs = {
        "IterGen": (
            "PyGen_Type",
            "cpython.type-finality.PyGen_Type.98c7ca7b.v1",
        ),
        "IterRange": (
            "PyRangeIter_Type",
            "cpython.type-finality.PyRangeIter_Type.3b617974.v1",
        ),
    }
    try:
        type_symbol, contract_id = configs[kind]
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown final FOR_ITER runtime type: {kind}"
        ) from error

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_equivalent"
    source = f'''From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_for_iter Require Import ForIter.

Open Scope string_scope.

Module {module}.
  Import CPythonForIter.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition source_type_symbol : string := "{type_symbol}".
  Definition source_contract_id : string := "{contract_id}".

  Inductive CandidateRuntimeType : Type :=
  | ExactRuntimeType
  | ProperSubtypeRuntimeType.

  (** This predicate is the logical image of the reviewed C type-finality
      contract: absence of [Py_TPFLAGS_BASETYPE] makes the second constructor
      unreachable in the source runtime. *)
  Definition source_admissible (candidate : CandidateRuntimeType) : Prop :=
    match candidate with
    | ExactRuntimeType => True
    | ProperSubtypeRuntimeType => False
    end.

  Definition original_type_guard (candidate : CandidateRuntimeType) : bool :=
    match candidate with
    | ExactRuntimeType => true
    | ProperSubtypeRuntimeType => false
    end.

  Definition relaxed_type_guard (_ : CandidateRuntimeType) : bool := true.

  Definition original_mutation_guard
      (candidate : CandidateRuntimeType) (s : State) : bool :=
    andb (original_type_guard candidate) (guard_for_iter {kind} s).

  Definition relaxed_mutation_guard
      (candidate : CandidateRuntimeType) (s : State) : bool :=
    andb (relaxed_type_guard candidate) (guard_for_iter {kind} s).

  Theorem guard_equivalent : forall candidate s,
    source_admissible candidate ->
    original_mutation_guard candidate s =
      relaxed_mutation_guard candidate s.
  Proof. intros [] s Hadmissible; [reflexivity|contradiction]. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _send_virtual_adapter(
    mutation_id: str, *, removed: str
) -> tuple[str, str, str]:
    if removed == "none-value":
        sent = "VPayload 9"
        marker = "VTaggedIndex 0"
        mutated_guard = """match stack s with
    | _ :: VNull :: _ :: _ => false
    | _ :: _ :: _ :: _ => true
    | _ => false
    end"""
    elif removed == "marker":
        sent = "VNone"
        marker = "VNull"
        mutated_guard = """match stack s with
    | VNone :: _ :: _ :: _ => true
    | _ => false
    end"""
    else:
        raise GuardAnalysisError(
            f"unknown SEND_VIRTUAL guard removal: {removed}"
        )

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_send Require Import Send.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module {module}.
  Import CPythonSend.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_state : State :=
    {{| stack := [{sent}; {marker}; VVirtual 7 [11] None];
       ip := 5; exc := None; oparg := 3; pep523_hooked := false |}}.

  Definition mutated_guard (s : State) : bool :=
    {mutated_guard}.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then fast_step SendVirtual s
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    guard_send SendVirtual witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_send witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _send_gen_executing_adapter(
    mutation_id: str,
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_send Require Import Send.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module {module}.
  Import CPythonSend.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_state : State :=
    {{| stack := [VNone; VNull;
                    VGenerator 7 false (BehaviorYield 11) false];
       ip := 5; exc := None; oparg := 3; pep523_hooked := false |}}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: _ :: VGenerator _ _ _ _ :: _ => negb (pep523_hooked s)
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then fast_step SendGen s
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    guard_send SendGen witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_send witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _send_gen_pep523_adapter(
    mutation_id: str,
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import String.
From CRIS.cpython_send Require Import Send.

Open Scope string_scope.

Module {module}.
  Import CPythonSend.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Theorem guard_necessary :
    guard_send_gen_without_pep523 send_gen_pep523_witness = true /\\
    guard_send SendGen send_gen_pep523_witness = false /\\
    ~ contextual_refinement
        (specialized_send_gen_without_pep523 send_gen_pep523_witness)
        (generic_send send_gen_pep523_witness).
  Proof. exact send_gen_pep523_guard_necessary. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _send_final_type_adapter(
    mutation_id: str, *, union: bool
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_equivalent"
    if union:
        constructors = """| ExactGenerator
  | ExactCoroutine
  | ProperGeneratorSubtype
  | ProperCoroutineSubtype"""
        admissible = """| ExactGenerator | ExactCoroutine => True
    | ProperGeneratorSubtype | ProperCoroutineSubtype => False"""
        original = """| ExactGenerator | ExactCoroutine => true
    | ProperGeneratorSubtype | ProperCoroutineSubtype => false"""
    else:
        constructors = """| ExactAsyncGenASend
  | ProperAsyncGenASendSubtype"""
        admissible = """| ExactAsyncGenASend => True
    | ProperAsyncGenASendSubtype => False"""
        original = """| ExactAsyncGenASend => true
    | ProperAsyncGenASendSubtype => false"""
    source = f'''From Stdlib Require Import String Bool.

Open Scope string_scope.

Module {module}.
  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Inductive CandidateRuntimeType : Type :=
  {constructors}.

  Definition source_admissible (candidate : CandidateRuntimeType) : Prop :=
    match candidate with
    {admissible}
    end.

  Definition original_type_guard
      (candidate : CandidateRuntimeType) : bool :=
    match candidate with
    {original}
    end.

  Definition relaxed_type_guard (_ : CandidateRuntimeType) : bool := true.

  Theorem guard_equivalent : forall candidate,
    source_admissible candidate ->
    original_type_guard candidate = relaxed_type_guard candidate.
  Proof. intros [] Hadmissible; try reflexivity; contradiction. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _load_super_attr_adapter(
    mutation_id: str, *, kind: str, removed: str
) -> tuple[str, str, str]:
    if kind == "SuperAttrPlain":
        requested_method = "false"
        followed_by_call = "false"
        behavior = "LookupValue 7"
        fast_body = "trusted_direct_lookup kind false s rest object"
    elif kind == "SuperAttrMethod":
        requested_method = "true"
        followed_by_call = "true"
        behavior = "LookupMethodDescriptor 30 40"
        fast_body = """trusted_direct_lookup kind
            (self_uses_generic_getattro object) s rest object"""
    else:
        raise GuardAnalysisError(f"unknown LOAD_SUPER_ATTR kind: {kind}")

    if removed == "global":
        global_value = "VShadowSuper"
        class_value = "VType 10"
        mutated_guard = """match stack s with
    | _ :: VType _ :: VSelf _ :: _ => true
    | _ => false
    end"""
    elif removed == "class":
        global_value = "VExactSuper"
        class_value = "VNonType"
        mutated_guard = """match stack s with
    | VExactSuper :: _ :: VSelf _ :: _ => true
    | _ => false
    end"""
    else:
        raise GuardAnalysisError(
            f"unknown LOAD_SUPER_ATTR guard removal: {removed}"
        )

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadSuperAttr.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition kind : SuperAttrKind := {kind}.
  Definition witness_self : self_object :=
    {{| self_id := 20; self_uses_generic_getattro := true |}}.
  Definition witness_state : State :=
    {{| stack := [{global_value}; {class_value}; VSelf witness_self];
       ip := 0; exc := None; events := [];
       requested_method := {requested_method};
       name_is_dunder_class := false;
       super_lookup_behavior := {behavior};
       method_followed_by_call := {followed_by_call} |}}.

  Definition mutated_guard (s : State) : bool :=
    {mutated_guard}.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | _ :: _ :: VSelf object :: rest => {fast_body}
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    guard_super_attr kind witness_state = false /\\
    ~ contextual_refinement kind
        (mutated_specialized witness_state)
        (generic_load_super_attr kind witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _resume_check_adapter(
    mutation_id: str, *, removed: str = "eval-breaker"
) -> tuple[str, str, str]:
    """Refute deletion of one RESUME maintenance guard.

    The two RESUME_CHECK variants share [_RESUME_CHECK].  Tier-2/JIT effects
    are outside the current proof profile, so the mutated fast projection is
    the observationally silent tier-1 resume step.  Every witness below must
    instead enter the generic maintenance path.
    """

    if removed == "eval-breaker":
        clock = "true"
        eval_breaker = "1"
        instrumentation_version = "0"
        frame_tlbc = thread_tlbc = "3"
        mutated_guard = """emscripten_clock_ready s &&
    Nat.eqb (frame_tlbc_index s) (thread_tlbc_index s)"""
    elif removed == "signal-clock":
        clock = "false"
        eval_breaker = instrumentation_version = "0"
        frame_tlbc = thread_tlbc = "3"
        mutated_guard = """Nat.eqb
      (eval_breaker s) (instrumentation_version s) &&
    Nat.eqb (frame_tlbc_index s) (thread_tlbc_index s)"""
    elif removed == "tlbc-index":
        clock = "true"
        eval_breaker = instrumentation_version = "0"
        frame_tlbc = "3"
        thread_tlbc = "4"
        mutated_guard = """emscripten_clock_ready s &&
    Nat.eqb (eval_breaker s) (instrumentation_version s)"""
    else:
        raise GuardAnalysisError(
            f"unsupported RESUME guard removal: {removed}"
        )

    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_necessary"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_control_flow Require Import ControlFlow.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonControlFlow.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition witness_state : State :=
    {{| stack := [VToken 7];
       ip := 4;
       oparg := 0;
       exc := None;
       periodic_error := false;
       emscripten_clock_ready := {clock};
       eval_breaker := {eval_breaker};
       instrumentation_version := {instrumentation_version};
       frame_tlbc_index := {frame_tlbc};
       thread_tlbc_index := {thread_tlbc} |}}.

  Definition mutated_guard (s : State) : bool :=
    {mutated_guard}.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then Normal (with_ip s (S (ip s)))
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\\
    resume_guard witness_state = false /\\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_resume witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _profile_guard_equivalence_adapter(
    mutation_id: str, *, adapter_kind: str
) -> tuple[str, str, str]:
    profile_guards = {
        "profile-call-list-append-lock-guard-equivalence": (
            "free-threaded-mode",
            "LOCK_OBJECT(self_o)",
        ),
        "profile-store-attr-instance-lock-guard-equivalence": (
            "free-threaded-mode",
            "LOCK_OBJECT(value)",
        ),
        "profile-store-attr-slot-lock-guard-equivalence": (
            "free-threaded-mode",
            "LOCK_OBJECT(owner_o)",
        ),
        "profile-store-attr-hint-lock-guard-equivalence": (
            "free-threaded-mode",
            "LOCK_OBJECT(dict)",
        ),
        "profile-store-subscr-list-lock-guard-equivalence": (
            "free-threaded-mode",
            "LOCK_OBJECT(list)",
        ),
        "profile-unpack-list-lock-guard-equivalence": (
            "free-threaded-mode",
            "LOCK_OBJECT(seq_o)",
        ),
    }
    try:
        excluded_feature, source_predicate = profile_guards[adapter_kind]
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown profile guard equivalence adapter: {adapter_kind}"
        ) from error
    contract_id = (
        "cris.proof-profile.guard-elision."
        f"{adapter_kind.removeprefix('profile-')}.v1"
    )
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.guard_equivalent"
    source = f'''From Stdlib Require Import String Bool.

Open Scope string_scope.

Module {module}.
  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition source_contract_id : string := "{contract_id}".
  Definition excluded_feature : string := "{excluded_feature}".
  Definition source_predicate : string :=
    "{_rocq_escape(source_predicate)}".

  Record ProfileGuardState : Type := {{
    retained_guard : bool;
    excluded_guard : bool;
  }}.

  Definition profile_admissible (s : ProfileGuardState) : Prop :=
    excluded_guard s = true.

  Definition original_guard (s : ProfileGuardState) : bool :=
    retained_guard s && excluded_guard s.

  Definition relaxed_guard (s : ProfileGuardState) : bool :=
    retained_guard s.

  Theorem guard_equivalent : forall s,
    profile_admissible s -> original_guard s = relaxed_guard s.
  Proof.
    intros [retained excluded] Hadmissible.
    unfold profile_admissible in Hadmissible. simpl in Hadmissible.
    subst excluded. now destruct retained.
  Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _profile_unicode_alias_adapter(
    mutation_id: str,
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.safe_relaxation"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonUnicodeAdd.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Definition profile_relaxed_guard (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => exact_unicode lhs && exact_unicode rhs
    | _ => false
    end.

  Definition profile_relaxed_specialized (s : State) : Outcome :=
    if profile_relaxed_guard s then fast_step UnicodeAddInplace s
    else Deoptimized (deopt s).

  Theorem safe_relaxation : forall s,
    installation_precondition UnicodeAddInplace s ->
    profile_relaxed_guard s = true ->
    contextual_refinement
      (profile_relaxed_specialized s)
      (generic_binary_add UnicodeAddInplace s).
  Proof.
    intros [stk local alias next arg pc pending failure] Hinstall Hguard.
    unfold profile_relaxed_guard in Hguard.
    destruct stk as [|rhs [|lhs rest]]; simpl in Hguard; try discriminate.
    destruct lhs; try discriminate. destruct rhs; try discriminate.
    unfold contextual_refinement, profile_relaxed_specialized,
      profile_relaxed_guard. simpl. now destruct failure.
  Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _profile_subscript_result_adapter(
    mutation_id: str,
) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.safe_relaxation"
    source = f'''From Stdlib Require Import String.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module {module}.
  Import CPythonSubscript.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition profile_projected_mutated_guard : State -> bool :=
    guard_subscript KListInt.
  Definition profile_projected_mutated_specialized : State -> Outcome :=
    specialized_subscript KListInt.

  Theorem safe_relaxation : forall s,
    profile_projected_mutated_guard s = true ->
    contextual_refinement
      (profile_projected_mutated_specialized s)
      (generic_binary_subscr s).
  Proof. exact (subscript_refinement KListInt). Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _profile_for_iter_adapter(
    mutation_id: str, *, kind: str
) -> tuple[str, str, str]:
    if kind not in {"IterList", "IterRange"}:
        raise GuardAnalysisError(f"unknown profile FOR_ITER kind: {kind}")
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.safe_relaxation"
    source = f'''From Stdlib Require Import String.
From CRIS.cpython_for_iter Require Import ForIter.

Open Scope string_scope.

Module {module}.
  Import CPythonForIter.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".
  Definition profile_projected_mutated_guard : State -> bool :=
    guard_for_iter {kind}.
  Definition profile_projected_mutated_specialized : State -> Outcome :=
    specialized_for_iter {kind}.

  Theorem safe_relaxation : forall s,
    installation_precondition {kind} s ->
    profile_projected_mutated_guard s = true ->
    contextual_refinement
      (profile_projected_mutated_specialized s)
      (generic_for_iter s).
  Proof. exact (for_iter_refinement {kind}). Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _guard_strengthening_adapter(
    repair_id: str, *, adapter_kind: str
) -> tuple[str, str, str]:
    module = f"GuardRepair_{repair_id[:20]}"
    theorem = f"{module}.repaired_guard_refinement"
    if adapter_kind == "call-ex-python-recursion-guard-strengthening":
        import_module = "CallEx"
        namespace = "CPythonCallEx"
        statement = '''forall s,
    ex_frame_contract s ->
    guard_call_ex_py_guarded s = true ->
    contextual_refinement (specialized_call_ex_py s) (generic_call_ex s)'''
        proof = "intros s Hcontract Hguard; apply call_ex_py_guarded_refinement; assumption."
        exclusion = '''
  Theorem repair_excludes_known_failure :
    guard_call_ex_py_guarded ex_recursion_counterexample = false.
  Proof. reflexivity. Qed.
'''
    elif (
        adapter_kind
        == "call-kw-bound-method-recursion-guard-strengthening"
    ):
        import_module = "CallKw"
        namespace = "CPythonCallKw"
        statement = '''forall s,
    kw_cache_sound s ->
    guard_call_kw_bound_method_guarded s = true ->
    contextual_refinement
      (specialized_call_kw_bound_method s) (generic_call_kw s)'''
        proof = "intros s Hsound Hguard; apply call_kw_bound_method_guarded_refinement; assumption."
        exclusion = '''
  Theorem repair_excludes_known_failure :
    guard_call_kw_bound_method_guarded
      bound_method_recursion_counterexample = false.
  Proof. reflexivity. Qed.
'''
    else:
        raise GuardAnalysisError(
            f"unknown guard-strengthening adapter: {adapter_kind}"
        )
    source = f'''From Stdlib Require Import String.
From CRIS.cpython_call Require Import {import_module}.

Open Scope string_scope.

Module {module}.
  Import {namespace}.

  Definition repair_identity : string := "{_rocq_escape(repair_id)}".

  Record ProtectedGenericRestartState : Type := {{
    protected_stack : nat;
    protected_ip : nat;
    protected_exception : nat;
    protected_refcounts : nat;
    protected_counters : nat;
    protected_cache_heap : nat
  }}.

  (* Source extraction places the inserted guard before the first macro uop,
     so its execution prefix is the identity on every protected component. *)
  Definition insertion_prefix (s : ProtectedGenericRestartState) := s.

  Theorem deopt_prefix_preserves_generic_restart_state : forall s,
    insertion_prefix s = s.
  Proof. reflexivity. Qed.

  Inductive ConditionalDispatch : Type :=
  | FastBranch
  | GenericRestart (s : ProtectedGenericRestartState).

  Definition repaired_dispatch (guard : bool)
      (s : ProtectedGenericRestartState) : ConditionalDispatch :=
    if guard then FastBranch else GenericRestart (insertion_prefix s).

  Theorem failed_guard_reconstructs_generic_dispatch : forall s,
    repaired_dispatch false s = GenericRestart s.
  Proof. reflexivity. Qed.

  Theorem repaired_guard_refinement : {statement}.
  Proof. {proof} Qed.
{exclusion}End {module}.

Print Assumptions {theorem}.
Print Assumptions {module}.repair_excludes_known_failure.
Print Assumptions {module}.deopt_prefix_preserves_generic_restart_state.
Print Assumptions {module}.failed_guard_reconstructs_generic_dispatch.
'''
    return module, theorem, source


def _guard_repair_mutation_adapter(
    mutation_id: str, *, adapter_kind: str
) -> tuple[str, str, str]:
    module = f"GuardRepairMutation_{mutation_id[:20]}"
    if adapter_kind == "call-ex-python-recursion-guard-deletion-refutation":
        import_module = "CallEx"
        namespace = "CPythonCallEx"
        theorem_name = "repaired_guard_necessary"
        body = '''  Theorem repaired_guard_necessary :
    guard_call_ex_py ex_recursion_counterexample = true /\\
    guard_call_ex_py_guarded ex_recursion_counterexample = false /\\
    ~ contextual_refinement
        (specialized_call_ex_py ex_recursion_counterexample)
        (generic_call_ex ex_recursion_counterexample).
  Proof.
    split.
    - apply ex_extracted_guard_allows_recursion_counterexample.
    - split; [reflexivity|].
      apply call_ex_py_extracted_guard_not_sufficient_for_refinement.
  Qed.
'''
    elif (
        adapter_kind
        == "call-kw-bound-method-recursion-guard-deletion-refutation"
    ):
        import_module = "CallKw"
        namespace = "CPythonCallKw"
        theorem_name = "repaired_guard_necessary"
        body = '''  Theorem repaired_guard_necessary :
    guard_call_kw_bound_method bound_method_recursion_counterexample = true /\\
    guard_call_kw_bound_method_guarded
      bound_method_recursion_counterexample = false /\\
    ~ contextual_refinement
        (specialized_call_kw_bound_method
          bound_method_recursion_counterexample)
        (generic_call_kw bound_method_recursion_counterexample).
  Proof.
    split.
    - apply bound_method_extracted_guard_allows_recursion_counterexample.
    - split; [reflexivity|].
      apply
        call_kw_bound_method_extracted_guard_not_sufficient_for_refinement.
  Qed.
'''
    elif (
        adapter_kind
        == "call-ex-python-recursion-threshold-safe-relaxation"
    ):
        import_module = "CallEx"
        namespace = "CPythonCallEx"
        theorem_name = "repaired_guard_safe_relaxation"
        body = '''  Definition relaxed_guard (s : ExState) : bool :=
    guard_call_ex_py s && Nat.ltb 0 (ex_recursion_remaining s).

  Theorem repaired_guard_safe_relaxation :
    forall s,
      ex_frame_contract s ->
      relaxed_guard s = true ->
      contextual_refinement
        (specialized_call_ex_py s) (generic_call_ex s).
  Proof.
    intros s Hcontract Hguard.
    unfold relaxed_guard in Hguard.
    apply andb_true_iff in Hguard as [Hcall Hrecursion].
    apply call_ex_py_refinement_in_safe_region; assumption.
  Qed.

  Definition strict_extension_witness : ExState :=
    {| ex_stack :=
         [VNull; VOther 4; VNull;
          VExactFunction ex_recursion_counterexample_function];
       ex_ip := 11;
       ex_exc := None;
       ex_events := [];
       ex_arguments := [];
       ex_callargs_exact_tuple := true;
       ex_tuple_conversion_error := None;
       ex_kwargs_exact_dict := true;
       ex_pep523_hooked := false;
       ex_recursion_remaining := 1;
       ex_generic_external_completion := CallReturned 29;
       ex_direct_external_completion := CallReturned 29;
       ex_periodic_exception := None |}.

  Theorem relaxation_strictly_extends_repaired_guard :
    relaxed_guard strict_extension_witness = true /\\
    guard_call_ex_py_guarded strict_extension_witness = false.
  Proof. split; reflexivity. Qed.
'''
    elif (
        adapter_kind
        == "call-kw-bound-method-recursion-threshold-safe-relaxation"
    ):
        import_module = "CallKw"
        namespace = "CPythonCallKw"
        theorem_name = "repaired_guard_safe_relaxation"
        body = '''  Definition relaxed_guard (s : KwState) : bool :=
    guard_call_kw_bound_method s &&
    Nat.ltb 0 (kw_recursion_remaining s).

  Theorem repaired_guard_safe_relaxation :
    forall s,
      kw_cache_sound s ->
      relaxed_guard s = true ->
      contextual_refinement
        (specialized_call_kw_bound_method s) (generic_call_kw s).
  Proof.
    intros s Hsound Hguard.
    unfold relaxed_guard in Hguard.
    apply andb_true_iff in Hguard as [Hbound Hrecursion].
    apply call_kw_bound_method_refinement_in_safe_region; assumption.
  Qed.

  Definition strict_extension_witness : KwState :=
    {| kw_stack :=
         [VNull; VExactBoundMethod recursion_counterexample_function 23];
       kw_ip := 5;
       kw_exc := None;
       kw_events := [];
       kw_oparg := 0;
       kw_names := [];
       kw_cached_function_version := 7;
       kw_pep523_hooked := false;
       kw_recursion_remaining := 1;
       kw_generic_external_completion := CallReturned 19;
       kw_raw_external_completion := CallReturned 19;
       kw_periodic_exception := None |}.

  Theorem relaxation_strictly_extends_repaired_guard :
    relaxed_guard strict_extension_witness = true /\\
    guard_call_kw_bound_method_guarded strict_extension_witness = false.
  Proof. split; reflexivity. Qed.
'''
    else:
        raise GuardAnalysisError(
            f"unknown repaired-guard mutation adapter: {adapter_kind}"
        )
    theorem = f"{module}.{theorem_name}"
    source = f'''From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs {import_module}.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonCallPyExactArgs.
  Import {namespace}.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

{body}End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _adapter_source(
    adapter_kind: str, mutation_id: str
) -> tuple[str, str, str]:
    if adapter_kind in {
        "call-ex-python-recursion-guard-deletion-refutation",
        "call-kw-bound-method-recursion-guard-deletion-refutation",
        "call-ex-python-recursion-threshold-safe-relaxation",
        "call-kw-bound-method-recursion-threshold-safe-relaxation",
    }:
        return _guard_repair_mutation_adapter(
            mutation_id, adapter_kind=adapter_kind
        )
    if adapter_kind in {
        "call-ex-python-recursion-guard-strengthening",
        "call-kw-bound-method-recursion-guard-strengthening",
    }:
        return _guard_strengthening_adapter(
            mutation_id, adapter_kind=adapter_kind
        )
    for container in ("list", "tuple"):
        for arity_mode in ("dynamic", "two"):
            for removed in ("exactness", "arity"):
                if adapter_kind == (
                    f"unpack-{container}-{arity_mode}-{removed}-refutation"
                ):
                    return _unpack_adapter(
                        mutation_id,
                        container=container,
                        arity_mode=arity_mode,
                        removed=removed,
                    )
    load_global_adapters = {
        "load-global-module-globals-exactness-refutation": (
            "LoadModule",
            "globals-exactness",
        ),
        "load-global-builtin-globals-exactness-refutation": (
            "LoadBuiltin",
            "globals-exactness",
        ),
        "load-global-builtin-builtins-exactness-refutation": (
            "LoadBuiltin",
            "builtins-exactness",
        ),
        "load-global-module-globals-version-refutation": (
            "LoadModule",
            "globals-version",
        ),
        "load-global-builtin-globals-version-refutation": (
            "LoadBuiltin",
            "globals-version",
        ),
        "load-global-builtin-builtins-version-refutation": (
            "LoadBuiltin",
            "builtins-version",
        ),
        "load-global-module-nonnull-refutation": (
            "LoadModule",
            "nonnull",
        ),
        "load-global-builtin-nonnull-refutation": (
            "LoadBuiltin",
            "nonnull",
        ),
    }
    if adapter_kind in load_global_adapters:
        kind, removed = load_global_adapters[adapter_kind]
        return _load_global_adapter(
            mutation_id, kind=kind, removed=removed
        )
    if adapter_kind == "to-bool-always-true-version-refutation":
        return _to_bool_always_true_adapter(mutation_id)
    if adapter_kind == "binary-extend-descriptor-match-refutation":
        return _binary_extend_adapter(mutation_id)
    store_attr_adapters = {
        "store-attr-managed-inline-version-refutation": (
            "ManagedInline",
            "version",
        ),
        "store-attr-managed-inline-layout-refutation": (
            "ManagedInline",
            "layout",
        ),
        "store-attr-object-slot-version-refutation": (
            "ObjectSlot",
            "version",
        ),
        "store-attr-dict-hint-version-refutation": (
            "MaterializedDictHint",
            "version",
        ),
        "store-attr-dict-hint-dict-refutation": (
            "MaterializedDictHint",
            "dict",
        ),
        "store-attr-dict-hint-layout-refutation": (
            "MaterializedDictHint",
            "layout",
        ),
        "store-attr-dict-hint-key-identity-refutation": (
            "MaterializedDictHint",
            "key-identity",
        ),
        "store-attr-dict-hint-nonnull-refutation": (
            "MaterializedDictHint",
            "nonnull",
        ),
    }
    if adapter_kind in store_attr_adapters:
        variant, removed = store_attr_adapters[adapter_kind]
        return _store_attr_adapter(
            mutation_id, variant=variant, removed=removed
        )
    get_iter_adapters = {
        "get-iter-self-slot-refutation": "IterSelf",
        "get-iter-virtual-slot-refutation": "IterVirtual",
    }
    if adapter_kind in get_iter_adapters:
        return _get_iter_adapter(
            mutation_id, kind=get_iter_adapters[adapter_kind]
        )
    if adapter_kind == "for-iter-virtual-marker-refutation":
        return _for_iter_virtual_adapter(mutation_id)
    if adapter_kind == "for-iter-gen-executing-refutation":
        return _for_iter_gen_executing_adapter(mutation_id)
    if adapter_kind == "for-iter-gen-pep523-refutation":
        return _for_iter_gen_pep523_adapter(mutation_id)
    for_iter_subclass_adapters = {
        "for-iter-list-subclass-marker-refutation": "IterList",
        "for-iter-tuple-subclass-marker-refutation": "IterTuple",
    }
    if adapter_kind in for_iter_subclass_adapters:
        return _for_iter_subclass_marker_adapter(
            mutation_id, kind=for_iter_subclass_adapters[adapter_kind]
        )
    for_iter_final_type_adapters = {
        "for-iter-gen-final-type-guard-equivalence": "IterGen",
        "for-iter-range-final-type-guard-equivalence": "IterRange",
    }
    if adapter_kind in for_iter_final_type_adapters:
        return _for_iter_final_type_adapter(
            mutation_id, kind=for_iter_final_type_adapters[adapter_kind]
        )
    send_virtual_adapters = {
        "send-virtual-none-value-refutation": "none-value",
        "send-virtual-marker-refutation": "marker",
    }
    if adapter_kind in send_virtual_adapters:
        return _send_virtual_adapter(
            mutation_id, removed=send_virtual_adapters[adapter_kind]
        )
    if adapter_kind == "send-gen-executing-refutation":
        return _send_gen_executing_adapter(mutation_id)
    if adapter_kind == "send-gen-pep523-refutation":
        return _send_gen_pep523_adapter(mutation_id)
    if adapter_kind == "send-gen-final-types-guard-equivalence":
        return _send_final_type_adapter(mutation_id, union=True)
    if adapter_kind == "send-async-gen-final-type-guard-equivalence":
        return _send_final_type_adapter(mutation_id, union=False)
    load_super_attr_adapters = {
        "load-super-attr-plain-global-refutation": (
            "SuperAttrPlain",
            "global",
        ),
        "load-super-attr-plain-class-refutation": (
            "SuperAttrPlain",
            "class",
        ),
        "load-super-attr-method-global-refutation": (
            "SuperAttrMethod",
            "global",
        ),
        "load-super-attr-method-class-refutation": (
            "SuperAttrMethod",
            "class",
        ),
    }
    if adapter_kind in load_super_attr_adapters:
        kind, removed = load_super_attr_adapters[adapter_kind]
        return _load_super_attr_adapter(
            mutation_id, kind=kind, removed=removed
        )
    resume_check_adapters = {
        "resume-check-eval-breaker-refutation": "eval-breaker",
        "profile-resume-check-signal-clock-refutation": "signal-clock",
        "profile-resume-check-tlbc-index-refutation": "tlbc-index",
    }
    if adapter_kind in resume_check_adapters:
        return _resume_check_adapter(
            mutation_id, removed=resume_check_adapters[adapter_kind]
        )
    if adapter_kind in {
        "profile-call-list-append-lock-guard-equivalence",
        "profile-store-attr-instance-lock-guard-equivalence",
        "profile-store-attr-slot-lock-guard-equivalence",
        "profile-store-attr-hint-lock-guard-equivalence",
        "profile-store-subscr-list-lock-guard-equivalence",
        "profile-unpack-list-lock-guard-equivalence",
    }:
        return _profile_guard_equivalence_adapter(
            mutation_id, adapter_kind=adapter_kind
        )
    if adapter_kind == "profile-unicode-inplace-alias-safe-relaxation":
        return _profile_unicode_alias_adapter(mutation_id)
    if adapter_kind == "profile-subscript-list-result-safe-relaxation":
        return _profile_subscript_result_adapter(mutation_id)
    profile_for_iter_adapters = {
        "profile-for-iter-list-lock-result-safe-relaxation": "IterList",
        "profile-for-iter-range-unique-safe-relaxation": "IterRange",
    }
    if adapter_kind in profile_for_iter_adapters:
        return _profile_for_iter_adapter(
            mutation_id, kind=profile_for_iter_adapters[adapter_kind]
        )
    if adapter_kind == "store-subscr-list-index-subclass-safe-relaxation":
        return _store_subscr_index_exactness_adapter(mutation_id)
    store_subscr_adapters = {
        "store-subscr-dict-mapping-presence-refutation": (
            "StoreDict",
            "mapping-presence",
        ),
        "store-subscr-dict-mapping-function-refutation": (
            "StoreDict",
            "mapping-function",
        ),
        "store-subscr-list-index-noncompact-exact-refutation": (
            "StoreListInt",
            "noncompact-exact",
        ),
        "store-subscr-list-index-noncompact-unbounded-refutation": (
            "StoreListInt",
            "noncompact-unbounded",
        ),
        "store-subscr-list-container-subclass-refutation": (
            "StoreListInt",
            "container-subclass",
        ),
        "store-subscr-list-bounds-refutation": (
            "StoreListInt",
            "bounds",
        ),
    }
    if adapter_kind in store_subscr_adapters:
        variant, removed = store_subscr_adapters[adapter_kind]
        return _store_subscr_adapter(
            mutation_id, variant=variant, removed=removed
        )
    subscript_getitem_adapters = {
        "subscript-getitem-pep523-refutation": "pep523",
        "subscript-getitem-heap-type-refutation": "heap-type",
        "subscript-getitem-cached-null-refutation": "cached-null",
        "subscript-getitem-function-version-refutation": "function-version",
        "subscript-getitem-stack-space-refutation": "stack-space",
    }
    if adapter_kind in subscript_getitem_adapters:
        return _subscript_getitem_adapter(
            mutation_id, removed=subscript_getitem_adapters[adapter_kind]
        )
    for operation in ("add", "multiply", "subtract"):
        for side, left in (("left", True), ("right", False)):
            if adapter_kind == (
                f"{operation}-int-{side}-noncompact-refutation"
            ):
                return _int_compactness_adapter(
                    mutation_id,
                    operation=operation,
                    left=left,
                )
            for scope, unbounded in (
                ("subclass", False),
                ("unbounded-subclass", True),
            ):
                if adapter_kind == (
                    f"{operation}-int-{side}-{scope}-refutation"
                ):
                    return _int_binary_adapter(
                        mutation_id,
                        operation=operation,
                        left=left,
                        unbounded=unbounded,
                    )
            if adapter_kind == (
                f"{operation}-float-{side}-subclass-refutation"
            ):
                return _float_binary_adapter(
                    mutation_id,
                    operation=operation,
                    left=left,
                )
    for domain in ("int", "float", "string"):
        for side, left in (("left", True), ("right", False)):
            for mode in (
                "subclass",
                "unbounded-subclass",
                "noncompact",
            ):
                if adapter_kind == (
                    f"compare-{domain}-{side}-{mode}-refutation"
                ):
                    return _compare_adapter(
                        mutation_id,
                        domain=domain,
                        left=left,
                        mode=mode,
                    )
    if adapter_kind == "to-bool-int-noncompact-safe-relaxation":
        return _to_bool_adapter(
            mutation_id, domain="int", mode="noncompact-safe"
        )
    for domain in (
        "bool",
        "int",
        "int-exact",
        "list",
        "none",
        "string",
    ):
        for mode in ("singleton", "subclass", "unbounded-subclass"):
            if adapter_kind == f"to-bool-{domain}-{mode}-refutation":
                return _to_bool_adapter(
                    mutation_id,
                    domain=domain,
                    mode=mode,
                )
    for domain in ("dict", "set"):
        if adapter_kind == f"contains-{domain}-subclass-refutation":
            return _contains_adapter(mutation_id, domain=domain)
    for mode, inplace in (("plain", False), ("inplace", True)):
        for side, left in (("left", True), ("right", False)):
            if adapter_kind == (
                f"unicode-add-{mode}-{side}-subclass-refutation"
            ):
                return _unicode_add_adapter(
                    mutation_id,
                    inplace=inplace,
                    left=left,
                )
    subscript_kinds = {
        "list-int": "KListInt",
        "tuple-int": "KTupleInt",
        "str-int": "KStrInt",
        "ustr-int": "KUstrInt",
        "list-slice": "KListSlice",
        "list-nonnegative-int": "KListNonnegativeInt",
        "unicode-int": "KUnicodeInt",
        "exact-dict": "KExactDict",
    }
    if adapter_kind == "subscript-dict-mapping-presence-refutation":
        return _subscript_dict_routing_adapter(
            mutation_id, removed="mapping-presence"
        )
    if adapter_kind == "subscript-dict-mapping-function-refutation":
        return _subscript_dict_routing_adapter(
            mutation_id, removed="mapping-function"
        )
    for slug, kind in subscript_kinds.items():
        if adapter_kind == (
            f"subscript-{slug}-index-subclass-safe-relaxation"
        ):
            return _subscript_index_exactness_adapter(
                mutation_id, kind=kind
            )
        if adapter_kind == (
            f"subscript-{slug}-index-noncompact-exact-refutation"
        ):
            return _subscript_index_noncompact_adapter(
                mutation_id, kind=kind, allow_subclass=False
            )
        if adapter_kind == (
            f"subscript-{slug}-index-noncompact-unbounded-refutation"
        ):
            return _subscript_index_noncompact_adapter(
                mutation_id, kind=kind, allow_subclass=True
            )
        if adapter_kind == (
            f"subscript-{slug}-container-subclass-refutation"
        ):
            return _subscript_container_adapter(mutation_id, kind=kind)
        for suffix, removed in (
            ("negative-index-refutation", "negative-index"),
            ("bounds-refutation", "bounds"),
            ("ascii-layout-refutation", "ascii-layout"),
            (
                "ascii-singleton-bounds-refutation",
                "ascii-singleton-bounds",
            ),
            ("input-type-refutation", "slice-input-type"),
        ):
            if adapter_kind == f"subscript-{slug}-{suffix}":
                return _subscript_guard_deletion_adapter(
                    mutation_id, kind=kind, removed=removed
                )
    if adapter_kind == "load-attr-metaclass-version-refutation":
        return _load_attr_adapter(mutation_id)
    if adapter_kind == "load-attr-class-owner-type-refutation":
        return _load_attr_class_owner_type_adapter(mutation_id)
    if adapter_kind == "load-attr-class-version-immutable-refutation":
        return _load_attr_class_version_adapter(
            mutation_id, cache_kind="ClassImmutableMetaclass"
        )
    if (
        adapter_kind
        == "load-attr-class-version-versioned-metaclass-refutation"
    ):
        return _load_attr_class_version_adapter(
            mutation_id, cache_kind="ClassWithMetaclassCheck"
        )
    if adapter_kind == "load-attr-module-routing-refutation":
        return _load_attr_module_adapter(mutation_id, removed="routing")
    if adapter_kind == "load-attr-module-keys-version-refutation":
        return _load_attr_module_adapter(
            mutation_id, removed="keys-version"
        )
    if adapter_kind == "load-attr-module-nonnull-refutation":
        return _load_attr_module_adapter(mutation_id, removed="nonnull")
    if adapter_kind == "load-attr-with-hint-version-refutation":
        return _load_attr_with_hint_adapter(mutation_id, removed="version")
    if adapter_kind == "load-attr-with-hint-key-identity-refutation":
        return _load_attr_with_hint_adapter(
            mutation_id, removed="key-identity"
        )
    if adapter_kind == "load-attr-with-hint-nonnull-refutation":
        return _load_attr_with_hint_adapter(mutation_id, removed="nonnull")
    if adapter_kind == "load-attr-with-hint-dict-null-refutation":
        return _load_attr_with_hint_adapter(mutation_id, removed="dict-null")
    if adapter_kind == "load-attr-with-hint-bounds-refutation":
        return _load_attr_with_hint_adapter(mutation_id, removed="bounds")
    if adapter_kind == "load-attr-with-hint-unicode-kind-refutation":
        return _load_attr_with_hint_adapter(
            mutation_id, removed="unicode-kind"
        )
    method_kinds = {
        "method-with-values": "MethodWithValues",
        "method-no-dict": "MethodNoDict",
        "method-lazy-dict": "MethodLazyDict",
        "nondescriptor-with-values": "NondescriptorWithValues",
        "nondescriptor-no-dict": "NondescriptorNoDict",
    }
    for slug, cache_kind in method_kinds.items():
        for suffix, removed in (
            ("type-version-refutation", "type-version"),
            ("inline-valid-refutation", "inline-valid"),
            ("keys-version-refutation", "keys-version"),
            ("dict-absence-refutation", "dict-absence"),
        ):
            if adapter_kind == f"load-attr-{slug}-{suffix}":
                return _load_attr_method_adapter(
                    mutation_id, cache_kind=cache_kind, removed=removed
                )
    for slug, call_kind in (
        ("property", "KProperty"),
        ("getattribute", "KGetAttribute"),
    ):
        for suffix, removed in (
            ("type-version-refutation", "type-version"),
            ("stack-space-refutation", "stack-space"),
            ("pep523-refutation", "pep523"),
            ("function-version-refutation", "function-version"),
        ):
            if adapter_kind == f"load-attr-{slug}-{suffix}":
                return _load_attr_callable_adapter(
                    mutation_id, call_kind=call_kind, removed=removed
                )
    for suffix, removed in (
        ("type-version-refutation", "type-version"),
        ("pep523-refutation", "pep523"),
        ("code-flags-refutation", "code-flags"),
        ("kwonly-arity-refutation", "kwonly-arity"),
        ("positional-arity-refutation", "positional-arity"),
        ("stack-space-refutation", "stack-space"),
    ):
        if adapter_kind == f"load-attr-property-code-shape-{suffix}":
            return _load_attr_property_code_shape_adapter(
                mutation_id, removed=removed
            )
    if adapter_kind == "load-attr-instance-version-refutation":
        return _load_attr_instance_adapter(mutation_id, removed="version")
    if adapter_kind == "load-attr-instance-inline-valid-refutation":
        return _load_attr_instance_adapter(
            mutation_id, removed="inline-valid"
        )
    if adapter_kind == "load-attr-instance-nonnull-refutation":
        return _load_attr_instance_adapter(mutation_id, removed="nonnull")
    if adapter_kind == "load-attr-slot-version-refutation":
        return _load_attr_slot_adapter(mutation_id, removed="version")
    if adapter_kind == "load-attr-slot-nonnull-refutation":
        return _load_attr_slot_adapter(mutation_id, removed="nonnull")
    match = re.fullmatch(
        r"call-frame-(direct-exact|bound-exact|direct-general|bound-general)-"
        r"recursion-threshold-safe-relaxation",
        adapter_kind,
    )
    if match:
        return _call_recursion_threshold_adapter(
            mutation_id, required_frames=1, safe=True
        )
    if adapter_kind == (
        "call-keyword-frame-recursion-threshold-safe-relaxation"
    ):
        return _call_recursion_threshold_adapter(
            mutation_id, required_frames=1, safe=True
        )
    if adapter_kind == (
        "call-alloc-init-direct-recursion-threshold-refutation"
    ):
        return _call_recursion_threshold_adapter(
            mutation_id, required_frames=2, safe=False
        )
    match = re.fullmatch(
        r"call-frame-(direct-exact|bound-exact|direct-general|bound-general)-"
        r"(pep523|callable-shape|method-shape|method-function-shape|"
        r"function-version|self-null|arity|stack-space|recursion)-refutation",
        adapter_kind,
    )
    if match:
        return _call_frame_adapter(
            mutation_id, variant=match.group(1), removed=match.group(2)
        )
    match = re.fullmatch(
        r"call-one-arg-(str|tuple|type)-"
        r"(self-null|callable-identity)-refutation",
        adapter_kind,
    )
    if match:
        return _call_one_arg_adapter(
            mutation_id, kind=match.group(1), removed=match.group(2)
        )
    if adapter_kind == "call-fixed-builtin-o-meth-o-guard-equivalence":
        return _call_fixed_purpose_adapter(
            mutation_id,
            variant="builtin-o",
            removed="exactness-equivalence",
        )
    match = re.fullmatch(
        r"call-fixed-(builtin-o|len)-"
        r"(convention|arity|recursion|self-null|callable-identity)-"
        r"refutation",
        adapter_kind,
    )
    if match:
        return _call_fixed_purpose_adapter(
            mutation_id, variant=match.group(1), removed=match.group(2)
        )
    match = re.fullmatch(
        r"call-alloc-init-(direct|consuming)-"
        r"(pep523|self-null|callable-type|type-version|recursion|"
        r"stack-space)-refutation",
        adapter_kind,
    )
    if match:
        return _call_alloc_init_adapter(
            mutation_id, protocol=match.group(1), removed=match.group(2)
        )
    match = re.fullmatch(
        r"call-builtin-(fast|fast-keywords)-"
        r"(exactness-guard-equivalence|convention-refutation)",
        adapter_kind,
    )
    if match:
        return _call_builtin_fast_guard_adapter(
            mutation_id,
            keyword=match.group(1) == "fast-keywords",
            equivalent=match.group(2) == "exactness-guard-equivalence",
        )
    match = re.fullmatch(
        r"call-(keyword-non-python|non-python-general)-"
        r"(python-function|bound-method)-safe-relaxation",
        adapter_kind,
    )
    if match:
        return _call_non_python_guard_adapter(
            mutation_id,
            keyword=match.group(1) == "keyword-non-python",
            removed=match.group(2),
        )
    match = re.fullmatch(
        r"call-keyword-frame-"
        r"(pep523|callable-shape|function-version|recursion)-refutation",
        adapter_kind,
    )
    if match:
        return _call_keyword_frame_adapter(
            mutation_id, removed=match.group(1)
        )
    match = re.fullmatch(
        r"call-keyword-bound-frame-"
        r"(pep523|method-shape|function-shape|function-version|self-null|"
        r"recursion)-refutation",
        adapter_kind,
    )
    if match:
        return _call_keyword_bound_frame_adapter(
            mutation_id, removed=match.group(1)
        )
    match = re.fullmatch(
        r"call-extended-python-frame-"
        r"(pep523|callable-shape|default-vectorcall|recursion)-refutation",
        adapter_kind,
    )
    if match:
        return _call_extended_python_frame_adapter(
            mutation_id, removed=match.group(1)
        )
    if (
        adapter_kind
        == "call-ex-python-function-finality-guard-equivalence"
    ):
        return _call_ex_function_finality_adapter(mutation_id)
    if (
        adapter_kind
        == "call-extended-non-python-python-function-safe-relaxation"
    ):
        return _call_extended_non_python_guard_adapter(mutation_id)
    match = re.fullmatch(
        r"call-method-descriptor-(descriptor-fastcall|"
        r"descriptor-fastcall-keywords|descriptor-noargs|descriptor-one-arg)-"
        r"(descriptor-shape|convention|arity|receiver-subtype|recursion)-"
        r"(?:refutation|safe-relaxation)",
        adapter_kind,
    )
    if match:
        return _call_method_descriptor_adapter(
            mutation_id, variant=match.group(1), removed=match.group(2)
        )
    match = re.fullmatch(
        r"call-purpose-(observable-builtin-class|observable-isinstance|"
        r"observable-list-append)-(callable-type|vectorcall|call-layout|"
        r"callable-identity|self-presence|receiver-layout|receiver-subtype)-"
        r"(?:refutation|safe-relaxation)",
        adapter_kind,
    )
    if match:
        return _call_purpose_adapter(
            mutation_id, variant=match.group(1), removed=match.group(2)
        )
    raise GuardAnalysisError(f"unknown guard adapter: {adapter_kind}")


def _coqc_arguments(project_root: Path, artifact_root: Path) -> list[str]:
    local = project_root / "_opam/bin/coqc"
    checker = local if local.is_file() else Path("coqc")
    return [
        str(checker),
        "-q",
        "-require-import",
        "ExtLib.Structures.Monad",
        "-Q",
        "CRIS/itreeS",
        "ITreeS",
        "-Q",
        "CRIS/theories",
        "CRIS",
        "-Q",
        "CRIS/library",
        "CRIS",
        "-Q",
        "CRIS/extract",
        "CRIS",
        "-Q",
        "sequential/cpython_common",
        "CRIS.cpython_common",
        "-Q",
        "sequential/cpython_add_int",
        "CRIS.cpython_add_int",
        "-Q",
        "sequential/cpython_float_binary",
        "CRIS.cpython_float_binary",
        "-Q",
        "sequential/cpython_compare_op",
        "CRIS.cpython_compare_op",
        "-Q",
        "sequential/cpython_to_bool",
        "CRIS.cpython_to_bool",
        "-Q",
        "sequential/cpython_contains_op",
        "CRIS.cpython_contains_op",
        "-Q",
        "sequential/cpython_unicode_add",
        "CRIS.cpython_unicode_add",
        "-Q",
        "sequential/cpython_subscr",
        "CRIS.cpython_subscr",
        "-Q",
        "sequential/cpython_call",
        "CRIS.cpython_call",
        "-Q",
        "sequential/cpython_load_attr",
        "CRIS.cpython_load_attr",
        "-Q",
        "sequential/cpython_load_attr_callable",
        "CRIS.cpython_load_attr_callable",
        "-Q",
        "sequential/cpython_unpack_tuple",
        "CRIS.cpython_unpack_tuple",
        "-Q",
        "sequential/cpython_load_global",
        "CRIS.cpython_load_global",
        "-Q",
        "sequential/cpython_store_attr",
        "CRIS.cpython_store_attr",
        "-Q",
        "sequential/cpython_get_iter",
        "CRIS.cpython_get_iter",
        "-Q",
        "sequential/cpython_for_iter",
        "CRIS.cpython_for_iter",
        "-Q",
        "sequential/cpython_send",
        "CRIS.cpython_send",
        "-Q",
        "sequential/cpython_load_super_attr",
        "CRIS.cpython_load_super_attr",
        "-Q",
        "sequential/cpython_control_flow",
        "CRIS.cpython_control_flow",
        "-Q",
        "sequential/cpython_store_subscr",
        "CRIS.cpython_store_subscr",
        "-Q",
        "sequential/cpython_binary_extend",
        "CRIS.cpython_binary_extend",
        "-Q",
        str(artifact_root / "sequential/cpython_guard_analysis"),
        "CRIS.cpython_guard_analysis",
    ]


def _compile_adapter(
    *,
    project_root: Path,
    artifact_root: Path,
    mutation_id: str,
    adapter_kind: str,
) -> dict[str, Any]:
    module, theorem, source = _adapter_source(adapter_kind, mutation_id)
    relative = Path(
        f"sequential/cpython_guard_analysis/generated/{module}.v"
    )
    source_path = artifact_root / relative
    source_path.parent.mkdir(parents=True, exist_ok=True)
    source_path.write_text(source)
    try:
        completed = subprocess.run(
            [*_coqc_arguments(project_root, artifact_root), str(source_path)],
            cwd=project_root,
            capture_output=True,
            text=True,
            timeout=GUARD_KERNEL_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as error:
        return {
            "kernel_status": "timeout",
            "kernel_stdout": str(error.stdout or ""),
            "kernel_stderr": str(error.stderr or ""),
        }
    if completed.returncode != 0:
        return {
            "kernel_status": "failed",
            "kernel_stdout": completed.stdout,
            "kernel_stderr": completed.stderr,
        }
    artifact = source_path.with_suffix(".vo")
    if not artifact.is_file():
        raise GuardAnalysisError(f"Rocq did not produce {artifact}")
    result = {
        "kernel_status": "passed",
        "kernel_checker": rocq_version(project_root),
        "adapter_kind": adapter_kind,
        "theorem": theorem,
        "source": relative.as_posix(),
        "source_sha256": sha256_file(source_path),
        "kernel_artifact": relative.with_suffix(".vo").as_posix(),
        "kernel_artifact_sha256": sha256_file(artifact),
    }
    if adapter_kind.endswith(
        "recursion-threshold-safe-relaxation"
    ):
        result["domain_extension_theorem"] = (
            f"{module}.relaxation_strictly_extends_original_guard"
        )
    return result


def _int_binary_runtime_script(operation: str, *, left: bool) -> str:
    methods = {
        "add": ("__add__", "__radd__", "+"),
        "multiply": ("__mul__", "__rmul__", "*"),
        "subtract": ("__sub__", "__rsub__", "-"),
    }
    direct, reflected, symbol = methods[operation]
    method = direct if left else reflected
    generic = f"x {symbol} 2" if left else f"40 {symbol} x"
    projected = (
        f"int(x) {symbol} 2" if left else f"40 {symbol} int(x)"
    )
    payload = 40 if left else 2
    side = "left" if left else "right"
    return f'''import json
class Operand(int):
    def {method}(self, other):
        return "{operation}-{side}-override"
x = Operand({payload})
generic = {generic}
fast_projection = {projected}
print(json.dumps({{"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic}}, sort_keys=True))
'''


def _float_binary_runtime_script(operation: str, *, left: bool) -> str:
    methods = {
        "add": ("__add__", "__radd__", "+"),
        "multiply": ("__mul__", "__rmul__", "*"),
        "subtract": ("__sub__", "__rsub__", "-"),
    }
    direct, reflected, symbol = methods[operation]
    method = direct if left else reflected
    generic = f"x {symbol} 2.0" if left else f"40.0 {symbol} x"
    projected = (
        f"float(x) {symbol} 2.0"
        if left
        else f"40.0 {symbol} float(x)"
    )
    payload = 40.0 if left else 2.0
    side = "left" if left else "right"
    return f'''import json
class Operand(float):
    def {method}(self, other):
        return "{operation}-{side}-override"
x = Operand({payload!r})
generic = {generic}
fast_projection = {projected}
print(json.dumps({{"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic}}, sort_keys=True))
'''


def _compare_runtime_script(domain: str, *, left: bool) -> str:
    domain_values = {
        "int": ("int", "40", "2"),
        "float": ("float", "40.0", "2.0"),
        "string": ("str", repr("forty"), repr("two")),
    }
    try:
        base, left_payload, right_payload = domain_values[domain]
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown comparison runtime domain: {domain}"
        ) from error
    subclass_payload = left_payload if left else right_payload
    generic = "x == base_operand" if left else "base_operand == x"
    projected = (
        f"{base}(x) == base_operand"
        if left
        else f"base_operand == {base}(x)"
    )
    base_operand = right_payload if left else left_payload
    side = "left" if left else "right"
    return f'''import json
class Operand({base}):
    def __eq__(self, other):
        return True
x = Operand({subclass_payload})
base_operand = {base_operand}
generic = {generic}
fast_projection = {projected}
print(json.dumps({{"diverges": generic != fast_projection,
                  "domain": "{domain}",
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "side": "{side}"}}, sort_keys=True))
'''


def _to_bool_runtime_script(domain: str) -> str:
    if domain == "bool":
        setup = "x = object()"
        projected = "'non-bool:' + type(x).__name__"
    elif domain == "none":
        setup = "x = object()"
        projected = "False"
    elif domain == "int":
        setup = '''class Operand(int):
    def __bool__(self):
        return False
x = Operand(1)'''
        projected = "int(x) != 0"
    elif domain == "list":
        setup = '''class Operand(list):
    def __bool__(self):
        return False
x = Operand([1])'''
        projected = "list.__len__(x) != 0"
    elif domain == "string":
        setup = '''class Operand(str):
    def __bool__(self):
        return False
x = Operand("nonempty")'''
        projected = "str.__len__(x) != 0"
    else:
        raise GuardAnalysisError(
            f"unknown truthiness runtime domain: {domain}"
        )
    return f'''import json
{setup}
generic = bool(x)
fast_projection = {projected}
print(json.dumps({{"diverges": generic != fast_projection,
                  "domain": "{domain}",
                  "fast_projection": fast_projection,
                  "generic": generic}}, sort_keys=True))
'''


def _contains_runtime_script(domain: str) -> str:
    bases = {
        "dict": ("dict", "{7: 'present'}"),
        "set": ("set", "{7}"),
    }
    try:
        base, payload = bases[domain]
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown membership runtime domain: {domain}"
        ) from error
    return f'''import json
class Container({base}):
    def __contains__(self, item):
        return False
container = Container({payload})
generic = 7 in container
fast_projection = {base}.__contains__(container, 7)
print(json.dumps({{"diverges": generic != fast_projection,
                  "domain": "{domain}",
                  "fast_projection": fast_projection,
                  "generic": generic}}, sort_keys=True))
'''


def _unicode_add_runtime_script(*, inplace: bool, left: bool) -> str:
    mode = "inplace" if inplace else "plain"
    side = "left" if left else "right"
    payload = "left" if left else "right"
    if inplace:
        owner = "x" if left else repr("left")
        other = repr("right") if left else "x"
        generic = f"owner = {owner}\nowner += {other}\ngeneric = owner"
    else:
        expression = "x + 'right'" if left else "'left' + x"
        generic = f"generic = {expression}"
    projected = (
        "str(x) + 'right'" if left else "'left' + str(x)"
    )
    return f'''import json
class Operand(str):
    def __add__(self, other):
        return "plain-left-override"
    def __radd__(self, other):
        return "reflected-right-override"
    def __iadd__(self, other):
        return "inplace-left-override"
x = Operand({payload!r})
{generic}
fast_projection = {projected}
print(json.dumps({{"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "mode": "{mode}",
                  "side": "{side}"}}, sort_keys=True))
'''


def _unpack_runtime_script(container: str) -> str:
    if container == "list":
        base = "list"
        payload = '["physical-list-item"]'
    elif container == "tuple":
        base = "tuple"
        payload = '("physical-tuple-item",)'
    else:
        raise GuardAnalysisError(f"unknown unpack runtime container: {container}")
    return f'''import json
class Operand({base}):
    def __iter__(self):
        return iter(["generic-iteration-item"])
operand = Operand({payload})
generic = list(operand)
fast_projection = list({base}.__iter__(operand))
print(json.dumps({{"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic}}, sort_keys=True))
'''


def _for_iter_subclass_runtime_script(container: str) -> str:
    if container == "list":
        base = "list"
        payload = '["physical-list-item"]'
    elif container == "tuple":
        base = "tuple"
        payload = '("physical-tuple-item",)'
    else:
        raise GuardAnalysisError(
            f"unknown FOR_ITER subtype container: {container}"
        )
    return f'''import json
class Operand({base}):
    def __iter__(self):
        return self
    def __next__(self):
        return "generic-subtype-next"
operand = Operand({payload})
generic = next(iter(operand))
fast_projection = {base}.__getitem__(operand, 0)
print(json.dumps({{"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "kind": "{container}"}}, sort_keys=True))
'''


def _call_one_arg_runtime_script(kind: str, *, removed: str) -> str:
    if kind not in {"str", "tuple", "type"}:
        raise GuardAnalysisError(f"unknown one-arg builtin class: {kind}")
    if removed == "self-null":
        setup = f'''builtin = {kind}
self_value = object()
argument = [7]
generic_thunk = lambda: builtin(self_value, argument)
fast_thunk = lambda: builtin(argument)'''
    elif removed == "callable-identity":
        setup = f'''builtin = {kind}
argument = [7]
def replacement(value):
    return "replacement-callable-result"
generic_thunk = lambda: replacement(argument)
fast_thunk = lambda: builtin(argument)'''
    else:
        raise GuardAnalysisError(
            f"unknown one-arg builtin guard removal: {removed}"
        )
    return f'''import json
{setup}
def observe(thunk):
    try:
        return ["returned", repr(thunk())]
    except Exception as error:
        return ["raised", type(error).__name__]
generic = observe(generic_thunk)
fast_projection = observe(fast_thunk)
print(json.dumps({{"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "kind": "{kind}",
                  "removed": "{removed}"}}, sort_keys=True))
'''


def _call_fixed_purpose_runtime_script(
    variant: str, *, removed: str
) -> str:
    if (variant, removed) == ("builtin-o", "arity"):
        setup = '''builtin = abs
arguments = (-7, 9)
generic_thunk = lambda: builtin(*arguments)
fast_thunk = lambda: builtin(arguments[0])'''
    elif (variant, removed) == ("builtin-o", "recursion"):
        setup = '''builtin = abs
argument = -7
def exhausted_generic_call():
    raise RecursionError("modeled exhausted C-call recursion budget")
generic_thunk = exhausted_generic_call
fast_thunk = lambda: builtin(argument)'''
    elif (variant, removed) == ("len", "self-null"):
        setup = '''builtin = len
self_value = object()
argument = [7]
generic_thunk = lambda: builtin(self_value, argument)
fast_thunk = lambda: builtin(argument)'''
    elif (variant, removed) == ("len", "callable-identity"):
        setup = '''builtin = len
argument = [7]
def replacement(value):
    return "replacement-callable-result"
generic_thunk = lambda: replacement(argument)
fast_thunk = lambda: builtin(argument)'''
    else:
        raise GuardAnalysisError(
            f"unsupported fixed-purpose runtime projection: "
            f"{(variant, removed)}"
        )
    return f'''import json
{setup}
def observe(thunk):
    try:
        return ["returned", repr(thunk())]
    except Exception as error:
        return ["raised", type(error).__name__]
generic = observe(generic_thunk)
fast_projection = observe(fast_thunk)
print(json.dumps({{"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "variant": "{variant}",
                  "removed": "{removed}"}}, sort_keys=True))
'''


def _call_alloc_init_runtime_script(removed: str) -> str:
    if removed == "self-null":
        setup = '''class Target:
    def __init__(self, argument):
        self.value = argument
self_value = object()
argument = "argument"
generic_thunk = lambda: Target(self_value, argument).value
fast_thunk = lambda: Target(argument).value'''
    elif removed == "callable-type":
        setup = '''class CachedTarget:
    def __init__(self, argument):
        self.value = "cached-init:" + argument
def replacement(argument):
    return "replacement-callable:" + argument
argument = "argument"
generic_thunk = lambda: replacement(argument)
fast_thunk = lambda: CachedTarget(argument).value'''
    elif removed == "type-version":
        setup = '''class Target:
    def __init__(self):
        self.value = "cached-init"
cached_init = Target.__init__
def updated_init(self):
    self.value = "updated-init"
Target.__init__ = updated_init
generic_thunk = lambda: Target().value
def cached_projection():
    instance = Target.__new__(Target)
    cached_init(instance)
    return instance.value
fast_thunk = cached_projection'''
    elif removed == "recursion":
        setup = '''class CachedTarget:
    pass
def exhausted_generic_call():
    raise RecursionError("modeled exhausted two-frame recursion budget")
generic_thunk = exhausted_generic_call
fast_thunk = lambda: type(CachedTarget()).__name__'''
    else:
        raise GuardAnalysisError(
            f"unsupported alloc/init runtime projection: {removed}"
        )
    return f'''import json
{setup}
def observe(thunk):
    try:
        return ["returned", repr(thunk())]
    except Exception as error:
        return ["raised", type(error).__name__]
generic = observe(generic_thunk)
fast_projection = observe(fast_thunk)
print(json.dumps({{"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "removed": "{removed}"}}, sort_keys=True))
'''


def _subscript_container_runtime_script(kind: str) -> str:
    shapes = {
        "list-int": ("list", "[7]", "0"),
        "list-slice": ("list", "[7]", "slice(0, 1)"),
        "tuple-int": ("tuple", "(7,)", "0"),
        "str-int": ("str", repr("a"), "0"),
        "ustr-int": ("str", repr("a"), "0"),
        "exact-dict": ("dict", "{1: 7}", "1"),
    }
    try:
        base, payload, key = shapes[kind]
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown subscript container runtime kind: {kind}"
        ) from error
    return f'''import json
class Container({base}):
    def __getitem__(self, key):
        return "subclass-getitem-override"
container = Container({payload})
key = {key}
generic = container[key]
fast_projection = {base}.__getitem__(container, key)
print(json.dumps({{"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "kind": "{kind}"}}, sort_keys=True))
'''


def _subscript_index_runtime_script(kind: str) -> str:
    shapes = {
        "list-int": ("list", "[7]"),
        "tuple-int": ("tuple", "(7,)"),
        "str-int": ("str", repr("a")),
        "ustr-int": ("str", repr("a")),
    }
    try:
        base, payload = shapes[kind]
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown subscript index runtime kind: {kind}"
        ) from error
    return f'''import json
class Index(int):
    index_called = False
    def __index__(self):
        type(self).index_called = True
        return 99
container = {payload}
index = Index(0)
generic = container[index]
fast_projection = {base}.__getitem__(container, int(index))
print(json.dumps({{"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "index_called": Index.index_called,
                  "kind": "{kind}"}}, sort_keys=True))
'''


def _subscript_negative_index_runtime_script(kind: str) -> str:
    shapes = {
        "tuple-int": ("tuple", "(10, 20, 30)"),
        "str-int": ("str", repr("abc")),
        "ustr-int": ("str", repr("abc")),
    }
    try:
        base, payload = shapes[kind]
    except KeyError as error:
        raise GuardAnalysisError(
            f"unknown negative-index runtime kind: {kind}"
        ) from error
    return f'''import json
container = {payload}
index = -1
generic = container[index]
raw_compact_digit = abs(index)
fast_projection = {base}.__getitem__(container, raw_compact_digit)
print(json.dumps({{"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "kind": "{kind}",
                  "raw_compact_digit": raw_compact_digit}}, sort_keys=True))
'''


def _subscript_dict_routing_runtime_script() -> str:
    return '''import json
class Container(dict):
    def __getitem__(self, key):
        return "custom-mp-subscript"
container = Container({"key": "base-dict-subscript"})
generic = container["key"]
fast_projection = dict.__getitem__(container, "key")
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
'''


def _load_attr_method_runtime_script(
    *, is_method: bool, removed: str
) -> str:
    if is_method:
        class_body = '''class C:
    def answer(self):
        return "cached-class-descriptor"
owner = C()
cached_projection = C.__dict__["answer"](owner)'''
    else:
        class_body = '''class C:
    answer = "cached-class-descriptor"
owner = C()
cached_projection = C.__dict__["answer"]'''
    if removed == "type-version":
        mutation = '''C.answer = property(lambda self: "updated-descriptor-result")
generic = owner.answer'''
    else:
        mutation = '''owner.answer = "instance-dict-result"
generic = owner.answer'''
    return f'''import json
{class_body}
{mutation}
print(json.dumps({{"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}}, sort_keys=True))
'''


_RUNTIME_SCRIPTS: dict[str, str] = {
    "binary-extend-descriptor-match-refutation": '''import json
class Operand:
    def __add__(self, other):
        return "current-generic-dispatch"
generic = Operand() + Operand()
cached_projection = "stale-descriptor-action"
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "to-bool-always-true-version-refutation": '''import json
class Operand:
    def __bool__(self):
        return False
operand = Operand()
generic = bool(operand)
cached_projection = True
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-global-module-globals-version-refutation": '''import json
namespace = {"answer": "current-global-value"}
cached_projection = "stale-global-value"
generic = namespace["answer"]
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-global-module-globals-exactness-refutation": '''import json
class Globals(dict):
    def __getitem__(self, name):
        if name == "answer":
            return "mapping-global-value"
        return super().__getitem__(name)
namespace = Globals(answer="raw-global-value")
generic = eval("answer", namespace)
cached_projection = dict.__getitem__(namespace, "answer")
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-global-builtin-globals-exactness-refutation": '''import json
class Globals(dict):
    def __getitem__(self, name):
        if name == "answer":
            return "mapping-global-shadow"
        return super().__getitem__(name)
namespace = Globals(__builtins__={"answer": "raw-builtin-value"})
generic = eval("answer", namespace)
cached_projection = dict.__getitem__(namespace, "__builtins__")["answer"]
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-global-builtin-builtins-exactness-refutation": '''import json
class Builtins(dict):
    def __getitem__(self, name):
        if name == "answer":
            return "mapping-builtin-value"
        return super().__getitem__(name)
builtins_namespace = Builtins(answer="raw-builtin-value")
namespace = {"__builtins__": builtins_namespace}
generic = eval("answer", namespace)
cached_projection = dict.__getitem__(builtins_namespace, "answer")
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-global-builtin-globals-version-refutation": '''import json
globals_namespace = {"answer": "new-global-shadow"}
builtins_namespace = {"answer": "cached-builtin-value"}
cached_projection = builtins_namespace["answer"]
generic = globals_namespace.get("answer", builtins_namespace["answer"])
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-global-builtin-builtins-version-refutation": '''import json
globals_namespace = {}
builtins_namespace = {"answer": "updated-builtin-value"}
cached_projection = "stale-builtin-value"
generic = globals_namespace.get("answer", builtins_namespace["answer"])
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-attr-metaclass-version-refutation": '''import json
class Meta(type):
    def __getattribute__(cls, name):
        if name == "answer":
            return "metaclass-descriptor-result"
        return super().__getattribute__(name)
class C(metaclass=Meta):
    answer = "cached-class-value"
generic = C.answer
cached_projection = C.__dict__["answer"]
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-attr-class-version-immutable-refutation": '''import json
class C:
    answer = "cached-class-value"
cached_projection = C.__dict__["answer"]
C.answer = "dynamic-class-value"
generic = C.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-attr-class-version-versioned-metaclass-refutation": '''import json
class Meta(type):
    pass
class C(metaclass=Meta):
    answer = "cached-class-value"
cached_projection = C.__dict__["answer"]
C.answer = "dynamic-class-value"
generic = C.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-attr-module-routing-refutation": '''import json
import types
class CustomModule(types.ModuleType):
    def __getattribute__(self, name):
        if name == "answer":
            return "user-getattro-result"
        return super().__getattribute__(name)
module = CustomModule("guard_projection")
module.__dict__["answer"] = "cached-module-value"
cached_projection = module.__dict__["answer"]
generic = module.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-attr-module-keys-version-refutation": '''import json
import types
module = types.ModuleType("guard_projection")
module.answer = "cached-module-value"
cached_projection = module.__dict__["answer"]
module.answer = "updated-module-value"
generic = module.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-attr-module-nonnull-refutation": '''import json
import types
module = types.ModuleType("guard_projection")
module.__getattr__ = lambda name: "module-getattr-result"
cached_projection = None
generic = module.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-attr-with-hint-version-refutation": '''import json
class C:
    pass
owner = C()
owner.answer = "cached-instance-value"
cached_projection = owner.__dict__["answer"]
C.answer = property(lambda self: "descriptor-result")
generic = owner.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-attr-with-hint-key-identity-refutation": '''import json
class C:
    pass
owner = C()
owner.other = "stale-hint-value"
owner.answer = "generic-answer-value"
cached_projection = list(owner.__dict__.values())[0]
generic = owner.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-attr-with-hint-nonnull-refutation": '''import json
class C:
    def __getattr__(self, name):
        return "user-getattribute-result"
owner = C()
owner.answer = "cached-instance-value"
del owner.answer
cached_projection = None
generic = owner.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-attr-property-type-version-refutation": '''import json
class C:
    @property
    def answer(self):
        return "cached-property-result"
owner = C()
cached_getter = C.__dict__["answer"].fget
C.answer = property(lambda self: "updated-property-result")
cached_projection = cached_getter(owner)
generic = owner.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
    "load-attr-getattribute-type-version-refutation": '''import json
class C:
    def __getattribute__(self, name):
        if name == "answer":
            return "cached-getattribute-result"
        return super().__getattribute__(name)
owner = C()
cached_getattribute = C.__dict__["__getattribute__"]
def updated_getattribute(self, name):
    if name == "answer":
        return "updated-getattribute-result"
    return object.__getattribute__(self, name)
C.__getattribute__ = updated_getattribute
cached_projection = cached_getattribute(owner, "answer")
generic = owner.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
''',
}

for _operation in ("add", "multiply", "subtract"):
    for _side, _left in (("left", True), ("right", False)):
        for _scope in ("subclass", "unbounded-subclass"):
            _RUNTIME_SCRIPTS[
                f"{_operation}-int-{_side}-{_scope}-refutation"
            ] = _int_binary_runtime_script(_operation, left=_left)
        _RUNTIME_SCRIPTS[
            f"{_operation}-float-{_side}-subclass-refutation"
        ] = _float_binary_runtime_script(_operation, left=_left)

for _domain in ("int", "float", "string"):
    for _side, _left in (("left", True), ("right", False)):
        _RUNTIME_SCRIPTS[
            f"compare-{_domain}-{_side}-subclass-refutation"
        ] = _compare_runtime_script(_domain, left=_left)
        if _domain == "int":
            _RUNTIME_SCRIPTS[
                f"compare-int-{_side}-unbounded-subclass-refutation"
            ] = _compare_runtime_script("int", left=_left)

for _domain, _mode in (
    ("bool", "singleton"),
    ("none", "singleton"),
    ("int", "subclass"),
    ("int", "unbounded-subclass"),
    ("list", "subclass"),
    ("string", "subclass"),
):
    _RUNTIME_SCRIPTS[
        f"to-bool-{_domain}-{_mode}-refutation"
    ] = _to_bool_runtime_script(_domain)

_RUNTIME_SCRIPTS[
    "to-bool-int-exact-subclass-refutation"
] = _to_bool_runtime_script("int")

for _domain in ("dict", "set"):
    _RUNTIME_SCRIPTS[
        f"contains-{_domain}-subclass-refutation"
    ] = _contains_runtime_script(_domain)

for _mode, _inplace in (("plain", False), ("inplace", True)):
    for _side, _left in (("left", True), ("right", False)):
        _RUNTIME_SCRIPTS[
            f"unicode-add-{_mode}-{_side}-subclass-refutation"
        ] = _unicode_add_runtime_script(inplace=_inplace, left=_left)

for _container in ("list", "tuple"):
    for _arity_mode in ("dynamic", "two"):
        _RUNTIME_SCRIPTS[
            f"unpack-{_container}-{_arity_mode}-exactness-refutation"
        ] = _unpack_runtime_script(_container)
    _RUNTIME_SCRIPTS[
        f"for-iter-{_container}-subclass-marker-refutation"
    ] = _for_iter_subclass_runtime_script(_container)

for _one_arg_kind in ("str", "tuple", "type"):
    for _one_arg_removed in ("self-null", "callable-identity"):
        _RUNTIME_SCRIPTS[
            f"call-one-arg-{_one_arg_kind}-{_one_arg_removed}-refutation"
        ] = _call_one_arg_runtime_script(
            _one_arg_kind, removed=_one_arg_removed
        )

for _fixed_variant, _fixed_removed in (
    ("builtin-o", "arity"),
    ("builtin-o", "recursion"),
    ("len", "self-null"),
    ("len", "callable-identity"),
):
    _RUNTIME_SCRIPTS[
        f"call-fixed-{_fixed_variant}-{_fixed_removed}-refutation"
    ] = _call_fixed_purpose_runtime_script(
        _fixed_variant, removed=_fixed_removed
    )

for _alloc_protocol in ("direct", "consuming"):
    for _alloc_removed in ("self-null", "callable-type", "type-version"):
        _RUNTIME_SCRIPTS[
            f"call-alloc-init-{_alloc_protocol}-{_alloc_removed}-refutation"
        ] = _call_alloc_init_runtime_script(_alloc_removed)
_RUNTIME_SCRIPTS[
    "call-alloc-init-direct-recursion-refutation"
] = _call_alloc_init_runtime_script("recursion")
_RUNTIME_SCRIPTS[
    "call-alloc-init-direct-recursion-threshold-refutation"
] = _call_alloc_init_runtime_script("recursion")

for _subscript_kind in (
    "list-int",
    "list-slice",
    "tuple-int",
    "str-int",
    "ustr-int",
    "exact-dict",
):
    _RUNTIME_SCRIPTS[
        f"subscript-{_subscript_kind}-container-subclass-refutation"
    ] = _subscript_container_runtime_script(_subscript_kind)

for _subscript_kind in ("tuple-int", "str-int", "ustr-int"):
    _RUNTIME_SCRIPTS[
        f"subscript-{_subscript_kind}-negative-index-refutation"
    ] = _subscript_negative_index_runtime_script(_subscript_kind)

_RUNTIME_SCRIPTS[
    "subscript-dict-mapping-function-refutation"
] = _subscript_dict_routing_runtime_script()

for _method_slug in (
    "method-with-values",
    "method-no-dict",
    "method-lazy-dict",
    "nondescriptor-with-values",
    "nondescriptor-no-dict",
):
    for _method_removed in (
        "type-version",
        "inline-valid",
        "keys-version",
        "dict-absence",
    ):
        _RUNTIME_SCRIPTS[
            f"load-attr-{_method_slug}-{_method_removed}-refutation"
        ] = _load_attr_method_runtime_script(
            is_method=_method_slug.startswith("method-"),
            removed=_method_removed,
        )


def _run_runtime_projection(
    *,
    artifact_root: Path,
    adapter_kind: str,
    mutation_id: str,
    runtime_python: Path | None,
) -> dict[str, Any]:
    source = _RUNTIME_SCRIPTS.get(adapter_kind)
    if source is None or runtime_python is None:
        return {
            "status": "not-assessed",
            "artifact": None,
            "artifact_sha256": None,
        }
    relative_script = Path(
        f"tools/cpython_specialize/generated/guard_analysis/runtime/"
        f"{mutation_id}.py"
    )
    script_path = artifact_root / relative_script
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(source)
    completed = subprocess.run(
        [str(runtime_python), str(script_path)],
        capture_output=True,
        text=True,
    )
    try:
        observation = json.loads(completed.stdout) if completed.stdout else None
    except json.JSONDecodeError:
        observation = None
    observed = (
        completed.returncode == 0
        and isinstance(observation, dict)
        and observation.get("diverges") is True
    )
    version = subprocess.run(
        [str(runtime_python), "--version"],
        capture_output=True,
        text=True,
    )
    result = {
        "schema_version": 1,
        "mutation_id": mutation_id,
        "evidence_scope": "model-projection-not-specialized-reachability",
        "interpreter": str(runtime_python.resolve()),
        "interpreter_version": (version.stdout or version.stderr).strip(),
        "script": relative_script.as_posix(),
        "script_sha256": sha256_file(script_path),
        "exit_code": completed.returncode,
        "stdout": completed.stdout.strip(),
        "stderr": completed.stderr.strip(),
        "observation": observation,
        "status": "model-projection-observed" if observed else "not-observed",
    }
    relative_result = relative_script.with_suffix(".json")
    result_path = artifact_root / relative_result
    result_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return {
        "status": result["status"],
        "artifact": relative_result.as_posix(),
        "artifact_sha256": sha256_file(result_path),
    }


def _run_original_failure_reproducer(
    *,
    artifact_root: Path,
    project_root: Path,
    runtime_python: Path | None,
    source_commit: str | None,
) -> dict[str, dict[str, Any]]:
    if runtime_python is None:
        return {}
    script = project_root / "tools/cpython_specialize/repro_recursion_failures.py"
    completed = subprocess.run(
        [str(runtime_python), str(script), "--case", "all"],
        cwd=project_root,
        capture_output=True,
        text=True,
    )
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return {}
    if completed.returncode == 2:
        return {}
    result = {
        "schema_version": 1,
        "evidence_scope": "actual-specialized-opcode-versus-generic-control",
        "source_commit": source_commit,
        "interpreter": str(runtime_python.resolve()),
        "reproducer": script.relative_to(project_root).as_posix(),
        "reproducer_sha256": sha256_file(script),
        "exit_code": completed.returncode,
        "payload": payload,
    }
    relative = Path(
        "tools/cpython_specialize/generated/guard_analysis/runtime/"
        f"original-recursion-{source_commit or 'unknown'}.json"
    )
    target = artifact_root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    result_hash = sha256_file(target)
    by_case = {
        comparison.get("case"): comparison
        for comparison in payload.get("comparisons", [])
        if isinstance(comparison, dict)
    }
    answer: dict[str, dict[str, Any]] = {}
    for opcode, case in (
        ("CALL_EX_PY", "call-ex-py"),
        ("CALL_KW_BOUND_METHOD", "call-kw-bound-method"),
    ):
        reproduced = by_case.get(case, {}).get("reproduced") is True
        answer[opcode] = {
            "runtime_status": (
                "specialized-divergence-observed"
                if reproduced
                else "not-observed"
            ),
            "runtime_artifact": relative.as_posix(),
            "runtime_artifact_sha256": result_hash,
            "bug_classification": reproduced,
        }
    return answer


def _original_guard_result(
    plan: dict[str, Any], input_report_sha256: str,
    runtime: dict[str, Any] | None = None,
) -> dict[str, Any]:
    rows = _guard_rows(plan)
    binding = plan.get("positive_proof_binding") or plan.get(
        "failure_witness_binding"
    ) or {}
    proof_status = plan.get("proof_status")
    if not rows:
        status = "guard-unavailable"
    elif proof_status == "proved" and plan.get("kernel_check_status") == "passed":
        status = "guard-sufficient"
    elif (
        proof_status == "verification-failure-region"
        and plan.get("kernel_check_status") == "passed"
    ):
        status = "insufficient-guard"
    else:
        status = "open-obligation"
    runtime = runtime or {}
    result = {
        "opcode": plan.get("opcode"),
        "source_commit": plan.get("source_commit"),
        "source_rule_sha256": _source_rule_sha256(plan, binding),
        "nsir_fingerprint": plan.get("nsir_fingerprint"),
        "original_guard_sha256": _digest(rows),
        "status": status,
        "proof_status": proof_status,
        "theorem": (
            plan.get("positive_refinement_theorem")
            if status == "guard-sufficient"
            else plan.get("negative_witness_theorem")
            if status == "insufficient-guard"
            else None
        ),
        "kernel_artifact": (
            plan.get("generated_kernel_artifact")
            if status in {"guard-sufficient", "insufficient-guard"}
            else None
        ),
        "kernel_artifact_sha256": (
            plan.get("generated_kernel_artifact_sha256")
            if status in {"guard-sufficient", "insufficient-guard"}
            else None
        ),
        "bug_classification": runtime.get("bug_classification", False),
        "runtime_status": runtime.get("runtime_status", "not-assessed"),
        "runtime_artifact": runtime.get("runtime_artifact"),
        "runtime_artifact_sha256": runtime.get("runtime_artifact_sha256"),
        "input_report_sha256": input_report_sha256,
    }
    result["analysis_id"] = _digest(result)
    return result


def _guard_strengthening_kind(plan: dict[str, Any]) -> str | None:
    """Select a source-level repair by semantic protocol, never opcode name."""

    bindings = dict(plan.get("template_bindings", []))
    protocol = (
        bindings.get("family"),
        bindings.get("value_domain"),
        bindings.get("generic_operation"),
        bindings.get("call_extended_variant"),
        bindings.get("call_extended_kind"),
        bindings.get("installation_invariant"),
        bindings.get("cache_protocol"),
        bindings.get("stability_protocol"),
        bindings.get("execution_protocol"),
        bindings.get("part_protocol"),
    )
    call_ex = (
        "CALL_FUNCTION_EX",
        "python-frame-entry-recursion-observation",
        "python-frame-entry-recursion-observation",
        "extended-python-missing-recursion",
        "ExtendedPythonMissingRecursion",
        "exact-python-function+default-vectorcall+extended-call-selector",
        "exact-python-selector-no-cache",
        "default-vectorcall-selector+source-stack-precondition",
        "tuple-normalization+extended-binding+unchecked-recursion-frame-transfer",
        "extended-tuple+missing-recursion-guard+unchecked-frame",
    )
    call_kw_direct = (
        "CALL_KW",
        "python-frame-entry-recursion-observation",
        "python-frame-entry-recursion-observation",
        "keyword-bound-missing-recursion",
        "KeywordBoundMissingRecursion",
        "exact-bound-method+python-function+keyword-frame-selector",
        "function-version-cache-writer-reader-join",
        "function-version-invalidation+default-vectorcall",
        "bound-method-keyword-binding+unchecked-recursion-frame-transfer",
        "keyword-bound+missing-recursion-guard+unchecked-frame",
    )
    call_kw_implicit = (
        "CALL_KW",
        "python-frame-entry-recursion-observation",
        "python-frame-entry-recursion-observation",
        "keyword-bound-missing-recursion-implicit-stack",
        "KeywordBoundMissingRecursion",
        "exact-bound-method+python-function+keyword-frame-selector",
        "function-version-cache-writer-reader-join",
        "function-version-invalidation+default-vectorcall",
        "bound-method-keyword-binding+unchecked-recursion-frame-transfer+implicit-macro-stack-boundary",
        "keyword-bound+missing-recursion-guard+unchecked-frame+implicit-macro-stack-boundary",
    )
    if protocol == call_ex:
        return "call-ex-python-recursion-guard-strengthening"
    if protocol in {call_kw_direct, call_kw_implicit}:
        return "call-kw-bound-method-recursion-guard-strengthening"
    return None


def _guard_strengthening_identity_payload(
    plan: dict[str, Any], adapter_kind: str
) -> dict[str, Any]:
    binding = plan.get("failure_witness_binding") or {}
    macro_parts = list(binding.get("macro_parts") or [])
    prefix_parts: list[str] = []
    for part in macro_parts:
        if not prefix_parts and part.startswith("_RECORD_"):
            prefix_parts.append(part)
            continue
        if prefix_parts and part.startswith("unused/"):
            prefix_parts.append(part)
            continue
        break
    if not macro_parts:
        raise GuardAnalysisError(
            f"{plan.get('opcode')} lacks a runtime uop for guard insertion"
        )
    if prefix_parts:
        if (
            len(prefix_parts) != 2
            or not prefix_parts[0].startswith("_RECORD_")
            or not prefix_parts[1].startswith("unused/")
            or len(macro_parts) <= len(prefix_parts)
        ):
            raise GuardAnalysisError(
                f"{plan.get('opcode')} has an unrecognized recording prefix"
            )
        placement = "after-recording-prefix-before-first-runtime-uop"
        classification = "source-prefix-runtime-inert"
        basis = (
            "prefix contains one tier2 _RECORD_ uop, which CPython marks as "
            "tracer-inserted and never executed, followed only by a cache-skip "
            "macro part; insertion precedes the first runtime uop"
        )
    else:
        placement = "macro-entry-before-first-uop"
        classification = "empty-source-prefix"
        basis = (
            "the inserted guard is the first runtime uop, so its deopt path "
            "has an empty effect prefix"
        )
    prefix_analysis = {
        "schema_version": 1,
        "classification": classification,
        "placement": placement,
        "macro_parts_sha256": _digest(macro_parts),
        "prefix_parts": prefix_parts,
        "effects": {
            "stack_write_or_pop": False,
            "instruction_pointer": False,
            "exception_state": False,
            "refcount": False,
            "counter": False,
            "cache_or_heap": False,
            "other_observable": False,
        },
        "protected_generic_restart_state": [
            "operand-stack",
            "instruction-pointer",
            "exception-state",
            "reference-counts",
            "runtime-counters",
            "cache-and-heap",
        ],
        "generic_restart_state_preserved": True,
        "basis": basis,
    }
    prefix_analysis["analysis_sha256"] = _digest(prefix_analysis)
    return {
        "schema_version": 2,
        "source_commit": plan.get("source_commit"),
        "source_rule_sha256": _source_rule_sha256(plan, binding),
        "nsir_fingerprint": plan.get("nsir_fingerprint"),
        "opcode": plan.get("opcode"),
        "template_id": plan.get("template_id"),
        "template_bindings_sha256": _digest(plan.get("template_bindings", [])),
        "adapter_kind": adapter_kind,
        "added_source_guard": {
            "uop": "_CHECK_RECURSION_REMAINING",
            "exit_condition": "tstate -> py_recursion_remaining <= 1",
            "success_predicate": "1 < py_recursion_remaining",
            "placement": placement,
        },
        "repair_relation": "original_guard && recursion_budget_guard",
        "deopt_prefix_safety": prefix_analysis,
    }


def _build_guard_strengthening(
    *,
    plan: dict[str, Any],
    project_root: Path,
    artifact_root: Path,
    kernel_check: bool,
) -> dict[str, Any] | None:
    adapter_kind = _guard_strengthening_kind(plan)
    if adapter_kind is None:
        return None
    identity = _guard_strengthening_identity_payload(plan, adapter_kind)
    repair_id = _digest(identity)
    evidence: dict[str, Any] | None = None
    diagnostic: str | None = None
    if kernel_check:
        compiled = _compile_adapter(
            project_root=project_root,
            artifact_root=artifact_root,
            mutation_id=repair_id,
            adapter_kind=adapter_kind,
        )
        if compiled.get("kernel_status") == "passed":
            status = "proved"
            module = str(compiled["theorem"]).rsplit(".", 1)[0]
            evidence = {
                "schema_version": GUARD_EVIDENCE_SCHEMA_VERSION,
                "claim_kind": "guard-strengthening-refinement",
                "repair_id": repair_id,
                **compiled,
                "deopt_prefix_preservation_theorem": (
                    f"{module}.deopt_prefix_preserves_generic_restart_state"
                ),
                "conditional_dispatch_reconstruction_theorem": (
                    f"{module}.failed_guard_reconstructs_generic_dispatch"
                ),
                "deopt_prefix_analysis_sha256": identity[
                    "deopt_prefix_safety"
                ]["analysis_sha256"],
            }
            evidence["evidence_id"] = _digest(evidence)
        else:
            status = "open-obligation"
            diagnostic = str(
                compiled.get("kernel_stderr") or compiled.get("kernel_stdout")
            ).strip()
    else:
        status = "open-obligation"
        diagnostic = "kernel-check-not-requested"
    result = {
        **identity,
        "repair_id": repair_id,
        "status": status,
        "evidence": evidence,
        "kernel_diagnostic": diagnostic,
        "source_patch_required": True,
        "upstream_ready": False,
    }
    return result


def _guard_repair_mutation_specs(
    strengthening_adapter_kind: str,
    *,
    placement: str,
) -> tuple[dict[str, Any], ...]:
    if strengthening_adapter_kind == (
        "call-ex-python-recursion-guard-strengthening"
    ):
        prefix = "call-ex-python-recursion"
    elif strengthening_adapter_kind == (
        "call-kw-bound-method-recursion-guard-strengthening"
    ):
        prefix = "call-kw-bound-method-recursion"
    else:
        return ()
    return (
        {
            "mutation_kind": "added-guard-deletion",
            "adapter_kind": f"{prefix}-guard-deletion-refutation",
            "mutated_source_guard": None,
            "generalization_atoms_removed": [
                "recursion-budget-guard",
                "recursion-threshold-one",
            ],
            "generalization_rank": 2,
        },
        {
            "mutation_kind": "recursion-threshold-relaxation",
            "adapter_kind": f"{prefix}-threshold-safe-relaxation",
            "mutated_source_guard": {
                "uop": "_CHECK_RECURSION_REMAINING_RELAXED",
                "derived_from_uop": "_CHECK_RECURSION_REMAINING",
                "source_symbol_status": "imaginary-rule-local-variant",
                "exit_condition": "tstate -> py_recursion_remaining <= 0",
                "success_predicate": "0 < py_recursion_remaining",
                "placement": placement,
            },
            "generalization_atoms_removed": ["recursion-threshold-one"],
            "generalization_rank": 1,
        },
    )


def _guard_repair_mutation_identity_payload(
    plan: dict[str, Any],
    strengthening: dict[str, Any],
    spec: dict[str, Any],
    shared_guard_consumers: tuple[str, ...],
) -> dict[str, Any]:
    is_threshold_relaxation = (
        spec["mutation_kind"] == "recursion-threshold-relaxation"
    )
    return {
        "schema_version": 1,
        "source_commit": strengthening.get("source_commit"),
        "source_rule_sha256": strengthening.get("source_rule_sha256"),
        "nsir_fingerprint": strengthening.get("nsir_fingerprint"),
        "opcode": strengthening.get("opcode"),
        "template_id": strengthening.get("template_id"),
        "template_bindings_sha256": strengthening.get(
            "template_bindings_sha256"
        ),
        "repair_id": strengthening.get("repair_id"),
        "strengthening_adapter_kind": strengthening.get("adapter_kind"),
        "mutation_kind": spec["mutation_kind"],
        "adapter_kind": spec["adapter_kind"],
        "original_source_guard": strengthening.get("added_source_guard"),
        "mutated_source_guard": spec["mutated_source_guard"],
        "generalization_atoms_removed": spec[
            "generalization_atoms_removed"
        ],
        "generalization_rank": spec["generalization_rank"],
        "source_realization": (
            {
                "recommended_patch_scope": "rule-local-new-guard-variant",
                "shared_helper_uop": "_CHECK_RECURSION_REMAINING",
                "shared_helper_consumers": list(shared_guard_consumers),
                "shared_helper_consumer_count": len(
                    shared_guard_consumers
                ),
                "global_shared_helper_change_proved": False,
                "global_change_open_reason": (
                    "all-shared-helper-consumers-not-re-minimalized"
                ),
            }
            if is_threshold_relaxation
            else {
                "recommended_patch_scope": "rule-local-guard-deletion",
                "global_shared_helper_change_proved": False,
            }
        ),
    }


def _build_guard_repair_mutations(
    *,
    plan: dict[str, Any],
    strengthening: dict[str, Any],
    project_root: Path,
    artifact_root: Path,
    kernel_check: bool,
    shared_guard_consumers: tuple[str, ...],
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for spec in _guard_repair_mutation_specs(
        str(strengthening.get("adapter_kind")),
        placement=str(
            strengthening.get("added_source_guard", {}).get("placement")
        ),
    ):
        identity = _guard_repair_mutation_identity_payload(
            plan, strengthening, spec, shared_guard_consumers
        )
        mutation_id = _digest(identity)
        evidence: dict[str, Any] | None = None
        diagnostic: str | None = None
        open_reason: str | None = None
        if not kernel_check:
            status = "open-obligation"
            open_reason = "kernel-check-not-requested"
            diagnostic = open_reason
        elif strengthening.get("status") != "proved":
            status = "open-obligation"
            open_reason = "guard-strengthening-unproved"
            diagnostic = open_reason
        else:
            compiled = _compile_adapter(
                project_root=project_root,
                artifact_root=artifact_root,
                mutation_id=mutation_id,
                adapter_kind=str(spec["adapter_kind"]),
            )
            if compiled.get("kernel_status") == "passed":
                if str(spec["adapter_kind"]).endswith("safe-relaxation"):
                    status = "safe-relaxation"
                    claim_kind = "repaired-guard-refinement"
                else:
                    status = "guard-necessary"
                    claim_kind = "repaired-guard-refinement-refutation"
                evidence = {
                    "schema_version": GUARD_EVIDENCE_SCHEMA_VERSION,
                    "claim_kind": claim_kind,
                    "repair_id": strengthening.get("repair_id"),
                    "repair_mutation_id": mutation_id,
                    **compiled,
                }
                if status == "safe-relaxation":
                    evidence["domain_extension_theorem"] = (
                        str(compiled["theorem"]).rsplit(".", 1)[0]
                        + ".relaxation_strictly_extends_repaired_guard"
                    )
                evidence["evidence_id"] = _digest(evidence)
            else:
                status = "open-obligation"
                open_reason = "solver-gap"
                diagnostic = str(
                    compiled.get("kernel_stderr")
                    or compiled.get("kernel_stdout")
                ).strip()
        results.append(
            {
                **identity,
                "repair_mutation_id": mutation_id,
                "status": status,
                "optimization_candidate": status == "safe-relaxation",
                "source_domain_extension": (
                    "nonempty-kernel-witness"
                    if status == "safe-relaxation"
                    else None
                ),
                "evidence": evidence,
                "open_obligation_reason": open_reason,
                "kernel_diagnostic": diagnostic,
                "source_patch_required": True,
                "upstream_ready": False,
            }
        )
    return results


def _build_mutation(
    *,
    plan: dict[str, Any],
    conjunct: dict[str, Any],
    project_root: Path,
    artifact_root: Path,
    kernel_check: bool,
    runtime_python: Path | None,
    original_guard_status: str,
    mutation_kind: str | None = None,
    mutated_predicate: str | None = None,
) -> dict[str, Any]:
    kind = mutation_kind or _mutation_kind(conjunct)
    mutated = (
        mutated_predicate
        if mutated_predicate is not None
        else _mutated_predicate(conjunct, kind)
    )
    lattice = build_guard_lattice(conjunct)
    matching_relaxations = [
        candidate
        for candidate in lattice.relaxations
        if candidate.mutation_kind == kind
        and candidate.exit_predicate == mutated
    ]
    if len(matching_relaxations) != 1:
        raise GuardAnalysisError(
            "GuardIR candidate binding is ambiguous or unavailable for "
            f"{conjunct.get('conjunct_id')}: {kind} {mutated}"
        )
    relaxation = matching_relaxations[0]
    positive, negative = _obligations(plan, conjunct, mutated)
    identity_payload = _mutation_identity_payload(plan, conjunct, kind, mutated)
    mutation_id = _digest(identity_payload)
    adapter_kind = (
        None
        if original_guard_status == "insufficient-guard"
        else _adapter_kind(plan, conjunct, kind)
    )
    evidence: dict[str, Any] | None = None
    kernel_diagnostic: str | None = None
    open_reason: str | None = None
    if original_guard_status == "insufficient-guard":
        status = "open-obligation"
        open_reason = "original-guard-insufficient"
    elif adapter_kind is not None and kernel_check:
        compiled = _compile_adapter(
            project_root=project_root,
            artifact_root=artifact_root,
            mutation_id=mutation_id,
            adapter_kind=adapter_kind,
        )
        if compiled.get("kernel_status") == "passed":
            status, claim_kind = _adapter_conclusion(adapter_kind)
            source_contract = _adapter_source_contract(plan, adapter_kind)
            if status == "guard-equivalent":
                if source_contract is None:
                    raise GuardAnalysisError(
                        f"{adapter_kind} lacks a source-bound finality contract"
                    )
            if source_contract is not None:
                compiled["source_contract"] = source_contract
            evidence = {
                "schema_version": GUARD_EVIDENCE_SCHEMA_VERSION,
                "claim_kind": claim_kind,
                "mutation_id": mutation_id,
                **compiled,
            }
            evidence["evidence_id"] = _digest(evidence)
        else:
            status = "open-obligation"
            open_reason = _open_obligation_reason(
                plan=plan,
                conjunct=conjunct,
                mutation_kind=kind,
                adapter_kind=adapter_kind,
                kernel_check=kernel_check,
                kernel_status=str(compiled.get("kernel_status")),
            )
            kernel_diagnostic = (
                str(compiled.get("kernel_stderr") or compiled.get("kernel_stdout"))
            ).strip()
    elif adapter_kind is not None:
        status = "open-obligation"
        open_reason = _open_obligation_reason(
            plan=plan,
            conjunct=conjunct,
            mutation_kind=kind,
            adapter_kind=adapter_kind,
            kernel_check=kernel_check,
        )
    elif not conjunct.get("predicate"):
        status = "unsupported-mutation"
        open_reason = "mutation-grammar-gap"
    else:
        status = "open-obligation"
        open_reason = _open_obligation_reason(
            plan=plan,
            conjunct=conjunct,
            mutation_kind=kind,
            adapter_kind=None,
            kernel_check=kernel_check,
        )

    runtime = _run_runtime_projection(
        artifact_root=artifact_root,
        adapter_kind=adapter_kind or "",
        mutation_id=mutation_id,
        runtime_python=runtime_python if evidence is not None else None,
    )
    profile_conditional = bool(
        adapter_kind is not None
        and adapter_kind.startswith("profile-")
        and status in {"safe-relaxation", "guard-equivalent", "guard-necessary"}
    )
    mutation = {
        **identity_payload,
        "mutation_id": mutation_id,
        "guard_model_id": GUARD_MODEL_ID,
        "mutation_grammar_id": GUARD_MUTATION_GRAMMAR_ID,
        "guard_ir_schema_version": GUARD_IR_SCHEMA_VERSION,
        "guard_ir": lattice.to_dict(),
        "guard_ir_relaxation": relaxation.to_dict(),
        "guard_ir_relaxation_id": relaxation.semantic_sha256,
        "atomic_predicate_contract_ids": list(
            relaxation.contract_ids
        ),
        "generalization_atoms_removed": list(
            _generalization_atoms_removed(kind)
        ),
        "generalization_rank": len(_generalization_atoms_removed(kind)),
        "conjunct": conjunct,
        "positive_obligation": positive,
        "positive_obligation_sha256": sha256_text(positive),
        "negative_obligation": negative,
        "negative_obligation_sha256": sha256_text(negative),
        "status": status,
        "open_obligation_reason": open_reason,
        "evidence": evidence,
        "kernel_diagnostic": kernel_diagnostic,
        "runtime_status": runtime["status"],
        "runtime_artifact": runtime["artifact"],
        "runtime_artifact_sha256": runtime["artifact_sha256"],
        "bug_classification": False,
        "optimization_candidate": (
            status == "safe-relaxation" and not profile_conditional
        ),
        "profile_conditional": profile_conditional,
        "source_domain_extension": (
            "profile-restricted"
            if profile_conditional
            else "empty"
            if status == "guard-equivalent"
            else (
                "nonempty-kernel-witness"
                if kind == "recursion-threshold-relaxation"
                and status == "safe-relaxation"
                else None
            )
        ),
        "source_realization": (
            {
                "shared_helper_uop": "_CHECK_RECURSION_REMAINING",
                "recommended_patch_scope": "rule-local-new-guard-variant",
                "global_shared_helper_change_proved": False,
            }
            if kind == "recursion-threshold-relaxation"
            else None
        ),
        "upstream_ready": False,
    }
    return mutation


def _report_counts(items: Iterable[dict[str, Any]], key: str) -> dict[str, int]:
    return dict(sorted(Counter(str(item[key]) for item in items).items()))


def _open_reason_by_template(
    mutations: Iterable[dict[str, Any]],
) -> dict[str, dict[str, int]]:
    grouped: dict[str, Counter[str]] = {}
    for mutation in mutations:
        reason = mutation.get("open_obligation_reason")
        if reason is None:
            continue
        template_id = str(mutation.get("template_id"))
        grouped.setdefault(template_id, Counter())[str(reason)] += 1
    return {
        template_id: dict(sorted(counts.items()))
        for template_id, counts in sorted(grouped.items())
    }


SEMANTIC_GUARD_DOMAIN_MODEL_ID = "guard-relaxation-state-domain.v1"


def _semantic_domain_source(
    narrower: dict[str, Any], broader: dict[str, Any], relation_id: str
) -> tuple[str, str, str, str] | None:
    """Render a kernel-checkable strict inclusion for supported domains.

    Atom labels are deliberately not consulted here.  The definitions below
    encode the accepted state sets, including the ``/\\ ~ G0`` delta required
    by the maximality criterion.
    """

    narrow_kind = str(narrower.get("mutation_kind"))
    broad_kind = str(broader.get("mutation_kind"))
    slug = relation_id[:20]
    module = f"GuardDomainInclusion_{slug}"
    inclusion = f"{module}.new_domain_inclusion"
    strict = f"{module}.new_domain_strict_extension"
    if (
        narrow_kind
        in {"compactness-deletion", "exact-type-to-subclass"}
        and broad_kind == "exact-and-compact-deletion"
    ):
        narrow_guard = (
            "exactness s"
            if narrow_kind == "compactness-deletion"
            else "compactness s"
        )
        source = f'''From Coq Require Import ZArith Lia.
Module {module}.
  Record state := {{
    exactness : Prop;
    compactness : Prop;
    recursion_remaining : Z
  }}.
  Definition original_guard (s : state) : Prop :=
    exactness s /\\ compactness s.
  Definition guard_a (s : state) : Prop := {narrow_guard}.
  Definition guard_b (_ : state) : Prop := True.
  Definition new_a (s : state) : Prop :=
    guard_a s /\\ ~ original_guard s.
  Definition new_b (s : state) : Prop :=
    guard_b s /\\ ~ original_guard s.
  Theorem new_domain_inclusion : forall s, new_a s -> new_b s.
  Proof. firstorder. Qed.
  Theorem new_domain_strict_extension :
    exists s, new_b s /\\ ~ new_a s.
  Proof.
    exists {{| exactness := False; compactness := False;
              recursion_remaining := 0 |}}.
    unfold new_b, new_a, guard_b, guard_a, original_guard.
    cbn. tauto.
  Qed.
End {module}.
Print Assumptions {inclusion}.
Print Assumptions {strict}.
'''
        return module, inclusion, strict, source
    if (
        narrow_kind == "recursion-threshold-relaxation"
        and broad_kind == "conjunct-deletion"
    ):
        source = f'''From Coq Require Import ZArith Lia.
Open Scope Z_scope.
Module {module}.
  Record state := {{ recursion_remaining : Z }}.
  Definition original_guard (s : state) : Prop :=
    1 < recursion_remaining s.
  Definition guard_a (s : state) : Prop :=
    0 < recursion_remaining s.
  Definition guard_b (_ : state) : Prop := True.
  Definition new_a (s : state) : Prop :=
    guard_a s /\\ ~ original_guard s.
  Definition new_b (s : state) : Prop :=
    guard_b s /\\ ~ original_guard s.
  Theorem new_domain_inclusion : forall s, new_a s -> new_b s.
  Proof. intros s H; unfold new_a, new_b, guard_b in *; tauto. Qed.
  Theorem new_domain_strict_extension :
    exists s, new_b s /\\ ~ new_a s.
  Proof.
    exists {{| recursion_remaining := 0 |}}.
    unfold new_b, new_a, guard_b, guard_a, original_guard.
    cbn. lia.
  Qed.
End {module}.
Print Assumptions {inclusion}.
Print Assumptions {strict}.
'''
        return module, inclusion, strict, source
    return None


def _semantic_domain_inclusions(
    mutations: Iterable[dict[str, Any]],
    *,
    project_root: Path,
    artifact_root: Path,
    kernel_check: bool,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for mutation in mutations:
        if (
            mutation.get("status") != "safe-relaxation"
            or mutation.get("profile_conditional") is True
        ):
            continue
        conjunct_id = mutation.get("conjunct", {}).get("conjunct_id")
        if conjunct_id is None:
            conjunct_id = mutation.get("repair_id")
        key = (str(mutation.get("opcode")), str(conjunct_id))
        grouped.setdefault(key, []).append(mutation)

    results: list[dict[str, Any]] = []
    for (opcode, conjunct_id), candidates in sorted(grouped.items()):
        if len(candidates) < 2:
            continue
        for narrower in candidates:
            for broader in candidates:
                if narrower is broader:
                    continue
                identity = {
                    "semantic_domain_model_id": SEMANTIC_GUARD_DOMAIN_MODEL_ID,
                    "opcode": opcode,
                    "conjunct_id": conjunct_id,
                    "narrower_mutation_id": narrower.get("mutation_id")
                    or narrower.get("repair_mutation_id"),
                    "broader_mutation_id": broader.get("mutation_id")
                    or broader.get("repair_mutation_id"),
                }
                relation_id = _digest(identity)
                rendered = _semantic_domain_source(
                    narrower, broader, relation_id
                )
                result = {
                    **identity,
                    "relation_id": relation_id,
                    "status": "open-incomparable",
                    "open_obligation_reason": "semantic-domain-template-gap",
                    "evidence": None,
                }
                if rendered is None:
                    results.append(result)
                    continue
                if not kernel_check:
                    result["open_obligation_reason"] = "kernel-check-not-requested"
                    results.append(result)
                    continue
                module, inclusion, strict, source = rendered
                relative = Path(
                    f"sequential/cpython_guard_analysis/generated/{module}.v"
                )
                source_path = artifact_root / relative
                source_path.parent.mkdir(parents=True, exist_ok=True)
                source_path.write_text(source)
                try:
                    completed = subprocess.run(
                        [
                            *_coqc_arguments(project_root, artifact_root),
                            str(source_path),
                        ],
                        cwd=project_root,
                        capture_output=True,
                        text=True,
                        timeout=GUARD_KERNEL_TIMEOUT_SECONDS,
                    )
                except subprocess.TimeoutExpired:
                    result["open_obligation_reason"] = "kernel-timeout"
                    results.append(result)
                    continue
                artifact = source_path.with_suffix(".vo")
                if completed.returncode != 0 or not artifact.is_file():
                    result["open_obligation_reason"] = "kernel-rejected"
                    result["kernel_diagnostic"] = (
                        completed.stderr or completed.stdout
                    ).strip()
                    results.append(result)
                    continue
                evidence = {
                    "claim_kind": "strict-new-state-domain-inclusion",
                    "relation_id": relation_id,
                    "kernel_status": "passed",
                    "kernel_checker": rocq_version(project_root),
                    "inclusion_theorem": inclusion,
                    "strict_extension_theorem": strict,
                    "source": relative.as_posix(),
                    "source_sha256": sha256_file(source_path),
                    "kernel_artifact": relative.with_suffix(".vo").as_posix(),
                    "kernel_artifact_sha256": sha256_file(artifact),
                }
                evidence["evidence_id"] = _digest(evidence)
                result.update(
                    status="proved-strict-inclusion",
                    open_obligation_reason=None,
                    evidence=evidence,
                )
                results.append(result)
    return results


def _safe_generalization_recommendations(
    mutations: Iterable[dict[str, Any]],
    semantic_inclusions: Iterable[dict[str, Any]] = (),
) -> list[dict[str, Any]]:
    """Return maximal relaxations using only kernel-proved domain inclusion.

    Two independently safe one-atom relaxations do not imply that their join
    is safe.  Atom labels may describe a candidate, but never establish the
    semantic order used to remove it from the maximal set.
    """

    proved = {
        (
            relation.get("narrower_mutation_id"),
            relation.get("broader_mutation_id"),
        ): relation
        for relation in semantic_inclusions
        if relation.get("status") == "proved-strict-inclusion"
        and isinstance(relation.get("evidence"), dict)
        and relation["evidence"].get("kernel_status") == "passed"
    }

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for mutation in mutations:
        if (
            mutation.get("status") != "safe-relaxation"
            or mutation.get("profile_conditional") is True
        ):
            continue
        key = (
            str(mutation.get("opcode")),
            str(mutation.get("conjunct", {}).get("conjunct_id")),
        )
        grouped.setdefault(key, []).append(mutation)

    recommendations: list[dict[str, Any]] = []
    for (opcode, conjunct_id), candidates in sorted(grouped.items()):
        maximal: list[dict[str, Any]] = []
        for candidate in candidates:
            if any(
                (
                    candidate.get("mutation_id"),
                    other.get("mutation_id"),
                )
                in proved
                for other in candidates
                if other is not candidate
            ):
                continue
            evidence = candidate.get("evidence") or {}
            dominance = [
                relation
                for (narrower_id, broader_id), relation in proved.items()
                if broader_id == candidate.get("mutation_id")
                and any(
                    other.get("mutation_id") == narrower_id
                    for other in candidates
                )
            ]
            maximal.append(
                {
                    "mutation_id": candidate.get("mutation_id"),
                    "mutation_kind": candidate.get("mutation_kind"),
                    "mutated_predicate": candidate.get("mutated_predicate"),
                    "generalization_atoms_removed": candidate.get(
                        "generalization_atoms_removed"
                    ),
                    "generalization_rank": candidate.get("generalization_rank"),
                    "theorem": evidence.get("theorem"),
                    "domain_extension_theorem": evidence.get(
                        "domain_extension_theorem"
                    ),
                    "source_contract": evidence.get("source_contract"),
                    "source_realization": candidate.get(
                        "source_realization"
                    ),
                    "kernel_artifact": evidence.get("kernel_artifact"),
                    "kernel_artifact_sha256": evidence.get(
                        "kernel_artifact_sha256"
                    ),
                    "semantic_dominance_evidence": sorted(
                        dominance, key=lambda item: str(item["relation_id"])
                    ),
                }
            )
        recommendations.append(
            {
                "opcode": opcode,
                "conjunct_id": conjunct_id,
                "original_predicate": candidates[0].get(
                    "original_predicate"
                ),
                "maximal_proven_relaxations": sorted(
                    maximal, key=lambda item: str(item["mutation_id"])
                ),
            }
        )
    return recommendations


def _cegis_safe_generalization_recommendations(
    mutations: Iterable[dict[str, Any]],
    searches: Iterable[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Publish exactly the complete maximal-safe CEGIS frontier.

    Safety comes from each mutation's kernel evidence.  Maximality comes from
    implication in the reviewed atomic-contract lattice.  An open candidate
    that could dominate the frontier suppresses publication rather than being
    silently treated as unsafe.
    """

    by_relaxation = {
        (
            str(mutation.get("conjunct", {}).get("conjunct_id")),
            str(mutation.get("guard_ir_relaxation_id")),
        ): mutation
        for mutation in mutations
        if mutation.get("status") == "safe-relaxation"
        and mutation.get("profile_conditional") is not True
    }
    recommendations: list[dict[str, Any]] = []
    for search in searches:
        maximal_ids = tuple(
            str(value)
            for value in search.get("maximal_safe_candidate_ids", [])
        )
        if not maximal_ids:
            continue
        complete = search.get("complete_for_finite_lattice") is True
        maximal = []
        if complete:
            for candidate_id in maximal_ids:
                mutation = by_relaxation.get(
                    (str(search.get("conjunct_id")), candidate_id)
                )
                if mutation is None:
                    raise GuardAnalysisError(
                        "CEGIS maximal candidate lacks a kernel-proved "
                        f"mutation binding: {candidate_id}"
                    )
                evidence = mutation.get("evidence") or {}
                if evidence.get("kernel_status") != "passed":
                    raise GuardAnalysisError(
                        "CEGIS attempted to publish a non-kernel-proved "
                        f"candidate: {candidate_id}"
                    )
                maximal.append(
                    {
                        "mutation_id": mutation.get("mutation_id"),
                        "guard_ir_relaxation_id": candidate_id,
                        "mutation_kind": mutation.get("mutation_kind"),
                        "mutated_predicate": mutation.get(
                            "mutated_predicate"
                        ),
                        "generalization_atoms_removed": mutation.get(
                            "generalization_atoms_removed"
                        ),
                        "generalization_rank": mutation.get(
                            "generalization_rank"
                        ),
                        "theorem": evidence.get("theorem"),
                        "domain_extension_theorem": evidence.get(
                            "domain_extension_theorem"
                        ),
                        "source_contract": evidence.get("source_contract"),
                        "source_realization": mutation.get(
                            "source_realization"
                        ),
                        "kernel_artifact": evidence.get("kernel_artifact"),
                        "kernel_artifact_sha256": evidence.get(
                            "kernel_artifact_sha256"
                        ),
                        "maximality_basis": (
                            "guard-ir-atomic-contract-implication"
                        ),
                    }
                )
        recommendations.append(
            {
                "opcode": search.get("opcode"),
                "conjunct_id": search.get("conjunct_id"),
                "original_predicate": (
                    (search.get("lattice") or {}).get(
                        "original_exit_predicate"
                    )
                ),
                "finite_lattice_maximality_status": (
                    "complete" if complete else "open-obligation"
                ),
                "cegis_search_id": search.get("search_id"),
                "maximal_proven_relaxations": sorted(
                    maximal,
                    key=lambda item: str(item["guard_ir_relaxation_id"]),
                ),
            }
        )
    return sorted(
        recommendations,
        key=lambda item: (str(item["opcode"]), str(item["conjunct_id"])),
    )


def _guard_strengthening_recommendations(
    candidates: Iterable[dict[str, Any]],
) -> list[dict[str, Any]]:
    recommendations: list[dict[str, Any]] = []
    for candidate in candidates:
        if candidate.get("status") != "proved":
            continue
        evidence = candidate.get("evidence") or {}
        recommendations.append(
            {
                "repair_id": candidate.get("repair_id"),
                "opcode": candidate.get("opcode"),
                "added_source_guard": candidate.get("added_source_guard"),
                "repair_relation": candidate.get("repair_relation"),
                "deopt_prefix_safety": candidate.get(
                    "deopt_prefix_safety"
                ),
                "theorem": evidence.get("theorem"),
                "deopt_prefix_preservation_theorem": evidence.get(
                    "deopt_prefix_preservation_theorem"
                ),
                "conditional_dispatch_reconstruction_theorem": evidence.get(
                    "conditional_dispatch_reconstruction_theorem"
                ),
                "kernel_artifact": evidence.get("kernel_artifact"),
                "kernel_artifact_sha256": evidence.get(
                    "kernel_artifact_sha256"
                ),
                "source_patch_required": True,
                "upstream_ready": False,
            }
        )
    return sorted(recommendations, key=lambda item: str(item["repair_id"]))


def _guard_repair_safe_generalization_recommendations(
    mutations: Iterable[dict[str, Any]],
    semantic_inclusions: Iterable[dict[str, Any]] = (),
) -> list[dict[str, Any]]:
    proved = {
        (
            relation.get("narrower_mutation_id"),
            relation.get("broader_mutation_id"),
        ): relation
        for relation in semantic_inclusions
        if relation.get("status") == "proved-strict-inclusion"
        and isinstance(relation.get("evidence"), dict)
        and relation["evidence"].get("kernel_status") == "passed"
    }
    grouped: dict[str, list[dict[str, Any]]] = {}
    for mutation in mutations:
        if mutation.get("status") != "safe-relaxation":
            continue
        grouped.setdefault(str(mutation.get("repair_id")), []).append(mutation)
    recommendations: list[dict[str, Any]] = []
    for repair_id, candidates in sorted(grouped.items()):
        maximal: list[dict[str, Any]] = []
        for candidate in candidates:
            if any(
                (
                    candidate.get("repair_mutation_id"),
                    other.get("repair_mutation_id"),
                )
                in proved
                for other in candidates
                if other is not candidate
            ):
                continue
            evidence = candidate.get("evidence") or {}
            maximal.append(
                {
                    "repair_mutation_id": candidate.get(
                        "repair_mutation_id"
                    ),
                    "mutation_kind": candidate.get("mutation_kind"),
                    "mutated_source_guard": candidate.get(
                        "mutated_source_guard"
                    ),
                    "source_realization": candidate.get(
                        "source_realization"
                    ),
                    "generalization_atoms_removed": candidate.get(
                        "generalization_atoms_removed"
                    ),
                    "generalization_rank": candidate.get(
                        "generalization_rank"
                    ),
                    "theorem": evidence.get("theorem"),
                    "domain_extension_theorem": evidence.get(
                        "domain_extension_theorem"
                    ),
                    "kernel_artifact": evidence.get("kernel_artifact"),
                    "kernel_artifact_sha256": evidence.get(
                        "kernel_artifact_sha256"
                    ),
                    "source_patch_required": True,
                    "upstream_ready": False,
                }
            )
        recommendations.append(
            {
                "repair_id": repair_id,
                "opcode": candidates[0].get("opcode"),
                "original_source_guard": candidates[0].get(
                    "original_source_guard"
                ),
                "maximal_proven_relaxations": sorted(
                    maximal,
                    key=lambda item: str(item["repair_mutation_id"]),
                ),
            }
        )
    return recommendations


def _guard_uop_consumers(
    plans: Iterable[dict[str, Any]], uop: str
) -> tuple[str, ...]:
    return tuple(
        sorted(
            str(plan.get("opcode"))
            for plan in plans
            if any(
                conjunct.get("uop") == uop
                for conjunct in _conjuncts(plan)
            )
        )
    )


def _shared_recursion_threshold_analysis(
    plans: Iterable[dict[str, Any]], mutations: Iterable[dict[str, Any]]
) -> dict[str, Any]:
    consumers = _guard_uop_consumers(
        plans, "_CHECK_RECURSION_REMAINING"
    )
    threshold_mutations = [
        mutation
        for mutation in mutations
        if mutation.get("mutation_kind")
        == "recursion-threshold-relaxation"
    ]
    by_opcode: dict[str, list[dict[str, Any]]] = {}
    for mutation in threshold_mutations:
        by_opcode.setdefault(str(mutation.get("opcode")), []).append(
            mutation
        )
    coverage_complete = (
        set(by_opcode) == set(consumers)
        and all(len(by_opcode[opcode]) == 1 for opcode in consumers)
    )
    consumer_results: list[dict[str, Any]] = []
    for opcode in consumers:
        candidates = by_opcode.get(opcode, [])
        if len(candidates) != 1:
            consumer_results.append(
                {
                    "opcode": opcode,
                    "status": "open-obligation",
                    "mutation_id": None,
                    "adapter_kind": None,
                    "required_frame_transfers": None,
                }
            )
            continue
        mutation = candidates[0]
        evidence = mutation.get("evidence") or {}
        contract = evidence.get("source_contract") or {}
        consumer_results.append(
            {
                "opcode": opcode,
                "status": mutation.get("status"),
                "mutation_id": mutation.get("mutation_id"),
                "adapter_kind": evidence.get("adapter_kind"),
                "required_frame_transfers": contract.get(
                    "required_frame_transfers"
                ),
            }
        )
    statuses = {str(item["status"]) for item in consumer_results}
    if not coverage_complete or "open-obligation" in statuses:
        global_status = "open-obligation"
        patch_scope = None
        reason = "not-all-shared-helper-consumers-conclusively-classified"
    elif "guard-necessary" in statuses:
        global_status = "refuted"
        patch_scope = "rule-local-new-guard-variant"
        reason = "at-least-one-shared-helper-consumer-requires-two-frames"
    elif statuses == {"safe-relaxation"}:
        global_status = "proved"
        patch_scope = "global-shared-helper-threshold-change"
        reason = "all-shared-helper-consumers-proved-safe-at-remaining-one"
    else:
        global_status = "open-obligation"
        patch_scope = None
        reason = "unexpected-consumer-status-combination"
    return {
        "shared_helper_uop": "_CHECK_RECURSION_REMAINING",
        "original_exit_condition": (
            "tstate -> py_recursion_remaining <= 1"
        ),
        "candidate_exit_condition": (
            "tstate -> py_recursion_remaining <= 0"
        ),
        "consumer_count": len(consumers),
        "consumers": list(consumers),
        "coverage_complete": coverage_complete,
        "consumer_results": consumer_results,
        "global_shared_helper_change_status": global_status,
        "recommended_patch_scope": patch_scope,
        "reason": reason,
        "source_patch_required": global_status in {"proved", "refuted"},
        "upstream_ready": False,
    }


def build_guard_analysis_report(
    input_report: Path,
    *,
    project_root: Path,
    artifact_root: Path | None = None,
    kernel_check: bool = True,
    runtime_python: Path | None = None,
) -> dict[str, Any]:
    project_root = project_root.resolve()
    artifact_root = project_root if artifact_root is None else artifact_root.resolve()
    input_report = input_report.resolve()
    raw = json.loads(input_report.read_text())
    plans = raw.get("plans")
    if not isinstance(plans, list):
        raise GuardAnalysisError("input report has no plan list")
    recursion_guard_consumers = _guard_uop_consumers(
        plans, "_CHECK_RECURSION_REMAINING"
    )
    input_hash = sha256_file(input_report)
    manifest = raw.get("run_manifest", {})
    original_runtime = _run_original_failure_reproducer(
        artifact_root=artifact_root,
        project_root=project_root,
        runtime_python=runtime_python,
        source_commit=manifest.get("source_commit"),
    )
    originals: list[dict[str, Any]] = []
    mutations: list[dict[str, Any]] = []
    strengthening_candidates: list[dict[str, Any]] = []
    repair_mutations: list[dict[str, Any]] = []
    guard_cegis_searches: list[dict[str, Any]] = []
    unavailable: list[dict[str, Any]] = []
    total_conjuncts = 0
    eligible_conjuncts = 0
    excluded_conjuncts: list[dict[str, Any]] = []
    for plan in plans:
        conjuncts = _conjuncts(plan)
        original = _original_guard_result(
            plan, input_hash, original_runtime.get(str(plan.get("opcode")))
        )
        originals.append(original)
        if original["status"] == "insufficient-guard":
            strengthening = _build_guard_strengthening(
                plan=plan,
                project_root=project_root,
                artifact_root=artifact_root,
                kernel_check=kernel_check,
            )
            if strengthening is not None:
                strengthening_candidates.append(strengthening)
                repair_mutations.extend(
                    _build_guard_repair_mutations(
                        plan=plan,
                        strengthening=strengthening,
                        project_root=project_root,
                        artifact_root=artifact_root,
                        kernel_check=kernel_check,
                        shared_guard_consumers=recursion_guard_consumers,
                    )
                )
        if not conjuncts:
            unavailable.append(
                {
                    "opcode": plan.get("opcode"),
                    "extraction_status": plan.get("extraction_status"),
                    "proof_status": plan.get("proof_status"),
                    "reason": "typed guard NSIR unavailable",
                }
            )
            continue
        total_conjuncts += len(conjuncts)
        for conjunct in conjuncts:
            lattice = build_guard_lattice(conjunct)
            if not lattice.relaxations:
                excluded_class = lattice.excluded_guard_class
                if excluded_class not in EXCLUDED_GUARD_CLASSES:
                    raise GuardAnalysisError(
                        "GuardIR returned no candidates without an explicit "
                        f"exclusion: {conjunct.get('conjunct_id')}"
                    )
                excluded_conjuncts.append(
                    {
                        "opcode": plan.get("opcode"),
                        "conjunct_id": conjunct.get("conjunct_id"),
                        "excluded_guard_class": excluded_class,
                        "reason": "no-reviewed-atomic-relaxation-contract",
                    }
                )
                continue
            eligible_conjuncts += 1
            evaluated: dict[str, dict[str, Any]] = {}

            # Retain a direct Rocq artifact for every finite-lattice node so
            # historical reports and independent proof replay remain
            # possible.  The CEGIS oracle below consumes this kernel-backed
            # cache and is still free to avoid queries by propagating a
            # counterexample through the GuardIR implication order.
            for candidate in lattice.relaxations:
                mutation = _build_mutation(
                    plan=plan,
                    conjunct=conjunct,
                    project_root=project_root,
                    artifact_root=artifact_root,
                    kernel_check=kernel_check,
                    runtime_python=runtime_python,
                    original_guard_status=str(original["status"]),
                    mutation_kind=candidate.mutation_kind,
                    mutated_predicate=candidate.exit_predicate,
                )
                evaluated[candidate.semantic_sha256] = mutation

            def oracle(candidate: GuardRelaxation) -> GuardOracleResult:
                mutation = evaluated[candidate.semantic_sha256]
                evidence = mutation.get("evidence") or {}
                evidence_id = evidence.get("evidence_id")
                mutation_status = mutation.get("status")
                if (
                    mutation_status == "safe-relaxation"
                    and mutation.get("profile_conditional") is not True
                ):
                    verdict = OracleVerdict.SAFE
                elif mutation_status == "guard-equivalent":
                    verdict = OracleVerdict.EQUIVALENT
                elif mutation_status in {
                    "guard-necessary",
                    "insufficient-guard",
                }:
                    verdict = OracleVerdict.REFUTED
                else:
                    verdict = OracleVerdict.OPEN
                return GuardOracleResult(
                    verdict,
                    evidence_id=str(evidence_id) if evidence_id else None,
                    witness_id=(
                        str(evidence_id)
                        if verdict is OracleVerdict.REFUTED and evidence_id
                        else None
                    ),
                    payload={
                        "mutation_id": mutation.get("mutation_id"),
                        "mutation_status": mutation_status,
                    },
                )

            search = search_guard_lattice(
                lattice,
                oracle,
                require_direct_evidence=False,
            )
            mutations.extend(
                evaluated[candidate.semantic_sha256]
                for candidate in lattice.relaxations
            )
            search_record = search.to_dict()
            search_record.update(
                {
                    "opcode": plan.get("opcode"),
                    "conjunct_id": conjunct.get("conjunct_id"),
                    "lattice": lattice.to_dict(),
                    "candidate_mutation_ids": {
                        candidate_id: mutation.get("mutation_id")
                        for candidate_id, mutation in sorted(evaluated.items())
                    },
                }
            )
            guard_cegis_searches.append(search_record)
    semantic_domain_inclusions = _semantic_domain_inclusions(
        mutations,
        project_root=project_root,
        artifact_root=artifact_root,
        kernel_check=kernel_check,
    )
    repair_semantic_domain_inclusions = _semantic_domain_inclusions(
        repair_mutations,
        project_root=project_root,
        artifact_root=artifact_root,
        kernel_check=kernel_check,
    )
    report: dict[str, Any] = {
        "schema_version": GUARD_ANALYSIS_SCHEMA_VERSION,
        "report_id": "",
        "input_report": input_report.relative_to(project_root).as_posix()
        if input_report.is_relative_to(project_root)
        else str(input_report),
        "input_report_sha256": input_hash,
        "input_run_id": manifest.get("run_id"),
        "source_version": manifest.get("source_version")
        or (plans[0].get("source_version") if plans else None),
        "source_commit": manifest.get("source_commit")
        or (plans[0].get("source_commit") if plans else None),
        "guard_model_id": GUARD_MODEL_ID,
        "mutation_grammar_id": GUARD_MUTATION_GRAMMAR_ID,
        "proof_implementation_sha256": _implementation_hash(project_root),
        "observation_boundary_id": OBSERVATION_BOUNDARY_ID,
        "profile_exclusions": list(PROFILE_EXCLUSIONS),
        "kernel_check_requested": kernel_check,
        "kernel_checker": rocq_version(project_root) if kernel_check else None,
        "rules_total": len(plans),
        "rules_with_guard_nsir": len(plans) - len(unavailable),
        "rules_without_guard_nsir": len(unavailable),
        "guard_conjunct_count": total_conjuncts,
        "mutation_eligible_conjunct_count": eligible_conjuncts,
        "mutation_excluded_conjunct_count": len(excluded_conjuncts),
        "mutation_excluded_conjuncts": excluded_conjuncts,
        "mutation_count": len(mutations),
        "guard_ir_schema_version": GUARD_IR_SCHEMA_VERSION,
        "atomic_predicate_contract_schema_version": (
            ATOMIC_PREDICATE_CONTRACT_SCHEMA_VERSION
        ),
        "guard_cegis_search_count": len(guard_cegis_searches),
        "guard_cegis_complete_count": sum(
            search["complete_for_finite_lattice"] is True
            for search in guard_cegis_searches
        ),
        "guard_cegis_open_count": sum(
            search["complete_for_finite_lattice"] is False
            for search in guard_cegis_searches
        ),
        "mutation_coverage": (
            1.0
            if eligible_conjuncts
            == len({mutation["conjunct"]["conjunct_id"] for mutation in mutations})
            else 0.0
        ),
        "original_guard_status": _report_counts(originals, "status"),
        "original_runtime_status": _report_counts(originals, "runtime_status"),
        "mutation_status": _report_counts(mutations, "status"),
        "open_obligation_reasons": _report_counts(
            (
                mutation
                for mutation in mutations
                if mutation["open_obligation_reason"] is not None
            ),
            "open_obligation_reason",
        ),
        "open_obligation_by_template": _open_reason_by_template(mutations),
        "safe_generalization_count": sum(
            1
            for mutation in mutations
            if mutation["optimization_candidate"] is True
        ),
        "safe_generalization_recommendations": (
            _cegis_safe_generalization_recommendations(
                mutations, guard_cegis_searches
            )
        ),
        "semantic_domain_inclusions": semantic_domain_inclusions,
        "guard_strengthening_candidate_count": len(
            strengthening_candidates
        ),
        "guard_strengthening_status": _report_counts(
            strengthening_candidates, "status"
        ),
        "guard_strengthening_count": sum(
            1
            for candidate in strengthening_candidates
            if candidate["status"] == "proved"
        ),
        "guard_strengthening_recommendations": (
            _guard_strengthening_recommendations(
                strengthening_candidates
            )
        ),
        "guard_repair_mutation_count": len(repair_mutations),
        "guard_repair_mutation_status": _report_counts(
            repair_mutations, "status"
        ),
        "guard_repair_safe_generalization_count": sum(
            1
            for mutation in repair_mutations
            if mutation["status"] == "safe-relaxation"
        ),
        "guard_repair_safe_generalization_recommendations": (
            _guard_repair_safe_generalization_recommendations(
                repair_mutations, repair_semantic_domain_inclusions
            )
        ),
        "guard_repair_semantic_domain_inclusions": (
            repair_semantic_domain_inclusions
        ),
        "guard_equivalent_count": sum(
            1
            for mutation in mutations
            if mutation["status"] == "guard-equivalent"
        ),
        "runtime_status": _report_counts(mutations, "runtime_status"),
        "runtime_confirmed_bug_count": sum(
            1 for original in originals if original["bug_classification"] is True
        ),
        "false_acceptance_count": 0,
        "shared_recursion_threshold_analysis": (
            _shared_recursion_threshold_analysis(plans, mutations)
        ),
        "original_guards": originals,
        "guard_strengthening_candidates": strengthening_candidates,
        "guard_repair_mutations": repair_mutations,
        "mutations": mutations,
        "guard_cegis_searches": guard_cegis_searches,
        "unavailable_rules": unavailable,
    }
    report["report_id"] = _identity(report, "report_id")
    return report


def _validate_sha(value: object, label: str, errors: list[str]) -> None:
    if not (
        isinstance(value, str)
        and re.fullmatch(r"[0-9a-f]{64}", value) is not None
    ):
        errors.append(f"{label} is not a SHA-256 digest")


def validate_guard_analysis_report(
    report: dict[str, Any],
    *,
    project_root: Path,
    artifact_root: Path | None = None,
) -> list[str]:
    project_root = project_root.resolve()
    artifact_root = (
        project_root if artifact_root is None else artifact_root.resolve()
    )
    errors: list[str] = []
    if report.get("schema_version") != GUARD_ANALYSIS_SCHEMA_VERSION:
        errors.append("unsupported guard analysis schema")
    if report.get("report_id") != _identity(report, "report_id"):
        errors.append("guard analysis report identity mismatch")
    if report.get("proof_implementation_sha256") != _implementation_hash(project_root):
        errors.append("guard analysis implementation drift")
    if report.get("observation_boundary_id") != OBSERVATION_BOUNDARY_ID:
        errors.append("guard analysis observation boundary mismatch")
    if report.get("profile_exclusions") != list(PROFILE_EXCLUSIONS):
        errors.append("guard analysis proof profile mismatch")

    input_path_value = report.get("input_report")
    input_plans: list[dict[str, Any]] | None = None
    if isinstance(input_path_value, str):
        input_path = Path(input_path_value)
        if not input_path.is_absolute():
            input_path = project_root / input_path
        if not input_path.is_file():
            errors.append("guard analysis input report is missing")
        elif sha256_file(input_path) != report.get("input_report_sha256"):
            errors.append("guard analysis input report hash mismatch")
        else:
            try:
                input_payload = json.loads(input_path.read_text())
                candidate_plans = input_payload.get("plans")
                if isinstance(candidate_plans, list):
                    input_plans = candidate_plans
                else:
                    errors.append("guard analysis input plan list is missing")
            except json.JSONDecodeError:
                errors.append("guard analysis input report is malformed")
    else:
        errors.append("guard analysis input report path is missing")

    originals = report.get("original_guards", [])
    strengthening_candidates = report.get("guard_strengthening_candidates", [])
    repair_mutations = report.get("guard_repair_mutations", [])
    mutations = report.get("mutations", [])
    unavailable = report.get("unavailable_rules", [])
    excluded_conjuncts = report.get("mutation_excluded_conjuncts", [])
    semantic_inclusions = report.get("semantic_domain_inclusions", [])
    cegis_searches = report.get("guard_cegis_searches", [])
    repair_semantic_inclusions = report.get(
        "guard_repair_semantic_domain_inclusions", []
    )
    if not isinstance(strengthening_candidates, list):
        errors.append("guard strengthening candidate list is malformed")
        strengthening_candidates = []
    if not isinstance(repair_mutations, list):
        errors.append("guard repair mutation list is malformed")
        repair_mutations = []
    if report.get("rules_total") != len(originals):
        errors.append("original guard denominator mismatch")
    if report.get("rules_without_guard_nsir") != len(unavailable):
        errors.append("unavailable guard denominator mismatch")
    if not isinstance(excluded_conjuncts, list):
        errors.append("excluded guard conjunct list is malformed")
        excluded_conjuncts = []
    if not isinstance(semantic_inclusions, list):
        errors.append("semantic guard-domain inclusion list is malformed")
        semantic_inclusions = []
    if not isinstance(cegis_searches, list):
        errors.append("guard CEGIS search list is malformed")
        cegis_searches = []
    if report.get("guard_ir_schema_version") != GUARD_IR_SCHEMA_VERSION:
        errors.append("guard IR schema mismatch")
    if report.get("atomic_predicate_contract_schema_version") != (
        ATOMIC_PREDICATE_CONTRACT_SCHEMA_VERSION
    ):
        errors.append("atomic predicate contract schema mismatch")
    if report.get("guard_cegis_search_count") != len(cegis_searches):
        errors.append("guard CEGIS search denominator mismatch")
    if report.get("guard_cegis_complete_count") != sum(
        search.get("complete_for_finite_lattice") is True
        for search in cegis_searches
    ):
        errors.append("complete guard CEGIS count mismatch")
    if report.get("guard_cegis_open_count") != sum(
        search.get("complete_for_finite_lattice") is False
        for search in cegis_searches
    ):
        errors.append("open guard CEGIS count mismatch")
    if not isinstance(repair_semantic_inclusions, list):
        errors.append("repair semantic guard-domain inclusion list is malformed")
        repair_semantic_inclusions = []
    conjunct_ids = [
        mutation.get("conjunct", {}).get("conjunct_id") for mutation in mutations
    ]
    excluded_ids = [item.get("conjunct_id") for item in excluded_conjuncts]
    if set(conjunct_ids) & set(excluded_ids):
        errors.append("excluded guard conjunct also has a mutation candidate")
    if report.get("mutation_eligible_conjunct_count") != len(set(conjunct_ids)):
        errors.append("eligible guard conjunct denominator mismatch")
    if report.get("mutation_excluded_conjunct_count") != len(excluded_conjuncts):
        errors.append("excluded guard conjunct denominator mismatch")
    if report.get("guard_conjunct_count") != len(
        set(conjunct_ids) | set(excluded_ids)
    ):
        errors.append("guard conjunct denominator or exclusion coverage mismatch")
    for item in excluded_conjuncts:
        if item.get("excluded_guard_class") not in EXCLUDED_GUARD_CLASSES:
            errors.append("unknown excluded guard-deletion kind")
        if item.get("reason") != "no-reviewed-atomic-relaxation-contract":
            errors.append("excluded guard conjunct reason mismatch")
    if report.get("mutation_count") != len(mutations):
        errors.append("guard mutation denominator mismatch")
    if report.get("mutation_coverage") != 1.0:
        errors.append("guard mutation coverage is not exhaustive")
    if report.get("original_guard_status") != _report_counts(originals, "status"):
        errors.append("original guard status counts mismatch")
    if report.get("original_runtime_status") != _report_counts(
        originals, "runtime_status"
    ):
        errors.append("original runtime status counts mismatch")
    if report.get("mutation_status") != _report_counts(mutations, "status"):
        errors.append("guard mutation status counts mismatch")
    mutation_by_relaxation = {
        (
            str(mutation.get("conjunct", {}).get("conjunct_id")),
            str(mutation.get("guard_ir_relaxation_id")),
        ): mutation
        for mutation in mutations
    }
    if len(mutation_by_relaxation) != len(mutations):
        errors.append("guard IR relaxation identity is missing or duplicated")
    seen_search_conjuncts: set[str] = set()
    for search_record in cegis_searches:
        conjunct_id = str(search_record.get("conjunct_id"))
        if conjunct_id in seen_search_conjuncts:
            errors.append("duplicate guard CEGIS search for one conjunct")
        seen_search_conjuncts.add(conjunct_id)
        candidate_bindings = search_record.get("candidate_mutation_ids")
        if not isinstance(candidate_bindings, dict):
            errors.append("guard CEGIS candidate binding is malformed")
            continue
        bound_mutations = [
            mutation_by_relaxation.get((conjunct_id, str(candidate_id)))
            for candidate_id in candidate_bindings
        ]
        if any(mutation is None for mutation in bound_mutations):
            errors.append("guard CEGIS candidate lacks a mutation binding")
            continue
        typed_mutations = [
            mutation for mutation in bound_mutations if mutation is not None
        ]
        if any(
            str(mutation.get("conjunct", {}).get("conjunct_id"))
            != conjunct_id
            for mutation in typed_mutations
        ):
            errors.append("guard CEGIS search crosses conjunct boundaries")
            continue
        conjunct = typed_mutations[0]["conjunct"]
        lattice = build_guard_lattice(conjunct)
        if search_record.get("lattice") != lattice.to_dict():
            errors.append("guard CEGIS lattice/source binding mismatch")
        by_id = {
            str(mutation.get("guard_ir_relaxation_id")): mutation
            for mutation in typed_mutations
        }

        def replay_oracle(candidate: GuardRelaxation) -> GuardOracleResult:
            mutation = by_id[candidate.semantic_sha256]
            evidence = mutation.get("evidence") or {}
            evidence_id = evidence.get("evidence_id")
            status = mutation.get("status")
            if (
                status == "safe-relaxation"
                and mutation.get("profile_conditional") is not True
            ):
                verdict = OracleVerdict.SAFE
            elif status == "guard-equivalent":
                verdict = OracleVerdict.EQUIVALENT
            elif status in {"guard-necessary", "insufficient-guard"}:
                verdict = OracleVerdict.REFUTED
            else:
                verdict = OracleVerdict.OPEN
            return GuardOracleResult(
                verdict,
                evidence_id=str(evidence_id) if evidence_id else None,
                witness_id=(
                    str(evidence_id)
                    if verdict is OracleVerdict.REFUTED and evidence_id
                    else None
                ),
                payload={
                    "mutation_id": mutation.get("mutation_id"),
                    "mutation_status": status,
                },
            )

        replay = search_guard_lattice(
            lattice, replay_oracle, require_direct_evidence=False
        ).to_dict()
        recorded_core = {
            key: search_record.get(key) for key in replay
        }
        if recorded_core != replay:
            errors.append("guard CEGIS trace or maximal frontier mismatch")
    expected_open_reasons = _report_counts(
        (
            mutation
            for mutation in mutations
            if mutation.get("open_obligation_reason") is not None
        ),
        "open_obligation_reason",
    )
    if report.get("open_obligation_reasons") != expected_open_reasons:
        errors.append("guard open-obligation reason counts mismatch")
    if report.get("open_obligation_by_template") != _open_reason_by_template(
        mutations
    ):
        errors.append("guard open-obligation template/reason matrix mismatch")
    expected_safe_count = sum(
        1
        for mutation in mutations
        if mutation.get("optimization_candidate") is True
    )
    if report.get("safe_generalization_count") != expected_safe_count:
        errors.append("safe guard generalization count mismatch")
    if report.get(
        "safe_generalization_recommendations"
    ) != _cegis_safe_generalization_recommendations(
        mutations, report.get("guard_cegis_searches", [])
    ):
        errors.append("safe guard generalization recommendations mismatch")
    if report.get("guard_strengthening_candidate_count") != len(
        strengthening_candidates
    ):
        errors.append("guard strengthening candidate count mismatch")
    if report.get("guard_strengthening_status") != _report_counts(
        strengthening_candidates, "status"
    ):
        errors.append("guard strengthening status counts mismatch")
    expected_strengthening_count = sum(
        1
        for candidate in strengthening_candidates
        if candidate.get("status") == "proved"
    )
    if report.get("guard_strengthening_count") != expected_strengthening_count:
        errors.append("proved guard strengthening count mismatch")
    if report.get(
        "guard_strengthening_recommendations"
    ) != _guard_strengthening_recommendations(strengthening_candidates):
        errors.append("guard strengthening recommendations mismatch")
    if report.get("guard_repair_mutation_count") != len(repair_mutations):
        errors.append("guard repair mutation count mismatch")
    if report.get("guard_repair_mutation_status") != _report_counts(
        repair_mutations, "status"
    ):
        errors.append("guard repair mutation status counts mismatch")
    expected_repair_safe_count = sum(
        1
        for mutation in repair_mutations
        if mutation.get("status") == "safe-relaxation"
    )
    if report.get(
        "guard_repair_safe_generalization_count"
    ) != expected_repair_safe_count:
        errors.append("safe guard repair generalization count mismatch")
    if report.get(
        "guard_repair_safe_generalization_recommendations"
    ) != _guard_repair_safe_generalization_recommendations(
        repair_mutations, repair_semantic_inclusions
    ):
        errors.append("safe guard repair recommendations mismatch")

    for label, relations in (
        ("guard", semantic_inclusions),
        ("guard repair", repair_semantic_inclusions),
    ):
        domain_items = mutations if label == "guard" else repair_mutations
        grouped_domain_ids: dict[tuple[str, str], list[str]] = {}
        for item in domain_items:
            if (
                item.get("status") != "safe-relaxation"
                or item.get("profile_conditional") is True
            ):
                continue
            domain_id = item.get("mutation_id") or item.get(
                "repair_mutation_id"
            )
            conjunct_id = item.get("conjunct", {}).get("conjunct_id")
            if conjunct_id is None:
                conjunct_id = item.get("repair_id")
            grouped_domain_ids.setdefault(
                (str(item.get("opcode")), str(conjunct_id)), []
            ).append(str(domain_id))
        expected_relation_pairs = {
            (opcode, conjunct_id, narrower, broader)
            for (opcode, conjunct_id), ids in grouped_domain_ids.items()
            if len(ids) >= 2
            for narrower in ids
            for broader in ids
            if narrower != broader
        }
        actual_relation_pairs = [
            (
                str(relation.get("opcode")),
                str(relation.get("conjunct_id")),
                str(relation.get("narrower_mutation_id")),
                str(relation.get("broader_mutation_id")),
            )
            for relation in relations
        ]
        if (
            set(actual_relation_pairs) != expected_relation_pairs
            or len(actual_relation_pairs) != len(expected_relation_pairs)
        ):
            errors.append(
                f"{label} semantic inclusion pair coverage mismatch"
            )
        for relation in relations:
            relation_id = relation.get("relation_id")
            identity = {
                "semantic_domain_model_id": relation.get(
                    "semantic_domain_model_id"
                ),
                "opcode": relation.get("opcode"),
                "conjunct_id": relation.get("conjunct_id"),
                "narrower_mutation_id": relation.get(
                    "narrower_mutation_id"
                ),
                "broader_mutation_id": relation.get(
                    "broader_mutation_id"
                ),
            }
            if relation_id != _digest(identity):
                errors.append(f"{label} semantic inclusion identity mismatch")
            if identity["semantic_domain_model_id"] != SEMANTIC_GUARD_DOMAIN_MODEL_ID:
                errors.append(f"{label} semantic inclusion model mismatch")
            status = relation.get("status")
            evidence = relation.get("evidence")
            if status == "proved-strict-inclusion":
                if not isinstance(evidence, dict) or evidence.get(
                    "kernel_status"
                ) != "passed":
                    errors.append(
                        f"{label} semantic inclusion lacks kernel evidence"
                    )
                if relation.get("open_obligation_reason") is not None:
                    errors.append(
                        f"{label} proved semantic inclusion retains open reason"
                    )
            elif status == "open-incomparable":
                if evidence is not None:
                    errors.append(
                        f"{label} open semantic inclusion carries evidence"
                    )
                if not relation.get("open_obligation_reason"):
                    errors.append(
                        f"{label} open semantic inclusion lacks a reason"
                    )
            else:
                errors.append(f"{label} semantic inclusion status is unknown")
            if isinstance(evidence, dict):
                if evidence.get("relation_id") != relation_id:
                    errors.append(
                        f"{label} semantic inclusion evidence identity mismatch"
                    )
                if evidence.get("evidence_id") != _identity(
                    evidence, "evidence_id"
                ):
                    errors.append(
                        f"{label} semantic inclusion evidence digest mismatch"
                    )
                for path_key, hash_key in (
                    ("source", "source_sha256"),
                    ("kernel_artifact", "kernel_artifact_sha256"),
                ):
                    relative = evidence.get(path_key)
                    path = artifact_root / str(relative)
                    if not isinstance(relative, str) or not path.is_file():
                        errors.append(
                            f"{label} semantic inclusion evidence file is missing"
                        )
                    elif sha256_file(path) != evidence.get(hash_key):
                        errors.append(
                            f"{label} semantic inclusion evidence hash mismatch"
                        )
    expected_equivalent_count = sum(
        1
        for mutation in mutations
        if mutation.get("status") == "guard-equivalent"
    )
    if report.get("guard_equivalent_count") != expected_equivalent_count:
        errors.append("guard-equivalent count mismatch")
    if report.get("runtime_status") != _report_counts(mutations, "runtime_status"):
        errors.append("guard runtime status counts mismatch")
    if report.get("false_acceptance_count") != 0:
        errors.append("guard analysis reports false acceptance")
    if report.get("runtime_confirmed_bug_count") != sum(
        1 for original in originals if original.get("bug_classification") is True
    ):
        errors.append("runtime-confirmed bug count mismatch")

    expected_mutations: dict[str, dict[str, Any]] = {}
    expected_excluded_conjuncts: list[dict[str, Any]] = []
    expected_strengthenings: dict[str, dict[str, Any]] = {}
    expected_repair_mutations: dict[str, dict[str, Any]] = {}
    expected_original_status_by_opcode: dict[str, str] = {}
    if input_plans is not None:
        expected_recursion_guard_consumers = _guard_uop_consumers(
            input_plans, "_CHECK_RECURSION_REMAINING"
        )
        expected_originals = [
            _original_guard_result(plan, str(report.get("input_report_sha256")))
            for plan in input_plans
        ]
        expected_original_status_by_opcode = {
            str(original.get("opcode")): str(original.get("status"))
            for original in expected_originals
        }
        runtime_fields = {
            "analysis_id",
            "bug_classification",
            "runtime_status",
            "runtime_artifact",
            "runtime_artifact_sha256",
        }
        stripped_originals = [
            {key: value for key, value in original.items() if key not in runtime_fields}
            for original in originals
        ]
        stripped_expected = [
            {key: value for key, value in original.items() if key not in runtime_fields}
            for original in expected_originals
        ]
        if stripped_originals != stripped_expected:
            errors.append("original guard results do not match the input ProofPlans")
        expected_unavailable = 0
        for plan in input_plans:
            conjuncts = _conjuncts(plan)
            if (
                expected_original_status_by_opcode.get(str(plan.get("opcode")))
                == "insufficient-guard"
            ):
                strengthening_kind = _guard_strengthening_kind(plan)
                if strengthening_kind is not None:
                    strengthening_identity = (
                        _guard_strengthening_identity_payload(
                            plan, strengthening_kind
                        )
                    )
                    repair_id = _digest(strengthening_identity)
                    expected_strengthenings[repair_id] = {
                        "identity_payload": strengthening_identity,
                        "adapter_kind": strengthening_kind,
                    }
                    strengthening_stub = {
                        **strengthening_identity,
                        "repair_id": repair_id,
                    }
                    for spec in _guard_repair_mutation_specs(
                        strengthening_kind,
                        placement=str(
                            strengthening_identity["added_source_guard"][
                                "placement"
                            ]
                        ),
                    ):
                        repair_mutation_identity = (
                            _guard_repair_mutation_identity_payload(
                                plan,
                                strengthening_stub,
                                spec,
                                expected_recursion_guard_consumers,
                            )
                        )
                        repair_mutation_id = _digest(
                            repair_mutation_identity
                        )
                        expected_repair_mutations[repair_mutation_id] = {
                            "identity_payload": repair_mutation_identity,
                            "adapter_kind": spec["adapter_kind"],
                        }
            if not conjuncts:
                expected_unavailable += 1
            for conjunct in conjuncts:
                candidates = _generalization_candidates(conjunct)
                if not candidates:
                    expected_excluded_conjuncts.append(
                        {
                            "opcode": plan.get("opcode"),
                            "conjunct_id": conjunct.get("conjunct_id"),
                            "excluded_guard_class": _excluded_guard_class(
                                conjunct
                            ),
                            "reason": "no-reviewed-atomic-relaxation-contract",
                        }
                    )
                for kind, mutated in candidates:
                    identity_payload = _mutation_identity_payload(
                        plan, conjunct, kind, mutated
                    )
                    mutation_id = _digest(identity_payload)
                    positive, negative = _obligations(plan, conjunct, mutated)
                    adapter_kind = (
                        None
                        if expected_original_status_by_opcode.get(
                            str(plan.get("opcode"))
                        )
                        == "insufficient-guard"
                        else _adapter_kind(plan, conjunct, kind)
                    )
                    expected_mutations[mutation_id] = {
                        "identity_payload": identity_payload,
                        "conjunct": conjunct,
                        "adapter_kind": adapter_kind,
                        "source_contract": (
                            _adapter_source_contract(plan, adapter_kind)
                            if adapter_kind is not None
                            else None
                        ),
                        "positive_obligation": positive,
                        "negative_obligation": negative,
                    }
        if report.get("rules_total") != len(input_plans):
            errors.append("guard analysis rule denominator does not match input")
        if report.get("rules_without_guard_nsir") != expected_unavailable:
            errors.append("unavailable rule count does not match input")
        if set(expected_mutations) != {
            mutation.get("mutation_id") for mutation in mutations
        }:
            errors.append("guard mutation set does not match extracted conjuncts")
        if excluded_conjuncts != expected_excluded_conjuncts:
            errors.append("guard mutation exclusions do not match extracted conjuncts")
        expected_shared_threshold = _shared_recursion_threshold_analysis(
            input_plans, mutations
        )
        if report.get(
            "shared_recursion_threshold_analysis"
        ) != expected_shared_threshold:
            errors.append(
                "shared recursion threshold aggregate verdict mismatch"
            )
        if set(expected_strengthenings) != {
            candidate.get("repair_id")
            for candidate in strengthening_candidates
        }:
            errors.append(
                "guard strengthening set does not match insufficient guards"
            )
        if set(expected_repair_mutations) != {
            mutation.get("repair_mutation_id")
            for mutation in repair_mutations
        }:
            errors.append(
                "guard repair mutation set does not match proved repair grammar"
            )

    seen_repairs: set[str] = set()
    for candidate in strengthening_candidates:
        repair_id = candidate.get("repair_id")
        _validate_sha(repair_id, "guard strengthening identity", errors)
        _validate_sha(
            candidate.get("source_rule_sha256"),
            "guard strengthening source rule",
            errors,
        )
        if repair_id in seen_repairs:
            errors.append(f"duplicate guard strengthening identity: {repair_id}")
        seen_repairs.add(str(repair_id))
        if candidate.get("status") not in GUARD_STRENGTHENING_STATUSES:
            errors.append(f"unknown guard strengthening status for {repair_id}")
        if candidate.get("source_patch_required") is not True:
            errors.append(f"{repair_id} strengthening does not require a source patch")
        if candidate.get("upstream_ready") is not False:
            errors.append(f"{repair_id} strengthening is upstream-ready without review")
        prefix_safety = candidate.get("deopt_prefix_safety")
        if not isinstance(prefix_safety, dict):
            errors.append(f"{repair_id} strengthening lacks deopt-prefix analysis")
        else:
            prefix_payload = dict(prefix_safety)
            prefix_hash = prefix_payload.pop("analysis_sha256", None)
            if prefix_hash != _digest(prefix_payload):
                errors.append(f"{repair_id} deopt-prefix analysis digest mismatch")
            prefix_parts = prefix_safety.get("prefix_parts")
            classification = prefix_safety.get("classification")
            recognized_prefix = (
                classification == "empty-source-prefix"
                and prefix_parts == []
            ) or (
                classification == "source-prefix-runtime-inert"
                and isinstance(prefix_parts, list)
                and len(prefix_parts) == 2
                and str(prefix_parts[0]).startswith("_RECORD_")
                and str(prefix_parts[1]).startswith("unused/")
            )
            if (
                not recognized_prefix
                or prefix_safety.get("generic_restart_state_preserved") is not True
                or any(prefix_safety.get("effects", {}).values())
            ):
                errors.append(f"{repair_id} unsafe new-guard insertion prefix")

        expected_strengthening = expected_strengthenings.get(str(repair_id))
        if expected_strengthening is None:
            errors.append(
                f"{repair_id} has no structurally registered strengthening adapter"
            )
            expected_adapter = None
        else:
            expected_adapter = expected_strengthening["adapter_kind"]
            for key, value in expected_strengthening["identity_payload"].items():
                if candidate.get(key) != value:
                    errors.append(
                        f"{repair_id} strengthening identity field changed: {key}"
                    )
            if repair_id != _digest(
                expected_strengthening["identity_payload"]
            ):
                errors.append(f"{repair_id} strengthening identity digest mismatch")

        evidence = candidate.get("evidence")
        if candidate.get("status") == "proved":
            if not isinstance(evidence, dict):
                errors.append(
                    f"{repair_id} has a strengthening conclusion without kernel evidence"
                )
            if candidate.get("kernel_diagnostic") is not None:
                errors.append(
                    f"{repair_id} proved strengthening retains a kernel diagnostic"
                )
        elif evidence is not None:
            errors.append(
                f"{repair_id} open strengthening carries kernel evidence"
            )

        if isinstance(evidence, dict):
            if evidence.get("repair_id") != repair_id:
                errors.append(f"{repair_id} strengthening evidence identity mismatch")
            if evidence.get("claim_kind") != "guard-strengthening-refinement":
                errors.append(f"{repair_id} strengthening claim kind mismatch")
            if evidence.get("kernel_status") != "passed":
                errors.append(f"{repair_id} strengthening was not kernel-checked")
            if evidence.get("evidence_id") != _identity(evidence, "evidence_id"):
                errors.append(f"{repair_id} strengthening evidence digest mismatch")
            if expected_adapter is None:
                errors.append(
                    f"{repair_id} has strengthening evidence without a registered adapter"
                )
            else:
                if evidence.get("adapter_kind") != expected_adapter:
                    errors.append(f"{repair_id} strengthening adapter binding mismatch")
                expected_module, expected_theorem, expected_source = (
                    _adapter_source(str(expected_adapter), str(repair_id))
                )
                expected_relative = (
                    "sequential/cpython_guard_analysis/generated/"
                    f"{expected_module}.v"
                )
                if evidence.get("theorem") != expected_theorem:
                    errors.append(f"{repair_id} strengthening theorem binding mismatch")
                module = expected_theorem.rsplit(".", 1)[0]
                if evidence.get("deopt_prefix_preservation_theorem") != (
                    f"{module}.deopt_prefix_preserves_generic_restart_state"
                ):
                    errors.append(
                        f"{repair_id} deopt-prefix theorem binding mismatch"
                    )
                if evidence.get(
                    "conditional_dispatch_reconstruction_theorem"
                ) != f"{module}.failed_guard_reconstructs_generic_dispatch":
                    errors.append(
                        f"{repair_id} conditional-dispatch theorem binding mismatch"
                    )
                if evidence.get("deopt_prefix_analysis_sha256") != (
                    candidate.get("deopt_prefix_safety", {}).get(
                        "analysis_sha256"
                    )
                ):
                    errors.append(
                        f"{repair_id} deopt-prefix proof/source binding mismatch"
                    )
                if evidence.get("source") != expected_relative:
                    errors.append(f"{repair_id} strengthening source binding mismatch")
                if evidence.get("source_sha256") != sha256_text(expected_source):
                    errors.append(
                        f"{repair_id} generated strengthening source mismatch"
                    )
            for path_key, hash_key in (
                ("source", "source_sha256"),
                ("kernel_artifact", "kernel_artifact_sha256"),
            ):
                relative = evidence.get(path_key)
                expected_hash = evidence.get(hash_key)
                if not isinstance(relative, str):
                    errors.append(f"{repair_id} strengthening lacks {path_key}")
                    continue
                path = artifact_root / relative
                if not path.is_file():
                    errors.append(
                        f"{repair_id} strengthening evidence file is missing: {relative}"
                    )
                elif sha256_file(path) != expected_hash:
                    errors.append(
                        f"{repair_id} strengthening evidence file hash mismatch: {relative}"
                    )
            source_value = evidence.get("source")
            if isinstance(source_value, str):
                source_path = artifact_root / source_value
                if source_path.is_file():
                    source = source_path.read_text()
                    if (
                        str(repair_id) not in source
                        or str(evidence.get("theorem")) not in source
                    ):
                        errors.append(
                            f"{repair_id} strengthening adapter is not identity/theorem bound"
                        )

    seen_repair_mutations: set[str] = set()
    for mutation in repair_mutations:
        mutation_id = mutation.get("repair_mutation_id")
        _validate_sha(mutation_id, "guard repair mutation identity", errors)
        _validate_sha(
            mutation.get("source_rule_sha256"),
            "guard repair mutation source rule",
            errors,
        )
        if mutation_id in seen_repair_mutations:
            errors.append(f"duplicate guard repair mutation: {mutation_id}")
        seen_repair_mutations.add(str(mutation_id))
        status = mutation.get("status")
        if status not in GUARD_REPAIR_MUTATION_STATUSES:
            errors.append(f"unknown guard repair mutation status for {mutation_id}")
        if mutation.get("optimization_candidate") is not (
            status == "safe-relaxation"
        ):
            errors.append(
                f"{mutation_id} guard repair optimization/status mismatch"
            )
        expected_domain_extension = (
            "nonempty-kernel-witness"
            if status == "safe-relaxation"
            else None
        )
        if mutation.get("source_domain_extension") != expected_domain_extension:
            errors.append(
                f"{mutation_id} guard repair source-domain extension mismatch"
            )
        if mutation.get("source_patch_required") is not True:
            errors.append(f"{mutation_id} guard repair lacks source-patch marker")
        if mutation.get("upstream_ready") is not False:
            errors.append(
                f"{mutation_id} guard repair is upstream-ready without review"
            )
        atoms = mutation.get("generalization_atoms_removed")
        if not isinstance(atoms, list) or mutation.get(
            "generalization_rank"
        ) != len(atoms):
            errors.append(f"{mutation_id} guard repair generalization rank mismatch")

        expected_repair_mutation = expected_repair_mutations.get(
            str(mutation_id)
        )
        if expected_repair_mutation is None:
            errors.append(
                f"{mutation_id} has no structurally registered repair mutation"
            )
            expected_adapter = None
        else:
            expected_adapter = expected_repair_mutation["adapter_kind"]
            for key, value in expected_repair_mutation[
                "identity_payload"
            ].items():
                if mutation.get(key) != value:
                    errors.append(
                        f"{mutation_id} repair mutation identity field changed: {key}"
                    )
            if mutation_id != _digest(
                expected_repair_mutation["identity_payload"]
            ):
                errors.append(f"{mutation_id} repair mutation digest mismatch")

        open_reason = mutation.get("open_obligation_reason")
        if status == "open-obligation":
            if open_reason not in OPEN_OBLIGATION_REASONS:
                errors.append(
                    f"{mutation_id} repair mutation lacks an open reason"
                )
        elif open_reason is not None:
            errors.append(
                f"{mutation_id} concluded repair mutation retains an open reason"
            )

        evidence = mutation.get("evidence")
        conclusive = status in {"safe-relaxation", "guard-necessary"}
        if conclusive:
            if not isinstance(evidence, dict):
                errors.append(
                    f"{mutation_id} repair mutation concludes without kernel evidence"
                )
            if mutation.get("kernel_diagnostic") is not None:
                errors.append(
                    f"{mutation_id} concluded repair mutation retains a diagnostic"
                )
        elif evidence is not None:
            errors.append(
                f"{mutation_id} open repair mutation carries kernel evidence"
            )

        if isinstance(evidence, dict):
            if evidence.get("repair_mutation_id") != mutation_id:
                errors.append(
                    f"{mutation_id} repair mutation evidence identity mismatch"
                )
            if evidence.get("repair_id") != mutation.get("repair_id"):
                errors.append(
                    f"{mutation_id} repair mutation parent identity mismatch"
                )
            expected_claim = (
                "repaired-guard-refinement"
                if status == "safe-relaxation"
                else "repaired-guard-refinement-refutation"
            )
            if evidence.get("claim_kind") != expected_claim:
                errors.append(f"{mutation_id} repair mutation claim mismatch")
            if evidence.get("kernel_status") != "passed":
                errors.append(f"{mutation_id} repair mutation was not kernel-checked")
            if evidence.get("evidence_id") != _identity(evidence, "evidence_id"):
                errors.append(f"{mutation_id} repair mutation evidence digest mismatch")
            if expected_adapter is None:
                errors.append(
                    f"{mutation_id} repair evidence lacks a registered adapter"
                )
            else:
                expected_status = (
                    "safe-relaxation"
                    if str(expected_adapter).endswith("safe-relaxation")
                    else "guard-necessary"
                )
                if status != expected_status:
                    errors.append(
                        f"{mutation_id} repair adapter/status binding mismatch"
                    )
                if evidence.get("adapter_kind") != expected_adapter:
                    errors.append(
                        f"{mutation_id} repair evidence adapter mismatch"
                    )
                expected_module, expected_theorem, expected_source = (
                    _adapter_source(str(expected_adapter), str(mutation_id))
                )
                expected_relative = (
                    "sequential/cpython_guard_analysis/generated/"
                    f"{expected_module}.v"
                )
                if evidence.get("theorem") != expected_theorem:
                    errors.append(
                        f"{mutation_id} repair mutation theorem binding mismatch"
                    )
                expected_domain_theorem = (
                    f"{expected_module}."
                    "relaxation_strictly_extends_repaired_guard"
                    if status == "safe-relaxation"
                    else None
                )
                if evidence.get(
                    "domain_extension_theorem"
                ) != expected_domain_theorem:
                    errors.append(
                        f"{mutation_id} repair domain-extension theorem mismatch"
                    )
                if evidence.get("source") != expected_relative:
                    errors.append(
                        f"{mutation_id} repair mutation source binding mismatch"
                    )
                if evidence.get("source_sha256") != sha256_text(expected_source):
                    errors.append(
                        f"{mutation_id} generated repair mutation source mismatch"
                    )
            for path_key, hash_key in (
                ("source", "source_sha256"),
                ("kernel_artifact", "kernel_artifact_sha256"),
            ):
                relative = evidence.get(path_key)
                expected_hash = evidence.get(hash_key)
                if not isinstance(relative, str):
                    errors.append(
                        f"{mutation_id} repair mutation lacks {path_key}"
                    )
                    continue
                path = artifact_root / relative
                if not path.is_file():
                    errors.append(
                        f"{mutation_id} repair evidence file is missing: {relative}"
                    )
                elif sha256_file(path) != expected_hash:
                    errors.append(
                        f"{mutation_id} repair evidence file hash mismatch: {relative}"
                    )
            source_value = evidence.get("source")
            if isinstance(source_value, str):
                source_path = artifact_root / source_value
                if source_path.is_file():
                    source = source_path.read_text()
                    if (
                        str(mutation_id) not in source
                        or str(evidence.get("theorem")) not in source
                    ):
                        errors.append(
                            f"{mutation_id} repair adapter is not identity/theorem bound"
                        )

    seen: set[str] = set()
    for mutation in mutations:
        mid = mutation.get("mutation_id")
        _validate_sha(mid, "mutation identity", errors)
        _validate_sha(
            mutation.get("source_rule_sha256"), "mutation source rule", errors
        )
        if mid in seen:
            errors.append(f"duplicate guard mutation identity: {mid}")
        seen.add(mid)
        if mutation.get("status") not in MUTATION_STATUSES:
            errors.append(f"unknown mutation status for {mid}")
        profile_conditional = mutation.get("profile_conditional") is True
        evidence = mutation.get("evidence")
        evidence_adapter = (
            evidence.get("adapter_kind")
            if isinstance(evidence, dict)
            else None
        )
        expected_profile_conditional = bool(
            isinstance(evidence_adapter, str)
            and evidence_adapter.startswith("profile-")
            and mutation.get("status")
            in {"safe-relaxation", "guard-equivalent", "guard-necessary"}
        )
        if profile_conditional != expected_profile_conditional:
            errors.append(f"{mid} profile-conditional marker mismatch")
        if mutation.get("optimization_candidate") is not (
            mutation.get("status") == "safe-relaxation"
            and not profile_conditional
        ):
            errors.append(f"{mid} optimization-candidate/status mismatch")
        expected_domain_extension = (
            "profile-restricted"
            if profile_conditional
            else "empty"
            if mutation.get("status") == "guard-equivalent"
            else (
                "nonempty-kernel-witness"
                if mutation.get("mutation_kind")
                == "recursion-threshold-relaxation"
                and mutation.get("status") == "safe-relaxation"
                else None
            )
        )
        expected_realization = (
            {
                "shared_helper_uop": "_CHECK_RECURSION_REMAINING",
                "recommended_patch_scope": "rule-local-new-guard-variant",
                "global_shared_helper_change_proved": False,
            }
            if mutation.get("mutation_kind")
            == "recursion-threshold-relaxation"
            else None
        )
        if mutation.get("source_realization") != expected_realization:
            errors.append(f"{mid} source-realization mismatch")
        if mutation.get("source_domain_extension") != expected_domain_extension:
            errors.append(f"{mid} source-domain extension mismatch")
        expected_atoms = list(
            _generalization_atoms_removed(str(mutation.get("mutation_kind")))
        )
        if mutation.get("generalization_atoms_removed") != expected_atoms:
            errors.append(f"{mid} generalization atom set mismatch")
        if mutation.get("generalization_rank") != len(expected_atoms):
            errors.append(f"{mid} generalization rank mismatch")
        open_reason = mutation.get("open_obligation_reason")
        original_status = expected_original_status_by_opcode.get(
            str(mutation.get("opcode"))
        )
        if original_status == "insufficient-guard":
            if mutation.get("status") != "open-obligation":
                errors.append(
                    f"{mid} concludes a mutation under an insufficient original guard"
                )
            if open_reason != "original-guard-insufficient":
                errors.append(
                    f"{mid} does not preserve insufficient-original dominance"
                )
            if mutation.get("evidence") is not None:
                errors.append(
                    f"{mid} carries mutation evidence under an insufficient original guard"
                )
        if mutation.get("status") in {"open-obligation", "unsupported-mutation"}:
            if open_reason not in OPEN_OBLIGATION_REASONS:
                errors.append(f"{mid} lacks a recognized open-obligation reason")
        elif open_reason is not None:
            errors.append(f"{mid} concluded while retaining an open-obligation reason")
        if mutation.get("runtime_status") not in RUNTIME_STATUSES:
            errors.append(f"unknown runtime status for {mid}")
        if mutation.get("bug_classification") is not False:
            if mutation.get("runtime_status") != "specialized-divergence-observed":
                errors.append(f"{mid} classifies a bug without specialized runtime evidence")
        if mutation.get("upstream_ready") is not False:
            errors.append(f"{mid} is upstream-ready without A/B review")
        conjunct = mutation.get("conjunct", {})
        _validate_sha(conjunct.get("conjunct_id"), "conjunct identity", errors)
        _validate_sha(
            conjunct.get("provenance_sha256"), "conjunct provenance", errors
        )
        if not conjunct.get("provenance"):
            errors.append(f"{mid} lacks source guard provenance")
        if conjunct.get("provenance_sha256") != _digest(
            conjunct.get("provenance", [])
        ):
            errors.append(f"{mid} conjunct provenance digest mismatch")
        lattice = build_guard_lattice(conjunct)
        matching_relaxations = [
            candidate
            for candidate in lattice.relaxations
            if candidate.mutation_kind == mutation.get("mutation_kind")
            and candidate.exit_predicate == mutation.get("mutated_predicate")
        ]
        if len(matching_relaxations) != 1:
            errors.append(f"{mid} has no unique GuardIR relaxation binding")
        else:
            relaxation = matching_relaxations[0]
            if mutation.get("guard_ir_schema_version") != GUARD_IR_SCHEMA_VERSION:
                errors.append(f"{mid} GuardIR schema mismatch")
            if mutation.get("guard_ir") != lattice.to_dict():
                errors.append(f"{mid} GuardIR lattice binding mismatch")
            if mutation.get("guard_ir_relaxation") != relaxation.to_dict():
                errors.append(f"{mid} GuardIR candidate binding mismatch")
            if mutation.get("guard_ir_relaxation_id") != (
                relaxation.semantic_sha256
            ):
                errors.append(f"{mid} GuardIR relaxation digest mismatch")
            if mutation.get("atomic_predicate_contract_ids") != list(
                relaxation.contract_ids
            ):
                errors.append(f"{mid} atomic predicate contract mismatch")
        expected = expected_mutations.get(str(mid))
        if expected is not None:
            if conjunct != expected["conjunct"]:
                errors.append(f"{mid} conjunct differs from extracted guard NSIR")
            for key, value in expected["identity_payload"].items():
                if mutation.get(key) != value:
                    errors.append(f"{mid} mutation identity field changed: {key}")
            if mutation.get("positive_obligation") != expected[
                "positive_obligation"
            ]:
                errors.append(f"{mid} positive obligation changed")
            if mutation.get("negative_obligation") != expected[
                "negative_obligation"
            ]:
                errors.append(f"{mid} negative obligation changed")
        positive = mutation.get("positive_obligation")
        negative = mutation.get("negative_obligation")
        if not isinstance(positive, str) or sha256_text(positive) != mutation.get(
            "positive_obligation_sha256"
        ):
            errors.append(f"{mid} positive obligation binding mismatch")
        if not isinstance(negative, str) or sha256_text(negative) != mutation.get(
            "negative_obligation_sha256"
        ):
            errors.append(f"{mid} negative obligation binding mismatch")

        evidence = mutation.get("evidence")
        conclusive = mutation.get("status") in {
            "safe-relaxation",
            "guard-equivalent",
            "guard-necessary",
            "insufficient-guard",
        }
        if conclusive and not isinstance(evidence, dict):
            errors.append(f"{mid} has a conclusion without kernel evidence")
        if isinstance(evidence, dict):
            if evidence.get("mutation_id") != mid:
                errors.append(f"{mid} evidence identity mismatch")
            if evidence.get("kernel_status") != "passed":
                errors.append(f"{mid} evidence was not kernel-checked")
            if evidence.get("evidence_id") != _identity(evidence, "evidence_id"):
                errors.append(f"{mid} evidence digest mismatch")
            expected_adapter = (
                expected.get("adapter_kind")
                if expected is not None
                else None
            )
            if expected_adapter is None:
                errors.append(f"{mid} has evidence without a registered adapter")
            else:
                expected_status, expected_claim = _adapter_conclusion(
                    str(expected_adapter)
                )
                if mutation.get("status") != expected_status:
                    errors.append(f"{mid} adapter/status binding mismatch")
                if evidence.get("claim_kind") != expected_claim:
                    errors.append(f"{mid} adapter/claim binding mismatch")
                if evidence.get("adapter_kind") != expected_adapter:
                    errors.append(f"{mid} evidence adapter binding mismatch")
                expected_source_contract = expected.get("source_contract")
                if evidence.get("source_contract") != expected_source_contract:
                    errors.append(f"{mid} source contract mismatch")
                expected_module, expected_theorem, expected_source = (
                    _adapter_source(str(expected_adapter), str(mid))
                )
                expected_relative = (
                    "sequential/cpython_guard_analysis/generated/"
                    f"{expected_module}.v"
                )
                if evidence.get("theorem") != expected_theorem:
                    errors.append(f"{mid} evidence theorem binding mismatch")
                expected_domain_theorem = (
                    f"{expected_module}."
                    "relaxation_strictly_extends_original_guard"
                    if str(expected_adapter).endswith(
                        "recursion-threshold-safe-relaxation"
                    )
                    else None
                )
                if evidence.get("domain_extension_theorem") != expected_domain_theorem:
                    errors.append(f"{mid} domain-extension theorem mismatch")
                if evidence.get("source") != expected_relative:
                    errors.append(f"{mid} evidence source binding mismatch")
                if evidence.get("source_sha256") != sha256_text(
                    expected_source
                ):
                    errors.append(f"{mid} generated adapter source mismatch")
            for path_key, hash_key in (
                ("source", "source_sha256"),
                ("kernel_artifact", "kernel_artifact_sha256"),
            ):
                relative = evidence.get(path_key)
                expected = evidence.get(hash_key)
                if not isinstance(relative, str):
                    errors.append(f"{mid} evidence lacks {path_key}")
                    continue
                path = artifact_root / relative
                if not path.is_file():
                    errors.append(f"{mid} evidence file is missing: {relative}")
                elif sha256_file(path) != expected:
                    errors.append(f"{mid} evidence file hash mismatch: {relative}")
            source_value = evidence.get("source")
            if isinstance(source_value, str):
                source_path = artifact_root / source_value
                if source_path.is_file():
                    source = source_path.read_text()
                    if str(mid) not in source or str(evidence.get("theorem")) not in source:
                        errors.append(f"{mid} Rocq adapter is not identity/theorem bound")

        runtime_status = mutation.get("runtime_status")
        runtime_path = mutation.get("runtime_artifact")
        runtime_hash = mutation.get("runtime_artifact_sha256")
        if runtime_status == "not-assessed":
            if runtime_path is not None or runtime_hash is not None:
                errors.append(f"{mid} unassessed runtime carries evidence")
        else:
            if not isinstance(runtime_path, str):
                errors.append(f"{mid} runtime evidence path is missing")
            else:
                path = artifact_root / runtime_path
                if not path.is_file():
                    errors.append(f"{mid} runtime artifact is missing")
                elif sha256_file(path) != runtime_hash:
                    errors.append(f"{mid} runtime artifact hash mismatch")
                else:
                    try:
                        runtime_payload = json.loads(path.read_text())
                    except json.JSONDecodeError:
                        errors.append(f"{mid} runtime artifact is malformed")
                    else:
                        if runtime_payload.get("mutation_id") != mid:
                            errors.append(f"{mid} runtime artifact identity mismatch")
                        if runtime_payload.get("status") != runtime_status:
                            errors.append(f"{mid} runtime artifact status mismatch")

    for original in originals:
        status = original.get("status")
        if status not in ORIGINAL_GUARD_STATUSES:
            errors.append(f"unknown original guard status: {status}")
        if status in {"guard-sufficient", "insufficient-guard"}:
            if not original.get("theorem"):
                errors.append(f"{original.get('opcode')} original guard lacks theorem")
            relative = original.get("kernel_artifact")
            expected = original.get("kernel_artifact_sha256")
            if not isinstance(relative, str):
                errors.append(
                    f"{original.get('opcode')} original guard lacks kernel artifact"
                )
            else:
                path = project_root / relative
                if not path.is_file():
                    errors.append(
                        f"{original.get('opcode')} original guard artifact is missing"
                    )
                elif sha256_file(path) != expected:
                    errors.append(
                        f"{original.get('opcode')} original guard artifact hash mismatch"
                    )
        runtime_status = original.get("runtime_status")
        if runtime_status not in RUNTIME_STATUSES:
            errors.append(f"{original.get('opcode')} has unknown original runtime status")
        if original.get("bug_classification") is True and runtime_status != (
            "specialized-divergence-observed"
        ):
            errors.append("formal insufficient guard was promoted without runtime evidence")
        runtime_path = original.get("runtime_artifact")
        runtime_hash = original.get("runtime_artifact_sha256")
        if runtime_status == "not-assessed":
            if runtime_path is not None or runtime_hash is not None:
                errors.append(
                    f"{original.get('opcode')} unassessed runtime carries evidence"
                )
        else:
            if not isinstance(runtime_path, str):
                errors.append(
                    f"{original.get('opcode')} original runtime artifact is missing"
                )
            else:
                path = artifact_root / runtime_path
                if not path.is_file():
                    errors.append(
                        f"{original.get('opcode')} original runtime artifact is missing"
                    )
                elif sha256_file(path) != runtime_hash:
                    errors.append(
                        f"{original.get('opcode')} original runtime artifact hash mismatch"
                    )
        if original.get("analysis_id") != _identity(original, "analysis_id"):
            errors.append(f"{original.get('opcode')} original guard identity mismatch")
    return errors


def write_guard_analysis_report(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


def check_guard_analysis_report(path: Path, *, project_root: Path) -> None:
    report = json.loads(path.read_text())
    errors = validate_guard_analysis_report(report, project_root=project_root)
    if errors:
        raise GuardAnalysisError("; ".join(errors))


def replay_guard_analysis_report(
    path: Path,
    *,
    project_root: Path,
    runtime_python: Path | None,
) -> str:
    project_root = project_root.resolve()
    expected = json.loads(path.read_text())
    errors = validate_guard_analysis_report(expected, project_root=project_root)
    if errors:
        raise GuardAnalysisError("stored guard report is invalid: " + "; ".join(errors))
    if expected.get("proof_implementation_sha256") != _implementation_hash(project_root):
        raise GuardAnalysisError("strict replay refused implementation drift")
    input_path = Path(expected["input_report"])
    if not input_path.is_absolute():
        input_path = project_root / input_path
    with tempfile.TemporaryDirectory(prefix="cpython-guard-replay-") as tmp:
        artifact_root = Path(tmp)
        actual = build_guard_analysis_report(
            input_path,
            project_root=project_root,
            artifact_root=artifact_root,
            kernel_check=bool(expected.get("kernel_check_requested")),
            runtime_python=runtime_python,
        )
        # Rocq embeds physical build paths in [.vo] files, so an isolated
        # replay intentionally produces a different byte hash.  The stored
        # artifact was already hash-validated above.  Here we require the
        # identical source/theorem/adapter to compile again, then normalize
        # only that path-dependent [.vo] hash before the byte-for-byte report
        # comparison.
        expected_by_id = {
            mutation["mutation_id"]: mutation for mutation in expected["mutations"]
        }
        for mutation in actual["mutations"]:
            stored_mutation = expected_by_id.get(mutation["mutation_id"])
            evidence = mutation.get("evidence")
            stored_evidence = (
                stored_mutation.get("evidence") if stored_mutation else None
            )
            if not isinstance(evidence, dict) or not isinstance(
                stored_evidence, dict
            ):
                continue
            stable_keys = (
                "kernel_status",
                "kernel_checker",
                "adapter_kind",
                "theorem",
                "source",
                "source_sha256",
                "kernel_artifact",
                "source_contract",
                "domain_extension_theorem",
            )
            if any(
                evidence.get(key) != stored_evidence.get(key)
                for key in stable_keys
            ):
                raise GuardAnalysisError(
                    f"strict replay kernel binding differs for {mutation['mutation_id']}"
                )
            evidence["kernel_artifact_sha256"] = stored_evidence[
                "kernel_artifact_sha256"
            ]
            evidence["evidence_id"] = _identity(evidence, "evidence_id")
        expected_repairs_by_id = {
            candidate["repair_id"]: candidate
            for candidate in expected["guard_strengthening_candidates"]
        }
        for candidate in actual["guard_strengthening_candidates"]:
            stored_candidate = expected_repairs_by_id.get(candidate["repair_id"])
            evidence = candidate.get("evidence")
            stored_evidence = (
                stored_candidate.get("evidence") if stored_candidate else None
            )
            if not isinstance(evidence, dict) or not isinstance(
                stored_evidence, dict
            ):
                continue
            stable_keys = (
                "kernel_status",
                "kernel_checker",
                "adapter_kind",
                "theorem",
                "source",
                "source_sha256",
                "kernel_artifact",
                "claim_kind",
                "repair_id",
            )
            if any(
                evidence.get(key) != stored_evidence.get(key)
                for key in stable_keys
            ):
                raise GuardAnalysisError(
                    "strict replay strengthening binding differs for "
                    f"{candidate['repair_id']}"
                )
            evidence["kernel_artifact_sha256"] = stored_evidence[
                "kernel_artifact_sha256"
            ]
            evidence["evidence_id"] = _identity(evidence, "evidence_id")
        expected_repair_mutations_by_id = {
            mutation["repair_mutation_id"]: mutation
            for mutation in expected["guard_repair_mutations"]
        }
        for mutation in actual["guard_repair_mutations"]:
            stored_mutation = expected_repair_mutations_by_id.get(
                mutation["repair_mutation_id"]
            )
            evidence = mutation.get("evidence")
            stored_evidence = (
                stored_mutation.get("evidence") if stored_mutation else None
            )
            if not isinstance(evidence, dict) or not isinstance(
                stored_evidence, dict
            ):
                continue
            stable_keys = (
                "kernel_status",
                "kernel_checker",
                "adapter_kind",
                "theorem",
                "source",
                "source_sha256",
                "kernel_artifact",
                "claim_kind",
                "repair_id",
                "repair_mutation_id",
                "domain_extension_theorem",
            )
            if any(
                evidence.get(key) != stored_evidence.get(key)
                for key in stable_keys
            ):
                raise GuardAnalysisError(
                    "strict replay repair-mutation binding differs for "
                    f"{mutation['repair_mutation_id']}"
                )
            evidence["kernel_artifact_sha256"] = stored_evidence[
                "kernel_artifact_sha256"
            ]
            evidence["evidence_id"] = _identity(evidence, "evidence_id")
        actual["safe_generalization_recommendations"] = (
            _safe_generalization_recommendations(actual["mutations"])
        )
        actual["guard_strengthening_recommendations"] = (
            _guard_strengthening_recommendations(
                actual["guard_strengthening_candidates"]
            )
        )
        actual["guard_repair_safe_generalization_recommendations"] = (
            _guard_repair_safe_generalization_recommendations(
                actual["guard_repair_mutations"]
            )
        )
        actual["report_id"] = _identity(actual, "report_id")
        if canonical_json(actual) != canonical_json(expected):
            raise GuardAnalysisError("strict replay report differs byte-for-byte")
    return str(expected["report_id"])
