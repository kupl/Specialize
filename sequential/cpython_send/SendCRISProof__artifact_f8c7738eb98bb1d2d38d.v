From CRIS.common Require Import CRIS.
From CRIS.cpython_send Require Import SendHeader__artifact_f8c7738eb98bb1d2d38d SendGeneric__artifact_f8c7738eb98bb1d2d38d SendSpecialized__artifact_f8c7738eb98bb1d2d38d.

Module SendCRISProof__artifact_f8c7738eb98bb1d2d38d. Section SendCRISProof__artifact_f8c7738eb98bb1d2d38d.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := SendGeneric__artifact_f8c7738eb98bb1d2d38d.t.
  Local Notation Specialized := SendSpecialized__artifact_f8c7738eb98bb1d2d38d.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_gen :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid SendHdr.gen).
  Proof.
    cStartFunSim.
    unfold SendGeneric__artifact_f8c7738eb98bb1d2d38d.run_gen, SendSpecialized__artifact_f8c7738eb98bb1d2d38d.run_gen.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite SendSpecialized__artifact_f8c7738eb98bb1d2d38d.run_gen_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_virtual :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid SendHdr.virtual).
  Proof.
    cStartFunSim.
    unfold SendGeneric__artifact_f8c7738eb98bb1d2d38d.run_virtual, SendSpecialized__artifact_f8c7738eb98bb1d2d38d.run_virtual.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite SendSpecialized__artifact_f8c7738eb98bb1d2d38d.run_virtual_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_async_gen :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid SendHdr.async_gen).
  Proof.
    cStartFunSim.
    unfold SendGeneric__artifact_f8c7738eb98bb1d2d38d.run_async_gen, SendSpecialized__artifact_f8c7738eb98bb1d2d38d.run_async_gen.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite SendSpecialized__artifact_f8c7738eb98bb1d2d38d.run_async_gen_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_gen.
    - iApply simF_virtual.
    - iApply simF_async_gen.
  Qed.

  Theorem send_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End SendCRISProof__artifact_f8c7738eb98bb1d2d38d. End SendCRISProof__artifact_f8c7738eb98bb1d2d38d.

Print Assumptions SendCRISProof__artifact_f8c7738eb98bb1d2d38d.send_ctx_refines.
