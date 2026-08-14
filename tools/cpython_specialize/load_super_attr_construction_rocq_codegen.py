from __future__ import annotations

from .load_super_attr_construction import (
    LOAD_SUPER_ATTR_CONSTRUCTION_SCHEMA_VERSION,
    SUPER_ATTR_SEMANTIC_PROFILES,
    LoadSuperAttrConstructionReport,
)


class LoadSuperAttrConstructionCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _bool_list(values: list[bool]) -> str:
    return "[" + "; ".join("true" if value else "false" for value in values) + "]"


def generate_load_super_attr_construction_rocq(
    report: LoadSuperAttrConstructionReport,
) -> str:
    if report.schema_version != LOAD_SUPER_ATTR_CONSTRUCTION_SCHEMA_VERSION:
        raise LoadSuperAttrConstructionCodegenError(
            "LOAD_SUPER_ATTR construction schema changed"
        )
    paths = {path.target: path for path in report.installation_paths}
    if len(paths) != len(SUPER_ATTR_SEMANTIC_PROFILES):
        raise LoadSuperAttrConstructionCodegenError(
            "LOAD_SUPER_ATTR installation paths are incomplete or ambiguous"
        )
    if any(not path.branch_facts for path in paths.values()):
        raise LoadSuperAttrConstructionCodegenError(
            "LOAD_SUPER_ATTR installer capability changed"
        )

    steps = (report.attr_fast_step, report.method_fast_step)
    by_kind = {step.rocq_kind: step for step in steps}
    if set(by_kind) != {profile.rocq_kind for profile in SUPER_ATTR_SEMANTIC_PROFILES}:
        raise LoadSuperAttrConstructionCodegenError(
            "LOAD_SUPER_ATTR semantic action set changed"
        )
    for profile in SUPER_ATTR_SEMANTIC_PROFILES:
        step = by_kind[profile.rocq_kind]
        contracts = frozenset(step.atomic_contract_ids)
        if (
            step.target not in paths
            or step.semantic_kind != profile.semantic_kind
            or step.variant_id != profile.variant_id
            or not frozenset(profile.required_atomic_contracts) <= contracts
            or frozenset(profile.forbidden_atomic_contracts) & contracts
            or step.installation_invariant != profile.installation_invariant
            or step.stability_protocol != profile.stability_protocol
            or step.execution_protocol != profile.execution_protocol
            or step.remaining_contract_indexes
            != profile.remaining_contract_indexes
            or step.passes_method_found_pointer_conditionally
            != (profile.rocq_kind == "SuperAttrMethod")
            or step.returns_self_or_null_call_shape
            != (profile.rocq_kind == "SuperAttrMethod")
            or any(not value for value in (
                step.source_effect_semantic_hash,
                step.atomic_contract_hash,
                step.source_content_hash,
                step.interprocedural_dataflow_hash,
            ))
        ):
            raise LoadSuperAttrConstructionCodegenError(
                "LOAD_SUPER_ATTR semantic action component changed"
            )

    compiler = report.compiler
    if (
        not {
            "ast-sequence-length",
            "bytecode-emission",
            "bytecode-name-emission",
            "compiler-name-predicate",
            "compiler-recursive-visit",
            "compiler-reference-kind",
            "compiler-scope-read",
        } <= frozenset(compiler.atomic_contract_ids)
        or not all((
            compiler.excludes_dunder_class,
            compiler.requires_global_implicit_super,
            compiler.accepts_exactly_zero_or_two_args,
            compiler.method_emits_following_call,
        ))
        or (compiler.attr_low_bits, compiler.method_low_bits) != (2, 3)
        or not compiler.binding_capability
    ):
        raise LoadSuperAttrConstructionCodegenError(
            "LOAD_SUPER_ATTR compiler evidence changed"
        )

    generic = report.generic_step
    if not all(
        (
            generic.constructs_super_with_vectorcall,
            generic.gets_attribute_from_super_object,
            generic.models_python_exception,
            generic.pushes_null_conditionally,
        )
    ) or not {
        "exception-boundary",
        "generic-attribute-lookup",
        "generic-call-boundary",
        "indexed-static-read",
        "null-marker-write",
    } <= frozenset(generic.atomic_contract_ids):
        raise LoadSuperAttrConstructionCodegenError(
            "LOAD_SUPER_ATTR generic step changed"
        )

    attr = by_kind["SuperAttrPlain"]
    method = by_kind["SuperAttrMethod"]

    protocol = report.super_protocol
    if (
        protocol.provider_contract_id != "super-lookup-boundary"
        or not protocol.atomic_contract_hash
    ):
        raise LoadSuperAttrConstructionCodegenError(
            "CPython super protocol evidence changed"
        )

    wanted_capabilities = {
        compiler.binding_capability,
        generic.binding_capability,
        f"super-attr-action-profile:{attr.semantic_kind}",
        f"super-attr-action-profile:{method.semantic_kind}",
        paths[attr.target].binding_capability,
        paths[method.target].binding_capability,
    }
    bindings = tuple(
        binding for binding in report.source_effect_bindings
        if binding.capability in wanted_capabilities
    )
    if (
        {binding.capability for binding in bindings} != wanted_capabilities
        or len(bindings) != len(wanted_capabilities)
        or any(not value for binding in bindings for value in (
            binding.source_effect_semantic_hash,
            binding.atomic_contract_hash,
            binding.source_content_hash,
            binding.interprocedural_binding_hash,
        ))
    ):
        raise LoadSuperAttrConstructionCodegenError(
            "LOAD_SUPER_ATTR SourceEffect binding is incomplete or ambiguous"
        )

    attr_path = paths[attr.target]
    method_path = paths[method.target]
    return f'''(** Generated from CPython's LOAD_SUPER_ATTR compiler lowering,
    installer, generic bytecode, specialized uops, and super lookup protocol
    in CPython {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.

Import ListNotations.
Open Scope string_scope.

Module LoadSuperAttrConstructionExtracted.
  Import CPythonLoadSuperAttr.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition installation_source_file : string :=
    {_rocq_string(report.installation_source_file)}.
  Definition bytecode_source_file : string :=
    {_rocq_string(report.bytecode_source_file)}.
  Definition compiler_source_file : string :=
    {_rocq_string(compiler.source_file)}.
  Definition protocol_source_file : string :=
    {_rocq_string(protocol.source_file)}.
  Definition installation_function : string :=
    {_rocq_string(report.installation_function)}.
  Definition compiler_exclusion_line : nat :=
    {compiler.optimize_function_line}.
  Definition compiler_method_line : nat := {compiler.method_function_line}.
  Definition compiler_encoding_line : nat := {compiler.encoding_function_line}.
  Definition generic_op_line : nat := {generic.source_line}.
  Definition push_null_line : nat := {generic.push_null_line}.
  Definition attr_guard_line : nat := {attr.guard_line}.
  Definition attr_action_line : nat := {attr.action_line}.
  Definition method_guard_line : nat := {method.guard_line}.
  Definition method_action_line : nat := {method.action_line}.
  Definition super_lookup_line : nat := {protocol.lookup_function_line}.
  Definition do_super_lookup_line : nat := {protocol.do_lookup_function_line}.
  Definition super_getattro_line : nat := {protocol.getattro_function_line}.
  Definition attr_install_line : nat := {attr_path.source_line}.
  Definition attr_branch_conditions : list string :=
    {_string_list([fact.condition for fact in attr_path.branch_facts])}.
  Definition attr_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in attr_path.branch_facts])}.
  Definition method_install_line : nat := {method_path.source_line}.
  Definition method_branch_conditions : list string :=
    {_string_list([fact.condition for fact in method_path.branch_facts])}.
  Definition method_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in method_path.branch_facts])}.
  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.

  Inductive SuccessfulSourcePath : SuperAttrKind -> Prop :=
  | source_attr_path : SuccessfulSourcePath SuperAttrPlain
  | source_method_path : SuccessfulSourcePath SuperAttrMethod.

  Record InstalledInput (kind : SuperAttrKind) : Type := {{
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
    installed_precondition : installation_precondition kind installed_state;
  }}.

  Theorem source_installation_sound :
    forall kind (input : InstalledInput kind),
      installation_precondition kind (installed_state kind input).
  Proof. intros kind input. exact (installed_precondition kind input). Qed.

  (** Emitted only after checking the compiler's [__class__] exclusion,
      method/CALL adjacency, low-bit encoding, exact-super/type guards,
      direct lookup protocol, descriptor branch, exception edge, and the
      generic construction/getattr route. *)
  Theorem source_generic_context_sound :
    forall kind (input : InstalledInput kind),
      guard_super_attr kind (installed_state kind input) = true ->
      contextual_refinement kind
        (specialized_super_attr kind (installed_state kind input))
        (generic_load_super_attr kind (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply super_attr_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End LoadSuperAttrConstructionExtracted.

Print Assumptions
  LoadSuperAttrConstructionExtracted.source_installation_sound.
Print Assumptions
  LoadSuperAttrConstructionExtracted.source_generic_context_sound.
'''
