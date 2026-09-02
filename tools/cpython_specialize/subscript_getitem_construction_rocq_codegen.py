from __future__ import annotations

from .subscript_getitem_construction import (
    SUBSCRIPT_GETITEM_CONSTRUCTION_SCHEMA_VERSION,
    SubscriptGetitemConstructionReport,
)


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _nat_list(values: list[int]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def generate_subscript_getitem_construction_rocq(
    report: SubscriptGetitemConstructionReport,
) -> str:
    if report.schema_version != SUBSCRIPT_GETITEM_CONSTRUCTION_SCHEMA_VERSION:
        raise ValueError("unsupported subscript getitem construction schema")
    installation = report.installation
    constructor = report.cache_constructor
    execution = report.execution
    generic = report.generic_execution
    invalidation = report.invalidation
    type_sites = invalidation.type_sites
    result = report.verification_result
    if execution.has_recursion_guard:
        if (
            result.status != "proved"
            or report.verification_failure_regions
            or generic.specialized_push_decrements_without_check
        ):
            raise ValueError("guarded getitem verification classification changed")
        classification = '''
  Theorem source_getitem_recursion_guard_closes_failure_region :
    forall s,
      Recursion.source_guard s &&
      Nat.ltb 1
        (Recursion.recursion_remaining s) = true ->
      Recursion.contextual_refinement
        (Recursion.specialized_guarded s)
        (Recursion.generic_selected s).
  Proof.
    exact Recursion.guarded_entry_matches_generic.
  Qed.
'''
        classification_print = '''
Print Assumptions
  SubscriptGetitemConstructionExtracted.source_getitem_recursion_guard_closes_failure_region.
'''
    else:
        regions = report.verification_failure_regions
        if (
            result.status != "refuted"
            or result.missing_source_guard != "_CHECK_RECURSION_REMAINING"
            or len(regions) != 1
            or regions[0].bug_classification
            or not generic.specialized_push_decrements_without_check
        ):
            raise ValueError("getitem failure-region classification changed")
        classification = '''
  (** Source-linked verification failure.  The source extractor emits this
      theorem only after binding the guard-reachable generic call chain to
      [start_frame]/[_Py_EnterRecursivePy], binding the specialized action to
      unchecked [_PUSH_FRAME], and confirming that its guard sequence omits
      [_CHECK_RECURSION_REMAINING]. *)
  Theorem source_getitem_refinement_failure_region :
    Recursion.source_guard Recursion.recursion_counterexample = true /\\
    ~ Recursion.contextual_refinement
        (Recursion.specialized_unchecked Recursion.recursion_counterexample)
        (Recursion.generic_selected Recursion.recursion_counterexample).
  Proof.
    exact Recursion.missing_recursion_guard_refutes_refinement.
  Qed.
'''
        classification_print = '''
Print Assumptions
  SubscriptGetitemConstructionExtracted.source_getitem_refinement_failure_region.
'''
    return f'''(** Generated from CPython's BINARY_OP_SUBSCR_GETITEM
    installation, per-type cache construction, execution, and invalidation
    sources.  {report.cpython_version} ({report.commit}).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_subscr Require Import
  SubscriptGetitem SubscriptGetitemRecursion.

Import ListNotations.
Open Scope string_scope.

Module SubscriptGetitemConstructionExtracted.
  Import CPythonSubscriptGetitem.
  Module Recursion := CPythonSubscriptGetitemRecursion.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.

  Definition installation_source : string :=
    {_rocq_string(installation.source_file)}.
  Definition installation_function : string :=
    {_rocq_string(installation.function)}.
  Definition installation_function_line : nat :=
    {installation.function_source_line}.
  Definition descriptor_lookup_line : nat :=
    {installation.lookup_call.source_line}.
  Definition function_kind_line : nat :=
    {installation.function_kind_call.source_line}.
  Definition specialization_enabled_line : nat :=
    {installation.specialization_enabled_call.source_line}.
  Definition specialization_gate_protocol : string :=
    {_rocq_string(installation.specialization_gate_protocol)}.
  Definition cache_constructor_call_line : nat :=
    {installation.cache_constructor_call.source_line}.
  Definition install_call_line : nat := {installation.install_call.source_line}.
  Definition installation_switch_cases : list string :=
    {_string_list(list(installation.switch_cases))}.
  Definition installation_conditions : list string :=
    {_string_list([fact.condition for fact in installation.branch_facts])}.

  Definition cache_constructor_source : string :=
    {_rocq_string(constructor.source_file)}.
  Definition cache_constructor_function : string :=
    {_rocq_string(constructor.function)}.
  Definition cache_constructor_function_line : nat :=
    {constructor.function_source_line}.
  Definition rejection_condition : string :=
    {_rocq_string(constructor.rejection_condition)}.
  Definition rejection_return : string :=
    {_rocq_string(constructor.rejection_return)}.
  Definition rejection_source_line : nat :=
    {constructor.rejection_source_line}.
  Definition cache_constructor_lock_lines : list nat :=
    [{constructor.lock_begin_line}; {constructor.lock_end_line}].
  Definition function_version_getter_line : nat :=
    {constructor.version_getter.source_line}.
  Definition function_version_validator_line : nat :=
    {constructor.version_validator.source_line}.
  Definition getitem_pointer_write_line : nat :=
    {constructor.pointer_store.source_line}.
  Definition getitem_version_write_line : nat :=
    {constructor.version_store.source_line}.
  Definition cache_write_guard : string :=
    {_rocq_string(constructor.success_guard)}.
  Definition cache_write_guard_line : nat :=
    {constructor.success_guard_line}.
  Definition cache_constructor_return : string :=
    {_rocq_string(constructor.final_return)}.
  Definition cache_constructor_return_line : nat :=
    {constructor.final_return_line}.
  Definition excluded_feature_condition : string :=
    {_rocq_string(constructor.excluded_feature_condition)}.
  Definition excluded_feature_context : list string :=
    {_string_list(list(constructor.excluded_feature_context))}.

  Definition execution_source : string := {_rocq_string(execution.source_file)}.
  Definition execution_line : nat := {execution.source_line}.
  Definition execution_macro_parts : list string :=
    {_string_list(list(execution.macro_parts))}.
  Definition execution_guard_uops : list string :=
    {_string_list(list(execution.guard_uops))}.
  Definition execution_guard_conditions : list string :=
    {_string_list(list(execution.guard_conditions))}.
  Definition getitem_pointer_read_line : nat :=
    {execution.pointer_load.source_line}.
  Definition getitem_version_read_line : nat :=
    {execution.version_load.source_line}.
  Definition execution_assertions : list string :=
    {_string_list(list(execution.assertions))}.
  Definition frame_contract : string :=
    {_rocq_string(execution.trusted_contract)}.
  Definition execution_protocol : string :=
    {_rocq_string(execution.execution_protocol)}.
  Definition execution_has_recursion_guard : bool :=
    {str(execution.has_recursion_guard).lower()}.

  Definition selected_generic_call_chain : list string :=
    {_string_list(list(generic.selected_call_chain))}.
  Definition selected_generic_source_files : list string :=
    {_string_list([item.source_file for item in generic.selected_source_slices])}.
  Definition selected_generic_source_start_lines : list nat :=
    {_nat_list([item.start_line for item in generic.selected_source_slices])}.
  Definition selected_generic_source_end_lines : list nat :=
    {_nat_list([item.end_line for item in generic.selected_source_slices])}.
  Definition selected_generic_source_sha256 : list string :=
    {_string_list([item.content_sha256 for item in generic.selected_source_slices])}.
  Definition selected_generic_semantic_facts : list string :=
    {_string_list([item.semantic_fact for item in generic.selected_source_slices])}.
  Definition generic_start_frame_line : nat :=
    {generic.start_frame_line}.
  Definition generic_enter_recursive_line : nat :=
    {generic.enter_recursive_line}.
  Definition generic_recursive_check_line : nat :=
    {generic.recursive_check_line}.
  Definition generic_recursion_error_line : nat :=
    {generic.recursion_error_line}.
  Definition generic_entry_checks_recursion : bool :=
    {str(generic.generic_entry_checks_recursion).lower()}.
  Definition specialized_push_decrements_without_check : bool :=
    {str(generic.specialized_push_decrements_without_check).lower()}.

  Definition type_invalidation_source : string :=
    {_rocq_string(invalidation.type_source_file)}.
  Definition type_invalidation_functions : list string :=
    {_string_list([site.function for site in type_sites])}.
  Definition type_version_clear_lines : list nat :=
    {_nat_list([site.version_clear_line for site in type_sites])}.
  Definition getitem_pointer_clear_lines : list nat :=
    {_nat_list([site.pointer_clear.source_line for site in type_sites])}.
  Definition getitem_pointer_clear_guards : list string :=
    {_string_list([site.pointer_clear_guard for site in type_sites])}.
  Definition getitem_pointer_clear_guard_lines : list nat :=
    {_nat_list([site.pointer_clear_guard_line for site in type_sites])}.
  Definition recursive_subclass_clear_lines : list nat :=
    {_nat_list([line for site in type_sites for line in site.recursive_lines])}.

  Definition function_invalidation_source : string :=
    {_rocq_string(invalidation.function_source_file)}.
  Definition function_version_clearer : string :=
    {_rocq_string(invalidation.function_clearer)}.
  Definition function_version_clear_line : nat :=
    {invalidation.function_clear_line}.
  Definition function_version_mutators : list string :=
    {_string_list(list(invalidation.function_mutators))}.
  Definition function_mutator_clear_lines : list nat :=
    {_nat_list(list(invalidation.function_mutator_clear_lines))}.

  (** A typed successful source path.  The Python extractor creates this
      interface only after checking exact-Python-function selection,
      SIMPLE_FUNCTION, arity two, specialization enablement, nonzero type
      version, valid function version, and both per-type cache writes. *)
  Record SuccessfulSourcePath : Type := {{
    source_type_id : nat;
    source_type_version : nat;
    source_descriptor : py_function;
    source_type_version_nonzero : source_type_version <> 0;
    source_exact_python_function : bool;
    source_exact_python_function_valid :
      source_exact_python_function = true;
    source_simple_function : bool;
    source_simple_function_valid : source_simple_function = true;
    source_specialization_enabled : bool;
    source_specialization_enabled_valid :
      source_specialization_enabled = true;
    source_two_argument_code : function_arity source_descriptor = 2;
    source_function_version_valid : function_version source_descriptor <> 0;
  }}.

  Definition certify_initial_construction
      (path : SuccessfulSourcePath) : GetitemCacheConstruction :=
    {{| captured_type_id := source_type_id path;
       captured_type_version := source_type_version path;
       captured_descriptor := source_descriptor path;
       captured_type_version_nonzero := source_type_version_nonzero path;
       captured_descriptor_exact_function :=
         source_exact_python_function path;
       captured_descriptor_exact_function_valid :=
         source_exact_python_function_valid path;
       captured_simple_function := source_simple_function path;
       captured_simple_function_valid := source_simple_function_valid path;
       captured_specialization_enabled :=
         source_specialization_enabled path;
       captured_specialization_enabled_valid :=
         source_specialization_enabled_valid path;
       captured_descriptor_arity := source_two_argument_code path;
       captured_descriptor_version_valid :=
         source_function_version_valid path |}}.

  Theorem source_initial_cache_is_sound :
    forall path,
      getitem_cache_invariant
        (install_getitem_type (certify_initial_construction path)).
  Proof.
    intros path.
    apply installed_getitem_cache_invariant.
  Qed.

  (** The extractor locates both type-cache pointer clears, recursive
      subclass invalidation, and all critical function-version mutators.  The
      semantic adequacy of those C mechanisms remains the explicit hybrid
      premise, universally quantified because the opcode may later see a
      different heap type. *)
  Definition remaining_runtime_contract (world : RuntimeWorld) : Prop :=
    runtime_getitem_cache_contract world.

  Record InstalledInput : Type := {{
    installed_source_path : SuccessfulSourcePath;
    installed_world : RuntimeWorld;
    installed_state : State;
    installed_container_type_reachable :
      forall subscript container rest,
        stack installed_state = subscript :: VObject container :: rest ->
        reachable_type installed_world (object_type container);
    installed_runtime_contract : remaining_runtime_contract installed_world;
  }}.

  Definition certify_input (input : InstalledInput) : CertifiedInput :=
    {{| input_world := installed_world input;
       input_state := installed_state input;
       input_container_type_reachable :=
         installed_container_type_reachable input;
       input_cache_contract := installed_runtime_contract input |}}.

  Theorem certified_state_preserved :
    forall input,
      input_state (certify_input input) = installed_state input.
  Proof. reflexivity. Qed.

  Theorem source_runtime_cache_sound :
    forall input,
      getitem_cache_sound (installed_state input).
  Proof.
    intros input.
    rewrite <- (certified_state_preserved input).
    apply input_cache_sound.
  Qed.

{classification}

  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.
End SubscriptGetitemConstructionExtracted.

Print Assumptions
  SubscriptGetitemConstructionExtracted.source_initial_cache_is_sound.
Print Assumptions
  SubscriptGetitemConstructionExtracted.source_runtime_cache_sound.
{classification_print}
'''
