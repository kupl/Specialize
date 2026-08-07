from __future__ import annotations

from .unicode_add_construction import (
    EXPECTED_PATHS,
    INPLACE_TARGET,
    PLAIN_TARGET,
    UNICODE_ADD_CONSTRUCTION_SCHEMA_VERSION,
    UnicodeAddConstructionReport,
)


class UnicodeAddConstructionCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _bool_list(values: list[bool]) -> str:
    return "[" + "; ".join("true" if value else "false" for value in values) + "]"


def generate_unicode_add_construction_rocq(
    report: UnicodeAddConstructionReport,
) -> str:
    if report.schema_version != UNICODE_ADD_CONSTRUCTION_SCHEMA_VERSION:
        raise UnicodeAddConstructionCodegenError(
            "unicode-add construction schema changed"
        )
    paths = {path.target: path for path in report.installation_paths}
    if set(paths) != set(EXPECTED_PATHS):
        raise UnicodeAddConstructionCodegenError(
            "unicode-add installation targets changed"
        )
    for target, expected in EXPECTED_PATHS.items():
        actual = tuple(
            (fact.condition, fact.branch_taken)
            for fact in paths[target].branch_facts
        )
        if actual != expected:
            raise UnicodeAddConstructionCodegenError(
                f"{target} selector path changed"
            )
        if paths[target].switch_cases != ("NB_ADD", "NB_INPLACE_ADD"):
            raise UnicodeAddConstructionCodegenError(
                f"{target} switch cases changed"
            )

    generic = report.generic_protocol
    if (
        generic.generic_op != "_BINARY_OP"
        or generic.add_dispatch_helper != "PyNumber_Add"
        or generic.inplace_dispatch_helper != "PyNumber_InPlaceAdd"
        or generic.success_cleanup_protocol not in {
            "retained-inputs+cleanup-uops",
            "consuming-decref-inputs",
        }
        or not all(
            (
                generic.calls_binary_dispatch_table,
                generic.error_no_pop,
                generic.add_tries_number_slot,
                generic.add_falls_back_to_sq_concat,
                generic.inplace_tries_inplace_then_add_slots,
                generic.inplace_falls_back_to_sq_inplace_or_concat,
            )
        )
    ):
        raise UnicodeAddConstructionCodegenError(
            "unicode-add generic protocol evidence changed"
        )
    helpers = report.unicode_helpers
    if not all(
        (
            helpers.exact_type_uses_sequence_table,
            helpers.number_add_slot_is_null,
            helpers.sequence_concat_is_unicode_concat,
            helpers.concat_checks_overflow_and_allocation,
            helpers.append_checks_overflow_and_allocation,
            helpers.append_may_resize_or_allocate,
            helpers.append_clears_left_on_error,
        )
    ):
        raise UnicodeAddConstructionCodegenError(
            "unicode helper/slot evidence changed"
        )
    if helpers.modifiable_helper not in {
        "_PyUnicode_IsModifiable",
        "unicode_modifiable",
    }:
        raise UnicodeAddConstructionCodegenError(
            "unicode append modifiability helper changed"
        )
    plain = report.plain_fast_step
    inplace = report.inplace_fast_step
    retained_protocol = (
        plain.error_primitive == "ERROR_NO_POP"
        and plain.preserves_inputs_until_error
        and (plain.output_arity, inplace.output_arity, inplace.guard_exit_primitive)
        == (3, 1, "EXIT_IF")
    )
    consuming_protocol = (
        plain.error_primitive == "ERROR_IF"
        and not plain.preserves_inputs_until_error
        and (plain.output_arity, inplace.output_arity, inplace.guard_exit_primitive)
        == (1, 0, "DEOPT_IF")
    )
    if (
        plain.op != "_BINARY_OP_ADD_UNICODE"
        or plain.helper != "PyUnicode_Concat"
        or not plain.exact_operand_assertions
        or retained_protocol == consuming_protocol
        or (
            retained_protocol
            and generic.success_cleanup_protocol
            != "retained-inputs+cleanup-uops"
        )
        or (
            consuming_protocol
            and generic.success_cleanup_protocol != "consuming-decref-inputs"
        )
        or plain.guard_exit_primitive is not None
        or plain.requires_next_store_fast
        or plain.guards_target_local_alias
        or inplace.op != "_BINARY_OP_INPLACE_ADD_UNICODE"
        or inplace.helper != "PyUnicode_Append"
        or inplace.error_primitive != "ERROR_IF"
        or not inplace.exact_operand_assertions
        or not inplace.requires_next_store_fast
        or not inplace.guards_target_local_alias
        or not inplace.closes_left_before_append
        or not inplace.clears_target_local
    ):
        raise UnicodeAddConstructionCodegenError(
            "unicode-add fast-step evidence changed"
        )

    plain_path = paths[PLAIN_TARGET]
    inplace_path = paths[INPLACE_TARGET]
    return f'''(** Generated from CPython's unicode-add installation,
    generic number/sequence protocol, exact-unicode slots, and fast uops in
    CPython {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.

Import ListNotations.
Open Scope string_scope.

Module UnicodeAddConstructionExtracted.
  Import CPythonUnicodeAdd.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition installation_source_file : string :=
    {_rocq_string(report.installation_source_file)}.
  Definition installation_function : string :=
    {_rocq_string(report.installation_function)}.
  Definition generic_op_line : nat := {generic.generic_op_line}.
  Definition generic_success_cleanup_protocol : string :=
    {_rocq_string(generic.success_cleanup_protocol)}.
  Definition add_dispatch_line : nat := {generic.add_dispatch_line}.
  Definition inplace_dispatch_line : nat := {generic.inplace_dispatch_line}.
  Definition add_protocol_line : nat := {generic.add_function_line}.
  Definition inplace_protocol_line : nat := {generic.inplace_add_function_line}.
  Definition concat_helper_line : nat := {helpers.concat_function_line}.
  Definition append_helper_line : nat := {helpers.append_function_line}.
  Definition plain_fast_line : nat := {plain.source_line}.
  Definition plain_error_primitive : string :=
    {_rocq_string(plain.error_primitive)}.
  Definition plain_preserves_inputs_until_error : bool :=
    {"true" if plain.preserves_inputs_until_error else "false"}.
  Definition plain_output_arity : nat := {plain.output_arity}.
  Definition inplace_fast_line : nat := {inplace.source_line}.
  Definition inplace_output_arity : nat := {inplace.output_arity}.
  Definition inplace_guard_exit_primitive : string :=
    {_rocq_string(inplace.guard_exit_primitive or "none")}.
  Definition plain_install_line : nat := {plain_path.source_line}.
  Definition plain_branch_conditions : list string :=
    {_string_list([fact.condition for fact in plain_path.branch_facts])}.
  Definition plain_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in plain_path.branch_facts])}.
  Definition inplace_install_line : nat := {inplace_path.source_line}.
  Definition inplace_branch_conditions : list string :=
    {_string_list([fact.condition for fact in inplace_path.branch_facts])}.
  Definition inplace_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in inplace_path.branch_facts])}.
  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.

  Inductive SuccessfulSourcePath : UnicodeAddKind -> Prop :=
  | source_plain_path : SuccessfulSourcePath UnicodeAddPlain
  | source_inplace_path : SuccessfulSourcePath UnicodeAddInplace.

  Record InstalledInput (kind : UnicodeAddKind) : Type := {{
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
    installed_precondition : installation_precondition kind installed_state;
  }}.

  (** The in-place case is a two-instruction theorem.  Source extraction
      proves that the selected fast opcode is followed by [STORE_FAST] for
      the same local; the remaining helper behavior is the explicit contract
      listed above. *)
  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      runtime_guard kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_unicode_add kind (installed_state kind input))
        (generic_binary_add kind (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply unicode_add_refinement.
    - exact (installed_precondition kind input).
    - exact Hguard.
  Qed.
End UnicodeAddConstructionExtracted.

Print Assumptions
  UnicodeAddConstructionExtracted.source_generic_step_sound.
'''
