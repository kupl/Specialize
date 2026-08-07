From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import
  CallHeader CallGeneric CallSpecialized__artifact_99f849335cea8d7504ed.

Module CallCRISProof__artifact_99f849335cea8d7504ed. Section CallCRISProof__artifact_99f849335cea8d7504ed.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := CallGeneric.t.
  Local Notation Specialized := CallSpecialized__artifact_99f849335cea8d7504ed.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_py_exact_args :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.py_exact_args).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run, CallSpecialized__artifact_99f849335cea8d7504ed.run.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallSpecialized__artifact_99f849335cea8d7504ed.run_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_bound_method_exact_args :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.bound_method_exact_args).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run, CallSpecialized__artifact_99f849335cea8d7504ed.run_bound_method.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallSpecialized__artifact_99f849335cea8d7504ed.run_bound_method_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_py_general :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.py_general).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run, CallSpecialized__artifact_99f849335cea8d7504ed.run_general.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallSpecialized__artifact_99f849335cea8d7504ed.run_general_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_bound_method_general :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.bound_method_general).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run, CallSpecialized__artifact_99f849335cea8d7504ed.run_bound_method_general.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallSpecialized__artifact_99f849335cea8d7504ed.run_bound_method_general_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_non_py_general :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.non_py_general).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run_non_py, CallSpecialized__artifact_99f849335cea8d7504ed.run_non_py.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallSpecialized__artifact_99f849335cea8d7504ed.run_non_py_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_builtin_fast :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.builtin_fast).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run_builtin, CallSpecialized__artifact_99f849335cea8d7504ed.run_builtin_fast.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallSpecialized__artifact_99f849335cea8d7504ed.run_builtin_fast_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_builtin_fast_with_keywords :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.builtin_fast_with_keywords).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run_builtin,
      CallSpecialized__artifact_99f849335cea8d7504ed.run_builtin_fast_with_keywords.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CallSpecialized__artifact_99f849335cea8d7504ed.run_builtin_fast_with_keywords_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_method_descriptor_fast :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.method_descriptor_fast).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run_method_descriptor,
      CallSpecialized__artifact_99f849335cea8d7504ed.run_method_descriptor_fast.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CallSpecialized__artifact_99f849335cea8d7504ed.run_method_descriptor_fast_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_method_descriptor_fast_with_keywords :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.method_descriptor_fast_with_keywords).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run_method_descriptor,
      CallSpecialized__artifact_99f849335cea8d7504ed.run_method_descriptor_fast_with_keywords.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CallSpecialized__artifact_99f849335cea8d7504ed.run_method_descriptor_fast_with_keywords_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_method_descriptor_noargs :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.method_descriptor_noargs).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run_method_descriptor,
      CallSpecialized__artifact_99f849335cea8d7504ed.run_method_descriptor_noargs.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CallSpecialized__artifact_99f849335cea8d7504ed.run_method_descriptor_noargs_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_method_descriptor_o :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.method_descriptor_o).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run_method_descriptor,
      CallSpecialized__artifact_99f849335cea8d7504ed.run_method_descriptor_o.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallSpecialized__artifact_99f849335cea8d7504ed.run_method_descriptor_o_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_type_one :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.type_one).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run_one_arg, CallSpecialized__artifact_99f849335cea8d7504ed.run_type_one.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallSpecialized__artifact_99f849335cea8d7504ed.run_type_one_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_str_one :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.str_one).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run_one_arg, CallSpecialized__artifact_99f849335cea8d7504ed.run_str_one.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallSpecialized__artifact_99f849335cea8d7504ed.run_str_one_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_tuple_one :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.tuple_one).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run_one_arg, CallSpecialized__artifact_99f849335cea8d7504ed.run_tuple_one.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallSpecialized__artifact_99f849335cea8d7504ed.run_tuple_one_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_builtin_o :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.builtin_o).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run_fixed, CallSpecialized__artifact_99f849335cea8d7504ed.run_builtin_o.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallSpecialized__artifact_99f849335cea8d7504ed.run_builtin_o_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_len :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CallHdr.len).
  Proof.
    cStartFunSim.
    unfold CallGeneric.run_fixed, CallSpecialized__artifact_99f849335cea8d7504ed.run_len.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallSpecialized__artifact_99f849335cea8d7504ed.run_len_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - timeout 30 mod_tac.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_py_exact_args.
    - iApply simF_bound_method_exact_args.
    - iApply simF_py_general.
    - iApply simF_bound_method_general.
    - iApply simF_non_py_general.
    - iApply simF_builtin_fast.
    - iApply simF_builtin_fast_with_keywords.
    - iApply simF_method_descriptor_fast.
    - iApply simF_method_descriptor_fast_with_keywords.
    - iApply simF_method_descriptor_noargs.
    - iApply simF_method_descriptor_o.
    - iApply simF_type_one.
    - iApply simF_str_one.
    - iApply simF_tuple_one.
    - iApply simF_builtin_o.
    - iApply simF_len.
  Qed.

  (** End-to-end CRIS theorem for sixteen source-extracted call
      specializations.  The source certificate supplies the dispatcher,
      cache-installation, execution-guard, and invalidation boundary; the
      remaining frame/vectorcall and external-vectorcall equivalences are
      explicit hybrid contracts. *)
  Theorem python_call_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.

  (** Compatibility name from the two exact-argument-rule milestone. *)
  Theorem call_exact_args_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof. exact python_call_ctx_refines. Qed.

  (** Backwards-compatible name retained for consumers of the first
      direct-function-only milestone. *)
  Theorem call_py_exact_args_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof. exact python_call_ctx_refines. Qed.
End CallCRISProof__artifact_99f849335cea8d7504ed. End CallCRISProof__artifact_99f849335cea8d7504ed.

Print Assumptions CallCRISProof__artifact_99f849335cea8d7504ed.python_call_ctx_refines.
Print Assumptions CallCRISProof__artifact_99f849335cea8d7504ed.call_exact_args_ctx_refines.
Print Assumptions CallCRISProof__artifact_99f849335cea8d7504ed.call_py_exact_args_ctx_refines.
