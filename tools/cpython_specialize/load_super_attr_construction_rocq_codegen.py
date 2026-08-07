from __future__ import annotations

from .load_super_attr_construction import (
    ATTR_TARGET,
    EXPECTED_PATHS,
    METHOD_TARGET,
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
    if report.schema_version != 1:
        raise LoadSuperAttrConstructionCodegenError(
            "LOAD_SUPER_ATTR construction schema changed"
        )
    paths = {path.target: path for path in report.installation_paths}
    if set(paths) != set(EXPECTED_PATHS):
        raise LoadSuperAttrConstructionCodegenError(
            "LOAD_SUPER_ATTR installation targets changed"
        )
    for target, expected in EXPECTED_PATHS.items():
        actual = tuple(
            (fact.condition, fact.branch_taken)
            for fact in paths[target].branch_facts
        )
        if actual != expected:
            raise LoadSuperAttrConstructionCodegenError(
                f"{target} selector path changed"
            )

    compiler = report.compiler
    if not all(
        (
            compiler.excludes_dunder_class,
            compiler.requires_global_implicit_super,
            compiler.accepts_exactly_zero_or_two_args,
            compiler.method_emits_following_call,
        )
    ) or (compiler.attr_low_bits, compiler.method_low_bits) != (2, 3):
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
    ) or generic.op != "_LOAD_SUPER_ATTR":
        raise LoadSuperAttrConstructionCodegenError(
            "LOAD_SUPER_ATTR generic step changed"
        )

    attr = report.attr_fast_step
    method = report.method_fast_step
    if (
        attr.target != ATTR_TARGET
        or attr.guard_op != ATTR_TARGET
        or attr.action_op != ATTR_TARGET
        or attr.error_primitive != "ERROR_IF"
        or not attr.checks_exact_global_super
        or not attr.checks_class_is_type
        or not attr.calls_direct_super_lookup
        or attr.passes_method_found_pointer_conditionally
        or attr.returns_self_or_null_call_shape
        or method.target != METHOD_TARGET
        or method.guard_op != "_GUARD_LOAD_SUPER_ATTR_METHOD"
        or method.action_op != "_LOAD_SUPER_ATTR_METHOD"
        or method.error_primitive != "ERROR_NO_POP"
        or not method.checks_exact_global_super
        or not method.checks_class_is_type
        or not method.calls_direct_super_lookup
        or not method.passes_method_found_pointer_conditionally
        or not method.returns_self_or_null_call_shape
    ):
        raise LoadSuperAttrConstructionCodegenError(
            "LOAD_SUPER_ATTR specialized steps changed"
        )

    protocol = report.super_protocol
    if not all(
        (
            protocol.lookup_calls_supercheck,
            protocol.lookup_calls_do_super_lookup,
            protocol.method_descriptor_flag_checked,
            protocol.descriptor_get_called,
            protocol.generic_getattr_fallback,
            protocol.getattro_special_cases_dunder_class,
        )
    ) or protocol.lookup_function != "_PySuper_Lookup":
        raise LoadSuperAttrConstructionCodegenError(
            "CPython super protocol evidence changed"
        )

    attr_path = paths[ATTR_TARGET]
    method_path = paths[METHOD_TARGET]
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
