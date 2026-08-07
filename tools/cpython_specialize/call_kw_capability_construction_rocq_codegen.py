from __future__ import annotations

from .call_kw_capability_construction import (
    CALL_KW_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
    BoundMethodCallKwConstructionReport,
    NonPythonCallKwConstructionReport,
    PythonFrameCallKwConstructionReport,
)


class CallKwCapabilityCodegenError(ValueError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _header(report: object, module: str) -> str:
    schema = getattr(report, "schema_version")
    if schema != CALL_KW_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION:
        raise CallKwCapabilityCodegenError(
            f"CALL_KW capability construction schema changed: {schema}"
        )
    version = getattr(report, "cpython_version")
    commit = getattr(report, "commit")
    return f'''(** Generated from one source-isolated CPython CALL_KW
    capability in {version} ({commit}).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallKw.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonCallKw.
  Definition source_version : string := {_rocq_string(version)}.
  Definition source_commit : string := {_rocq_string(commit)}.
'''


def generate_python_frame_call_kw_construction_rocq(
    report: PythonFrameCallKwConstructionReport,
) -> str:
    if (
        report.execution.variant_id not in {
            "keyword-python",
            "keyword-python-implicit-stack",
        }
        or not report.execution.has_recursion_guard
        or report.verification_result.target != report.execution.target
        or report.verification_result.status != "proved"
        or len(report.remaining_trusted_contracts) != 3
    ):
        raise CallKwCapabilityCodegenError(
            "CALL_KW Python-frame classification changed"
        )
    module = "CallKwPythonFrameConstructionExtracted"
    return _header(report, module) + r'''
  Record PyInstalledInput : Type := {
    py_installed_state : KwState;
    py_installed_cache_sound : kw_cache_sound py_installed_state;
  }.

  Theorem source_call_kw_py_refinement :
    forall input,
      guard_call_kw_py (py_installed_state input) = true ->
      contextual_refinement
        (specialized_call_kw_py (py_installed_state input))
        (generic_call_kw (py_installed_state input)).
  Proof.
    intros input Hguard. apply call_kw_py_refinement.
    - exact (py_installed_cache_sound input).
    - exact Hguard.
  Qed.

  Theorem source_call_kw_py_deopt_preservation :
    forall input,
      guard_call_kw_py (py_installed_state input) = false ->
      contextual_refinement
        (generic_call_kw (deopt_kw (py_installed_state input)))
        (generic_call_kw (py_installed_state input)).
  Proof. intros. apply call_kw_py_deopt_preservation. assumption. Qed.
End CallKwPythonFrameConstructionExtracted.

Print Assumptions
  CallKwPythonFrameConstructionExtracted.source_call_kw_py_refinement.
'''


def generate_bound_method_call_kw_construction_rocq(
    report: BoundMethodCallKwConstructionReport,
) -> str:
    if (
        report.verification_result.target != report.execution.target
        or len(report.remaining_trusted_contracts) != 3
    ):
        raise CallKwCapabilityCodegenError(
            "CALL_KW bound-method classification changed"
        )
    module = "CallKwBoundMethodConstructionExtracted"
    if (
        report.execution.variant_id in {
            "keyword-bound-python",
            "keyword-bound-python-implicit-stack",
        }
        and report.execution.has_recursion_guard
        and report.verification_result.status == "proved"
        and report.verification_result.missing_source_guard is None
    ):
        return _header(report, module) + r'''
  Record BoundPyInstalledInput : Type := {
    bound_py_installed_state : KwState;
    bound_py_installed_cache_sound :
      kw_cache_sound bound_py_installed_state;
  }.

  Theorem source_call_kw_bound_method_refinement :
    forall input,
      guard_call_kw_bound_method_guarded
        (bound_py_installed_state input) = true ->
      contextual_refinement
        (specialized_call_kw_bound_method
          (bound_py_installed_state input))
        (generic_call_kw (bound_py_installed_state input)).
  Proof.
    intros input Hguard. apply call_kw_bound_method_guarded_refinement.
    - exact (bound_py_installed_cache_sound input).
    - exact Hguard.
  Qed.

  Theorem source_call_kw_bound_method_deopt_preservation :
    forall input,
      guard_call_kw_bound_method_guarded
        (bound_py_installed_state input) = false ->
      contextual_refinement
        (generic_call_kw (deopt_kw (bound_py_installed_state input)))
        (generic_call_kw (bound_py_installed_state input)).
  Proof.
    intros. apply call_kw_bound_method_guarded_deopt_preservation. assumption.
  Qed.
End CallKwBoundMethodConstructionExtracted.

Print Assumptions
  CallKwBoundMethodConstructionExtracted.source_call_kw_bound_method_refinement.
'''
    if not (
        report.execution.variant_id in {
            "keyword-bound-method",
            "keyword-bound-method-implicit-stack",
        }
        and not report.execution.has_recursion_guard
        and report.verification_result.status == "refuted"
        and report.verification_result.missing_source_guard
        == "_CHECK_RECURSION_REMAINING"
    ):
        raise CallKwCapabilityCodegenError(
            "CALL_KW bound-method classification changed"
        )
    return _header(report, module) + r'''
  (** Emitted only after checking the generic recursion entry, the unchecked
      [_PUSH_FRAME], and the absence of the recursion guard in this rule. *)
  Theorem source_call_kw_bound_method_refinement_refuted :
    guard_call_kw_bound_method bound_method_recursion_counterexample = true /\
    ~ contextual_refinement
        (specialized_call_kw_bound_method
          bound_method_recursion_counterexample)
        (generic_call_kw bound_method_recursion_counterexample).
  Proof.
    split.
    - exact bound_method_extracted_guard_allows_recursion_counterexample.
    - exact
        call_kw_bound_method_extracted_guard_not_sufficient_for_refinement.
  Qed.
End CallKwBoundMethodConstructionExtracted.

Print Assumptions
  CallKwBoundMethodConstructionExtracted.source_call_kw_bound_method_refinement_refuted.
'''


def generate_non_python_call_kw_construction_rocq(
    report: NonPythonCallKwConstructionReport,
) -> str:
    if (
        report.execution.variant_id not in {
            "keyword-non-python",
            "keyword-non-python-consuming",
        }
        or report.execution.has_recursion_guard
        or report.verification_result.target != report.execution.target
        or report.verification_result.status != "proved"
        or len(report.remaining_trusted_contracts) != 3
    ):
        raise CallKwCapabilityCodegenError(
            "CALL_KW non-Python classification changed"
        )
    module = "CallKwNonPythonConstructionExtracted"
    return _header(report, module) + r'''
  Record NonPyInstalledInput : Type := {
    non_py_installed_state : KwState;
    non_py_installed_vectorcall_contract :
      kw_external_vectorcall_contract non_py_installed_state;
  }.

  Theorem source_call_kw_non_py_refinement :
    forall input,
      guard_call_kw_non_py (non_py_installed_state input) = true ->
      contextual_refinement
        (specialized_call_kw_non_py (non_py_installed_state input))
        (generic_call_kw (non_py_installed_state input)).
  Proof.
    intros input Hguard. apply call_kw_non_py_refinement.
    - exact (non_py_installed_vectorcall_contract input).
    - exact Hguard.
  Qed.

  Theorem source_call_kw_non_py_deopt_preservation :
    forall input,
      guard_call_kw_non_py (non_py_installed_state input) = false ->
      contextual_refinement
        (generic_call_kw (deopt_kw (non_py_installed_state input)))
        (generic_call_kw (non_py_installed_state input)).
  Proof. intros. apply call_kw_non_py_deopt_preservation. assumption. Qed.
End CallKwNonPythonConstructionExtracted.

Print Assumptions
  CallKwNonPythonConstructionExtracted.source_call_kw_non_py_refinement.
'''


def generate_call_kw_capability_compatibility_rocq(
    bound_report: BoundMethodCallKwConstructionReport | None = None,
) -> str:
    """Render the legacy facade without making it a rule-local dependency."""

    bound_alias = (
        r'''
  Definition BoundPyInstalledInput :=
    CallKwBoundMethodConstructionExtracted.BoundPyInstalledInput.
  Definition bound_py_installed_state :=
    CallKwBoundMethodConstructionExtracted.bound_py_installed_state.
  Definition bound_py_installed_cache_sound :=
    CallKwBoundMethodConstructionExtracted.bound_py_installed_cache_sound.
  Definition source_call_kw_bound_method_refinement :=
    CallKwBoundMethodConstructionExtracted.source_call_kw_bound_method_refinement.
  Definition source_call_kw_bound_method_deopt_preservation :=
    CallKwBoundMethodConstructionExtracted.source_call_kw_bound_method_deopt_preservation.
'''
        if bound_report is not None
        and bound_report.verification_result.status == "proved"
        else r'''
  Definition source_call_kw_bound_method_refinement_refuted :=
    CallKwBoundMethodConstructionExtracted.source_call_kw_bound_method_refinement_refuted.
'''
    )
    return r'''(** Compatibility facade over three independently generated
    CALL_KW construction capabilities.  New rule-local certificates import
    exactly one capability module. *)
From CRIS.cpython_call.generated Require Import
  CallKwPythonFrameConstructionExtracted
  CallKwBoundMethodConstructionExtracted
  CallKwNonPythonConstructionExtracted.

Module CallKwConstructionExtracted.
  Definition source_version :=
    CallKwPythonFrameConstructionExtracted.source_version.
  Definition source_commit :=
    CallKwPythonFrameConstructionExtracted.source_commit.

  Definition PyInstalledInput :=
    CallKwPythonFrameConstructionExtracted.PyInstalledInput.
  Definition py_installed_state :=
    CallKwPythonFrameConstructionExtracted.py_installed_state.
  Definition py_installed_cache_sound :=
    CallKwPythonFrameConstructionExtracted.py_installed_cache_sound.
  Definition source_call_kw_py_refinement :=
    CallKwPythonFrameConstructionExtracted.source_call_kw_py_refinement.
  Definition source_call_kw_py_deopt_preservation :=
    CallKwPythonFrameConstructionExtracted.source_call_kw_py_deopt_preservation.

  Definition NonPyInstalledInput :=
    CallKwNonPythonConstructionExtracted.NonPyInstalledInput.
  Definition non_py_installed_state :=
    CallKwNonPythonConstructionExtracted.non_py_installed_state.
  Definition non_py_installed_vectorcall_contract :=
    CallKwNonPythonConstructionExtracted.non_py_installed_vectorcall_contract.
  Definition source_call_kw_non_py_refinement :=
    CallKwNonPythonConstructionExtracted.source_call_kw_non_py_refinement.
  Definition source_call_kw_non_py_deopt_preservation :=
    CallKwNonPythonConstructionExtracted.source_call_kw_non_py_deopt_preservation.

''' + bound_alias + r'''End CallKwConstructionExtracted.
'''
