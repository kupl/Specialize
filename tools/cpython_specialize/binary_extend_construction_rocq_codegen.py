from __future__ import annotations

from .binary_extend_construction import (
    BINARY_EXTEND_CONSTRUCTION_SCHEMA_VERSION,
    BinaryExtendConstructionReport,
    descriptor_table_sha256,
)


class BinaryExtendConstructionCodegenError(RuntimeError):
    pass


def _s(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def generate_binary_extend_construction_rocq(
    report: BinaryExtendConstructionReport,
) -> str:
    if report.schema_version != BINARY_EXTEND_CONSTRUCTION_SCHEMA_VERSION:
        raise BinaryExtendConstructionCodegenError(
            "binary-extend construction schema changed"
        )
    if (
        not report.descriptor_rows
        or len(report.descriptor_table_sha256) != 64
        or descriptor_table_sha256(report.descriptor_rows)
        != report.descriptor_table_sha256
    ):
        raise BinaryExtendConstructionCodegenError(
            "binary descriptor table certificate is incomplete"
        )
    selection = report.selection
    installation = report.installation
    generic = report.generic_step
    guard = report.guard_step
    action = report.action_step
    retained_protocol = (
        report.descriptor_layout_protocol
        == "guard-or-exact-types-seven-field"
    )
    if report.descriptor_layout_protocol not in {
        "guard-only-three-field",
        "guard-or-exact-types-seven-field",
    }:
        raise BinaryExtendConstructionCodegenError(
            "binary descriptor layout protocol changed"
        )
    expected_layout = (
        (
            "int oparg;",
            "binaryopguardfunc guard;",
            "binaryopactionfunc action;",
            "PyTypeObject *result_type;",
            "int result_unique;",
            "PyTypeObject *lhs_type;",
            "PyTypeObject *rhs_type;",
        )
        if retained_protocol
        else (
            "int oparg;",
            "binaryopguardfunc guard;",
            "binaryopactionfunc action;",
        )
    )
    expected_field_count = 7 if retained_protocol else 3
    if (
        report.descriptor_layout_fields != expected_layout
        or {row.field_count for row in report.descriptor_rows}
        != {expected_field_count}
    ):
        raise BinaryExtendConstructionCodegenError(
            "binary descriptor row/layout protocol changed"
        )
    if not all(
        (
            selection.iterates_static_table,
            selection.matches_oparg_first,
            selection.writes_selected_descriptor,
            selection.returns_success_only_after_write,
            selection.returns_failure_after_scan,
            installation.specializes_before_cache_write,
            generic.preserves_inputs_on_error,
            generic.consumes_inputs_on_success,
            guard.checks_non_null_descriptor,
            guard.invokes_guard_or_checks_exact_types,
            guard.exits_on_mismatch,
            action.calls_descriptor_action,
            action.consumes_inputs_on_success,
        )
    ) or (
        selection.selection_protocol != report.descriptor_layout_protocol
        or selection.selects_guard_or_exact_types != retained_protocol
        or installation.cache_field != "external_cache/4"
        or generic.error_primitive != "ERROR_NO_POP"
        or generic.success_cleanup_protocol not in {
            "retained-inputs+cleanup-uops",
            "consuming-decref-inputs",
        }
        or generic.success_cleanup_protocol
        != (
            "retained-inputs+cleanup-uops"
            if retained_protocol
            else "consuming-decref-inputs"
        )
        or guard.cache_width != 4
        or guard.guard_protocol != report.descriptor_layout_protocol
        or guard.exit_primitive != ("EXIT_IF" if retained_protocol else "DEOPT_IF")
        or action.cache_width != 4
        or action.action_protocol != report.descriptor_layout_protocol
        or action.error_primitive != ("ERROR_NO_POP" if retained_protocol else "ERROR_IF")
        or action.preserves_inputs_on_error != retained_protocol
        or action.checks_result_type != retained_protocol
        or action.checks_result_uniqueness != retained_protocol
    ):
        raise BinaryExtendConstructionCodegenError(
            "binary descriptor construction protocol changed"
        )
    return f'''(** Generated source certificate for CPython {report.cpython_version}
    ({report.commit}); do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.
Module BinaryOpExtendConstructionExtracted.
  Import CPythonBinaryOpExtend.
  Definition source_commit : string := {_s(report.commit)}.
  Definition descriptor_layout_protocol : string :=
    {_s(report.descriptor_layout_protocol)}.
  Definition descriptor_table_sha256 : string :=
    {_s(report.descriptor_table_sha256)}.
  Definition descriptor_count : nat := {len(report.descriptor_rows)}.
  Definition generic_success_cleanup_protocol : string :=
    {_s(generic.success_cleanup_protocol)}.
  Definition guard_exit_primitive : string := {_s(guard.exit_primitive)}.
  Definition action_error_primitive : string :=
    {_s(action.error_primitive)}.
  Definition action_contract_source : string :=
    "kernel-checked Clight row relation under an arbitrary observation projection".
  Record InstalledInput := {{
    installed_state : State;
    installed_stack_shape : exists rhs lhs rest,
      stack installed_state = rhs :: lhs :: rest;
    installed_descriptor_row : nat;
    installed_descriptor_row_bound :
      installed_descriptor_row < descriptor_count;
    installed_fast_completions : completion_relation;
    installed_generic_completions : completion_relation;
  }}.
  (** A positive certificate is proof-carrying.  The relation evidence is
      produced by the aggregate CompCert theorem; it is not a handwritten
      semantic field of [InstalledInput]. *)
  Record CertifiedInstalledInput := {{
    certified_installed_input : InstalledInput;
    certified_relation_evidence : action_relational_contract
      (installed_fast_completions certified_installed_input)
      (installed_generic_completions certified_installed_input);
  }}.
  Theorem source_guard_sufficient : forall input,
    guard_extend (installed_state input) = true ->
    fast_path_precondition (installed_state input).
  Proof. intros input Hg. apply guard_sufficient; [exact Hg|apply installed_stack_shape]. Qed.
  Theorem source_refinement : forall input,
    action_relational_contract
      (installed_fast_completions input)
      (installed_generic_completions input) ->
    guard_extend (installed_state input) = true ->
    contextual_relational_refinement
      (specialized_extend_relation (installed_state input)
        (installed_fast_completions input))
      (generic_binary_op_relation (installed_state input)
        (installed_generic_completions input)).
  Proof.
    intros input Hagreement Hg.
    apply relational_refinement; assumption.
  Qed.
  Theorem source_deopt_preservation : forall input,
    guard_extend (installed_state input) = false ->
    contextual_relational_refinement
      (generic_binary_op_relation
        (deopt_relation (installed_state input))
        (installed_generic_completions input))
      (generic_binary_op_relation (installed_state input)
        (installed_generic_completions input)).
  Proof.
    intros input Hguard.
    apply relational_deopt_preservation. exact Hguard.
  Qed.
End BinaryOpExtendConstructionExtracted.
Print Assumptions BinaryOpExtendConstructionExtracted.source_refinement.
'''
