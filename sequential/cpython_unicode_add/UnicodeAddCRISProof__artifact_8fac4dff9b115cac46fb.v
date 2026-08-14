From CRIS.common Require Import CRIS.
From CRIS.cpython_unicode_add Require Import
  UnicodeAddHeader__artifact_8fac4dff9b115cac46fb UnicodeAddGeneric__artifact_8fac4dff9b115cac46fb UnicodeAddSpecialized__artifact_8fac4dff9b115cac46fb.

Module UnicodeAddCRISProof__artifact_8fac4dff9b115cac46fb. Section UnicodeAddCRISProof__artifact_8fac4dff9b115cac46fb.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := UnicodeAddGeneric__artifact_8fac4dff9b115cac46fb.t.
  Local Notation Specialized := UnicodeAddSpecialized__artifact_8fac4dff9b115cac46fb.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_plain :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid UnicodeAddHdr.plain).
  Proof.
    cStartFunSim.
    unfold UnicodeAddGeneric__artifact_8fac4dff9b115cac46fb.run_plain,
      UnicodeAddSpecialized__artifact_8fac4dff9b115cac46fb.run_plain.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite UnicodeAddSpecialized__artifact_8fac4dff9b115cac46fb.run_plain_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_inplace :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid UnicodeAddHdr.inplace).
  Proof.
    cStartFunSim.
    unfold UnicodeAddGeneric__artifact_8fac4dff9b115cac46fb.run_inplace,
      UnicodeAddSpecialized__artifact_8fac4dff9b115cac46fb.run_inplace.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite UnicodeAddSpecialized__artifact_8fac4dff9b115cac46fb.run_inplace_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_plain.
    - iApply simF_inplace.
  Qed.

  Theorem unicode_add_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End UnicodeAddCRISProof__artifact_8fac4dff9b115cac46fb. End UnicodeAddCRISProof__artifact_8fac4dff9b115cac46fb.

Print Assumptions UnicodeAddCRISProof__artifact_8fac4dff9b115cac46fb.unicode_add_ctx_refines.
