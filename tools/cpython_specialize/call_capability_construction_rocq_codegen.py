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
from .call_frame_component_construction import (
    CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION,
)
from .call_fixed_component_construction import (
    CALL_FIXED_CONSTRUCTION_SCHEMA_VERSION,
)
from .call_one_arg_component_construction import (
    CALL_ONE_ARG_CONSTRUCTION_SCHEMA_VERSION,
)


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _header(report: object, module: str, imports: str) -> str:
    schema = getattr(report, "schema_version")
    expected_schema = (
        CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION
        if module == "CallPythonFrameConstructionExtracted"
        else (
            CALL_FIXED_CONSTRUCTION_SCHEMA_VERSION
            if module == "CallFixedPurposeOneArgConstructionExtracted"
            else (
                CALL_ONE_ARG_CONSTRUCTION_SCHEMA_VERSION
                if module
                == "CallOneArgBuiltinClassConstructionExtracted"
                else CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION
            )
        )
    )
    if schema != expected_schema:
        raise ValueError(f"CALL capability construction schema changed: {schema}")
    version = getattr(report, "cpython_version")
    commit = getattr(report, "commit")
    return f'''(** Generated from one source-isolated CPython CALL capability.
    {version} ({commit}).  Do not edit. *)
From Stdlib Require Import List String Bool Arith Lia.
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
    source_function_version_first_valid : 2 <= source_function_version;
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

  Record InstalledInput : Type := {
    installed_source_path : SuccessfulSourcePath;
    installed_state : State;
    installed_cache_matches_source :
      cached_function_version installed_state =
        source_function_version installed_source_path;
    installed_cache_history :
      forall view normalized_view function,
        decode_call installed_state = Some view ->
        normalize_call_view view = Some (normalized_view, function) ->
        function_version_cache_history
          (cached_function_version installed_state)
          (source_default_vectorcall installed_source_path)
          function;
    installed_frame_contract : call_frame_sound installed_state;
  }.

  Theorem source_cached_version_first_valid :
    forall input, 2 <= cached_function_version (installed_state input).
  Proof.
    intros input.
    rewrite (installed_cache_matches_source input).
    exact (source_function_version_first_valid
      (installed_source_path input)).
  Qed.

  Theorem source_runtime_version_cache_sound :
    forall input, call_version_cache_sound (installed_state input).
  Proof.
    intros input view normalized_view function
      Hdecode Hnormalized Hversion.
    pose proof (installed_cache_history input
      view normalized_view function Hdecode Hnormalized) as Hhistory.
    inversion Hhistory as
      [current Hlive Hdefault | current Hcleared]; subst.
    - unfold function_cache_contract.
      rewrite Hdefault.
      exact (source_default_vectorcall_valid
        (installed_source_path input)).
    - apply Nat.eqb_eq in Hversion.
      pose proof (source_cached_version_first_valid input) as Hvalid.
      lia.
  Qed.

  Theorem source_runtime_frame_sound :
    forall input, call_frame_sound (installed_state input).
  Proof. intros input; exact (installed_frame_contract input). Qed.

  Theorem source_runtime_call_sound :
    forall input, call_cache_sound (installed_state input).
  Proof.
    intros input.
    apply call_cache_sound_from_components.
    - apply source_runtime_version_cache_sound.
    - apply source_runtime_frame_sound.
  Qed.
End CallPythonFrameConstructionExtracted.

Print Assumptions
  CallPythonFrameConstructionExtracted.source_initial_call_contract.
Print Assumptions
  CallPythonFrameConstructionExtracted.source_runtime_version_cache_sound.
Print Assumptions
  CallPythonFrameConstructionExtracted.source_runtime_frame_sound.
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
  | BuiltinFastRoute | BuiltinFastWithKeywordsRoute | BuiltinORoute.
  Record SuccessfulBuiltinSourcePath : Type := {
    source_builtin_route : BuiltinInstallationRoute;
  }.
  Record BuiltinInstalledInput : Type := {
    installed_builtin_source_path : SuccessfulBuiltinSourcePath;
    installed_builtin_state : BuiltinState;
    installed_builtin_observable_boundary :
      builtin_observable_boundary installed_builtin_state;
  }.
  Theorem source_builtin_observable_boundary :
    forall input, builtin_observable_boundary (installed_builtin_state input).
  Proof.
    intros input; exact (installed_builtin_observable_boundary input).
  Qed.
End CallBuiltinFastConstructionExtracted.
Print Assumptions
  CallBuiltinFastConstructionExtracted.source_builtin_observable_boundary.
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
    installed_method_descriptor_observable_boundary :
      method_descriptor_observable_boundary installed_method_descriptor_state;
  }.
  Theorem source_method_descriptor_observable_boundary :
    forall input,
      method_descriptor_observable_boundary
        (installed_method_descriptor_state input).
  Proof.
    intros input.
    exact (installed_method_descriptor_observable_boundary input).
  Qed.
End CallMethodDescriptorConstructionExtracted.
Print Assumptions
  CallMethodDescriptorConstructionExtracted.source_method_descriptor_observable_boundary.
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

  (** The CompCert path does not inherit the historical whole-call equality
      above.  It carries only source-installed arity plus the observable
      result-validation/periodic boundary selected for this exact builtin. *)
  Record OneArgObservableInstalledInput (kind : OneArgKind) : Type := {
    installed_observable_one_arg_source_path :
      SuccessfulOneArgSourcePath kind;
    installed_observable_one_arg_state : OneArgState;
    installed_observable_one_arg_arity :
      oparg
        (one_arg_machine_state installed_observable_one_arg_state) = 1;
    installed_observable_one_arg_boundary :
      one_arg_observable_boundary
        kind installed_observable_one_arg_state;
  }.
  Arguments installed_observable_one_arg_source_path {kind} _.
  Arguments installed_observable_one_arg_state {kind} _.
  Arguments installed_observable_one_arg_arity {kind} _.
  Arguments installed_observable_one_arg_boundary {kind} _.
  Theorem source_observable_one_arg_arity_sound :
    forall kind (input : OneArgObservableInstalledInput kind),
      oparg
        (one_arg_machine_state
          (installed_observable_one_arg_state input)) = 1.
  Proof.
    intros kind input. exact (installed_observable_one_arg_arity input).
  Qed.
  Theorem source_one_arg_observable_boundary_sound :
    forall kind (input : OneArgObservableInstalledInput kind),
      one_arg_observable_boundary kind
        (installed_observable_one_arg_state input).
  Proof.
    intros kind input. exact (installed_observable_one_arg_boundary input).
  Qed.
End CallOneArgBuiltinClassConstructionExtracted.
Print Assumptions
  CallOneArgBuiltinClassConstructionExtracted.source_one_arg_runtime_sound.
Print Assumptions
  CallOneArgBuiltinClassConstructionExtracted.source_one_arg_observable_boundary_sound.
'''


def generate_fixed_purpose_one_arg_call_construction_rocq(
    report: FixedPurposeOneArgCallConstructionReport,
) -> str:
    module = "CallFixedPurposeOneArgConstructionExtracted"
    return _header(
        report, module, "CallNonPyGeneral CallFixedPurpose"
    ) + r'''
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

  (** CALL_LEN's CompCert path must not inherit the historical whole-call
      equality stored in [FixedPurposeInstalledInput].  Its input carries
      only the extracted arity fact, the cache-identity adequacy frontier,
      the two source-derived generic residual conditions, and periodic
      quiescence. *)
  Record FixedPurposeLenInstalledInput : Type := {
    installed_len_source_path : SuccessfulFixedPurposeSourcePath CallLen;
    installed_len_state : FixedPurposeState;
    installed_len_source_precondition :
      fixed_source_precondition CallLen installed_len_state;
    installed_len_cache_adequacy :
      fixed_len_cache_adequate installed_len_state = true;
    installed_len_recursion_entry :
      fixed_len_generic_recursion_entry installed_len_state = true;
    installed_len_result_validation :
      fixed_len_result_validation_preserves installed_len_state = true;
    installed_len_periodic_quiescence :
      periodic_exception (fixed_non_py_state installed_len_state) = None;
  }.
  Theorem source_fixed_len_precondition_sound :
    forall input : FixedPurposeLenInstalledInput,
      fixed_source_precondition CallLen (installed_len_state input).
  Proof. intros input; exact (installed_len_source_precondition input). Qed.
  Theorem source_fixed_len_observable_boundary_sound :
    forall input : FixedPurposeLenInstalledInput,
      fixed_len_observable_boundary (installed_len_state input).
  Proof.
    intros input. repeat split.
    - exact (installed_len_cache_adequacy input).
    - exact (installed_len_recursion_entry input).
    - exact (installed_len_result_validation input).
    - exact (installed_len_periodic_quiescence input).
  Qed.
End CallFixedPurposeOneArgConstructionExtracted.
Print Assumptions
  CallFixedPurposeOneArgConstructionExtracted.source_fixed_runtime_sound.
Print Assumptions
  CallFixedPurposeOneArgConstructionExtracted.source_fixed_len_observable_boundary_sound.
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
  Definition source_builtin_observable_boundary :=
    CallBuiltinFastConstructionExtracted.source_builtin_observable_boundary.

  Definition MethodDescriptorInstalledInput :=
    CallMethodDescriptorConstructionExtracted.MethodDescriptorInstalledInput.
  Definition installed_method_descriptor_state :=
    CallMethodDescriptorConstructionExtracted.installed_method_descriptor_state.
  Definition source_method_descriptor_observable_boundary :=
    CallMethodDescriptorConstructionExtracted.source_method_descriptor_observable_boundary.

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
  Definition FixedPurposeLenInstalledInput :=
    CallFixedPurposeOneArgConstructionExtracted.FixedPurposeLenInstalledInput.
  Definition installed_len_state :=
    CallFixedPurposeOneArgConstructionExtracted.installed_len_state.
  Definition source_fixed_len_precondition_sound :=
    CallFixedPurposeOneArgConstructionExtracted.source_fixed_len_precondition_sound.
  Definition source_fixed_len_observable_boundary_sound :=
    CallFixedPurposeOneArgConstructionExtracted.source_fixed_len_observable_boundary_sound.
End CallPyExactArgsConstructionExtracted.
'''
