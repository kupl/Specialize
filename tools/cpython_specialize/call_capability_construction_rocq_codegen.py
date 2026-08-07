from __future__ import annotations

from .call_capability_construction import (
    CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
    BuiltinFastCallConstructionReport,
    FixedPurposeOneArgCallConstructionReport,
    MethodDescriptorCallConstructionReport,
    NonPythonGeneralCallConstructionReport,
    OneArgBuiltinClassCallConstructionReport,
    PythonFrameCallConstructionReport,
)


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _header(report: object, module: str, imports: str) -> str:
    schema = getattr(report, "schema_version")
    if schema != CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION:
        raise ValueError(f"CALL capability construction schema changed: {schema}")
    version = getattr(report, "cpython_version")
    commit = getattr(report, "commit")
    return f'''(** Generated from one source-isolated CPython CALL capability.
    {version} ({commit}).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import {imports}.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import {" ".join("CPython" + item for item in imports.split())}.

  Definition source_version : string := {_rocq_string(version)}.
  Definition source_commit : string := {_rocq_string(commit)}.
'''


def generate_python_frame_call_construction_rocq(
    report: PythonFrameCallConstructionReport,
) -> str:
    module = "CallPythonFrameConstructionExtracted"
    return _header(report, module, "CallPyExactArgs") + r'''
  Inductive CallTarget : Type :=
  | PyExactArgs
  | BoundMethodExactArgs
  | PyGeneral
  | BoundMethodGeneral.

  Record SuccessfulSourcePath : Type := {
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
          source_has_self = false /\
          source_function_arity = source_oparg + 1
      | PyGeneral =>
          source_function_arity <>
            source_oparg + (if source_has_self then 1 else 0)
      | BoundMethodGeneral =>
          source_has_self = false /\
          source_function_arity <> source_oparg + 1
      end;
    source_function_version_nonzero : source_function_version <> 0;
    source_exact_python_function : bool;
    source_exact_python_function_valid : source_exact_python_function = true;
    source_simple_function : bool;
    source_simple_function_valid : source_simple_function = true;
    source_default_vectorcall : bool;
    source_default_vectorcall_valid : source_default_vectorcall = true;
    source_specialization_enabled : bool;
    source_specialization_enabled_valid :
      source_specialization_enabled = true;
  }.

  Definition certify_initial_construction
      (path : SuccessfulSourcePath) : PythonCallConstruction :=
    {| captured_function_id := source_function_id path;
       captured_function_version := source_function_version path;
       captured_function_arity := source_function_arity path;
       captured_function_result := source_function_result path;
       captured_version_nonzero := source_function_version_nonzero path;
       captured_exact_python_function := source_exact_python_function path;
       captured_exact_python_function_valid :=
         source_exact_python_function_valid path;
       captured_simple_function := source_simple_function path;
       captured_simple_function_valid := source_simple_function_valid path;
       captured_default_vectorcall := source_default_vectorcall path;
       captured_default_vectorcall_valid :=
         source_default_vectorcall_valid path;
       captured_specialization_enabled := source_specialization_enabled path;
       captured_specialization_enabled_valid :=
         source_specialization_enabled_valid path |}.

  Theorem source_initial_call_contract :
    forall path,
      function_call_contract
        (installed_function (certify_initial_construction path)).
  Proof. intros path; apply installed_function_call_contract. Qed.

  Definition remaining_runtime_contract
      (world : RuntimeWorld) (cached_version : nat) : Prop :=
    runtime_call_contract world cached_version.

  Record InstalledInput : Type := {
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
  }.

  Definition certify_input (input : InstalledInput) : CertifiedInput :=
    {| input_world := installed_world input;
       input_state := installed_state input;
       input_callable_reachable := installed_callable_reachable input;
       input_runtime_contract := installed_runtime_contract input |}.

  Theorem certified_state_preserved :
    forall input, input_state (certify_input input) = installed_state input.
  Proof. reflexivity. Qed.

  Theorem source_runtime_call_sound :
    forall input, call_cache_sound (installed_state input).
  Proof.
    intros input; rewrite <- (certified_state_preserved input).
    apply input_call_cache_sound.
  Qed.
End CallPythonFrameConstructionExtracted.

Print Assumptions
  CallPythonFrameConstructionExtracted.source_initial_call_contract.
Print Assumptions
  CallPythonFrameConstructionExtracted.source_runtime_call_sound.
'''


def generate_non_python_general_call_construction_rocq(
    report: NonPythonGeneralCallConstructionReport,
) -> str:
    module = "CallNonPythonGeneralConstructionExtracted"
    return _header(report, module, "CallNonPyGeneral") + r'''
  Inductive NonPyInstallationRoute : Type :=
  | ClassFallback | MethodDescriptorFallback
  | CFunctionFallback | DispatcherFallback.

  Record SuccessfulNonPySourcePath : Type := {
    source_non_py_route : NonPyInstallationRoute;
  }.
  Record NonPyInstalledInput : Type := {
    installed_non_py_source_path : SuccessfulNonPySourcePath;
    installed_non_py_state : NonPyState;
    installed_non_py_vectorcall_contract :
      external_vectorcall_contract installed_non_py_state;
  }.
  Theorem source_non_py_runtime_sound :
    forall input, external_vectorcall_contract (installed_non_py_state input).
  Proof. intros input; exact (installed_non_py_vectorcall_contract input). Qed.
End CallNonPythonGeneralConstructionExtracted.
Print Assumptions
  CallNonPythonGeneralConstructionExtracted.source_non_py_runtime_sound.
'''


def generate_builtin_fast_call_construction_rocq(
    report: BuiltinFastCallConstructionReport,
) -> str:
    module = "CallBuiltinFastConstructionExtracted"
    return _header(report, module, "CallBuiltinFast") + r'''
  Inductive BuiltinInstallationRoute : Type :=
  | BuiltinFastRoute | BuiltinFastWithKeywordsRoute.
  Record SuccessfulBuiltinSourcePath : Type := {
    source_builtin_route : BuiltinInstallationRoute;
  }.
  Record BuiltinInstalledInput : Type := {
    installed_builtin_source_path : SuccessfulBuiltinSourcePath;
    installed_builtin_state : BuiltinState;
    installed_builtin_direct_contract :
      builtin_direct_contract installed_builtin_state;
  }.
  Theorem source_builtin_runtime_sound :
    forall input, builtin_direct_contract (installed_builtin_state input).
  Proof. intros input; exact (installed_builtin_direct_contract input). Qed.
End CallBuiltinFastConstructionExtracted.
Print Assumptions CallBuiltinFastConstructionExtracted.source_builtin_runtime_sound.
'''


def generate_method_descriptor_call_construction_rocq(
    report: MethodDescriptorCallConstructionReport,
) -> str:
    module = "CallMethodDescriptorConstructionExtracted"
    return _header(report, module, "CallMethodDescriptor") + r'''
  Inductive MethodDescriptorInstallationRoute : Type :=
  | MethodDescriptorFastRoute | MethodDescriptorFastWithKeywordsRoute
  | MethodDescriptorNoArgsRoute | MethodDescriptorOneArgRoute.
  Record SuccessfulMethodDescriptorSourcePath : Type := {
    source_method_descriptor_route : MethodDescriptorInstallationRoute;
  }.
  Record MethodDescriptorInstalledInput : Type := {
    installed_method_descriptor_source_path :
      SuccessfulMethodDescriptorSourcePath;
    installed_method_descriptor_state : MethodDescriptorState;
    installed_method_descriptor_direct_contract :
      method_descriptor_direct_contract installed_method_descriptor_state;
  }.
  Theorem source_method_descriptor_runtime_sound :
    forall input,
      method_descriptor_direct_contract
        (installed_method_descriptor_state input).
  Proof.
    intros input; exact (installed_method_descriptor_direct_contract input).
  Qed.
End CallMethodDescriptorConstructionExtracted.
Print Assumptions
  CallMethodDescriptorConstructionExtracted.source_method_descriptor_runtime_sound.
'''


def generate_one_arg_builtin_class_call_construction_rocq(
    report: OneArgBuiltinClassCallConstructionReport,
) -> str:
    module = "CallOneArgBuiltinClassConstructionExtracted"
    return _header(report, module, "CallPyExactArgs CallOneArg") + r'''
  Inductive SuccessfulOneArgSourcePath : OneArgKind -> Type :=
  | TypeOneSourcePath : SuccessfulOneArgSourcePath CallTypeOne
  | StrOneSourcePath : SuccessfulOneArgSourcePath CallStrOne
  | TupleOneSourcePath : SuccessfulOneArgSourcePath CallTupleOne.
  Record OneArgInstalledInput (kind : OneArgKind) : Type := {
    installed_one_arg_source_path : SuccessfulOneArgSourcePath kind;
    installed_one_arg_state : OneArgState;
    installed_one_arg_arity :
      oparg (one_arg_machine_state installed_one_arg_state) = 1;
    installed_one_arg_direct_contract :
      one_arg_direct_contract kind installed_one_arg_state;
  }.
  Arguments installed_one_arg_source_path {kind} _.
  Arguments installed_one_arg_state {kind} _.
  Arguments installed_one_arg_arity {kind} _.
  Arguments installed_one_arg_direct_contract {kind} _.
  Theorem source_one_arg_arity_sound :
    forall kind (input : OneArgInstalledInput kind),
      oparg (one_arg_machine_state (installed_one_arg_state input)) = 1.
  Proof. intros kind input; exact (installed_one_arg_arity input). Qed.
  Theorem source_one_arg_runtime_sound :
    forall kind (input : OneArgInstalledInput kind),
      one_arg_direct_contract kind (installed_one_arg_state input).
  Proof. intros kind input; exact (installed_one_arg_direct_contract input). Qed.
End CallOneArgBuiltinClassConstructionExtracted.
Print Assumptions
  CallOneArgBuiltinClassConstructionExtracted.source_one_arg_runtime_sound.
'''


def generate_fixed_purpose_one_arg_call_construction_rocq(
    report: FixedPurposeOneArgCallConstructionReport,
) -> str:
    module = "CallFixedPurposeOneArgConstructionExtracted"
    return _header(report, module, "CallFixedPurpose") + r'''
  Inductive SuccessfulFixedPurposeSourcePath : FixedPurposeKind -> Type :=
  | BuiltinOSourcePath : SuccessfulFixedPurposeSourcePath CallBuiltinO
  | LenSourcePath : SuccessfulFixedPurposeSourcePath CallLen.
  Record FixedPurposeInstalledInput (kind : FixedPurposeKind) : Type := {
    installed_fixed_source_path : SuccessfulFixedPurposeSourcePath kind;
    installed_fixed_state : FixedPurposeState;
    installed_fixed_source_precondition :
      fixed_source_precondition kind installed_fixed_state;
    installed_fixed_direct_contract :
      fixed_direct_contract kind installed_fixed_state;
  }.
  Arguments installed_fixed_source_path {kind} _.
  Arguments installed_fixed_state {kind} _.
  Arguments installed_fixed_source_precondition {kind} _.
  Arguments installed_fixed_direct_contract {kind} _.
  Theorem source_fixed_precondition_sound :
    forall kind (input : FixedPurposeInstalledInput kind),
      fixed_source_precondition kind (installed_fixed_state input).
  Proof. intros kind input; exact (installed_fixed_source_precondition input). Qed.
  Theorem source_fixed_runtime_sound :
    forall kind (input : FixedPurposeInstalledInput kind),
      fixed_direct_contract kind (installed_fixed_state input).
  Proof. intros kind input; exact (installed_fixed_direct_contract input). Qed.
End CallFixedPurposeOneArgConstructionExtracted.
Print Assumptions
  CallFixedPurposeOneArgConstructionExtracted.source_fixed_runtime_sound.
'''


def generate_call_capability_compatibility_rocq() -> str:
    """Expose the historical combined API as transparent aliases.

    The source certificates remain six independent libraries.  This facade
    exists only while the higher-level CRIS context module is being split; it
    introduces no new theorem and every definition is convertible to the
    corresponding capability-owned definition.
    """

    return r'''(** Compatibility facade over independently generated CALL
    capability certificates.  No source fact or theorem is introduced here. *)
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallBuiltinFast CallMethodDescriptor
  CallOneArg CallFixedPurpose.
From CRIS.cpython_call.generated Require Import
  CallPythonFrameConstructionExtracted
  CallNonPythonGeneralConstructionExtracted
  CallBuiltinFastConstructionExtracted
  CallMethodDescriptorConstructionExtracted
  CallOneArgBuiltinClassConstructionExtracted
  CallFixedPurposeOneArgConstructionExtracted.

Module CallPyExactArgsConstructionExtracted.
  Definition InstalledInput :=
    CallPythonFrameConstructionExtracted.InstalledInput.
  Definition installed_state :=
    CallPythonFrameConstructionExtracted.installed_state.
  Definition source_initial_call_contract :=
    CallPythonFrameConstructionExtracted.source_initial_call_contract.
  Definition source_runtime_call_sound :=
    CallPythonFrameConstructionExtracted.source_runtime_call_sound.

  Definition NonPyInstalledInput :=
    CallNonPythonGeneralConstructionExtracted.NonPyInstalledInput.
  Definition installed_non_py_state :=
    CallNonPythonGeneralConstructionExtracted.installed_non_py_state.
  Definition source_non_py_runtime_sound :=
    CallNonPythonGeneralConstructionExtracted.source_non_py_runtime_sound.

  Definition BuiltinInstalledInput :=
    CallBuiltinFastConstructionExtracted.BuiltinInstalledInput.
  Definition installed_builtin_state :=
    CallBuiltinFastConstructionExtracted.installed_builtin_state.
  Definition source_builtin_runtime_sound :=
    CallBuiltinFastConstructionExtracted.source_builtin_runtime_sound.

  Definition MethodDescriptorInstalledInput :=
    CallMethodDescriptorConstructionExtracted.MethodDescriptorInstalledInput.
  Definition installed_method_descriptor_state :=
    CallMethodDescriptorConstructionExtracted.installed_method_descriptor_state.
  Definition source_method_descriptor_runtime_sound :=
    CallMethodDescriptorConstructionExtracted.source_method_descriptor_runtime_sound.

  Definition OneArgInstalledInput :=
    CallOneArgBuiltinClassConstructionExtracted.OneArgInstalledInput.
  Definition installed_one_arg_state :=
    @CallOneArgBuiltinClassConstructionExtracted.installed_one_arg_state.
  Arguments installed_one_arg_state {kind} _.
  Definition source_one_arg_arity_sound :=
    CallOneArgBuiltinClassConstructionExtracted.source_one_arg_arity_sound.
  Definition source_one_arg_runtime_sound :=
    CallOneArgBuiltinClassConstructionExtracted.source_one_arg_runtime_sound.

  Definition FixedPurposeInstalledInput :=
    CallFixedPurposeOneArgConstructionExtracted.FixedPurposeInstalledInput.
  Definition installed_fixed_state :=
    @CallFixedPurposeOneArgConstructionExtracted.installed_fixed_state.
  Arguments installed_fixed_state {kind} _.
  Definition source_fixed_precondition_sound :=
    CallFixedPurposeOneArgConstructionExtracted.source_fixed_precondition_sound.
  Definition source_fixed_runtime_sound :=
    CallFixedPurposeOneArgConstructionExtracted.source_fixed_runtime_sound.
End CallPyExactArgsConstructionExtracted.
'''
