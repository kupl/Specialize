From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import
  CallPurposeHeader CallPurposeGeneric CallPurposeSpecialized__artifact_9c1e6cba9d0f325617ac.

Module CallPurposeCRISProof__artifact_9c1e6cba9d0f325617ac. Section CallPurposeCRISProof__artifact_9c1e6cba9d0f325617ac.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := CallPurposeGeneric.t.
  Local Notation Specialized := CallPurposeSpecialized__artifact_9c1e6cba9d0f325617ac.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_builtin_class :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid CallPurposeHdr.builtin_class).
  Proof.
    cStartFunSim.
    unfold CallPurposeGeneric.run_builtin_class,
      CallPurposeSpecialized__artifact_9c1e6cba9d0f325617ac.run_builtin_class.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallPurposeSpecialized__artifact_9c1e6cba9d0f325617ac.run_builtin_class_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_isinstance :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid CallPurposeHdr.isinstance).
  Proof.
    cStartFunSim.
    unfold CallPurposeGeneric.run_isinstance,
      CallPurposeSpecialized__artifact_9c1e6cba9d0f325617ac.run_isinstance.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallPurposeSpecialized__artifact_9c1e6cba9d0f325617ac.run_isinstance_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_list_append :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid CallPurposeHdr.list_append).
  Proof.
    cStartFunSim.
    unfold CallPurposeGeneric.run_list_append,
      CallPurposeSpecialized__artifact_9c1e6cba9d0f325617ac.run_list_append.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallPurposeSpecialized__artifact_9c1e6cba9d0f325617ac.run_list_append_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_builtin_class.
    - iApply simF_isinstance.
    - iApply simF_list_append.
  Qed.

  Theorem call_purpose_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End CallPurposeCRISProof__artifact_9c1e6cba9d0f325617ac. End CallPurposeCRISProof__artifact_9c1e6cba9d0f325617ac.

Print Assumptions CallPurposeCRISProof__artifact_9c1e6cba9d0f325617ac.call_purpose_ctx_refines.
