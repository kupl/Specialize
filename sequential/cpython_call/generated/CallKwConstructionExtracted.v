(** Compatibility facade over three independently generated
    CALL_KW construction capabilities.  New rule-local certificates import
    exactly one capability module. *)
From CRIS.cpython_call.generated Require Import
  CallKwPythonFrameConstructionExtracted
  CallKwBoundMethodConstructionExtracted
  CallKwNonPythonConstructionExtracted.

Module CallKwConstructionExtracted.
  Definition source_version :=
    CallKwPythonFrameConstructionExtracted.source_version.
  Definition source_commit :=
    CallKwPythonFrameConstructionExtracted.source_commit.

  Definition PyInstalledInput :=
    CallKwPythonFrameConstructionExtracted.PyInstalledInput.
  Definition py_installed_state :=
    CallKwPythonFrameConstructionExtracted.py_installed_state.
  Definition py_installed_cache_sound :=
    CallKwPythonFrameConstructionExtracted.py_installed_cache_sound.
  Definition source_call_kw_py_refinement :=
    CallKwPythonFrameConstructionExtracted.source_call_kw_py_refinement.
  Definition source_call_kw_py_deopt_preservation :=
    CallKwPythonFrameConstructionExtracted.source_call_kw_py_deopt_preservation.

  Definition NonPyInstalledInput :=
    CallKwNonPythonConstructionExtracted.NonPyInstalledInput.
  Definition non_py_installed_state :=
    CallKwNonPythonConstructionExtracted.non_py_installed_state.
  Definition non_py_installed_vectorcall_contract :=
    CallKwNonPythonConstructionExtracted.non_py_installed_vectorcall_contract.
  Definition source_call_kw_non_py_refinement :=
    CallKwNonPythonConstructionExtracted.source_call_kw_non_py_refinement.
  Definition source_call_kw_non_py_deopt_preservation :=
    CallKwNonPythonConstructionExtracted.source_call_kw_non_py_deopt_preservation.


  Definition BoundPyInstalledInput :=
    CallKwBoundMethodConstructionExtracted.BoundPyInstalledInput.
  Definition bound_py_installed_state :=
    CallKwBoundMethodConstructionExtracted.bound_py_installed_state.
  Definition bound_py_installed_cache_sound :=
    CallKwBoundMethodConstructionExtracted.bound_py_installed_cache_sound.
  Definition source_call_kw_bound_method_refinement :=
    CallKwBoundMethodConstructionExtracted.source_call_kw_bound_method_refinement.
  Definition source_call_kw_bound_method_deopt_preservation :=
    CallKwBoundMethodConstructionExtracted.source_call_kw_bound_method_deopt_preservation.
End CallKwConstructionExtracted.
