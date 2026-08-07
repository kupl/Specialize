From CRIS.common Require Import CRIS.
From CRIS.cpython_load_const Require Import
  LoadConstHeader LoadConstGeneric LoadConstSpecialized__artifact_d4409ad4d619a7b6e810.
From CRIS.cpython_load_const.generated Require Import
  LoadConstImmortalExtracted__artifact_d4409ad4d619a7b6e810 LoadConstMortalExtracted.

Module LoadConstCRISProof__artifact_d4409ad4d619a7b6e810. Section LoadConstCRISProof__artifact_d4409ad4d619a7b6e810.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := LoadConstGeneric.t.
  Local Notation Specialized := LoadConstSpecialized__artifact_d4409ad4d619a7b6e810.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_immortal :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid LoadConstHdr.run_immortal).
  Proof.
    cStartFunSim.
    unfold LoadConstGeneric.run, LoadConstSpecialized__artifact_d4409ad4d619a7b6e810.run_immortal.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadConstImmortalExtracted__artifact_d4409ad4d619a7b6e810.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_mortal :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid LoadConstHdr.run_mortal).
  Proof.
    cStartFunSim.
    unfold LoadConstGeneric.run, LoadConstSpecialized__artifact_d4409ad4d619a7b6e810.run_mortal.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadConstMortalExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    try (unfold Generic, LoadConstGeneric.t, SMod.to_mod,
        LoadConstGeneric.smod, LoadConstGeneric.fnsems; mod_tac).
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_immortal.
    - iApply simF_mortal.
  Qed.

  Theorem load_const_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End LoadConstCRISProof__artifact_d4409ad4d619a7b6e810. End LoadConstCRISProof__artifact_d4409ad4d619a7b6e810.

Print Assumptions LoadConstCRISProof__artifact_d4409ad4d619a7b6e810.load_const_ctx_refines.
