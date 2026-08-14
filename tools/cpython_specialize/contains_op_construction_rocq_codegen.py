from __future__ import annotations

from .contains_op_construction import (
    DICT_TARGET,
    SET_TARGET,
    ContainsOpConstructionReport,
)


class ContainsOpConstructionCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _bool_list(values: list[bool]) -> str:
    return "[" + "; ".join("true" if value else "false" for value in values) + "]"


def generate_contains_op_construction_rocq(
    report: ContainsOpConstructionReport,
) -> str:
    if report.schema_version != 1:
        raise ContainsOpConstructionCodegenError(
            "CONTAINS_OP construction schema changed"
        )
    paths = {path.target: path for path in report.installation_paths}
    if set(paths) != {DICT_TARGET, SET_TARGET}:
        raise ContainsOpConstructionCodegenError(
            "CONTAINS_OP installation targets changed"
        )
    for target, path in paths.items():
        if not path.branch_facts or not path.branch_facts[-1].branch_taken:
            raise ContainsOpConstructionCodegenError(
                f"{target} has no successful selector path"
            )

    generic = report.generic_step
    dict_fast = report.dict_fast_step
    set_fast = report.set_fast_step
    if (
        "PySequence_Contains" not in generic.helper_call
        or not generic.error_no_pop
        or not generic.boolean_xor_oparg
        or "PyDict_Contains" not in dict_fast.helper_call
        or not dict_fast.error_no_pop
        or not dict_fast.boolean_xor_oparg
        or "_PySet_Contains" not in set_fast.helper_call
        or not set_fast.error_no_pop
        or not set_fast.boolean_xor_oparg
    ):
        raise ContainsOpConstructionCodegenError(
            "CONTAINS_OP bytecode-step evidence changed"
        )
    protocol = report.protocol_dispatch
    if not all(
        (
            protocol.reads_sequence_slot,
            protocol.calls_sq_contains,
            protocol.iterator_fallback,
            protocol.dict_direct_and_slot_share_helper,
            protocol.dict_and_frozendict_share_sequence_table,
            protocol.set_slot_delegates_to_direct_helper,
            protocol.set_and_frozenset_share_sequence_table,
        )
    ):
        raise ContainsOpConstructionCodegenError(
            "CONTAINS_OP protocol-dispatch evidence changed"
        )
    if not (
        protocol.sequence_function in generic.helper_call
        and protocol.dict_public_helper in dict_fast.helper_call
        and protocol.set_direct_helper in set_fast.helper_call
        and protocol.dict_slot_helper
        and protocol.set_slot_helper
    ):
        raise ContainsOpConstructionCodegenError(
            "CONTAINS_OP helper join changed"
        )

    dict_path = paths[DICT_TARGET]
    set_path = paths[SET_TARGET]
    return f'''(** Generated from CPython's CONTAINS_OP installer, generic
    protocol dispatch, native container slots, and specialized uops in
    CPython {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module ContainsOpConstructionExtracted.
  Import CPythonContainsOp.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition installation_source_file : string :=
    {_rocq_string(report.installation_source_file)}.
  Definition bytecode_source_file : string :=
    {_rocq_string(report.bytecode_source_file)}.
  Definition installation_function : string :=
    {_rocq_string(report.installation_function)}.
  Definition generic_op : string := {_rocq_string(generic.op)}.
  Definition generic_op_line : nat := {generic.source_line}.
  Definition generic_helper_line : nat := {generic.helper_line}.
  Definition dict_fast_op : string := {_rocq_string(dict_fast.op)}.
  Definition dict_fast_line : nat := {dict_fast.source_line}.
  Definition dict_helper_line : nat := {dict_fast.helper_line}.
  Definition set_fast_op : string := {_rocq_string(set_fast.op)}.
  Definition set_fast_line : nat := {set_fast.source_line}.
  Definition set_helper_line : nat := {set_fast.helper_line}.
  Definition sequence_dispatch_line : nat :=
    {protocol.sequence_function_line}.
  Definition dict_public_helper_line : nat :=
    {protocol.dict_public_helper_line}.
  Definition set_direct_helper_line : nat :=
    {protocol.set_direct_helper_line}.
  Definition dict_install_line : nat := {dict_path.source_line}.
  Definition dict_branch_conditions : list string :=
    {_string_list([fact.condition for fact in dict_path.branch_facts])}.
  Definition dict_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in dict_path.branch_facts])}.
  Definition set_install_line : nat := {set_path.source_line}.
  Definition set_branch_conditions : list string :=
    {_string_list([fact.condition for fact in set_path.branch_facts])}.
  Definition set_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in set_path.branch_facts])}.
  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.

  Inductive SuccessfulSourcePath : ContainsKind -> Prop :=
  | source_dict_path : SuccessfulSourcePath ContainsDict
  | source_set_path : SuccessfulSourcePath ContainsSet.

  Record InstalledInput (kind : ContainsKind) : Type := {{
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
  }}.

  (** Emitted only after checking [PySequence_Contains]'s slot dispatch,
      exact dict/frozendict and set/frozenset sequence-table bindings, the
      direct helper/slot joins, ERROR_NO_POP, and result inversion. *)
  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      guard_contains kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_contains kind (installed_state kind input))
        (generic_contains (installed_state kind input)).
  Proof.
    intros kind input Hguard. apply contains_refinement. exact Hguard.
  Qed.
End ContainsOpConstructionExtracted.

Print Assumptions
  ContainsOpConstructionExtracted.source_generic_step_sound.
'''


# Preserve the public import path while selecting the typed component
# generator.  The legacy implementation above remains reviewable but is not
# invoked.
from .contains_op_component_rocq_codegen import (  # noqa: E402
    ContainsOpConstructionCodegenError,
    generate_contains_op_construction_rocq,
)
