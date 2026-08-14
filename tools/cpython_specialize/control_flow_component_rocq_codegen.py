from __future__ import annotations

from .control_flow_component_construction import (
    CONTROL_FLOW_CONSTRUCTION_SCHEMA_VERSION,
    ControlFlowConstructionReport,
)


class ControlFlowConstructionCodegenError(RuntimeError):
    pass


_ROCQ_CONSTRUCTORS = {
    "JumpBackwardNoJit": "source_jump_no_jit",
    "JumpBackwardJit": "source_jump_jit",
    "ResumeCheck": "source_resume_check",
    "ResumeCheckJit": "source_resume_check_jit",
}


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _nat_list(values: list[int]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def generate_control_flow_construction_rocq(
    report: ControlFlowConstructionReport,
) -> str:
    if report.schema_version != CONTROL_FLOW_CONSTRUCTION_SCHEMA_VERSION:
        raise ControlFlowConstructionCodegenError(
            "control-flow construction schema changed"
        )
    if not report.installations:
        raise ControlFlowConstructionCodegenError(
            "control-flow source components are empty"
        )
    target_keys = tuple(item.target for item in report.installations)
    if tuple(item.target for item in report.execution) != target_keys:
        raise ControlFlowConstructionCodegenError(
            "control-flow extraction/component joins changed"
        )
    generic_kinds = tuple(
        item.semantic_kind for item in report.generic_instructions
    )
    if set(generic_kinds) != {
        "backward-periodic-transfer", "resume-maintenance"
    } or len(generic_kinds) != 2:
        raise ControlFlowConstructionCodegenError(
            "control-flow generic semantic components changed"
        )

    binding_by_capability = {}
    for binding in report.source_effect_bindings:
        binding_by_capability.setdefault(binding.capability, []).append(binding)
    variants = set()
    constructors = []
    for path in report.installations:
        action = path.action
        if action.variant_id in variants:
            raise ControlFlowConstructionCodegenError(
                "control-flow semantic variants are ambiguous"
            )
        variants.add(action.variant_id)
        constructor = _ROCQ_CONSTRUCTORS.get(action.rocq_kind)
        if (
            constructor is None
            or not path.branch_facts
            or not action.source_effect_semantic_hash
            or not action.atomic_contract_hash
            or not action.source_content_hash
            or not action.interprocedural_dataflow_hash
            or len(binding_by_capability.get(path.binding_capability, ())) != 1
        ):
            raise ControlFlowConstructionCodegenError(
                "control-flow typed source component is incomplete"
            )
        constructors.append(
            f"  | {constructor} : SuccessfulSourcePath {action.rocq_kind}"
        )
    if not (
        report.jit.checks_tier2_eligibility
        and report.jit.performs_counter_transition
        and report.jit.crosses_tier2_boundary
        and report.jit.transfers_to_tier2
    ):
        raise ControlFlowConstructionCodegenError(
            "tier-2 component evidence changed"
        )

    constructor_text = "\n".join(constructors) + "."
    install_lines = [item.source_line for item in report.installations]
    execution_lines = [item.source_line for item in report.execution]
    generic_lines = [item.source_line for item in report.generic_instructions]
    return f'''(** Generated from name-independent typed SourceEffectIR evidence.
    Concrete provider names below are diagnostic provenance only.
    CPython {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_control_flow Require Import ControlFlow.

Import ListNotations.
Open Scope string_scope.

Module ControlFlowConstructionExtracted.
  Import CPythonControlFlow.

  Definition source_version : string :=
    {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition bytecode_source_file : string :=
    {_rocq_string(report.bytecode_source_file)}.
  Definition specialization_source_file : string :=
    {_rocq_string(report.specialization_source_file)}.
  Definition target_names : list string :=
    {_string_list(list(target_keys))}.
  Definition installation_lines : list nat := {_nat_list(install_lines)}.
  Definition execution_lines : list nat := {_nat_list(execution_lines)}.
  Definition generic_instruction_lines : list nat :=
    {_nat_list(generic_lines)}.
  Definition jit_component_line : nat := {report.jit.source_line}.

  Inductive SuccessfulSourcePath : ControlKind -> Prop :=
{constructor_text}

  Record InstalledInput (kind : ControlKind) : Type := {{
    installed_state : State;
    installed_jit_contract : JitOracle;
    installed_source_path : SuccessfulSourcePath kind;
    installed_precondition : installation_precondition kind installed_state;
  }}.

  Theorem source_installation_sound :
    forall kind (input : InstalledInput kind),
      installation_precondition kind (installed_state kind input).
  Proof. intros kind input. exact (installed_precondition kind input). Qed.

  (** Emitted only after checking the typed generic/action components,
      installer dataflow, observable boundaries, and complete tier-2 bundle. *)
  Theorem source_control_refinement :
    forall kind (input : InstalledInput kind),
      guard_control kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_control kind
          (installed_jit_contract kind input)
          (installed_state kind input))
        (generic_control kind (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply control_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End ControlFlowConstructionExtracted.

Print Assumptions
  ControlFlowConstructionExtracted.source_installation_sound.
Print Assumptions
  ControlFlowConstructionExtracted.source_control_refinement.
'''
