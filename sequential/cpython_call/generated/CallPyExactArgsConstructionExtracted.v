(** Compatibility facade over independently generated CALL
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
