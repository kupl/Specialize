from __future__ import annotations

"""Rocq rendering for a semantically matched CONTAINS_OP component."""

from typing import Any


class ContainsOpRuleCodegenError(RuntimeError):
    pass


_ROCQ_RENDERING = {
    "ContainsDict": ("ContainsOpDictExtracted", "ContainsDict"),
    "ContainsSet": ("ContainsOpSetExtracted", "ContainsSet"),
}


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def generate_contains_op_rule_rocq(
    rule: Any,
    normalized_rule: Any,
    generic_path_ir: Any | None = None,
) -> str:
    from .templates.typed_renderer_bindings import typed_renderer_bindings

    # Semantic coverage and layout validity have already been established by
    # the stateful typed-effect production.  Rendering consumes only the
    # terminal's constructor projection; it must not re-run a family/profile
    # matcher and thereby acquire proof-selection authority.
    try:
        bindings = dict(typed_renderer_bindings(
            "membership.exact-container-direct.v1", normalized_rule
        ))
    except ValueError as error:
        raise ContainsOpRuleCodegenError(str(error)) from error
    kind = bindings.get("contains_op_kind")
    rendering = _ROCQ_RENDERING.get(kind)
    if rendering is None:
        raise ContainsOpRuleCodegenError(
            "CONTAINS_OP semantic kind has no Rocq rendering"
        )
    if rule.family != "CONTAINS_OP" or rule.deopt.target != "CONTAINS_OP":
        raise ContainsOpRuleCodegenError(
            "CONTAINS_OP family/deopt binding changed"
        )
    action = rule.fast_action
    if action.trusted_contract != f"trusted:uop:{action.uop}":
        raise ContainsOpRuleCodegenError(
            "CONTAINS_OP action contract changed"
        )

    module_name, kind = rendering
    parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    generic_definition = '''  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    generic_contains (extracted_state input).'''
    refinement_proof = (
        "intros input Hguard. apply source_generic_step_sound. exact Hguard."
    )
    conditional_proof = (
        "intros input.\n"
        "    apply dispatch_contains_matches_generic."
    )
    dispatch_rhs = "generic_contains (extracted_state input)"
    dispatch_proof = '''intros input.
    change (contextual_refinement
      (CPythonSpecialization.dispatch extracted_semantics input)
      (extracted_generic input)).
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations input).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "membership-with-protocol-effects"
            or generic_path_ir.value_domain != "contains-op-construction"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise ContainsOpRuleCodegenError(
                "guard-directed CONTAINS_OP path disagrees with the source action"
            )
        generic_definition = f'''  (** Generic membership dispatch, protocol
      slot resolution, installation, and the selected action are independently
      covered by this SourceEffectIR certificate. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_contains (extracted_state input).

  Theorem extracted_generic_matches_generic :
    forall input,
      extracted_generic input = generic_contains (extracted_state input).
  Proof.
    intros input.
    unfold extracted_generic.
    destruct (extracted_guard input) eqn:Hguard.
    - apply source_generic_step_sound. exact Hguard.
    - reflexivity.
  Qed.'''
        refinement_proof = (
            "intros input Hguard.\n"
            "    unfold extracted_generic. rewrite Hguard. reflexivity."
        )
        conditional_proof = '''intros input.
    unfold extracted_dispatch, dispatch_contains, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (guard_contains extracted_kind (extracted_state input));
      reflexivity.'''
        dispatch_rhs = "generic_contains (extracted_state input)"
        dispatch_proof = '''intros input.
    transitivity (extracted_generic input).
    - change (contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input)).
      exact (CPythonSpecialization.conditional_contextual_refinement
        extracted_semantics extracted_proof_obligations input).
    - apply extracted_generic_matches_generic.'''
    return f'''(** Generated from a typed semantic CONTAINS_OP component in
    CPython {rule.source.cpython_version} ({rule.source.commit}).
    Concrete opcode/uop spellings are diagnostic provenance only. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_contains_op Require Import ContainsOp.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonContainsOp ContainsOpConstructionExtracted.

  Definition source_version : string :=
    {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(parts))}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in rule.runtime_effects
    ])}.
  Definition required_contract : string :=
    {_rocq_string(action.trusted_contract)}.

  Definition extracted_kind : ContainsKind := {kind}.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_contains extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_contains extracted_kind (extracted_state input).
{generic_definition}
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard. apply contains_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := InstalledInput extracted_kind;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch
      (input : InstalledInput extracted_kind) : Outcome :=
    dispatch_contains extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      CPythonSpecialization.dispatch extracted_semantics input = {dispatch_rhs}.
  Proof.
    {dispatch_proof}
  Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions
  {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
'''
