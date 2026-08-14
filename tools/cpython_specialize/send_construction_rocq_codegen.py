from __future__ import annotations

from .send_construction import (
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
    if not paths or len(paths) != len(report.installation_paths):
        raise SendConstructionCodegenError(
            "SEND installation targets are missing/ambiguous"
        )
    if len({path.action.semantic_kind for path in paths.values()}) != len(paths):
        raise SendConstructionCodegenError("SEND semantic variants are ambiguous")
    for target, path in paths.items():
        if not path.branch_facts:
            raise SendConstructionCodegenError(f"{target} selector path changed")

    generic = report.generic_send
    marker = report.marker_origin
    generic_contracts = frozenset(generic.atomic_contract_ids)
    if (
        not {
            "frame-stack-transition", "iterator-none-predicate",
            "control-transfer", "exception-boundary",
        } <= generic_contracts
        or not generic.dispatches_inlined_frame
        or not generic.distinguishes_virtual_error_from_return
        or not generic.iter_send_is_virtual_else
        or not generic.distinguishes_send_error_from_return
        or not {
            "await-expression-case", "await-value-compilation",
            "bytecode-emit-get-awaitable", "bytecode-emit-none-marker",
            "bytecode-emit-yield-from",
        } <= frozenset(marker.atomic_contract_ids)
    ):
        raise SendConstructionCodegenError(
            "SEND generic/marker protocol evidence changed"
        )

    def suffix(path: object) -> str:
        return path.action.variant_id.replace("-", "_")

    path_defs = []
    for path in paths.values():
        name = suffix(path)
        path_defs.append(
            f'''  Definition {name}_install_line : nat := {path.source_line}.
  Definition {name}_branch_conditions : list string :=
    {_string_list([fact.condition for fact in path.branch_facts])}.
  Definition {name}_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in path.branch_facts])}.'''
        )
    constructors = "\n".join(
        f"  | source_{suffix(path)}_path : "
        f"SuccessfulSourcePath {path.action.rocq_kind}"
        + ("." if index == len(paths) - 1 else "")
        for index, path in enumerate(paths.values())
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
{constructors}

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
