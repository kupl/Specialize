from __future__ import annotations

from .unpack_installation import UnpackInstallationReport


class UnpackInstallationCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _bool_list(values: list[bool]) -> str:
    return "[" + "; ".join("true" if value else "false" for value in values) + "]"


def generate_unpack_installation_rocq(report: UnpackInstallationReport) -> str:
    items = {item.target_opcode: item for item in report.constructions}
    expected = {
        "UNPACK_SEQUENCE_TUPLE",
        "UNPACK_SEQUENCE_TWO_TUPLE",
        "UNPACK_SEQUENCE_LIST",
    }
    if set(items) != expected:
        raise UnpackInstallationCodegenError("unpack installation target set changed")
    tuple_item = items["UNPACK_SEQUENCE_TUPLE"]
    two_item = items["UNPACK_SEQUENCE_TWO_TUPLE"]
    list_item = items["UNPACK_SEQUENCE_LIST"]
    for item, predicate, size_fragment in (
        (tuple_item, "PyTuple_CheckExact", "PyTuple_GET_SIZE"),
        (two_item, "PyTuple_CheckExact", "PyTuple_GET_SIZE"),
        (list_item, "PyList_CheckExact", "PyList_GET_SIZE"),
    ):
        if predicate not in item.exact_type_predicate:
            raise UnpackInstallationCodegenError(
                f"{item.target_opcode} exact-type path changed"
            )
        if size_fragment not in item.arity_gate.condition or "!= oparg" not in item.arity_gate.condition:
            raise UnpackInstallationCodegenError(
                f"{item.target_opcode} arity gate changed"
            )
        if not item.arity_gate.failure_branch_returns:
            raise UnpackInstallationCodegenError(
                f"{item.target_opcode} arity failure no longer exits"
            )
    if (
        two_item.fixed_arity != 2
        or two_item.fixed_arity_branch is not True
        or two_item.fixed_arity_condition is None
        or "== 2" not in two_item.fixed_arity_condition
    ):
        raise UnpackInstallationCodegenError("two-tuple fixed arity changed")
    if tuple_item.fixed_arity_branch is not False:
        raise UnpackInstallationCodegenError("generic tuple branch changed")
    return f'''(** Generated from [{report.function}] in {report.source_file}.
    The checked fallthrough arity gates establish that TWO_TUPLE can only be
    installed with bytecode operand 2. {report.cpython_version}
    ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool Arith.

Import ListNotations.
Open Scope string_scope.

Module UnpackInstallationExtracted.
  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition source_file : string := {_rocq_string(report.source_file)}.
  Definition construction_function : string := {_rocq_string(report.function)}.

  Definition tuple_install_line : nat := {tuple_item.install_source_line}.
  Definition tuple_exact_type_condition : string :=
    {_rocq_string(tuple_item.exact_type_predicate)}.
  Definition tuple_arity_gate : string :=
    {_rocq_string(tuple_item.arity_gate.condition)}.

  Definition list_install_line : nat := {list_item.install_source_line}.
  Definition list_exact_type_condition : string :=
    {_rocq_string(list_item.exact_type_predicate)}.
  Definition list_arity_gate : string :=
    {_rocq_string(list_item.arity_gate.condition)}.

  Definition two_tuple_install_line : nat := {two_item.install_source_line}.
  Definition two_tuple_branch_conditions : list string :=
    {_string_list([fact.condition for fact in two_item.installation_branch_facts])}.
  Definition two_tuple_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in two_item.installation_branch_facts])}.
  Definition two_tuple_arity_gate : string :=
    {_rocq_string(two_item.arity_gate.condition)}.
  Definition two_tuple_fixed_condition : string :=
    {_rocq_string(two_item.fixed_arity_condition or '')}.

  (** The generated opcode backend consumes this source-derived constant
      instead of accepting an arbitrary [oparg]. *)
  Definition two_tuple_installed_oparg : nat := 2.

  Theorem two_tuple_installed_oparg_is_two :
    two_tuple_installed_oparg = 2.
  Proof. reflexivity. Qed.
End UnpackInstallationExtracted.

Print Assumptions UnpackInstallationExtracted.two_tuple_installed_oparg_is_two.
'''
