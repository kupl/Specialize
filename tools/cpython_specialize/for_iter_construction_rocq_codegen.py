from __future__ import annotations

import re

from .for_iter_construction import (
    FOR_ITER_CONSTRUCTION_SCHEMA_VERSION,
    ForIterConstructionReport,
)


class ForIterConstructionCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _bool_list(values: list[bool]) -> str:
    return "[" + "; ".join("true" if value else "false" for value in values) + "]"


def _identifier(value: str) -> str:
    result = re.sub(r"[^A-Za-z0-9_]", "_", value).strip("_").lower()
    if not result or result[0].isdigit():
        raise ForIterConstructionCodegenError(
            f"invalid FOR_ITER semantic identifier: {value!r}"
        )
    return result


def generate_for_iter_construction_rocq(
    report: ForIterConstructionReport,
) -> str:
    if report.schema_version != FOR_ITER_CONSTRUCTION_SCHEMA_VERSION:
        raise ForIterConstructionCodegenError("FOR_ITER construction schema changed")
    if not report.installation_paths:
        raise ForIterConstructionCodegenError("FOR_ITER installation paths are empty")

    semantic_kinds = tuple(
        path.action.semantic_kind for path in report.installation_paths
    )
    if len(set(semantic_kinds)) != len(semantic_kinds):
        raise ForIterConstructionCodegenError(
            "FOR_ITER semantic action components are ambiguous"
        )
    binding_by_capability = {}
    for binding in report.source_effect_bindings:
        binding_by_capability.setdefault(binding.capability, []).append(binding)
    for path in report.installation_paths:
        action = path.action
        if (
            not path.branch_facts
            or not action.semantic_kind
            or not action.rocq_kind
            or not action.source_effect_semantic_hash
            or not action.atomic_contract_hash
            or not action.source_content_hash
            or not action.interprocedural_dataflow_hash
            or len(binding_by_capability.get(path.binding_capability, ())) != 1
        ):
            raise ForIterConstructionCodegenError(
                "FOR_ITER typed source component is incomplete"
            )

    helper = report.generic_next
    marker = report.marker_origin
    protocol_pairs = {
        "tagged-index-dispatch": (
            "exception-match-clear-or-item",
            "tagged-zero-or-null-marker",
        ),
        "iterator-object-dispatch": (
            "status-distinguishes-error-item-exhaustion",
            "iterator-object-state",
        ),
    }
    if protocol_pairs.get(helper.protocol_kind) != (
        helper.outcome_protocol,
        marker.marker_kind,
    ):
        raise ForIterConstructionCodegenError(
            "FOR_ITER generic/helper protocol evidence changed"
        )

    path_defs = []
    constructors = []
    for path in report.installation_paths:
        suffix = _identifier(path.action.semantic_kind)
        path_defs.append(
            f"""  Definition {suffix}_install_line : nat := {path.source_line}.
  Definition {suffix}_source_target : string := {_rocq_string(path.target)}.
  Definition {suffix}_branch_conditions : list string :=
    {_string_list([fact.condition for fact in path.branch_facts])}.
  Definition {suffix}_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in path.branch_facts])}."""
        )
        constructors.append(
            f"  | source_{suffix}_path : "
            f"SuccessfulSourcePath {path.action.rocq_kind}"
        )
    constructor_text = "\n".join(constructors)

    return f"""(** Generated from name-independent typed SourceEffectIR evidence.
    Concrete provider names below are diagnostic provenance only.
    CPython {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.

Module ForIterConstructionExtracted.
  Import CPythonForIter.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition installation_source_file : string :=
    {_rocq_string(report.installation_source_file)}.
  Definition installation_function : string :=
    {_rocq_string(report.installation_function)}.
  Definition generic_source_file : string :=
    {_rocq_string(helper.source_file)}.
  Definition generic_function : string := {_rocq_string(helper.function)}.
  Definition marker_origin_function : string :=
    {_rocq_string(marker.function)}.

{chr(10).join(path_defs)}

  Definition generic_next_line : nat := {helper.function_source_line}.
  Definition selector_line : nat := {helper.selector_source_line}.
  Definition marker_origin_line : nat := {marker.source_line}.

  Inductive SuccessfulSourcePath : ForIterKind -> Prop :=
{constructor_text}.

  Record InstalledInput (kind : ForIterKind) : Type := {{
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

  (** Emitted only after checking the typed producer/consumer protocol,
      observable outcome boundaries, action effects, and dataflow binding. *)
  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      guard_for_iter kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_for_iter kind (installed_state kind input))
        (generic_for_iter (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply for_iter_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End ForIterConstructionExtracted.

Print Assumptions ForIterConstructionExtracted.source_installation_sound.
Print Assumptions ForIterConstructionExtracted.source_generic_step_sound.
"""
