From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallBuiltinFast CallMethodDescriptor
  CallOneArg CallFixedPurpose CallHeader.
From CRIS.cpython_call.generated Require Import
  CallPyExactArgsConstructionExtracted CallPyExactArgsExtracted
  CallBoundMethodExactArgsExtracted CallPyGeneralExtracted
  CallBoundMethodGeneralExtracted CallNonPyGeneralExtracted
  CallBuiltinFastExtracted CallBuiltinFastWithKeywordsExtracted
  CallMethodDescriptorFastExtracted
  CallMethodDescriptorFastWithKeywordsExtracted
  CallMethodDescriptorNoArgsExtracted CallMethodDescriptorOExtracted
  CallTypeOneExtracted CallStrOneExtracted CallTupleOneExtracted__artifact_1e2810f2953de058e412
  CallBuiltinOExtracted CallLenExtracted.

Module CallSpecialized__artifact_1e2810f2953de058e412. Section CallSpecialized__artifact_1e2810f2953de058e412.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallBuiltinFast CPythonCallMethodDescriptor CPythonCallOneArg
    CPythonCallFixedPurpose.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run
      (input : CallPyExactArgsConstructionExtracted.InstalledInput)
      : itree crisE Outcome :=
    Ret (CallPyExactArgsExtracted.extracted_dispatch input).

  Definition run_bound_method
      (input : CallPyExactArgsConstructionExtracted.InstalledInput)
      : itree crisE Outcome :=
    Ret (CallBoundMethodExactArgsExtracted.extracted_dispatch input).

  Definition run_general
      (input : CallPyExactArgsConstructionExtracted.InstalledInput)
      : itree crisE Outcome :=
    Ret (CallPyGeneralExtracted.extracted_dispatch input).

  Definition run_bound_method_general
      (input : CallPyExactArgsConstructionExtracted.InstalledInput)
      : itree crisE Outcome :=
    Ret (CallBoundMethodGeneralExtracted.extracted_dispatch input).

  Definition run_non_py
      (input : CallPyExactArgsConstructionExtracted.NonPyInstalledInput)
      : itree crisE Outcome :=
    Ret (CallNonPyGeneralExtracted.extracted_dispatch input).

  Definition run_builtin_fast
      (input : CallPyExactArgsConstructionExtracted.BuiltinInstalledInput)
      : itree crisE Outcome :=
    Ret (CallBuiltinFastExtracted.extracted_dispatch input).

  Definition run_builtin_fast_with_keywords
      (input : CallPyExactArgsConstructionExtracted.BuiltinInstalledInput)
      : itree crisE Outcome :=
    Ret (CallBuiltinFastWithKeywordsExtracted.extracted_dispatch input).

  Definition run_method_descriptor_fast
      (input :
        CallPyExactArgsConstructionExtracted.MethodDescriptorInstalledInput)
      : itree crisE Outcome :=
    Ret (CallMethodDescriptorFastExtracted.extracted_dispatch input).

  Definition run_method_descriptor_fast_with_keywords
      (input :
        CallPyExactArgsConstructionExtracted.MethodDescriptorInstalledInput)
      : itree crisE Outcome :=
    Ret
      (CallMethodDescriptorFastWithKeywordsExtracted.extracted_dispatch input).

  Definition run_method_descriptor_noargs
      (input :
        CallPyExactArgsConstructionExtracted.MethodDescriptorInstalledInput)
      : itree crisE Outcome :=
    Ret (CallMethodDescriptorNoArgsExtracted.extracted_dispatch input).

  Definition run_method_descriptor_o
      (input :
        CallPyExactArgsConstructionExtracted.MethodDescriptorInstalledInput)
      : itree crisE Outcome :=
    Ret (CallMethodDescriptorOExtracted.extracted_dispatch input).

  Definition run_type_one
      (input :
        CallPyExactArgsConstructionExtracted.OneArgInstalledInput
          CallTypeOne) : itree crisE Outcome :=
    Ret (CallTypeOneExtracted.extracted_dispatch input).

  Definition run_str_one
      (input :
        CallPyExactArgsConstructionExtracted.OneArgInstalledInput
          CallStrOne) : itree crisE Outcome :=
    Ret (CallStrOneExtracted.extracted_dispatch input).

  Definition run_tuple_one
      (input :
        CallPyExactArgsConstructionExtracted.OneArgInstalledInput
          CallTupleOne) : itree crisE Outcome :=
    Ret (CallTupleOneExtracted__artifact_1e2810f2953de058e412.extracted_dispatch input).

  Definition run_builtin_o
      (input :
        CallPyExactArgsConstructionExtracted.FixedPurposeInstalledInput
          CallBuiltinO) : itree crisE Outcome :=
    Ret (CallBuiltinOExtracted.extracted_dispatch input).

  Definition run_len
      (input :
        CallPyExactArgsConstructionExtracted.FixedPurposeInstalledInput
          CallLen) : itree crisE Outcome :=
    Ret (CallLenExtracted.extracted_dispatch input).

  Lemma run_result_matches_generic
      (input : CallPyExactArgsConstructionExtracted.InstalledInput) :
    CallPyExactArgsExtracted.extracted_dispatch input =
    generic_call
      (CallPyExactArgsConstructionExtracted.installed_state input).
  Proof.
    apply CallPyExactArgsExtracted.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_general_result_matches_generic
      (input : CallPyExactArgsConstructionExtracted.InstalledInput) :
    CallPyGeneralExtracted.extracted_dispatch input =
    generic_call
      (CallPyExactArgsConstructionExtracted.installed_state input).
  Proof.
    apply CallPyGeneralExtracted.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_bound_method_general_result_matches_generic
      (input : CallPyExactArgsConstructionExtracted.InstalledInput) :
    CallBoundMethodGeneralExtracted.extracted_dispatch input =
    generic_call
      (CallPyExactArgsConstructionExtracted.installed_state input).
  Proof.
    apply CallBoundMethodGeneralExtracted.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_bound_method_result_matches_generic
      (input : CallPyExactArgsConstructionExtracted.InstalledInput) :
    CallBoundMethodExactArgsExtracted.extracted_dispatch input =
    generic_call
      (CallPyExactArgsConstructionExtracted.installed_state input).
  Proof.
    apply
      CallBoundMethodExactArgsExtracted.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_non_py_result_matches_generic
      (input : CallPyExactArgsConstructionExtracted.NonPyInstalledInput) :
    CallNonPyGeneralExtracted.extracted_dispatch input =
    generic_non_py_call
      (CallPyExactArgsConstructionExtracted.installed_non_py_state input).
  Proof.
    apply CallNonPyGeneralExtracted.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_builtin_fast_result_matches_generic
      (input : CallPyExactArgsConstructionExtracted.BuiltinInstalledInput) :
    CallBuiltinFastExtracted.extracted_dispatch input =
    generic_builtin_call
      (CallPyExactArgsConstructionExtracted.installed_builtin_state input).
  Proof.
    apply CallBuiltinFastExtracted.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_builtin_fast_with_keywords_result_matches_generic
      (input : CallPyExactArgsConstructionExtracted.BuiltinInstalledInput) :
    CallBuiltinFastWithKeywordsExtracted.extracted_dispatch input =
    generic_builtin_call
      (CallPyExactArgsConstructionExtracted.installed_builtin_state input).
  Proof.
    apply
      CallBuiltinFastWithKeywordsExtracted.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_method_descriptor_fast_result_matches_generic
      (input :
        CallPyExactArgsConstructionExtracted.MethodDescriptorInstalledInput) :
    CallMethodDescriptorFastExtracted.extracted_dispatch input =
    generic_method_descriptor_call
      (CallPyExactArgsConstructionExtracted.installed_method_descriptor_state
        input).
  Proof.
    apply CallMethodDescriptorFastExtracted.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_method_descriptor_fast_with_keywords_result_matches_generic
      (input :
        CallPyExactArgsConstructionExtracted.MethodDescriptorInstalledInput) :
    CallMethodDescriptorFastWithKeywordsExtracted.extracted_dispatch input =
    generic_method_descriptor_call
      (CallPyExactArgsConstructionExtracted.installed_method_descriptor_state
        input).
  Proof.
    apply
      CallMethodDescriptorFastWithKeywordsExtracted.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_method_descriptor_noargs_result_matches_generic
      (input :
        CallPyExactArgsConstructionExtracted.MethodDescriptorInstalledInput) :
    CallMethodDescriptorNoArgsExtracted.extracted_dispatch input =
    generic_method_descriptor_call
      (CallPyExactArgsConstructionExtracted.installed_method_descriptor_state
        input).
  Proof.
    apply
      CallMethodDescriptorNoArgsExtracted.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_method_descriptor_o_result_matches_generic
      (input :
        CallPyExactArgsConstructionExtracted.MethodDescriptorInstalledInput) :
    CallMethodDescriptorOExtracted.extracted_dispatch input =
    generic_method_descriptor_call
      (CallPyExactArgsConstructionExtracted.installed_method_descriptor_state
        input).
  Proof.
    apply CallMethodDescriptorOExtracted.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_type_one_result_matches_generic
      (input :
        CallPyExactArgsConstructionExtracted.OneArgInstalledInput
          CallTypeOne) :
    CallTypeOneExtracted.extracted_dispatch input =
    generic_one_arg_call
      (CallPyExactArgsConstructionExtracted.installed_one_arg_state input).
  Proof. apply CallTypeOneExtracted.extracted_dispatch_matches_generic. Qed.

  Lemma run_str_one_result_matches_generic
      (input :
        CallPyExactArgsConstructionExtracted.OneArgInstalledInput
          CallStrOne) :
    CallStrOneExtracted.extracted_dispatch input =
    generic_one_arg_call
      (CallPyExactArgsConstructionExtracted.installed_one_arg_state input).
  Proof. apply CallStrOneExtracted.extracted_dispatch_matches_generic. Qed.

  Lemma run_tuple_one_result_matches_generic
      (input :
        CallPyExactArgsConstructionExtracted.OneArgInstalledInput
          CallTupleOne) :
    CallTupleOneExtracted__artifact_1e2810f2953de058e412.extracted_dispatch input =
    generic_one_arg_call
      (CallPyExactArgsConstructionExtracted.installed_one_arg_state input).
  Proof. apply CallTupleOneExtracted__artifact_1e2810f2953de058e412.extracted_dispatch_matches_generic. Qed.

  Lemma run_builtin_o_result_matches_generic
      (input :
        CallPyExactArgsConstructionExtracted.FixedPurposeInstalledInput
          CallBuiltinO) :
    CallBuiltinOExtracted.extracted_dispatch input =
    generic_fixed_call
      (CallPyExactArgsConstructionExtracted.installed_fixed_state input).
  Proof. apply CallBuiltinOExtracted.extracted_dispatch_matches_generic. Qed.

  Lemma run_len_result_matches_generic
      (input :
        CallPyExactArgsConstructionExtracted.FixedPurposeInstalledInput
          CallLen) :
    CallLenExtracted.extracted_dispatch input =
    generic_fixed_call
      (CallPyExactArgsConstructionExtracted.installed_fixed_state input).
  Proof. apply CallLenExtracted.extracted_dispatch_matches_generic. Qed.

  Definition fnsems : fnsemmap :=
    {[fid CallHdr.py_exact_args #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.py_exact_args run));
      fid CallHdr.bound_method_exact_args #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.bound_method_exact_args run_bound_method));
      fid CallHdr.py_general #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.py_general run_general));
      fid CallHdr.bound_method_general #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.bound_method_general
            run_bound_method_general));
      fid CallHdr.non_py_general #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.non_py_general run_non_py));
      fid CallHdr.builtin_fast #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.builtin_fast run_builtin_fast));
      fid CallHdr.builtin_fast_with_keywords #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.builtin_fast_with_keywords
            run_builtin_fast_with_keywords));
      fid CallHdr.method_descriptor_fast #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.method_descriptor_fast
            run_method_descriptor_fast));
      fid CallHdr.method_descriptor_fast_with_keywords #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.method_descriptor_fast_with_keywords
            run_method_descriptor_fast_with_keywords));
      fid CallHdr.method_descriptor_noargs #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.method_descriptor_noargs
            run_method_descriptor_noargs));
      fid CallHdr.method_descriptor_o #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.method_descriptor_o
            run_method_descriptor_o));
      fid CallHdr.type_one #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.type_one run_type_one));
      fid CallHdr.str_one #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.str_one run_str_one));
      fid CallHdr.tuple_one #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.tuple_one run_tuple_one));
      fid CallHdr.builtin_o #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.builtin_o run_builtin_o));
      fid CallHdr.len #
        (msk_scp scopes msk_true,
          (None, cfunU CallHdr.len run_len))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End CallSpecialized__artifact_1e2810f2953de058e412. End CallSpecialized__artifact_1e2810f2953de058e412.
