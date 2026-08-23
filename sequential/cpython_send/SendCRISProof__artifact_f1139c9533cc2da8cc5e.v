From CRIS.common Require Import CRIS.
From CRIS.cpython_send Require Import SendHeader__artifact_f1139c9533cc2da8cc5e SendGeneric__artifact_f1139c9533cc2da8cc5e SendSpecialized__artifact_f1139c9533cc2da8cc5e.

Module SendCRISProof__artifact_f1139c9533cc2da8cc5e. Section SendCRISProof__artifact_f1139c9533cc2da8cc5e.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := SendGeneric__artifact_f1139c9533cc2da8cc5e.t.
  Local Notation Specialized := SendSpecialized__artifact_f1139c9533cc2da8cc5e.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_gen :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid SendHdr.gen).
  Proof.
    cStartFunSim.
    unfold SendGeneric__artifact_f1139c9533cc2da8cc5e.run_gen, SendSpecialized__artifact_f1139c9533cc2da8cc5e.run_gen.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite SendSpecialized__artifact_f1139c9533cc2da8cc5e.run_gen_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_virtual :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid SendHdr.virtual).
  Proof.
    cStartFunSim.
    unfold SendGeneric__artifact_f1139c9533cc2da8cc5e.run_virtual, SendSpecialized__artifact_f1139c9533cc2da8cc5e.run_virtual.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite SendSpecialized__artifact_f1139c9533cc2da8cc5e.run_virtual_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_async_gen :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid SendHdr.async_gen).
  Proof.
    cStartFunSim.
    unfold SendGeneric__artifact_f1139c9533cc2da8cc5e.run_async_gen, SendSpecialized__artifact_f1139c9533cc2da8cc5e.run_async_gen.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite SendSpecialized__artifact_f1139c9533cc2da8cc5e.run_async_gen_result_matches_generic.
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
End SendCRISProof__artifact_f1139c9533cc2da8cc5e. End SendCRISProof__artifact_f1139c9533cc2da8cc5e.

Print Assumptions SendCRISProof__artifact_f1139c9533cc2da8cc5e.send_ctx_refines.
