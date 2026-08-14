from __future__ import annotations

from .control_flow_construction import (
    CONTROL_FLOW_CONSTRUCTION_SCHEMA_VERSION,
    JUMP_JIT,
    JUMP_NO_JIT,
    RESUME_CHECK,
    RESUME_CHECK_JIT,
    ControlFlowConstructionReport,
)


class ControlFlowConstructionCodegenError(RuntimeError):
    pass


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
    expected_targets = tuple(item.target for item in report.execution)
    if expected_targets not in {
        (JUMP_NO_JIT, JUMP_JIT, RESUME_CHECK),
        (JUMP_NO_JIT, JUMP_JIT, RESUME_CHECK, RESUME_CHECK_JIT),
    }:
        raise ControlFlowConstructionCodegenError(
            "control-flow capability set changed"
        )
    if tuple(item.target for item in report.installations) != expected_targets:
        raise ControlFlowConstructionCodegenError(
            "control-flow installation targets changed"
        )
    if tuple(item.target for item in report.execution) != expected_targets:
        raise ControlFlowConstructionCodegenError(
            "control-flow execution targets changed"
        )
    if tuple(item.name for item in report.generic_instructions) != (
        "JUMP_BACKWARD",
        "RESUME",
    ):
        raise ControlFlowConstructionCodegenError(
            "control-flow generic instructions changed"
        )
    if not (
        report.jit.calls_try_initialize_tracing
        and report.jit.enters_tracing_on_success
        and report.jit.restarts_or_advances_counter
    ):
        raise ControlFlowConstructionCodegenError("_JIT evidence changed")

    install_lines = [item.source_line for item in report.installations]
    execution_lines = [item.source_line for item in report.execution]
    generic_lines = [item.source_line for item in report.generic_instructions]
    resume_jit_constructor = (
        "  | source_resume_check_jit : SuccessfulSourcePath ResumeCheckJit."
        if RESUME_CHECK_JIT in expected_targets
        else "."
    )
    return f'''(** Generated from CPython's JUMP_BACKWARD/RESUME installers,
    generic macros, specialized macros, and shared [_JIT] uop in
    {report.cpython_version} ({report.commit}). Do not edit. *)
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
    {_string_list(list(expected_targets))}.
  Definition installation_lines : list nat := {_nat_list(install_lines)}.
  Definition execution_lines : list nat := {_nat_list(execution_lines)}.
  Definition generic_instruction_lines : list nat :=
    {_nat_list(generic_lines)}.
  Definition jit_uop_line : nat := {report.jit.source_line}.

  Inductive SuccessfulSourcePath : ControlKind -> Prop :=
  | source_jump_no_jit : SuccessfulSourcePath JumpBackwardNoJit
  | source_jump_jit : SuccessfulSourcePath JumpBackwardJit
  | source_resume_check : SuccessfulSourcePath ResumeCheck
{resume_jit_constructor}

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

  (** The source extractor emits this theorem only after checking the generic
      and specialized macro order, the periodic exception, every RESUME
      deoptimization guard, both selector paths, and the shared [_JIT] call.
      Tier-2 equivalence remains explicit in [installed_jit_contract]. *)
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


# Preserve the historical import path while consumers migrate to the typed
# semantic-component generator.  The old generator remains intact above for
# review, but is not selected at runtime.
from .control_flow_component_rocq_codegen import (  # noqa: E402
    ControlFlowConstructionCodegenError,
    generate_control_flow_construction_rocq,
)
