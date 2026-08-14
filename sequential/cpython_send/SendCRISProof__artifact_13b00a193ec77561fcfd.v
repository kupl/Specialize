From CRIS.common Require Import CRIS.
From CRIS.cpython_send Require Import SendHeader__artifact_13b00a193ec77561fcfd SendGeneric__artifact_13b00a193ec77561fcfd SendSpecialized__artifact_13b00a193ec77561fcfd.

Module SendCRISProof__artifact_13b00a193ec77561fcfd. Section SendCRISProof__artifact_13b00a193ec77561fcfd.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := SendGeneric__artifact_13b00a193ec77561fcfd.t.
  Local Notation Specialized := SendSpecialized__artifact_13b00a193ec77561fcfd.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_gen :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid SendHdr.gen).
  Proof.
    cStartFunSim.
    unfold SendGeneric__artifact_13b00a193ec77561fcfd.run_gen, SendSpecialized__artifact_13b00a193ec77561fcfd.run_gen.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite SendSpecialized__artifact_13b00a193ec77561fcfd.run_gen_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_virtual :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid SendHdr.virtual).
  Proof.
    cStartFunSim.
    unfold SendGeneric__artifact_13b00a193ec77561fcfd.run_virtual, SendSpecialized__artifact_13b00a193ec77561fcfd.run_virtual.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite SendSpecialized__artifact_13b00a193ec77561fcfd.run_virtual_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_async_gen :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid SendHdr.async_gen).
  Proof.
    cStartFunSim.
    unfold SendGeneric__artifact_13b00a193ec77561fcfd.run_async_gen, SendSpecialized__artifact_13b00a193ec77561fcfd.run_async_gen.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite SendSpecialized__artifact_13b00a193ec77561fcfd.run_async_gen_result_matches_generic.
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
End SendCRISProof__artifact_13b00a193ec77561fcfd. End SendCRISProof__artifact_13b00a193ec77561fcfd.

Print Assumptions SendCRISProof__artifact_13b00a193ec77561fcfd.send_ctx_refines.
