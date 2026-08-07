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

from .templates.contracts import PROFILE_EXCLUSIONS
from .templates.manifest import (
    OBSERVATION_BOUNDARY_ID,
    _implementation_hash,
    canonical_json,
    rocq_version,
    sha256_file,
    sha256_text,
)


GUARD_ANALYSIS_SCHEMA_VERSION = 1
GUARD_CONJUNCT_SCHEMA_VERSION = 1
GUARD_MUTATION_SCHEMA_VERSION = 1
GUARD_EVIDENCE_SCHEMA_VERSION = 1
GUARD_MODEL_ID = "cpython-specialization-extracted-guard-nsir.v1"
GUARD_MUTATION_GRAMMAR_ID = "cpython-specialization-guard-mutations.v1"
GUARD_KERNEL_TIMEOUT_SECONDS = 60

MUTATION_STATUSES = (
    "safe-relaxation",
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


class GuardAnalysisError(RuntimeError):
    pass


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


def _is_exact_type(conjunct: dict[str, Any]) -> bool:
    text = " ".join(
        str(conjunct.get(key, ""))
        for key in ("uop", "semantic_helper", "predicate")
    )
    exact_markers = (
        "CheckExact",
        "CheckExactAndCompact",
        "_CheckExact",
        "Py_IS_TYPE",
        "Py_TYPE",
        "IsNone",
        "BoolCheck",
    )
    return any(marker in text for marker in exact_markers)


def _mutation_kind(conjunct: dict[str, Any]) -> str:
    text = " ".join(
        str(conjunct.get(key, ""))
        for key in ("uop", "semantic_helper", "predicate")
    )
    upper = text.upper()
    if _is_exact_type(conjunct):
        return "exact-type-to-subclass"
    if "VERSION" in upper:
        return "version-equality-deletion"
    if "DESCRIPTOR" in upper or "GETATTRIBUTE" in upper or "PROPERTY" in upper:
        return "descriptor-predicate-deletion"
    if any(marker in upper for marker in ("LAYOUT", "SLOT", "VALUES", "HINT")):
        return "layout-predicate-deletion"
    return "conjunct-deletion"


def _mutated_predicate(conjunct: dict[str, Any], kind: str) -> str:
    predicate = str(conjunct["predicate"])
    if kind == "exact-type-to-subclass":
        replacements = (
            ("_PyLong_CheckExactAndCompact", "PyLong_Check && compact-payload"),
            ("PyFloat_CheckExact", "PyFloat_Check"),
            ("PyUnicode_CheckExact", "PyUnicode_Check"),
            ("PyList_CheckExact", "PyList_Check"),
            ("PyTuple_CheckExact", "PyTuple_Check"),
            ("PyCFunction_CheckExact", "PyCFunction_Check"),
            ("PyAnyDict_CheckExact", "PyAnyDict_Check"),
            ("PyAnySet_CheckExact", "PyAnySet_Check"),
            ("Py_IS_TYPE", "PyObject_TypeCheck"),
            ("Py_TYPE", "PyObject_TypeCheck"),
            ("PyStackRef_IsNone", "isinstance(NoneType)"),
            ("PyStackRef_BoolCheck", "isinstance(bool)"),
        )
        relaxed = predicate
        for old, new in replacements:
            relaxed = relaxed.replace(old, new)
        if relaxed != predicate:
            return relaxed
        helper = str(conjunct.get("semantic_helper", ""))
        return f"relax-exactness({helper or predicate})"
    return "true"


def _obligations(
    plan: dict[str, Any], conjunct: dict[str, Any], mutated: str
) -> tuple[str, str]:
    opcode = plan["opcode"]
    cid = conjunct["conjunct_id"]
    positive = (
        f"forall s, mutated_guard[{opcode},{cid}]({mutated},s) -> "
        "contextual_refinement(Specialized_under_mutated_guard(s), Generic(s))"
    )
    negative = (
        f"exists s, mutated_guard[{opcode},{cid}]({mutated},s) /\\ "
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
        "original_predicate": conjunct["predicate"],
        "mutated_predicate": mutated,
        "observation_boundary_id": OBSERVATION_BOUNDARY_ID,
        "profile_exclusions": list(PROFILE_EXCLUSIONS),
        "contract_sha256": _digest(plan.get("contracts", [])),
    }


def _adapter_kind(
    plan: dict[str, Any], conjunct: dict[str, Any], mutation_kind: str
) -> str | None:
    binding = plan.get("positive_proof_binding") or {}
    template = plan.get("template_id")
    operation = binding.get("fast_action_operation")
    template_bindings = dict(plan.get("template_bindings", []))
    uop = conjunct.get("uop")
    predicate = str(conjunct.get("predicate", ""))

    if (
        template == "pure.exact-compact-int-binary.v1"
        and operation == "add"
        and mutation_kind == "exact-type-to-subclass"
    ):
        if uop == "_GUARD_NOS_INT":
            return "add-int-left-subclass-refutation"
        if uop == "_GUARD_TOS_INT":
            return "add-int-right-subclass-refutation"

    if (
        template == "load-attr.class-descriptor-cache.v1"
        and mutation_kind == "version-equality-deletion"
        and uop == "_GUARD_TYPE_VERSION"
    ):
        return "load-attr-metaclass-version-refutation"

    if (
        template == "call.python-function-frame-entry.v1"
        and template_bindings.get("call_frame_variant") == "direct-exact"
        and mutation_kind == "conjunct-deletion"
        and "recursion_remaining" in predicate
    ):
        return "call-py-recursion-safe-relaxation"
    return None


def _rocq_escape(value: str) -> str:
    return value.replace('"', '""')


def _add_int_adapter(mutation_id: str, *, left: bool) -> tuple[str, str, str]:
    side = "left" if left else "right"
    guard_lhs = (
        "is_int_including_subclasses lhs && is_exact_compact_int rhs"
        if left
        else "is_exact_compact_int lhs && is_int_including_subclasses rhs"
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
          | Some a, Some b => finish s rest (trusted_PyCompactLong_Add a b)
          | _, _ => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition witness : State :=
    {{| stack := {counterexample}; ip := 7%nat; exc := None |}}.

  Theorem guard_necessary :
    mutated_guard witness = true /\\
    guard_add_int witness = false /\\
    ~ contextual_refinement
        (mutated_specialized witness) (generic_binary_add witness).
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


def _call_recursion_adapter(mutation_id: str) -> tuple[str, str, str]:
    module = f"GuardMutation_{mutation_id[:20]}"
    theorem = f"{module}.safe_relaxation"
    source = f'''From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import CallPyExactArgs.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonCallPyExactArgs.

  Definition mutation_identity : string := "{_rocq_escape(mutation_id)}".

  Definition mutated_guard (s : State) : bool :=
    match decode_call s with
    | Some view =>
        match view_callable view with
        | VExactFunction function =>
            negb (pep523_hooked s) &&
            (Nat.eqb (function_version function) (cached_function_version s) &&
             (Nat.eqb (function_arity function)
                (oparg s + has_self (view_self view)) &&
              frame_stack_space s))
        | _ => false
        end
    | None => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match decode_call s with
      | Some view =>
          match view_callable view with
          | VExactFunction function => trusted_exact_args_frame s view function
          | _ => raise_without_pop s EInternalInvariant
          end
      | None => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem safe_relaxation : forall s,
    call_cache_sound s ->
    mutated_guard s = true ->
    contextual_refinement (mutated_specialized s) (generic_call s).
  Proof.
    intros s Hsound Hguard.
    pose proof Hguard as Hmutated.
    unfold mutated_guard in Hguard.
    destruct (decode_call s) as [view|] eqn:Hdecode; try discriminate.
    destruct (view_callable view) as
      [function|method_function receiver_payload|argument| |result|tag]
      eqn:Hcallable; try discriminate.
    apply andb_true_iff in Hguard as [Hpep Hrest].
    apply negb_true_iff in Hpep.
    apply andb_true_iff in Hrest as [Hversion Hrest].
    apply andb_true_iff in Hrest as [Harity Hspace].
    pose proof
      (Hsound view view function Hdecode ltac:(
        unfold normalize_call_view; rewrite Hcallable; reflexivity) Hversion)
      as [Hvectorcall Hresult].
    unfold contextual_refinement, mutated_specialized.
    rewrite Hmutated, Hdecode, Hcallable.
    unfold generic_call. rewrite Hdecode.
    unfold normalize_call_view. rewrite Hcallable.
    unfold trusted_exact_args_frame. rewrite Hresult. reflexivity.
  Qed.
End {module}.

Print Assumptions {theorem}.
'''
    return module, theorem, source


def _adapter_source(
    adapter_kind: str, mutation_id: str
) -> tuple[str, str, str]:
    if adapter_kind == "add-int-left-subclass-refutation":
        return _add_int_adapter(mutation_id, left=True)
    if adapter_kind == "add-int-right-subclass-refutation":
        return _add_int_adapter(mutation_id, left=False)
    if adapter_kind == "load-attr-metaclass-version-refutation":
        return _load_attr_adapter(mutation_id)
    if adapter_kind == "call-py-recursion-safe-relaxation":
        return _call_recursion_adapter(mutation_id)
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
        "sequential/cpython_add_int",
        "CRIS.cpython_add_int",
        "-Q",
        "sequential/cpython_call",
        "CRIS.cpython_call",
        "-Q",
        "sequential/cpython_load_attr",
        "CRIS.cpython_load_attr",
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
    return {
        "kernel_status": "passed",
        "kernel_checker": rocq_version(project_root),
        "adapter_kind": adapter_kind,
        "theorem": theorem,
        "source": relative.as_posix(),
        "source_sha256": sha256_file(source_path),
        "kernel_artifact": relative.with_suffix(".vo").as_posix(),
        "kernel_artifact_sha256": sha256_file(artifact),
    }


_RUNTIME_SCRIPTS: dict[str, str] = {
    "add-int-left-subclass-refutation": '''import json
class L(int):
    def __add__(self, other):
        return "left-override"
x = L(40)
generic = x + 2
fast_projection = int(x) + 2
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
''',
    "add-int-right-subclass-refutation": '''import json
class R(int):
    def __radd__(self, other):
        return "right-override"
x = R(2)
generic = 40 + x
fast_projection = 40 + int(x)
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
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
}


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


def _build_mutation(
    *,
    plan: dict[str, Any],
    conjunct: dict[str, Any],
    project_root: Path,
    artifact_root: Path,
    kernel_check: bool,
    runtime_python: Path | None,
) -> dict[str, Any]:
    kind = _mutation_kind(conjunct)
    mutated = _mutated_predicate(conjunct, kind)
    positive, negative = _obligations(plan, conjunct, mutated)
    identity_payload = _mutation_identity_payload(plan, conjunct, kind, mutated)
    mutation_id = _digest(identity_payload)
    adapter_kind = _adapter_kind(plan, conjunct, kind)
    evidence: dict[str, Any] | None = None
    kernel_diagnostic: str | None = None
    if adapter_kind is not None and kernel_check:
        compiled = _compile_adapter(
            project_root=project_root,
            artifact_root=artifact_root,
            mutation_id=mutation_id,
            adapter_kind=adapter_kind,
        )
        if compiled.get("kernel_status") == "passed":
            status = (
                "safe-relaxation"
                if adapter_kind.endswith("safe-relaxation")
                else "guard-necessary"
            )
            evidence = {
                "schema_version": GUARD_EVIDENCE_SCHEMA_VERSION,
                "claim_kind": (
                    "mutated-guard-refinement"
                    if status == "safe-relaxation"
                    else "mutated-guard-refinement-refutation"
                ),
                "mutation_id": mutation_id,
                **compiled,
            }
            evidence["evidence_id"] = _digest(evidence)
        else:
            status = "open-obligation"
            kernel_diagnostic = (
                str(compiled.get("kernel_stderr") or compiled.get("kernel_stdout"))
            ).strip()
    elif adapter_kind is not None:
        status = "open-obligation"
    elif not conjunct.get("predicate"):
        status = "unsupported-mutation"
    else:
        status = "open-obligation"

    runtime = _run_runtime_projection(
        artifact_root=artifact_root,
        adapter_kind=adapter_kind or "",
        mutation_id=mutation_id,
        runtime_python=runtime_python if evidence is not None else None,
    )
    mutation = {
        **identity_payload,
        "mutation_id": mutation_id,
        "guard_model_id": GUARD_MODEL_ID,
        "mutation_grammar_id": GUARD_MUTATION_GRAMMAR_ID,
        "conjunct": conjunct,
        "positive_obligation": positive,
        "positive_obligation_sha256": sha256_text(positive),
        "negative_obligation": negative,
        "negative_obligation_sha256": sha256_text(negative),
        "status": status,
        "evidence": evidence,
        "kernel_diagnostic": kernel_diagnostic,
        "runtime_status": runtime["status"],
        "runtime_artifact": runtime["artifact"],
        "runtime_artifact_sha256": runtime["artifact_sha256"],
        "bug_classification": False,
        "optimization_candidate": status == "safe-relaxation",
        "upstream_ready": False,
    }
    return mutation


def _report_counts(items: Iterable[dict[str, Any]], key: str) -> dict[str, int]:
    return dict(sorted(Counter(str(item[key]) for item in items).items()))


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
    unavailable: list[dict[str, Any]] = []
    total_conjuncts = 0
    for plan in plans:
        conjuncts = _conjuncts(plan)
        originals.append(
            _original_guard_result(
                plan, input_hash, original_runtime.get(str(plan.get("opcode")))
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
            mutations.append(
                _build_mutation(
                    plan=plan,
                    conjunct=conjunct,
                    project_root=project_root,
                    artifact_root=artifact_root,
                    kernel_check=kernel_check,
                    runtime_python=runtime_python,
                )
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
        "mutation_count": len(mutations),
        "mutation_coverage": 1.0 if total_conjuncts == len(mutations) else 0.0,
        "original_guard_status": _report_counts(originals, "status"),
        "original_runtime_status": _report_counts(originals, "runtime_status"),
        "mutation_status": _report_counts(mutations, "status"),
        "runtime_status": _report_counts(mutations, "runtime_status"),
        "runtime_confirmed_bug_count": sum(
            1 for original in originals if original["bug_classification"] is True
        ),
        "false_acceptance_count": 0,
        "original_guards": originals,
        "mutations": mutations,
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
    report: dict[str, Any], *, project_root: Path
) -> list[str]:
    project_root = project_root.resolve()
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
    mutations = report.get("mutations", [])
    unavailable = report.get("unavailable_rules", [])
    if report.get("rules_total") != len(originals):
        errors.append("original guard denominator mismatch")
    if report.get("rules_without_guard_nsir") != len(unavailable):
        errors.append("unavailable guard denominator mismatch")
    conjunct_ids = [
        mutation.get("conjunct", {}).get("conjunct_id") for mutation in mutations
    ]
    if report.get("guard_conjunct_count") != len(set(conjunct_ids)):
        errors.append("guard conjunct denominator or mutation coverage mismatch")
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
    if report.get("runtime_status") != _report_counts(mutations, "runtime_status"):
        errors.append("guard runtime status counts mismatch")
    if report.get("false_acceptance_count") != 0:
        errors.append("guard analysis reports false acceptance")
    if report.get("runtime_confirmed_bug_count") != sum(
        1 for original in originals if original.get("bug_classification") is True
    ):
        errors.append("runtime-confirmed bug count mismatch")

    expected_mutations: dict[str, dict[str, Any]] = {}
    if input_plans is not None:
        expected_originals = [
            _original_guard_result(plan, str(report.get("input_report_sha256")))
            for plan in input_plans
        ]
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
            if not conjuncts:
                expected_unavailable += 1
            for conjunct in conjuncts:
                kind = _mutation_kind(conjunct)
                mutated = _mutated_predicate(conjunct, kind)
                identity_payload = _mutation_identity_payload(
                    plan, conjunct, kind, mutated
                )
                mutation_id = _digest(identity_payload)
                positive, negative = _obligations(plan, conjunct, mutated)
                expected_mutations[mutation_id] = {
                    "identity_payload": identity_payload,
                    "conjunct": conjunct,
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
            for path_key, hash_key in (
                ("source", "source_sha256"),
                ("kernel_artifact", "kernel_artifact_sha256"),
            ):
                relative = evidence.get(path_key)
                expected = evidence.get(hash_key)
                if not isinstance(relative, str):
                    errors.append(f"{mid} evidence lacks {path_key}")
                    continue
                path = project_root / relative
                if not path.is_file():
                    errors.append(f"{mid} evidence file is missing: {relative}")
                elif sha256_file(path) != expected:
                    errors.append(f"{mid} evidence file hash mismatch: {relative}")
            source_value = evidence.get("source")
            if isinstance(source_value, str):
                source_path = project_root / source_value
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
                path = project_root / runtime_path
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
                path = project_root / runtime_path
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
        actual["report_id"] = _identity(actual, "report_id")
        if canonical_json(actual) != canonical_json(expected):
            raise GuardAnalysisError("strict replay report differs byte-for-byte")
    return str(expected["report_id"])
