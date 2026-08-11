From CRIS.common Require Import CRIS.
From CRIS.cpython_unicode_add Require Import
  UnicodeAddHeader__artifact_d6f16e5876b0a2a7608e UnicodeAddGeneric__artifact_d6f16e5876b0a2a7608e UnicodeAddSpecialized__artifact_d6f16e5876b0a2a7608e.

Module UnicodeAddCRISProof__artifact_d6f16e5876b0a2a7608e. Section UnicodeAddCRISProof__artifact_d6f16e5876b0a2a7608e.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := UnicodeAddGeneric__artifact_d6f16e5876b0a2a7608e.t.
  Local Notation Specialized := UnicodeAddSpecialized__artifact_d6f16e5876b0a2a7608e.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_plain :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid UnicodeAddHdr.plain).
  Proof.
    cStartFunSim.
    unfold UnicodeAddGeneric__artifact_d6f16e5876b0a2a7608e.run_plain,
      UnicodeAddSpecialized__artifact_d6f16e5876b0a2a7608e.run_plain.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite UnicodeAddSpecialized__artifact_d6f16e5876b0a2a7608e.run_plain_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_inplace :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid UnicodeAddHdr.inplace).
  Proof.
    cStartFunSim.
    unfold UnicodeAddGeneric__artifact_d6f16e5876b0a2a7608e.run_inplace,
      UnicodeAddSpecialized__artifact_d6f16e5876b0a2a7608e.run_inplace.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite UnicodeAddSpecialized__artifact_d6f16e5876b0a2a7608e.run_inplace_result_matches_generic.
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
End UnicodeAddCRISProof__artifact_d6f16e5876b0a2a7608e. End UnicodeAddCRISProof__artifact_d6f16e5876b0a2a7608e.

Print Assumptions UnicodeAddCRISProof__artifact_d6f16e5876b0a2a7608e.unicode_add_ctx_refines.
