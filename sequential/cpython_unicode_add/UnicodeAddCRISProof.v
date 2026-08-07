From CRIS.common Require Import CRIS.
From CRIS.cpython_unicode_add Require Import
  UnicodeAddHeader UnicodeAddGeneric UnicodeAddSpecialized.

Module UnicodeAddCRISProof. Section UnicodeAddCRISProof.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := UnicodeAddGeneric.t.
  Local Notation Specialized := UnicodeAddSpecialized.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_plain :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid UnicodeAddHdr.plain).
  Proof.
    cStartFunSim.
    unfold UnicodeAddGeneric.run_plain,
      UnicodeAddSpecialized.run_plain.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite UnicodeAddSpecialized.run_plain_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_inplace :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid UnicodeAddHdr.inplace).
  Proof.
    cStartFunSim.
    unfold UnicodeAddGeneric.run_inplace,
      UnicodeAddSpecialized.run_inplace.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite UnicodeAddSpecialized.run_inplace_result_matches_generic.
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
End UnicodeAddCRISProof. End UnicodeAddCRISProof.

Print Assumptions UnicodeAddCRISProof.unicode_add_ctx_refines.
