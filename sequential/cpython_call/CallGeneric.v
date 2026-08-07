From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallBuiltinFast CallMethodDescriptor
  CallOneArg CallFixedPurpose CallHeader.
From CRIS.cpython_call.generated Require Import
  CallPythonFrameConstructionExtracted
  CallNonPythonGeneralConstructionExtracted
  CallBuiltinFastConstructionExtracted
  CallMethodDescriptorConstructionExtracted
  CallOneArgBuiltinClassConstructionExtracted
  CallFixedPurposeOneArgConstructionExtracted.

Module CallGeneric. Section CallGeneric.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallBuiltinFast CPythonCallMethodDescriptor CPythonCallOneArg
    CPythonCallFixedPurpose.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run
      (input : CallPythonFrameConstructionExtracted.InstalledInput)
      : itree crisE Outcome :=
    Ret (generic_call
      (CallPythonFrameConstructionExtracted.installed_state input)).

  Definition run_non_py
      (input : CallNonPythonGeneralConstructionExtracted.NonPyInstalledInput)
      : itree crisE Outcome :=
    Ret (generic_non_py_call
      (CallNonPythonGeneralConstructionExtracted.installed_non_py_state input)).

  Definition run_builtin
      (input : CallBuiltinFastConstructionExtracted.BuiltinInstalledInput)
      : itree crisE Outcome :=
    Ret (generic_builtin_call
      (CallBuiltinFastConstructionExtracted.installed_builtin_state input)).

  Definition run_method_descriptor
      (input :
        CallMethodDescriptorConstructionExtracted.MethodDescriptorInstalledInput)
      : itree crisE Outcome :=
    Ret (generic_method_descriptor_call
      (CallMethodDescriptorConstructionExtracted.installed_method_descriptor_state
        input)).

  Definition run_one_arg
      (kind : OneArgKind)
      (input :
        CallOneArgBuiltinClassConstructionExtracted.OneArgInstalledInput kind)
      : itree crisE Outcome :=
    Ret (generic_one_arg_call
      (CallOneArgBuiltinClassConstructionExtracted.installed_one_arg_state input)).

  Definition run_fixed
      (kind : FixedPurposeKind)
      (input :
        CallFixedPurposeOneArgConstructionExtracted.FixedPurposeInstalledInput kind)
      : itree crisE Outcome :=
    Ret (generic_fixed_call
      (CallFixedPurposeOneArgConstructionExtracted.installed_fixed_state input)).

  Definition fnsems : fnsemmap :=
    {[fid CallHdr.py_exact_args #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.py_exact_args run));
      fid CallHdr.bound_method_exact_args #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.bound_method_exact_args run));
      fid CallHdr.py_general #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.py_general run));
      fid CallHdr.bound_method_general #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.bound_method_general run));
      fid CallHdr.non_py_general #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.non_py_general run_non_py));
      fid CallHdr.builtin_fast #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.builtin_fast run_builtin));
      fid CallHdr.builtin_fast_with_keywords #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.builtin_fast_with_keywords run_builtin));
      fid CallHdr.method_descriptor_fast #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.method_descriptor_fast
            run_method_descriptor));
      fid CallHdr.method_descriptor_fast_with_keywords #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.method_descriptor_fast_with_keywords
            run_method_descriptor));
      fid CallHdr.method_descriptor_noargs #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.method_descriptor_noargs
            run_method_descriptor));
      fid CallHdr.method_descriptor_o #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.method_descriptor_o
            run_method_descriptor));
      fid CallHdr.type_one #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.type_one (run_one_arg CallTypeOne)));
      fid CallHdr.str_one #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.str_one (run_one_arg CallStrOne)));
      fid CallHdr.tuple_one #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.tuple_one (run_one_arg CallTupleOne)));
      fid CallHdr.builtin_o #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.builtin_o (run_fixed CallBuiltinO)));
      fid CallHdr.len #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.len (run_fixed CallLen)))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End CallGeneric. End CallGeneric.
