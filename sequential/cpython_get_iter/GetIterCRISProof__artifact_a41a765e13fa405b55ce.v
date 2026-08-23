From CRIS.common Require Import CRIS.
From CRIS.cpython_get_iter Require Import
  GetIterHeader__artifact_a41a765e13fa405b55ce GetIterGeneric__artifact_a41a765e13fa405b55ce GetIterSpecialized__artifact_a41a765e13fa405b55ce.
From CRIS.cpython_get_iter.generated Require Import
  GetIterSelfExtracted__artifact_a41a765e13fa405b55ce GetIterVirtualExtracted__artifact_a41a765e13fa405b55ce.

Module GetIterCRISProof__artifact_a41a765e13fa405b55ce. Section GetIterCRISProof__artifact_a41a765e13fa405b55ce.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := GetIterGeneric__artifact_a41a765e13fa405b55ce.t.
  Local Notation Specialized := GetIterSpecialized__artifact_a41a765e13fa405b55ce.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_self :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid GetIterHdr.self).
  Proof.
    cStartFunSim.
    unfold GetIterGeneric__artifact_a41a765e13fa405b55ce.run_self, GetIterSpecialized__artifact_a41a765e13fa405b55ce.run_self.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite GetIterSpecialized__artifact_a41a765e13fa405b55ce.run_self_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_virtual :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid GetIterHdr.virtual).
  Proof.
    cStartFunSim.
    unfold GetIterGeneric__artifact_a41a765e13fa405b55ce.run_virtual, GetIterSpecialized__artifact_a41a765e13fa405b55ce.run_virtual.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite GetIterSpecialized__artifact_a41a765e13fa405b55ce.run_virtual_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_self.
    - iApply simF_virtual.
  Qed.

  Theorem get_iter_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End GetIterCRISProof__artifact_a41a765e13fa405b55ce. End GetIterCRISProof__artifact_a41a765e13fa405b55ce.

Print Assumptions GetIterCRISProof__artifact_a41a765e13fa405b55ce.get_iter_ctx_refines.
