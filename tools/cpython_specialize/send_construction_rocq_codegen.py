from __future__ import annotations

from .send_construction import (
    EXPECTED_PATHS,
    SEND_CONSTRUCTION_SCHEMA_VERSION,
    SendConstructionReport,
)


class SendConstructionCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _bool_list(values: list[bool]) -> str:
    return "[" + "; ".join("true" if value else "false" for value in values) + "]"


def generate_send_construction_rocq(report: SendConstructionReport) -> str:
    if report.schema_version != SEND_CONSTRUCTION_SCHEMA_VERSION:
        raise SendConstructionCodegenError("SEND construction schema changed")
    paths = {path.target: path for path in report.installation_paths}
    if set(paths) != set(EXPECTED_PATHS):
        raise SendConstructionCodegenError("SEND installation targets changed")
    for target, expected in EXPECTED_PATHS.items():
        actual = tuple(
            (fact.condition, fact.branch_taken)
            for fact in paths[target].branch_facts
        )
        if actual != expected:
            raise SendConstructionCodegenError(f"{target} selector path changed")

    generic = report.generic_send
    marker = report.marker_origin
    if (
        generic.op != "_SEND"
        or not generic.dispatches_inlined_frame
        or not generic.distinguishes_virtual_error_from_return
        or not generic.iter_send_is_virtual_else
        or not generic.distinguishes_send_error_from_return
        or marker.get_iter_function != "_PyEval_GetIter"
        or marker.await_codegen_function not in {
            "codegen_visit_expr",
            "codegen_visit_expr_impl",
        }
        or "PUSH_NULL" not in marker.await_sequence
    ):
        raise SendConstructionCodegenError(
            "SEND generic/marker protocol evidence changed"
        )

    kind_by_target = {
        "SEND_GEN": "SendGen",
        "SEND_VIRTUAL": "SendVirtual",
        "SEND_ASYNC_GEN": "SendAsyncGen",
    }
    path_defs = []
    for target in EXPECTED_PATHS:
        path = paths[target]
        suffix = target.removeprefix("SEND_").lower()
        path_defs.append(
            f'''  Definition {suffix}_install_line : nat := {path.source_line}.
  Definition {suffix}_branch_conditions : list string :=
    {_string_list([fact.condition for fact in path.branch_facts])}.
  Definition {suffix}_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in path.branch_facts])}.'''
        )
    constructors = "\n".join(
        f"  | source_{target.removeprefix('SEND_').lower()}_path : "
        f"SuccessfulSourcePath {kind}"
        for target, kind in kind_by_target.items()
    )

    return f'''(** Generated from [{report.installation_function}],
    [{generic.op}], [{marker.get_iter_function}], and
    [{marker.await_codegen_function}] in CPython {report.cpython_version}
    ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_send Require Import Send.

Import ListNotations.
Open Scope string_scope.

Module SendConstructionExtracted.
  Import CPythonSend.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition installation_source_file : string :=
    {_rocq_string(report.installation_source_file)}.
  Definition installation_function : string :=
    {_rocq_string(report.installation_function)}.
  Definition generic_source_file : string :=
    {_rocq_string(generic.source_file)}.
  Definition generic_op : string := {_rocq_string(generic.op)}.

{chr(10).join(path_defs)}

  Definition generic_op_line : nat := {generic.op_source_line}.
  Definition generic_generator_line : nat := {generic.generator_condition_line}.
  Definition generic_virtual_line : nat := {generic.virtual_condition_line}.
  Definition get_iter_tagged_zero_line : nat :=
    {marker.get_iter_tagged_zero_line}.
  Definition await_case_line : nat := {marker.await_case_line}.
  Definition await_null_push_line : nat := {marker.await_null_push_line}.

  Inductive SuccessfulSourcePath : SendKind -> Prop :=
{constructors}.

  Record InstalledInput (kind : SendKind) : Type := {{
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
    installed_protocol_relation :
      installation_precondition kind installed_state;
  }}.

  Theorem source_installation_sound :
    forall kind (input : InstalledInput kind),
      installation_precondition kind (installed_state kind input).
  Proof.
    intros kind input. exact (installed_protocol_relation kind input).
  Qed.

  (** Emitted only after checking the ordered generator/virtual/_PyIter_Send
      generic branches, their error/return distinctions, all ordered
      installer fallthrough facts, GET_ITER's tagged marker, and the compiler
      await path's explicit PUSH_NULL. *)
  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      guard_send kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_send kind (installed_state kind input))
        (generic_send (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply send_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End SendConstructionExtracted.

Print Assumptions SendConstructionExtracted.source_installation_sound.
Print Assumptions SendConstructionExtracted.source_generic_step_sound.
'''
