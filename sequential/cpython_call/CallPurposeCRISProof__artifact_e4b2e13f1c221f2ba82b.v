From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import
  CallPurposeHeader__artifact_e4b2e13f1c221f2ba82b CallPurposeGeneric__artifact_e4b2e13f1c221f2ba82b CallPurposeSpecialized__artifact_e4b2e13f1c221f2ba82b.

Module CallPurposeCRISProof__artifact_e4b2e13f1c221f2ba82b. Section CallPurposeCRISProof__artifact_e4b2e13f1c221f2ba82b.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := CallPurposeGeneric__artifact_e4b2e13f1c221f2ba82b.t.
  Local Notation Specialized := CallPurposeSpecialized__artifact_e4b2e13f1c221f2ba82b.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_builtin_class :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid CallPurposeHdr.builtin_class).
  Proof.
    cStartFunSim.
    unfold CallPurposeGeneric__artifact_e4b2e13f1c221f2ba82b.run_builtin_class,
      CallPurposeSpecialized__artifact_e4b2e13f1c221f2ba82b.run_builtin_class.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallPurposeSpecialized__artifact_e4b2e13f1c221f2ba82b.run_builtin_class_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_isinstance :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid CallPurposeHdr.isinstance).
  Proof.
    cStartFunSim.
    unfold CallPurposeGeneric__artifact_e4b2e13f1c221f2ba82b.run_isinstance,
      CallPurposeSpecialized__artifact_e4b2e13f1c221f2ba82b.run_isinstance.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallPurposeSpecialized__artifact_e4b2e13f1c221f2ba82b.run_isinstance_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_list_append :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid CallPurposeHdr.list_append).
  Proof.
    cStartFunSim.
    unfold CallPurposeGeneric__artifact_e4b2e13f1c221f2ba82b.run_list_append,
      CallPurposeSpecialized__artifact_e4b2e13f1c221f2ba82b.run_list_append.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallPurposeSpecialized__artifact_e4b2e13f1c221f2ba82b.run_list_append_result_matches_generic.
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
End CallPurposeCRISProof__artifact_e4b2e13f1c221f2ba82b. End CallPurposeCRISProof__artifact_e4b2e13f1c221f2ba82b.

Print Assumptions CallPurposeCRISProof__artifact_e4b2e13f1c221f2ba82b.call_purpose_ctx_refines.
