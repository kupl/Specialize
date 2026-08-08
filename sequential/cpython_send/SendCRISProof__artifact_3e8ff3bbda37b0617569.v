From CRIS.common Require Import CRIS.
From CRIS.cpython_send Require Import SendHeader SendGeneric SendSpecialized__artifact_3e8ff3bbda37b0617569.

Module SendCRISProof__artifact_3e8ff3bbda37b0617569. Section SendCRISProof__artifact_3e8ff3bbda37b0617569.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := SendGeneric.t.
  Local Notation Specialized := SendSpecialized__artifact_3e8ff3bbda37b0617569.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_gen :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid SendHdr.gen).
  Proof.
    cStartFunSim.
    unfold SendGeneric.run_gen, SendSpecialized__artifact_3e8ff3bbda37b0617569.run_gen.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite SendSpecialized__artifact_3e8ff3bbda37b0617569.run_gen_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_virtual :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid SendHdr.virtual).
  Proof.
    cStartFunSim.
    unfold SendGeneric.run_virtual, SendSpecialized__artifact_3e8ff3bbda37b0617569.run_virtual.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite SendSpecialized__artifact_3e8ff3bbda37b0617569.run_virtual_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_async_gen :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid SendHdr.async_gen).
  Proof.
    cStartFunSim.
    unfold SendGeneric.run_async_gen, SendSpecialized__artifact_3e8ff3bbda37b0617569.run_async_gen.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite SendSpecialized__artifact_3e8ff3bbda37b0617569.run_async_gen_result_matches_generic.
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
End SendCRISProof__artifact_3e8ff3bbda37b0617569. End SendCRISProof__artifact_3e8ff3bbda37b0617569.

Print Assumptions SendCRISProof__artifact_3e8ff3bbda37b0617569.send_ctx_refines.
