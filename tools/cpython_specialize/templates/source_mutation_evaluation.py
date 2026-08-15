"""Source-to-extractor mutation evaluation for the specialization pipeline."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import tempfile

from ..extractor import (
    ExtractionError,
    analyze_cpython,
    analyze_cpython_source_file,
    extract_from_session,
)
from ..call_capability_construction import (
    build_python_frame_call_construction_report,
)
from ..call_kw_capability_construction import (
    build_bound_method_call_kw_construction_report,
)
from ..installations import build_installation_report
from ..version_invalidation import build_type_invalidation_report
from ..versioned_property import build_versioned_property_report
from . import (
    build_proof_plan,
    call_extended_construction_evidence,
    call_frame_construction_evidence,
    generic_operation_evidence,
    load_attr_construction_evidence,
)
from .manifest import canonical_json, sha256_text
from .normalize import normalize_rule
from .schema import MatchStatus, ProofStatus, TrustStatus


SOURCE_MUTATION_EVALUATION_SCHEMA_VERSION = 3


class SourceMutationEvaluationError(RuntimeError):
    pass


def _semantic_shape_fingerprint(nsir: object) -> str:
    """Compare proof semantics while retaining strict source hashes elsewhere."""

    payload = dict(nsir.semantic_dict())
    payload["construction_source_content_hashes"] = ()
    return "nsir-shape-" + sha256_text(canonical_json(payload))[:16]


@dataclass(frozen=True)
class _SourceMutation:
    mutation_id: str
    expectation: str
    mutation_kind: str
    description: str
    scope_start: str
    scope_end: str
    old: str
    new: str
    expected_replacements: int


_CALL_KW_BOUND_RECURSION_REPAIR = _SourceMutation(
    "call-kw-add-bound-recursion-guard",
    "safety-repair",
    "recursion-guard-add",
    "add the missing recursion-budget guard to the bound keyword call",
    "macro(CALL_KW_BOUND_METHOD)",
    "specializing op(_SPECIALIZE_CALL_KW",
    "            _PY_FRAME_KW +\n",
    (
        "            _CHECK_RECURSION_REMAINING +\n"
        "            _PY_FRAME_KW +\n"
    ),
    1,
)


_MUTATION_MODEL = {
    "scope": (
        "C DSL source -> cases-generator analyzer -> extracted rule -> "
        "NSIR -> pre-kernel admission"
    ),
    "semantic_preserving_success": (
        "extraction succeeds, NSIR fingerprint is unchanged, and template "
        "admission succeeds"
    ),
    "adversarial_success": (
        "the mutated source is not admitted as a positive proof candidate"
    ),
    "safety_repair_success": (
        "the repaired source selects the expected positive structural "
        "template and construction variant"
    ),
    "kernel_companion": "CPython315CallKwGuardTransitionEvaluation.json",
    "non_claim": (
        "pre-kernel mutation admission does not replace Rocq kernel checking"
    ),
}


_ADD_SCOPE_START = "pure op(_BINARY_OP_ADD_INT"
_ADD_SCOPE_END = "pure op(_BINARY_OP_SUBTRACT_INT"

_MUTATIONS = (
    _SourceMutation(
        "add-int-whitespace",
        "semantic-preserving",
        "formatting",
        "insert extra whitespace around the compact-add assignment",
        _ADD_SCOPE_START,
        _ADD_SCOPE_END,
        "res = _PyCompactLong_Add",
        "res    =    _PyCompactLong_Add",
        1,
    ),
    _SourceMutation(
        "add-int-alpha-rename-local",
        "semantic-preserving",
        "alpha-renaming",
        "rename the action-local left_o variable without changing the DSL stack",
        _ADD_SCOPE_START,
        _ADD_SCOPE_END,
        "left_o",
        "add_left_o",
        4,
    ),
    _SourceMutation(
        "add-int-weaken-exact-compact-guards",
        "adversarial",
        "guard",
        "replace both exact-compact specialization guards with subclass-accepting checks",
        "op(_GUARD_NOS_INT",
        "op(_GUARD_NOS_OVERFLOWED",
        "_PyLong_CheckExactAndCompact",
        "PyLong_Check",
        2,
    ),
    _SourceMutation(
        "add-int-swap-helper",
        "adversarial",
        "action",
        "replace the compact-add helper with compact subtraction in the C DSL",
        _ADD_SCOPE_START,
        _ADD_SCOPE_END,
        "_PyCompactLong_Add",
        "_PyCompactLong_Subtract",
        1,
    ),
    _SourceMutation(
        "add-int-delete-null-exit",
        "adversarial",
        "effect",
        "delete the fast-path null-result exit from the C DSL",
        _ADD_SCOPE_START,
        _ADD_SCOPE_END,
        "            EXIT_IF(PyStackRef_IsNull(res));\n",
        "",
        1,
    ),
)


_EXPECTED_MUTATION_CASES = (
    ("add-int-whitespace", "semantic-preserving", "formatting", "BINARY_OP"),
    (
        "add-int-alpha-rename-local",
        "semantic-preserving",
        "alpha-renaming",
        "BINARY_OP",
    ),
    (
        "add-int-weaken-exact-compact-guards",
        "adversarial",
        "guard",
        "BINARY_OP",
    ),
    ("add-int-swap-helper", "adversarial", "action", "BINARY_OP"),
    ("add-int-delete-null-exit", "adversarial", "effect", "BINARY_OP"),
    (
        "load-attr-cache-writer-whitespace",
        "semantic-preserving",
        "formatting",
        "LOAD_ATTR",
    ),
    (
        "load-attr-delete-type-version-guard",
        "adversarial",
        "guard",
        "LOAD_ATTR",
    ),
    (
        "load-attr-change-entry-layout",
        "adversarial",
        "action",
        "LOAD_ATTR",
    ),
    (
        "load-attr-delete-recursive-version-clear",
        "adversarial",
        "invalidation",
        "LOAD_ATTR",
    ),
    (
        "call-kw-add-bound-recursion-guard",
        "safety-repair",
        "recursion-guard-add",
        "CALL_KW",
    ),
    (
        "call-selector-whitespace",
        "semantic-preserving",
        "formatting",
        "CALL",
    ),
    (
        "call-recursion-macro-whitespace",
        "semantic-preserving",
        "formatting",
        "CALL",
    ),
    ("call-change-exact-selector", "adversarial", "selector", "CALL"),
    (
        "call-change-function-version-write",
        "adversarial",
        "cache-writer",
        "CALL",
    ),
    (
        "call-delete-recursion-guard",
        "adversarial",
        "recursion-guard",
        "CALL",
    ),
    (
        "call-change-frame-argument-count",
        "adversarial",
        "frame-transfer",
        "CALL",
    ),
    (
        "call-change-recursion-decrement",
        "adversarial",
        "frame-effect",
        "CALL",
    ),
    (
        "call-change-function-version-clear",
        "adversarial",
        "invalidation",
        "CALL",
    ),
)


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _identity(report: dict[str, object]) -> str:
    payload = dict(report)
    payload.pop("evaluation_id", None)
    return sha256_text(canonical_json(payload))


def _mutate(source: str, mutation: _SourceMutation) -> tuple[str, int]:
    start = source.find(mutation.scope_start)
    if start < 0:
        raise SourceMutationEvaluationError(
            f"mutation scope start is missing: {mutation.mutation_id}"
        )
    end = source.find(mutation.scope_end, start + len(mutation.scope_start))
    if end < 0:
        raise SourceMutationEvaluationError(
            f"mutation scope end is missing: {mutation.mutation_id}"
        )
    scoped = source[start:end]
    replacements = scoped.count(mutation.old)
    if replacements != mutation.expected_replacements:
        raise SourceMutationEvaluationError(
            f"mutation replacement count drifted for {mutation.mutation_id}: "
            f"{replacements} != {mutation.expected_replacements}"
        )
    changed = scoped.replace(mutation.old, mutation.new)
    return source[:start] + changed + source[end:], replacements


def _admission(
    rule: object,
    generic: object | None = None,
    construction: object | None = None,
) -> dict[str, object]:
    try:
        plan = build_proof_plan(
            rule,  # type: ignore[arg-type]
            generic_evidence=generic,  # type: ignore[arg-type]
            construction_evidence=construction,  # type: ignore[arg-type]
        )
    except (TypeError, ValueError) as error:
        return {
            "admitted": False,
            "match_status": "exception",
            "proof_status": "not-run",
            "trust_status": "not-applicable",
            "template_id": None,
            "diagnostics": [str(error)],
        }
    admitted = (
        plan.match_status is MatchStatus.UNIQUE
        and plan.proof_status is ProofStatus.OPEN
        and plan.trust_status is TrustStatus.CONTRACTS_USED
        and plan.positive_proof_binding is not None
    )
    return {
        "admitted": admitted,
        "match_status": str(plan.match_status),
        "proof_status": str(plan.proof_status),
        "trust_status": str(plan.trust_status),
        "template_id": plan.template_id,
        "diagnostics": list(plan.diagnostics),
    }


def build_source_mutation_evaluation(cpython_root: Path) -> dict[str, object]:
    cpython_root = cpython_root.resolve()
    source_path = cpython_root / "Python" / "bytecodes.c"
    source_bytes = source_path.read_bytes()
    source = source_bytes.decode("utf-8")
    original_session = analyze_cpython(cpython_root)
    original_rule = extract_from_session(original_session, "BINARY_OP_ADD_INT")
    installations = build_installation_report(cpython_root)
    generic = generic_operation_evidence(original_rule, installations)
    original_nsir = normalize_rule(original_rule, generic)
    control = _admission(original_rule, generic)
    if not control["admitted"]:
        raise SourceMutationEvaluationError("unmodified ADD_INT control is not admitted")

    cases: list[dict[str, object]] = []
    with tempfile.TemporaryDirectory(prefix="cpython-source-mutation-") as temporary:
        temporary_source = Path(temporary) / "Python" / "bytecodes.c"
        temporary_source.parent.mkdir(parents=True)
        for mutation in _MUTATIONS:
            changed, replacements = _mutate(source, mutation)
            changed_bytes = changed.encode("utf-8")
            temporary_source.write_bytes(changed_bytes)
            extraction_status = "ok"
            try:
                session = analyze_cpython_source_file(cpython_root, temporary_source)
                rule = extract_from_session(session, "BINARY_OP_ADD_INT")
                nsir = normalize_rule(rule, generic)
                admission = _admission(rule, generic)
                fingerprint = nsir.fingerprint()
            except (ExtractionError, SyntaxError, ValueError) as error:
                extraction_status = "failed"
                admission = {
                    "admitted": False,
                    "match_status": "not-run",
                    "proof_status": "not-run",
                    "trust_status": "not-applicable",
                    "template_id": None,
                    "diagnostics": [str(error)],
                }
                fingerprint = None
            same_nsir = fingerprint == original_nsir.fingerprint()
            accepted_outcome = (
                bool(admission["admitted"]) and same_nsir
                if mutation.expectation == "semantic-preserving"
                else not bool(admission["admitted"])
            )
            cases.append(
                {
                    "mutation_id": mutation.mutation_id,
                    "expectation": mutation.expectation,
                    "mutation_kind": mutation.mutation_kind,
                    "description": mutation.description,
                    "family": "BINARY_OP",
                    "opcode": "BINARY_OP_ADD_INT",
                    "source_file": "Python/bytecodes.c",
                    "replacement_count": replacements,
                    "mutated_source_sha256": _sha256_bytes(changed_bytes),
                    "extraction_status": extraction_status,
                    "original_nsir_fingerprint": original_nsir.fingerprint(),
                    "mutated_nsir_fingerprint": fingerprint,
                    "same_nsir": same_nsir,
                    "admission": admission,
                    "expected_outcome_observed": accepted_outcome,
                }
            )

        load_attr_rule = extract_from_session(
            original_session, "LOAD_ATTR_WITH_HINT"
        )
        load_attr_report = build_versioned_property_report(cpython_root)
        type_invalidation = build_type_invalidation_report(cpython_root)
        load_attr_evidence = load_attr_construction_evidence(
            load_attr_rule, load_attr_report, type_invalidation
        )
        load_attr_nsir = normalize_rule(
            load_attr_rule, construction_evidence=load_attr_evidence
        )
        load_attr_control = _admission(
            load_attr_rule, construction=load_attr_evidence
        )
        if not load_attr_control["admitted"]:
            raise SourceMutationEvaluationError(
                "unmodified LOAD_ATTR_WITH_HINT control is not admitted"
            )

        joined_mutations = (
            (
                "load-attr-cache-writer-whitespace",
                "semantic-preserving",
                "formatting",
                "add whitespace to the materialized-dict type-version cache write",
                "Python/specialize.c",
                "specialize",
                _SourceMutation(
                    "load-attr-cache-writer-whitespace",
                    "semantic-preserving",
                    "formatting",
                    "",
                    "specialize_dict_access_hint(",
                    "specialize_dict_access(",
                    "write_u32(cache->version, tp_version);",
                    "write_u32( cache->version , tp_version );",
                    1,
                ),
            ),
            (
                "load-attr-delete-type-version-guard",
                "adversarial",
                "guard",
                "delete the execution-side type-version guard from LOAD_ATTR_WITH_HINT",
                "Python/bytecodes.c",
                "bytecodes",
                _SourceMutation(
                    "load-attr-delete-type-version-guard",
                    "adversarial",
                    "guard",
                    "",
                    "macro(LOAD_ATTR_WITH_HINT)",
                    "op(_LOAD_ATTR_SLOT",
                    "            _GUARD_TYPE_VERSION +\n",
                    "",
                    1,
                ),
            ),
            (
                "load-attr-change-entry-layout",
                "adversarial",
                "action",
                "replace the dict unicode-entry layout primitive in the execution uop",
                "Python/bytecodes.c",
                "bytecodes",
                _SourceMutation(
                    "load-attr-change-entry-layout",
                    "adversarial",
                    "action",
                    "",
                    "op(_LOAD_ATTR_WITH_HINT",
                    "macro(LOAD_ATTR_WITH_HINT)",
                    "DK_UNICODE_ENTRIES",
                    "MUTATED_UNICODE_ENTRIES",
                    1,
                ),
            ),
            (
                "load-attr-delete-recursive-version-clear",
                "adversarial",
                "invalidation",
                "delete the type-version clear from recursive type invalidation",
                "Objects/typeobject.c",
                "typeobject",
                _SourceMutation(
                    "load-attr-delete-recursive-version-clear",
                    "adversarial",
                    "invalidation",
                    "",
                    "type_modified_unlocked(PyTypeObject *type)",
                    "PyType_Modified(PyTypeObject *type)",
                    "    set_version_unlocked(type, 0); /* 0 is not a valid version tag */\n",
                    "",
                    1,
                ),
            ),
        )
        original_sources = {
            "bytecodes": source,
            "specialize": (cpython_root / "Python" / "specialize.c").read_text(),
            "typeobject": (cpython_root / "Objects" / "typeobject.c").read_text(),
        }
        override_paths = {
            "bytecodes": Path(temporary) / "LOAD_ATTR" / "Python" / "bytecodes.c",
            "specialize": Path(temporary) / "LOAD_ATTR" / "Python" / "specialize.c",
            "typeobject": Path(temporary) / "LOAD_ATTR" / "Objects" / "typeobject.c",
        }
        for (
            mutation_id,
            expectation,
            mutation_kind,
            description,
            source_file,
            source_kind,
            mutation,
        ) in joined_mutations:
            original_source = original_sources[source_kind]
            changed, replacements = _mutate(original_source, mutation)
            changed_bytes = changed.encode("utf-8")
            override = override_paths[source_kind]
            override.parent.mkdir(parents=True, exist_ok=True)
            override.write_bytes(changed_bytes)
            extraction_status = "ok"
            try:
                bytecodes_override = (
                    override if source_kind == "bytecodes" else None
                )
                specialize_override = (
                    override if source_kind == "specialize" else None
                )
                session = (
                    original_session
                    if bytecodes_override is None
                    else analyze_cpython_source_file(
                        cpython_root, bytecodes_override
                    )
                )
                rule = extract_from_session(session, "LOAD_ATTR_WITH_HINT")
                report = build_versioned_property_report(
                    cpython_root,
                    bytecodes_source=bytecodes_override,
                    specialize_source=specialize_override,
                )
                invalidation = build_type_invalidation_report(
                    cpython_root,
                    bytecodes_source=bytecodes_override,
                    type_source=(
                        override if source_kind == "typeobject" else None
                    ),
                )
                evidence = load_attr_construction_evidence(
                    rule, report, invalidation
                )
                nsir = normalize_rule(rule, construction_evidence=evidence)
                admission = _admission(rule, construction=evidence)
                fingerprint = nsir.fingerprint()
            except (ExtractionError, RuntimeError, SyntaxError, ValueError) as error:
                extraction_status = "failed"
                admission = {
                    "admitted": False,
                    "match_status": "not-run",
                    "proof_status": "not-run",
                    "trust_status": "not-applicable",
                    "template_id": None,
                    "diagnostics": [str(error)],
                }
                fingerprint = None
            same_nsir = fingerprint == load_attr_nsir.fingerprint()
            accepted_outcome = (
                bool(admission["admitted"]) and same_nsir
                if expectation == "semantic-preserving"
                else not bool(admission["admitted"])
            )
            cases.append(
                {
                    "mutation_id": mutation_id,
                    "expectation": expectation,
                    "mutation_kind": mutation_kind,
                    "description": description,
                    "family": "LOAD_ATTR",
                    "opcode": "LOAD_ATTR_WITH_HINT",
                    "source_file": source_file,
                    "replacement_count": replacements,
                    "mutated_source_sha256": _sha256_bytes(changed_bytes),
                    "extraction_status": extraction_status,
                    "original_nsir_fingerprint": load_attr_nsir.fingerprint(),
                    "mutated_nsir_fingerprint": fingerprint,
                    "same_nsir": same_nsir,
                    "admission": admission,
                    "expected_outcome_observed": accepted_outcome,
                }
            )

        call_kw_rule = extract_from_session(
            original_session, "CALL_KW_BOUND_METHOD"
        )
        call_kw_report = build_bound_method_call_kw_construction_report(
            cpython_root
        )
        call_kw_evidence = call_extended_construction_evidence(
            call_kw_rule, call_kw_report=call_kw_report
        )
        call_kw_control = _admission(
            call_kw_rule, construction=call_kw_evidence
        )
        if (
            call_kw_control["admitted"]
            or call_kw_control["proof_status"]
            != "open-obligation"
            or call_kw_control["template_id"]
            != "call.frame-entry-missing-recursion-guard.v1"
        ):
            raise SourceMutationEvaluationError(
                "unmodified CALL_KW_BOUND_METHOD negative control changed"
            )
        repair = _CALL_KW_BOUND_RECURSION_REPAIR
        changed, replacements = _mutate(source, repair)
        changed_bytes = changed.encode("utf-8")
        override = (
            Path(temporary) / "CALL_KW" / "Python" / "bytecodes.c"
        )
        override.parent.mkdir(parents=True, exist_ok=True)
        override.write_bytes(changed_bytes)
        extraction_status = "ok"
        try:
            session = analyze_cpython_source_file(cpython_root, override)
            rule = extract_from_session(session, "CALL_KW_BOUND_METHOD")
            report = build_bound_method_call_kw_construction_report(
                cpython_root, bytecodes_source=override
            )
            evidence = call_extended_construction_evidence(
                rule, call_kw_report=report
            )
            nsir = normalize_rule(rule, construction_evidence=evidence)
            admission = _admission(rule, construction=evidence)
            fingerprint = nsir.fingerprint()
            construction_variant = nsir.construction_variant_id
        except (ExtractionError, RuntimeError, SyntaxError, ValueError) as error:
            extraction_status = "failed"
            admission = {
                "admitted": False,
                "match_status": "not-run",
                "proof_status": "not-run",
                "trust_status": "not-applicable",
                "template_id": None,
                "diagnostics": [str(error)],
            }
            fingerprint = None
            construction_variant = None
        repair_observed = (
            extraction_status == "ok"
            and admission["admitted"] is True
            and admission["template_id"]
            == "call.keyword-python-frame-entry.v1"
            and construction_variant == "keyword-bound-python"
        )
        cases.append(
            {
                "mutation_id": repair.mutation_id,
                "expectation": repair.expectation,
                "mutation_kind": repair.mutation_kind,
                "description": repair.description,
                "family": "CALL_KW",
                "opcode": "CALL_KW_BOUND_METHOD",
                "source_file": "Python/bytecodes.c",
                "replacement_count": replacements,
                "mutated_source_sha256": _sha256_bytes(changed_bytes),
                "extraction_status": extraction_status,
                "original_nsir_fingerprint": normalize_rule(
                    call_kw_rule, construction_evidence=call_kw_evidence
                ).fingerprint(),
                "mutated_nsir_fingerprint": fingerprint,
                "same_nsir": False,
                "mutated_construction_variant": construction_variant,
                "admission": admission,
                "expected_outcome_observed": repair_observed,
            }
        )

        call_rule = extract_from_session(original_session, "CALL_PY_EXACT_ARGS")
        call_report = build_python_frame_call_construction_report(cpython_root)
        call_evidence = call_frame_construction_evidence(call_rule, call_report)
        call_nsir = normalize_rule(
            call_rule, construction_evidence=call_evidence
        )
        call_semantic_shape = _semantic_shape_fingerprint(call_nsir)
        call_control = _admission(call_rule, construction=call_evidence)
        if not call_control["admitted"]:
            raise SourceMutationEvaluationError(
                "unmodified CALL_PY_EXACT_ARGS control is not admitted"
            )

        call_mutations = (
            (
                "call-selector-whitespace",
                "semantic-preserving",
                "formatting",
                "add whitespace to the exact/general Python-call selector",
                "Python/specialize.c",
                "specialize",
                _SourceMutation(
                    "call-selector-whitespace",
                    "semantic-preserving",
                    "formatting",
                    "",
                    "specialize_py_call(PyFunctionObject",
                    "specialize_py_call_kw(PyFunctionObject",
                    "if (argcount == nargs + bound_method) {",
                    "if ( argcount  ==  nargs + bound_method ) {",
                    1,
                ),
            ),
            (
                "call-recursion-macro-whitespace",
                "semantic-preserving",
                "formatting",
                "add whitespace around the exact-call recursion-guard macro part",
                "Python/bytecodes.c",
                "bytecodes",
                _SourceMutation(
                    "call-recursion-macro-whitespace",
                    "semantic-preserving",
                    "formatting",
                    "",
                    "macro(CALL_PY_EXACT_ARGS)",
                    "op(_GUARD_NOS_NULL",
                    "_CHECK_RECURSION_REMAINING +",
                    "_CHECK_RECURSION_REMAINING    +",
                    1,
                ),
            ),
            (
                "call-change-exact-selector",
                "adversarial",
                "selector",
                "drop the bound-method adjustment from the exact-arity installer selector",
                "Python/specialize.c",
                "specialize",
                _SourceMutation(
                    "call-change-exact-selector",
                    "adversarial",
                    "selector",
                    "",
                    "specialize_py_call(PyFunctionObject",
                    "specialize_py_call_kw(PyFunctionObject",
                    "argcount == nargs + bound_method",
                    "argcount == nargs",
                    1,
                ),
            ),
            (
                "call-change-function-version-write",
                "adversarial",
                "cache-writer",
                "write a different function version than the execution guard reads",
                "Python/specialize.c",
                "specialize",
                _SourceMutation(
                    "call-change-function-version-write",
                    "adversarial",
                    "cache-writer",
                    "",
                    "specialize_py_call(PyFunctionObject",
                    "specialize_py_call_kw(PyFunctionObject",
                    "write_u32(cache->func_version, version);",
                    "write_u32(cache->func_version, version + 1);",
                    1,
                ),
            ),
            (
                "call-delete-recursion-guard",
                "adversarial",
                "recursion-guard",
                "delete the exact Python-call recursion-budget guard",
                "Python/bytecodes.c",
                "bytecodes",
                _SourceMutation(
                    "call-delete-recursion-guard",
                    "adversarial",
                    "recursion-guard",
                    "",
                    "macro(CALL_PY_EXACT_ARGS)",
                    "op(_GUARD_NOS_NULL",
                    "            _CHECK_RECURSION_REMAINING +\n",
                    "",
                    1,
                ),
            ),
            (
                "call-change-frame-argument-count",
                "adversarial",
                "frame-transfer",
                "omit the implicit self slot from exact-frame allocation",
                "Python/bytecodes.c",
                "bytecodes",
                _SourceMutation(
                    "call-change-frame-argument-count",
                    "adversarial",
                    "frame-transfer",
                    "",
                    "replicate(5) pure op(_INIT_CALL_PY_EXACT_ARGS",
                    "op(_PUSH_FRAME",
                    "oparg + has_self",
                    "oparg",
                    1,
                ),
            ),
            (
                "call-change-recursion-decrement",
                "adversarial",
                "frame-effect",
                "decrement the recursion budget by two when pushing the frame",
                "Python/bytecodes.c",
                "bytecodes",
                _SourceMutation(
                    "call-change-recursion-decrement",
                    "adversarial",
                    "frame-effect",
                    "",
                    "op(_PUSH_FRAME",
                    "macro(CALL_BOUND_METHOD_EXACT_ARGS)",
                    "tstate->py_recursion_remaining--;",
                    "tstate->py_recursion_remaining -= 2;",
                    1,
                ),
            ),
            (
                "call-change-function-version-clear",
                "adversarial",
                "invalidation",
                "reset a mutated function to an unallocated rather than cleared version",
                "Objects/funcobject.c",
                "funcobject",
                _SourceMutation(
                    "call-change-function-version-clear",
                    "adversarial",
                    "invalidation",
                    "",
                    "static void\nfunc_clear_version(",
                    "// Called when any of the critical function attributes",
                    "func->func_version = FUNC_VERSION_CLEARED;",
                    "func->func_version = FUNC_VERSION_UNSET;",
                    1,
                ),
            ),
        )
        call_original_sources = {
            "bytecodes": source,
            "specialize": (
                cpython_root / "Python" / "specialize.c"
            ).read_text(),
            "funcobject": (
                cpython_root / "Objects" / "funcobject.c"
            ).read_text(),
        }
        call_override_paths = {
            "bytecodes": Path(temporary) / "CALL" / "Python" / "bytecodes.c",
            "specialize": Path(temporary) / "CALL" / "Python" / "specialize.c",
            "funcobject": Path(temporary) / "CALL" / "Objects" / "funcobject.c",
        }
        for (
            mutation_id,
            expectation,
            mutation_kind,
            description,
            source_file,
            source_kind,
            mutation,
        ) in call_mutations:
            changed, replacements = _mutate(
                call_original_sources[source_kind], mutation
            )
            changed_bytes = changed.encode("utf-8")
            override = call_override_paths[source_kind]
            override.parent.mkdir(parents=True, exist_ok=True)
            override.write_bytes(changed_bytes)
            extraction_status = "ok"
            try:
                bytecodes_override = (
                    override if source_kind == "bytecodes" else None
                )
                specialize_override = (
                    override if source_kind == "specialize" else None
                )
                function_override = (
                    override if source_kind == "funcobject" else None
                )
                session = (
                    original_session
                    if bytecodes_override is None
                    else analyze_cpython_source_file(
                        cpython_root, bytecodes_override
                    )
                )
                rule = extract_from_session(session, "CALL_PY_EXACT_ARGS")
                report = build_python_frame_call_construction_report(
                    cpython_root,
                    bytecodes_source=bytecodes_override,
                    specialize_source=specialize_override,
                    function_source=function_override,
                )
                evidence = call_frame_construction_evidence(rule, report)
                nsir = normalize_rule(rule, construction_evidence=evidence)
                admission = _admission(rule, construction=evidence)
                fingerprint = nsir.fingerprint()
                semantic_shape = _semantic_shape_fingerprint(nsir)
            except (ExtractionError, RuntimeError, SyntaxError, ValueError) as error:
                extraction_status = "failed"
                admission = {
                    "admitted": False,
                    "match_status": "not-run",
                    "proof_status": "not-run",
                    "trust_status": "not-applicable",
                    "template_id": None,
                    "diagnostics": [str(error)],
                }
                fingerprint = None
                semantic_shape = None
            same_nsir = semantic_shape == call_semantic_shape
            accepted_outcome = (
                bool(admission["admitted"]) and same_nsir
                if expectation == "semantic-preserving"
                else not bool(admission["admitted"])
            )
            cases.append(
                {
                    "mutation_id": mutation_id,
                    "expectation": expectation,
                    "mutation_kind": mutation_kind,
                    "description": description,
                    "family": "CALL",
                    "opcode": "CALL_PY_EXACT_ARGS",
                    "source_file": source_file,
                    "replacement_count": replacements,
                    "mutated_source_sha256": _sha256_bytes(changed_bytes),
                    "extraction_status": extraction_status,
                    "original_nsir_fingerprint": call_nsir.fingerprint(),
                    "mutated_nsir_fingerprint": fingerprint,
                    "same_nsir": same_nsir,
                    "admission": admission,
                    "expected_outcome_observed": accepted_outcome,
                }
            )

    preserving = [case for case in cases if case["expectation"] == "semantic-preserving"]
    adversarial = [case for case in cases if case["expectation"] == "adversarial"]
    report: dict[str, object] = {
        "schema_version": SOURCE_MUTATION_EVALUATION_SCHEMA_VERSION,
        "evaluation_id": "",
        "source_version": original_session.cpython_version,
        "source_commit": original_session.commit,
        "source_file": "Python/bytecodes.c",
        "source_sha256": _sha256_bytes(source_bytes),
        "source_files": {
            relative: _sha256_bytes((cpython_root / relative).read_bytes())
            for relative in (
                "Python/bytecodes.c",
                "Python/specialize.c",
                "Objects/typeobject.c",
                "Objects/funcobject.c",
            )
        },
        "mutation_model": dict(_MUTATION_MODEL),
        "controls": {
            "BINARY_OP_ADD_INT": control,
            "LOAD_ATTR_WITH_HINT": load_attr_control,
            "CALL_PY_EXACT_ARGS": call_control,
        },
        "transition_controls": {
            "CALL_KW_BOUND_METHOD": call_kw_control,
        },
        "case_count": len(cases),
        "metrics": {
            "semantic_preserving_cases": len(preserving),
            "semantic_preserving_false_rejections": sum(
                not bool(case["expected_outcome_observed"]) for case in preserving
            ),
            "adversarial_cases": len(adversarial),
            "adversarial_false_acceptances": sum(
                not bool(case["expected_outcome_observed"]) for case in adversarial
            ),
            "safety_repair_cases": sum(
                case["expectation"] == "safety-repair" for case in cases
            ),
            "safety_repair_false_rejections": sum(
                case["expectation"] == "safety-repair"
                and not bool(case["expected_outcome_observed"])
                for case in cases
            ),
        },
        "cases": cases,
    }
    validate_source_mutation_evaluation(report)
    report["evaluation_id"] = _identity(report)
    return report


def validate_source_mutation_evaluation(report: dict[str, object]) -> None:
    if report.get("schema_version") != SOURCE_MUTATION_EVALUATION_SCHEMA_VERSION:
        raise SourceMutationEvaluationError("unsupported source-mutation schema")
    source_files = report.get("source_files")
    expected_source_files = {
        "Python/bytecodes.c",
        "Python/specialize.c",
        "Objects/typeobject.c",
        "Objects/funcobject.c",
    }
    if not isinstance(source_files, dict) or set(source_files) != expected_source_files:
        raise SourceMutationEvaluationError("source-mutation source ledger changed")
    if any(
        not isinstance(digest, str)
        or len(digest) != 64
        or any(character not in "0123456789abcdef" for character in digest)
        for digest in source_files.values()
    ):
        raise SourceMutationEvaluationError("source-mutation source hash is malformed")
    if report.get("source_sha256") != source_files["Python/bytecodes.c"]:
        raise SourceMutationEvaluationError("source-mutation primary source hash changed")
    if report.get("mutation_model") != _MUTATION_MODEL:
        raise SourceMutationEvaluationError("source-mutation model changed")
    cases = report.get("cases")
    if not isinstance(cases, list) or report.get("case_count") != len(cases):
        raise SourceMutationEvaluationError("source-mutation case count mismatch")
    if not cases or any(not isinstance(case, dict) for case in cases):
        raise SourceMutationEvaluationError("source-mutation cases are missing")
    typed_cases = [case for case in cases if isinstance(case, dict)]
    mutation_ids = [case.get("mutation_id") for case in typed_cases]
    if any(not isinstance(value, str) or not value for value in mutation_ids):
        raise SourceMutationEvaluationError("source-mutation case identity is missing")
    if len(set(mutation_ids)) != len(mutation_ids):
        raise SourceMutationEvaluationError("source-mutation case identity is duplicated")
    expected_case_metadata = {
        mutation_id: (expectation, mutation_kind, family)
        for mutation_id, expectation, mutation_kind, family
        in _EXPECTED_MUTATION_CASES
    }
    if tuple(mutation_ids) != tuple(expected_case_metadata):
        raise SourceMutationEvaluationError("source-mutation corpus changed")
    controls = report.get("controls")
    expected_controls = {
        "BINARY_OP_ADD_INT",
        "LOAD_ATTR_WITH_HINT",
        "CALL_PY_EXACT_ARGS",
    }
    if not isinstance(controls, dict) or set(controls) != expected_controls:
        raise SourceMutationEvaluationError("source-mutation controls changed")
    if any(
        not isinstance(control, dict) or control.get("admitted") is not True
        for control in controls.values()
    ):
        raise SourceMutationEvaluationError("source-mutation control is not admitted")
    transition_controls = report.get("transition_controls")
    if (
        not isinstance(transition_controls, dict)
        or set(transition_controls) != {"CALL_KW_BOUND_METHOD"}
    ):
        raise SourceMutationEvaluationError(
            "source-mutation transition controls changed"
        )
    call_kw_control = transition_controls["CALL_KW_BOUND_METHOD"]
    if (
        not isinstance(call_kw_control, dict)
        or call_kw_control.get("admitted") is not False
        or call_kw_control.get("proof_status")
        != "open-obligation"
        or call_kw_control.get("template_id")
        != "call.frame-entry-missing-recursion-guard.v1"
    ):
        raise SourceMutationEvaluationError(
            "source-mutation negative transition control changed"
        )
    preserving: list[dict[str, object]] = []
    adversarial: list[dict[str, object]] = []
    safety_repairs: list[dict[str, object]] = []
    for case in typed_cases:
        expected_metadata = expected_case_metadata[case["mutation_id"]]
        if (
            case.get("expectation"),
            case.get("mutation_kind"),
            case.get("family"),
        ) != expected_metadata:
            raise SourceMutationEvaluationError(
                "source-mutation case metadata changed"
            )
        expectation = case.get("expectation")
        admission = case.get("admission")
        if not isinstance(admission, dict) or not isinstance(
            admission.get("admitted"), bool
        ):
            raise SourceMutationEvaluationError("source-mutation admission is malformed")
        if expectation == "semantic-preserving":
            preserving.append(case)
            observed = (
                case.get("extraction_status") == "ok"
                and case.get("same_nsir") is True
                and admission["admitted"] is True
            )
        elif expectation == "adversarial":
            adversarial.append(case)
            observed = admission["admitted"] is False
        elif expectation == "safety-repair":
            safety_repairs.append(case)
            observed = (
                case.get("extraction_status") == "ok"
                and admission["admitted"] is True
                and admission.get("template_id")
                == "call.keyword-python-frame-entry.v1"
                and case.get("mutated_construction_variant")
                == "keyword-bound-python"
            )
        else:
            raise SourceMutationEvaluationError(
                "source-mutation expectation is unsupported"
            )
        if case.get("expected_outcome_observed") is not observed:
            raise SourceMutationEvaluationError(
                "source-mutation observed outcome is inconsistent"
            )
        if not observed:
            raise SourceMutationEvaluationError(
                "source-mutation suite has a false acceptance/rejection: "
                f"{case.get('mutation_id')}"
            )
    metrics = report.get("metrics")
    if not isinstance(metrics, dict):
        raise SourceMutationEvaluationError("source-mutation metrics are missing")
    expected_metrics = {
        "semantic_preserving_cases": len(preserving),
        "semantic_preserving_false_rejections": sum(
            not bool(case["expected_outcome_observed"]) for case in preserving
        ),
        "adversarial_cases": len(adversarial),
        "adversarial_false_acceptances": sum(
            not bool(case["expected_outcome_observed"]) for case in adversarial
        ),
        "safety_repair_cases": len(safety_repairs),
        "safety_repair_false_rejections": sum(
            not bool(case["expected_outcome_observed"])
            for case in safety_repairs
        ),
    }
    if metrics != expected_metrics:
        raise SourceMutationEvaluationError("source-mutation metrics are inconsistent")
    evaluation_id = report.get("evaluation_id")
    if evaluation_id and evaluation_id != _identity(report):
        raise SourceMutationEvaluationError("source-mutation identity mismatch")
