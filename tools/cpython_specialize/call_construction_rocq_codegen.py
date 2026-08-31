from __future__ import annotations

from .call_construction import (
    CALL_CONSTRUCTION_SCHEMA_VERSION,
    CallConstructionReport,
)


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _nat_list(values: list[int]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def _string_lists(values: list[list[str]]) -> str:
    return "[" + "; ".join(_string_list(value) for value in values) + "]"


def generate_call_construction_rocq(report: CallConstructionReport) -> str:
    if report.schema_version != CALL_CONSTRUCTION_SCHEMA_VERSION:
        raise ValueError(
            f"CALL construction schema changed: {report.schema_version}"
        )
    dispatcher = report.dispatcher
    bound_dispatcher = report.bound_method_dispatcher
    installation = report.installation
    execution = report.execution
    bound_execution = report.bound_method_execution
    general_execution = report.general_execution
    bound_general_execution = report.bound_method_general_execution
    non_py_installation = report.non_py_installation
    non_py_execution = report.non_py_execution
    builtin_installation = report.builtin_installation
    builtin_fast_execution = report.builtin_execution.fast
    builtin_keywords_execution = report.builtin_execution.fast_with_keywords
    descriptor_installation = report.method_descriptor_installation
    descriptor_executions = (
        report.method_descriptor_execution.fast,
        report.method_descriptor_execution.fast_with_keywords,
        report.method_descriptor_execution.noargs,
        report.method_descriptor_execution.one_arg,
    )
    one_arg_installation = report.one_arg_installation
    one_arg_executions = (
        report.one_arg_execution.type_one,
        report.one_arg_execution.str_one,
        report.one_arg_execution.tuple_one,
    )
    fixed_installation = report.fixed_purpose_installation
    fixed_executions = (
        report.fixed_purpose_execution.builtin_o,
        report.fixed_purpose_execution.length,
    )
    invalidation = report.invalidation
    return f'''(** Generated from CPython's Python-call dispatcher,
    inline-cache installation, execution, and function invalidation sources.
    {report.cpython_version} ({report.commit}).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallBuiltinFast CallMethodDescriptor
  CallOneArg CallFixedPurpose.

Import ListNotations.
Open Scope string_scope.

Module CallPyExactArgsConstructionExtracted.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallBuiltinFast CPythonCallMethodDescriptor CPythonCallOneArg
    CPythonCallFixedPurpose.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.

  Definition dispatcher_source : string :=
    {_rocq_string(dispatcher.source_file)}.
  Definition dispatcher_function : string :=
    {_rocq_string(dispatcher.function)}.
  Definition dispatcher_function_line : nat :=
    {dispatcher.function_source_line}.
  Definition dispatcher_exact_function_condition : string :=
    {_rocq_string(dispatcher.exact_function_condition)}.
  Definition dispatcher_exact_function_line : nat :=
    {dispatcher.exact_function_branch_line}.
  Definition dispatcher_python_call_line : nat :=
    {dispatcher.specialize_py_call.source_line}.
  Definition dispatcher_bound_method_condition : string :=
    {_rocq_string(bound_dispatcher.method_condition)}.
  Definition dispatcher_bound_method_line : nat :=
    {bound_dispatcher.method_branch_line}.
  Definition dispatcher_bound_function_binding : string :=
    {_rocq_string(bound_dispatcher.function_binding.expression)}.
  Definition dispatcher_bound_function_condition : string :=
    {_rocq_string(bound_dispatcher.function_condition)}.
  Definition dispatcher_bound_function_line : nat :=
    {bound_dispatcher.function_branch_line}.
  Definition dispatcher_bound_python_call_line : nat :=
    {bound_dispatcher.specialize_py_call.source_line}.

  Definition cache_layout_source : string :=
    {_rocq_string(report.cache_layout_source)}.
  Definition cache_field_names : list string :=
    {_string_list([field.name for field in report.cache_layout])}.
  Definition cache_field_offsets : list nat :=
    {_nat_list([field.offset for field in report.cache_layout])}.
  Definition cache_field_sizes : list nat :=
    {_nat_list([field.size for field in report.cache_layout])}.
  Definition cache_size : nat := {report.cache_size}.

  Definition installation_source : string :=
    {_rocq_string(installation.source_file)}.
  Definition installation_function : string :=
    {_rocq_string(installation.function)}.
  Definition installation_function_line : nat :=
    {installation.function_source_line}.
  Definition installation_failure_conditions : list string :=
    {_string_list([check.condition for check in installation.failure_checks])}.
  Definition installation_failure_lines : list nat :=
    {_nat_list([check.source_line for check in installation.failure_checks])}.
  Definition simple_function_condition : string :=
    {_rocq_string(installation.simple_function_condition)}.
  Definition simple_function_branch_line : nat :=
    {installation.simple_function_branch_line}.
  Definition selector_conditions : list string :=
    {_string_list([fact.condition for fact in installation.selector_facts])}.
  Definition selector_branches : list bool :=
    [{'; '.join('true' if fact.branch_taken else 'false' for fact in installation.selector_facts)}].
  Definition selector_origin_line : nat :=
    {installation.selector_origin_line}.
  Definition bound_method_selector_conditions : list string :=
    {_string_list([fact.condition for fact in installation.bound_method_selector_facts])}.
  Definition bound_method_selector_branches : list bool :=
    [{'; '.join('true' if fact.branch_taken else 'false' for fact in installation.bound_method_selector_facts)}].
  Definition bound_method_selector_origin_line : nat :=
    {installation.bound_method_selector_origin_line}.
  Definition general_selector_conditions : list string :=
    {_string_list([fact.condition for fact in installation.general_selector_facts])}.
  Definition general_selector_branches : list bool :=
    [{'; '.join('true' if fact.branch_taken else 'false' for fact in installation.general_selector_facts)}].
  Definition general_selector_origin_line : nat :=
    {installation.general_selector_origin_line}.
  Definition bound_method_general_selector_conditions : list string :=
    {_string_list([fact.condition for fact in installation.bound_method_general_selector_facts])}.
  Definition bound_method_general_selector_branches : list bool :=
    [{'; '.join('true' if fact.branch_taken else 'false' for fact in installation.bound_method_general_selector_facts)}].
  Definition bound_method_general_selector_origin_line : nat :=
    {installation.bound_method_general_selector_origin_line}.
  Definition function_version_write_line : nat :=
    {installation.cache_write.source_line}.
  Definition install_call_line : nat := {installation.install_call.source_line}.
  Definition installation_return_line : nat :=
    {installation.final_return_line}.

  Definition execution_source : string :=
    {_rocq_string(execution.source_file)}.
  Definition execution_line : nat := {execution.source_line}.
  Definition execution_macro_parts : list string :=
    {_string_list(list(execution.macro_parts))}.
  Definition execution_guard_conditions : list string :=
    {_string_list(list(execution.guard_conditions))}.
  Definition execution_guard_physical_offsets : list (list string) :=
    {_string_lists([list(values) for values in execution.guard_offset_expressions])}.
  Definition execution_runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in execution.runtime_effects
    ])}.
  Definition execution_cache_name : string :=
    {_rocq_string(execution.cache_name)}.
  Definition execution_cache_size : nat := {execution.cache_size}.
  Definition frame_contract : string :=
    {_rocq_string(execution.trusted_contract)}.

  Definition bound_method_execution_line : nat :=
    {bound_execution.source_line}.
  Definition bound_method_execution_macro_parts : list string :=
    {_string_list(list(bound_execution.macro_parts))}.
  Definition bound_method_execution_guard_conditions : list string :=
    {_string_list(list(bound_execution.guard_conditions))}.
  Definition bound_method_execution_guard_physical_offsets :
      list (list string) :=
    {_string_lists([list(values) for values in bound_execution.guard_offset_expressions])}.
  Definition bound_method_execution_runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in bound_execution.runtime_effects
    ])}.
  Definition bound_method_frame_contract : string :=
    {_rocq_string(bound_execution.trusted_contract)}.

  Definition general_execution_line : nat :=
    {general_execution.source_line}.
  Definition general_execution_macro_parts : list string :=
    {_string_list(list(general_execution.macro_parts))}.
  Definition general_execution_guard_conditions : list string :=
    {_string_list(list(general_execution.guard_conditions))}.
  Definition general_execution_guard_physical_offsets :
      list (list string) :=
    {_string_lists([list(values) for values in general_execution.guard_offset_expressions])}.
  Definition general_execution_runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in general_execution.runtime_effects
    ])}.
  Definition general_frame_contract : string :=
    {_rocq_string(general_execution.trusted_contract)}.

  Definition bound_method_general_execution_line : nat :=
    {bound_general_execution.source_line}.
  Definition bound_method_general_execution_macro_parts : list string :=
    {_string_list(list(bound_general_execution.macro_parts))}.
  Definition bound_method_general_execution_guard_conditions : list string :=
    {_string_list(list(bound_general_execution.guard_conditions))}.
  Definition bound_method_general_execution_guard_physical_offsets :
      list (list string) :=
    {_string_lists([list(values) for values in bound_general_execution.guard_offset_expressions])}.
  Definition bound_method_general_execution_runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in bound_general_execution.runtime_effects
    ])}.
  Definition bound_method_general_frame_contract : string :=
    {_rocq_string(bound_general_execution.trusted_contract)}.

  Definition non_py_installation_functions : list string :=
    {_string_list([site.function for site in non_py_installation.sites])}.
  Definition non_py_installation_lines : list nat :=
    {_nat_list([site.source_line for site in non_py_installation.sites])}.
  Definition non_py_dispatcher_branch_conditions : list string :=
    {_string_list([
        fact.condition
        for site in non_py_installation.sites
        if site.function == "_Py_Specialize_Call"
        for fact in site.branch_facts
    ])}.
  Definition non_py_dispatcher_branch_results : list bool :=
    [{'; '.join(
        'true' if fact.branch_taken else 'false'
        for site in non_py_installation.sites
        if site.function == "_Py_Specialize_Call"
        for fact in site.branch_facts
    )}].
  Definition non_py_execution_line : nat :=
    {non_py_execution.source_line}.
  Definition non_py_execution_macro_parts : list string :=
    {_string_list(list(non_py_execution.macro_parts))}.
  Definition non_py_execution_guard_conditions : list string :=
    {_string_list(list(non_py_execution.guard_conditions))}.
  Definition non_py_execution_guard_physical_offsets :
      list (list string) :=
    {_string_lists([list(values) for values in non_py_execution.guard_offset_expressions])}.
  Definition non_py_execution_runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in non_py_execution.runtime_effects
    ])}.
  Definition non_py_vectorcall_contract : string :=
    {_rocq_string(non_py_execution.trusted_contract)}.

  Definition builtin_fast_installation_function : string :=
    {_rocq_string(builtin_installation.fast.function)}.
  Definition builtin_fast_installation_line : nat :=
    {builtin_installation.fast.source_line}.
  Definition builtin_fast_installation_switch_cases : list string :=
    {_string_list(list(builtin_installation.fast.switch_cases))}.
  Definition builtin_keywords_installation_function : string :=
    {_rocq_string(builtin_installation.fast_with_keywords.function)}.
  Definition builtin_keywords_installation_line : nat :=
    {builtin_installation.fast_with_keywords.source_line}.
  Definition builtin_keywords_installation_switch_cases : list string :=
    {_string_list(list(builtin_installation.fast_with_keywords.switch_cases))}.

  Definition builtin_fast_execution_line : nat :=
    {builtin_fast_execution.source_line}.
  Definition builtin_fast_execution_macro_parts : list string :=
    {_string_list(list(builtin_fast_execution.macro_parts))}.
  Definition builtin_fast_execution_guard_conditions : list string :=
    {_string_list(list(builtin_fast_execution.guard_conditions))}.
  Definition builtin_fast_execution_guard_physical_offsets :
      list (list string) :=
    {_string_lists([list(values) for values in builtin_fast_execution.guard_offset_expressions])}.
  Definition builtin_fast_execution_runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in builtin_fast_execution.runtime_effects
    ])}.
  Definition builtin_fast_direct_contract : string :=
    {_rocq_string(builtin_fast_execution.trusted_contract)}.

  Definition builtin_keywords_execution_line : nat :=
    {builtin_keywords_execution.source_line}.
  Definition builtin_keywords_execution_macro_parts : list string :=
    {_string_list(list(builtin_keywords_execution.macro_parts))}.
  Definition builtin_keywords_execution_guard_conditions : list string :=
    {_string_list(list(builtin_keywords_execution.guard_conditions))}.
  Definition builtin_keywords_execution_guard_physical_offsets :
      list (list string) :=
    {_string_lists([list(values) for values in builtin_keywords_execution.guard_offset_expressions])}.
  Definition builtin_keywords_execution_runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in builtin_keywords_execution.runtime_effects
    ])}.
  Definition builtin_keywords_direct_contract : string :=
    {_rocq_string(builtin_keywords_execution.trusted_contract)}.

  Definition method_descriptor_installation_functions : list string :=
    {_string_list([
        descriptor_installation.fast.function,
        descriptor_installation.fast_with_keywords.function,
        descriptor_installation.noargs.function,
        descriptor_installation.one_arg.function,
    ])}.
  Definition method_descriptor_installation_lines : list nat :=
    {_nat_list([
        descriptor_installation.fast.source_line,
        descriptor_installation.fast_with_keywords.source_line,
        descriptor_installation.noargs.source_line,
        descriptor_installation.one_arg.source_line,
    ])}.
  Definition method_descriptor_installation_switch_cases :
      list (list string) :=
    {_string_lists([
        list(descriptor_installation.fast.switch_cases),
        list(descriptor_installation.fast_with_keywords.switch_cases),
        list(descriptor_installation.noargs.switch_cases),
        list(descriptor_installation.one_arg.switch_cases),
    ])}.
  Definition method_descriptor_execution_lines : list nat :=
    {_nat_list([execution.source_line for execution in descriptor_executions])}.
  Definition method_descriptor_execution_macro_parts :
      list (list string) :=
    {_string_lists([list(execution.macro_parts) for execution in descriptor_executions])}.
  Definition method_descriptor_execution_guard_conditions :
      list (list string) :=
    {_string_lists([list(execution.guard_conditions) for execution in descriptor_executions])}.
  Definition method_descriptor_execution_contracts : list string :=
    {_string_list([execution.trusted_contract for execution in descriptor_executions])}.

  Definition one_arg_installation_functions : list string :=
    {_string_list([
        one_arg_installation.type_one.function,
        one_arg_installation.str_one.function,
        one_arg_installation.tuple_one.function,
    ])}.
  Definition one_arg_installation_lines : list nat :=
    {_nat_list([
        one_arg_installation.type_one.source_line,
        one_arg_installation.str_one.source_line,
        one_arg_installation.tuple_one.source_line,
    ])}.
  Definition one_arg_selector_conditions : list (list string) :=
    {_string_lists([
        [fact.condition for fact in one_arg_installation.type_one.branch_facts],
        [fact.condition for fact in one_arg_installation.str_one.branch_facts],
        [fact.condition for fact in one_arg_installation.tuple_one.branch_facts],
    ])}.
  Definition one_arg_selector_results : list (list bool) :=
    [{'; '.join(
        '[' + '; '.join(
            'true' if fact.branch_taken else 'false'
            for fact in installation.branch_facts
        ) + ']'
        for installation in (
            one_arg_installation.type_one,
            one_arg_installation.str_one,
            one_arg_installation.tuple_one,
        )
    )}].
  Definition one_arg_execution_lines : list nat :=
    {_nat_list([execution.source_line for execution in one_arg_executions])}.
  Definition one_arg_execution_macro_parts : list (list string) :=
    {_string_lists([list(execution.macro_parts) for execution in one_arg_executions])}.
  Definition one_arg_execution_guard_conditions : list (list string) :=
    {_string_lists([list(execution.guard_conditions) for execution in one_arg_executions])}.
  Definition one_arg_execution_guard_physical_offsets :
      list (list (list string)) :=
    [{'; '.join(
        _string_lists([
            list(offsets) for offsets in execution.guard_offset_expressions
        ])
        for execution in one_arg_executions
    )}].
  Definition one_arg_execution_runtime_effects : list (list string) :=
    {_string_lists([
        [f"{effect.uop}:{effect.primitive}:{effect.classification}"
         for effect in execution.runtime_effects]
        for execution in one_arg_executions
    ])}.
  Definition one_arg_execution_contracts : list string :=
    {_string_list([execution.trusted_contract for execution in one_arg_executions])}.

  Definition fixed_purpose_installation_function : string :=
    {_rocq_string(fixed_installation.function)}.
  Definition fixed_purpose_function_nonnull_condition : string :=
    {_rocq_string(fixed_installation.function_nonnull_check.condition)}.
  Definition fixed_purpose_function_nonnull_line : nat :=
    {fixed_installation.function_nonnull_check.source_line}.
  Definition fixed_purpose_one_argument_condition : string :=
    {_rocq_string(fixed_installation.one_argument_check.condition)}.
  Definition fixed_purpose_one_argument_line : nat :=
    {fixed_installation.one_argument_check.source_line}.
  Definition fixed_purpose_len_selector_condition : string :=
    {_rocq_string(fixed_installation.len_selector_check.condition)}.
  Definition fixed_purpose_len_selector_line : nat :=
    {fixed_installation.len_selector_check.source_line}.
  Definition fixed_purpose_installation_lines : list nat :=
    {_nat_list([
        fixed_installation.builtin_o.source_line,
        fixed_installation.length.source_line,
    ])}.
  Definition fixed_purpose_selector_results : list bool :=
    [{'; '.join(
        'true' if site.branch_facts[0].branch_taken else 'false'
        for site in (fixed_installation.builtin_o, fixed_installation.length)
    )}].
  Definition fixed_purpose_switch_cases : list (list string) :=
    {_string_lists([
        list(fixed_installation.builtin_o.switch_cases),
        list(fixed_installation.length.switch_cases),
    ])}.
  Definition fixed_purpose_execution_lines : list nat :=
    {_nat_list([execution.source_line for execution in fixed_executions])}.
  Definition fixed_purpose_execution_macro_parts : list (list string) :=
    {_string_lists([list(execution.macro_parts) for execution in fixed_executions])}.
  Definition fixed_purpose_execution_guard_conditions : list (list string) :=
    {_string_lists([list(execution.guard_conditions) for execution in fixed_executions])}.
  Definition fixed_purpose_execution_guard_physical_offsets :
      list (list (list string)) :=
    [{'; '.join(
        _string_lists([
            list(offsets) for offsets in execution.guard_offset_expressions
        ])
        for execution in fixed_executions
    )}].
  Definition fixed_purpose_execution_runtime_effects : list (list string) :=
    {_string_lists([
        [f"{effect.uop}:{effect.primitive}:{effect.classification}"
         for effect in execution.runtime_effects]
        for execution in fixed_executions
    ])}.
  Definition fixed_purpose_execution_contracts : list string :=
    {_string_list([execution.trusted_contract for execution in fixed_executions])}.

  Definition invalidation_source : string :=
    {_rocq_string(invalidation.source_file)}.
  Definition function_version_clearer : string :=
    {_rocq_string(invalidation.clear_function)}.
  Definition function_version_clear_line : nat :=
    {invalidation.clear_line}.
  Definition function_version_mutators : list string :=
    {_string_list(list(invalidation.mutators))}.
  Definition function_mutator_clear_lines : list nat :=
    {_nat_list(list(invalidation.mutator_clear_lines))}.
  Definition invalidated_function_fields : list string :=
    {_string_list(list(invalidation.relevant_fields))}.

  (** Typed image of the successful source path.  The generated interface is
      emitted only after the extractor has checked the exact-function
      dispatcher edge, default vectorcall, SIMPLE_FUNCTION arity assignment,
      valid function version, inline-cache write, arity selector, and
      installation call. *)
  Inductive CallTarget : Type :=
  | PyExactArgs
  | BoundMethodExactArgs
  | PyGeneral
  | BoundMethodGeneral.

  Record SuccessfulSourcePath : Type := {{
    source_target : CallTarget;
    source_function_id : nat;
    source_function_version : nat;
    source_function_arity : nat;
    source_function_result : nat;
    source_oparg : nat;
    source_has_self : bool;
    source_selector_matches :
      match source_target with
      | PyExactArgs =>
          source_function_arity =
            source_oparg + (if source_has_self then 1 else 0)
      | BoundMethodExactArgs =>
          source_has_self = false /\\
          source_function_arity = source_oparg + 1
      | PyGeneral =>
          source_function_arity <>
            source_oparg + (if source_has_self then 1 else 0)
      | BoundMethodGeneral =>
          source_has_self = false /\\
          source_function_arity <> source_oparg + 1
      end;
    source_function_version_nonzero : source_function_version <> 0;
    source_exact_python_function : bool;
    source_exact_python_function_valid :
      source_exact_python_function = true;
    source_simple_function : bool;
    source_simple_function_valid : source_simple_function = true;
    source_default_vectorcall : bool;
    source_default_vectorcall_valid : source_default_vectorcall = true;
    source_specialization_enabled : bool;
    source_specialization_enabled_valid :
      source_specialization_enabled = true;
  }}.

  Definition certify_initial_construction
      (path : SuccessfulSourcePath) : PythonCallConstruction :=
    {{| captured_function_id := source_function_id path;
       captured_function_version := source_function_version path;
       captured_function_arity := source_function_arity path;
       captured_function_result := source_function_result path;
       captured_version_nonzero := source_function_version_nonzero path;
       captured_exact_python_function :=
         source_exact_python_function path;
       captured_exact_python_function_valid :=
         source_exact_python_function_valid path;
       captured_simple_function := source_simple_function path;
       captured_simple_function_valid :=
         source_simple_function_valid path;
       captured_default_vectorcall := source_default_vectorcall path;
       captured_default_vectorcall_valid :=
         source_default_vectorcall_valid path;
       captured_specialization_enabled :=
         source_specialization_enabled path;
       captured_specialization_enabled_valid :=
         source_specialization_enabled_valid path |}}.

  Theorem source_initial_call_contract :
    forall path,
      function_call_contract
        (installed_function (certify_initial_construction path)).
  Proof.
    intros path.
    apply installed_function_call_contract.
  Qed.

  Definition remaining_runtime_contract
      (world : RuntimeWorld) (cached_version : nat) : Prop :=
    runtime_call_contract world cached_version.

  Record InstalledInput : Type := {{
    installed_source_path : SuccessfulSourcePath;
    installed_world : RuntimeWorld;
    installed_state : State;
    installed_callable_reachable :
      forall view normalized_view function,
        decode_call installed_state = Some view ->
        normalize_call_view view = Some (normalized_view, function) ->
        reachable_function installed_world function;
    installed_runtime_contract :
      remaining_runtime_contract
        installed_world (cached_function_version installed_state);
  }}.

  Definition certify_input (input : InstalledInput) : CertifiedInput :=
    {{| input_world := installed_world input;
       input_state := installed_state input;
       input_callable_reachable := installed_callable_reachable input;
       input_runtime_contract := installed_runtime_contract input |}}.

  Theorem certified_state_preserved :
    forall input,
      input_state (certify_input input) = installed_state input.
  Proof. reflexivity. Qed.

  Theorem source_runtime_call_sound :
    forall input,
      call_cache_sound (installed_state input).
  Proof.
    intros input.
    rewrite <- (certified_state_preserved input).
    apply input_call_cache_sound.
  Qed.

  (** The four constructors are emitted only after the extractor has found
      all direct [CALL_NON_PY_GENERAL] installation routes in
      [specialize.c].  Raw-versus-generic vectorcall equivalence remains an
      explicit hybrid premise because arbitrary extension code lies beyond
      structural source extraction. *)
  Inductive NonPyInstallationRoute : Type :=
  | ClassFallback
  | MethodDescriptorFallback
  | CFunctionFallback
  | DispatcherFallback.

  Record SuccessfulNonPySourcePath : Type := {{
    source_non_py_route : NonPyInstallationRoute;
  }}.

  Record NonPyInstalledInput : Type := {{
    installed_non_py_source_path : SuccessfulNonPySourcePath;
    installed_non_py_state : NonPyState;
    installed_non_py_vectorcall_contract :
      external_vectorcall_contract installed_non_py_state;
  }}.

  Theorem source_non_py_runtime_sound :
    forall input,
      external_vectorcall_contract (installed_non_py_state input).
  Proof. intros input; exact (installed_non_py_vectorcall_contract input). Qed.

  (** These constructors are emitted only after [specialize_c_call]'s two
      calling-convention switch arms and their corresponding bytecode macros
      have been checked.  Native payload equality is supplied by CompCert;
      this input retains only generic-only observable boundary conditions. *)
  Inductive BuiltinInstallationRoute : Type :=
  | BuiltinFastRoute
  | BuiltinFastWithKeywordsRoute.

  Record SuccessfulBuiltinSourcePath : Type := {{
    source_builtin_route : BuiltinInstallationRoute;
  }}.

  Record BuiltinInstalledInput : Type := {{
    installed_builtin_source_path : SuccessfulBuiltinSourcePath;
    installed_builtin_state : BuiltinState;
    installed_builtin_observable_boundary :
      builtin_observable_boundary installed_builtin_state;
  }}.

  Theorem source_builtin_observable_boundary :
    forall input,
      builtin_observable_boundary (installed_builtin_state input).
  Proof.
    intros input; exact (installed_builtin_observable_boundary input).
  Qed.

  (** The four constructors are emitted only after the corresponding
      [specialize_method_descriptor] flag arms, receiver/arity guards,
      optional recursion guards, and direct-call effects have been checked. *)
  Inductive MethodDescriptorInstallationRoute : Type :=
  | MethodDescriptorFastRoute
  | MethodDescriptorFastWithKeywordsRoute
  | MethodDescriptorNoArgsRoute
  | MethodDescriptorOneArgRoute.

  Record SuccessfulMethodDescriptorSourcePath : Type := {{
    source_method_descriptor_route : MethodDescriptorInstallationRoute;
  }}.

  Record MethodDescriptorInstalledInput : Type := {{
    installed_method_descriptor_source_path :
      SuccessfulMethodDescriptorSourcePath;
    installed_method_descriptor_state : MethodDescriptorState;
    installed_method_descriptor_observable_boundary :
      method_descriptor_observable_boundary installed_method_descriptor_state;
  }}.

  Theorem source_method_descriptor_observable_boundary :
    forall input,
      method_descriptor_observable_boundary
        (installed_method_descriptor_state input).
  Proof.
    intros input.
    exact (installed_method_descriptor_observable_boundary input).
  Qed.

  (** The indexed constructors are emitted only after
      [specialize_class_call]'s immutable exact-builtin branches establish
      [nargs = 1] and [oparg = 1], and the three corresponding execution
      macros have been checked.  The index prevents a source path for one
      builtin class from being reused for another specialization. *)
  Inductive SuccessfulOneArgSourcePath : OneArgKind -> Type :=
  | TypeOneSourcePath : SuccessfulOneArgSourcePath CallTypeOne
  | StrOneSourcePath : SuccessfulOneArgSourcePath CallStrOne
  | TupleOneSourcePath : SuccessfulOneArgSourcePath CallTupleOne.

  Record OneArgInstalledInput (kind : OneArgKind) : Type := {{
    installed_one_arg_source_path : SuccessfulOneArgSourcePath kind;
    installed_one_arg_state : OneArgState;
    installed_one_arg_arity :
      oparg (one_arg_machine_state installed_one_arg_state) = 1;
    installed_one_arg_direct_contract :
      one_arg_direct_contract kind installed_one_arg_state;
  }}.

  Arguments installed_one_arg_source_path {{kind}} _.
  Arguments installed_one_arg_state {{kind}} _.
  Arguments installed_one_arg_arity {{kind}} _.
  Arguments installed_one_arg_direct_contract {{kind}} _.

  Theorem source_one_arg_arity_sound :
    forall kind (input : OneArgInstalledInput kind),
      oparg (one_arg_machine_state (installed_one_arg_state input)) = 1.
  Proof. intros kind input; exact (installed_one_arg_arity input). Qed.

  Theorem source_one_arg_runtime_sound :
    forall kind (input : OneArgInstalledInput kind),
      one_arg_direct_contract kind (installed_one_arg_state input).
  Proof.
    intros kind input.
    exact (installed_one_arg_direct_contract input).
  Qed.

  (** The two constructors are emitted only after the extractor checks the
      dominating non-null C-function and one-argument returns, the [METH_O]
      switch arm, the len-identity selector, and both execution macros.  The
      index prevents CALL_LEN's installed arity fact from being reused as
      CALL_BUILTIN_O's function-pointer fact (or conversely). *)
  Inductive SuccessfulFixedPurposeSourcePath :
      FixedPurposeKind -> Type :=
  | BuiltinOSourcePath :
      SuccessfulFixedPurposeSourcePath CallBuiltinO
  | LenSourcePath : SuccessfulFixedPurposeSourcePath CallLen.

  Record FixedPurposeInstalledInput
      (kind : FixedPurposeKind) : Type := {{
    installed_fixed_source_path : SuccessfulFixedPurposeSourcePath kind;
    installed_fixed_state : FixedPurposeState;
    installed_fixed_source_precondition :
      fixed_source_precondition kind installed_fixed_state;
    installed_fixed_direct_contract :
      fixed_direct_contract kind installed_fixed_state;
  }}.

  Arguments installed_fixed_source_path {{kind}} _.
  Arguments installed_fixed_state {{kind}} _.
  Arguments installed_fixed_source_precondition {{kind}} _.
  Arguments installed_fixed_direct_contract {{kind}} _.

  Theorem source_fixed_precondition_sound :
    forall kind (input : FixedPurposeInstalledInput kind),
      fixed_source_precondition kind (installed_fixed_state input).
  Proof.
    intros kind input.
    exact (installed_fixed_source_precondition input).
  Qed.

  Theorem source_fixed_runtime_sound :
    forall kind (input : FixedPurposeInstalledInput kind),
      fixed_direct_contract kind (installed_fixed_state input).
  Proof.
    intros kind input.
    exact (installed_fixed_direct_contract input).
  Qed.

  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.
End CallPyExactArgsConstructionExtracted.

Print Assumptions
  CallPyExactArgsConstructionExtracted.source_initial_call_contract.
Print Assumptions
  CallPyExactArgsConstructionExtracted.source_runtime_call_sound.
Print Assumptions
  CallPyExactArgsConstructionExtracted.source_non_py_runtime_sound.
Print Assumptions
  CallPyExactArgsConstructionExtracted.source_builtin_observable_boundary.
Print Assumptions
  CallPyExactArgsConstructionExtracted.source_method_descriptor_observable_boundary.
Print Assumptions
  CallPyExactArgsConstructionExtracted.source_one_arg_arity_sound.
Print Assumptions
  CallPyExactArgsConstructionExtracted.source_one_arg_runtime_sound.
Print Assumptions
  CallPyExactArgsConstructionExtracted.source_fixed_precondition_sound.
Print Assumptions
  CallPyExactArgsConstructionExtracted.source_fixed_runtime_sound.
'''
