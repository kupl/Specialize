from __future__ import annotations

from .get_iter_construction import (
    GET_ITER_CONSTRUCTION_SCHEMA_VERSION,
    GetIterConstructionReport,
)


class GetIterConstructionCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _bool_list(values: list[bool]) -> str:
    return "[" + "; ".join("true" if value else "false" for value in values) + "]"


def generate_get_iter_construction_rocq(
    report: GetIterConstructionReport,
) -> str:
    if report.schema_version != GET_ITER_CONSTRUCTION_SCHEMA_VERSION:
        raise GetIterConstructionCodegenError(
            "GET_ITER construction schema changed"
        )
    virtual_facts = report.virtual_installation.branch_facts
    self_facts = report.self_installation.branch_facts
    if (
        report.virtual_installation.target != "GET_ITER_VIRTUAL"
        or report.self_installation.target != "GET_ITER_SELF"
        or [(fact.condition, fact.branch_taken) for fact in virtual_facts]
        != [("tp -> _tp_iteritem != NULL", True)]
        or [(fact.condition, fact.branch_taken) for fact in self_facts]
        != [
            ("tp -> _tp_iteritem != NULL", False),
            ("tp -> tp_iter == PyObject_SelfIter", True),
        ]
    ):
        raise GetIterConstructionCodegenError(
            "GET_ITER source selector paths changed"
        )
    binding_by_capability = {}
    for binding in report.source_effect_bindings:
        binding_by_capability.setdefault(binding.capability, []).append(binding)
    for path in (
        report.virtual_installation,
        report.self_installation,
    ):
        capabilities = (
            path.generic_binding_capability,
            path.action_binding_capability,
            path.route_binding_capability,
        )
        if (
            not path.atomic_contract_ids
            or any(not capability for capability in capabilities)
            or any(
                len(binding_by_capability.get(capability, ())) != 1
                for capability in capabilities
            )
        ):
            raise GetIterConstructionCodegenError(
                "GET_ITER typed source bindings are incomplete"
            )
    helper = report.generic_helper
    if (
        helper.function != "_PyEval_GetIter"
        or helper.virtual_branch.direct_return_expression != "iterable"
        or "PyStackRef_TagInt ( 0 )" not in helper.virtual_branch.body
        or helper.self_branch.direct_return_expression != "iterable"
    ):
        raise GetIterConstructionCodegenError(
            "GET_ITER generic helper evidence changed"
        )
    return f'''(** Generated from [{report.installation_function}] and
    [{helper.function}] in CPython {report.cpython_version}
    ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_get_iter Require Import GetIter.

Import ListNotations.
Open Scope string_scope.

Module GetIterConstructionExtracted.
  Import CPythonGetIter.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition installation_source_file : string :=
    {_rocq_string(report.installation_source_file)}.
  Definition installation_function : string :=
    {_rocq_string(report.installation_function)}.
  Definition generic_source_file : string :=
    {_rocq_string(helper.source_file)}.
  Definition generic_function : string := {_rocq_string(helper.function)}.

  Definition virtual_install_line : nat :=
    {report.virtual_installation.source_line}.
  Definition virtual_branch_conditions : list string :=
    {_string_list([fact.condition for fact in virtual_facts])}.
  Definition virtual_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in virtual_facts])}.
  Definition self_install_line : nat :=
    {report.self_installation.source_line}.
  Definition self_branch_conditions : list string :=
    {_string_list([fact.condition for fact in self_facts])}.
  Definition self_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in self_facts])}.

  Definition generic_virtual_line : nat :=
    {helper.virtual_branch.source_line}.
  Definition generic_null_assignment_line : nat :=
    {helper.null_assignment_line}.
  Definition generic_self_line : nat := {helper.self_branch.source_line}.

  Inductive SuccessfulSourcePath : GetIterKind -> Prop :=
  | source_self_path : SuccessfulSourcePath IterSelf
  | source_virtual_path : SuccessfulSourcePath IterVirtual.

  Record InstalledInput (kind : GetIterKind) : Type := {{
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
    installed_type_relation : installation_precondition kind installed_state;
  }}.

  Theorem source_installation_sound :
    forall kind (input : InstalledInput kind),
      installation_precondition kind (installed_state kind input).
  Proof. intros kind input. exact (installed_type_relation kind input). Qed.

  (** The code generator only emits this lemma after structurally checking
      both early-return branches and their marker assignments in
      [_PyEval_GetIter]. *)
  Theorem source_generic_branch_order_sound :
    forall kind (input : InstalledInput kind),
      guard_get_iter kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_get_iter kind (installed_state kind input))
        (generic_get_iter (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply get_iter_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End GetIterConstructionExtracted.

Print Assumptions GetIterConstructionExtracted.source_installation_sound.
Print Assumptions
  GetIterConstructionExtracted.source_generic_branch_order_sound.
'''
