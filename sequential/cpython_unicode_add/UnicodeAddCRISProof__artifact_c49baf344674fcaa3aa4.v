From CRIS.common Require Import CRIS.
From CRIS.cpython_unicode_add Require Import
  UnicodeAddHeader__artifact_c49baf344674fcaa3aa4 UnicodeAddGeneric__artifact_c49baf344674fcaa3aa4 UnicodeAddSpecialized__artifact_c49baf344674fcaa3aa4.

Module UnicodeAddCRISProof__artifact_c49baf344674fcaa3aa4. Section UnicodeAddCRISProof__artifact_c49baf344674fcaa3aa4.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := UnicodeAddGeneric__artifact_c49baf344674fcaa3aa4.t.
  Local Notation Specialized := UnicodeAddSpecialized__artifact_c49baf344674fcaa3aa4.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_plain :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid UnicodeAddHdr.plain).
  Proof.
    cStartFunSim.
    unfold UnicodeAddGeneric__artifact_c49baf344674fcaa3aa4.run_plain,
      UnicodeAddSpecialized__artifact_c49baf344674fcaa3aa4.run_plain.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite UnicodeAddSpecialized__artifact_c49baf344674fcaa3aa4.run_plain_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_inplace :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid UnicodeAddHdr.inplace).
  Proof.
    cStartFunSim.
    unfold UnicodeAddGeneric__artifact_c49baf344674fcaa3aa4.run_inplace,
      UnicodeAddSpecialized__artifact_c49baf344674fcaa3aa4.run_inplace.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite UnicodeAddSpecialized__artifact_c49baf344674fcaa3aa4.run_inplace_result_matches_generic.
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
End UnicodeAddCRISProof__artifact_c49baf344674fcaa3aa4. End UnicodeAddCRISProof__artifact_c49baf344674fcaa3aa4.

Print Assumptions UnicodeAddCRISProof__artifact_c49baf344674fcaa3aa4.unicode_add_ctx_refines.
