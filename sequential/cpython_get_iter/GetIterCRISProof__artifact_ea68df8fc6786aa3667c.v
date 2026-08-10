From CRIS.common Require Import CRIS.
From CRIS.cpython_get_iter Require Import
  GetIterHeader__artifact_ea68df8fc6786aa3667c GetIterGeneric__artifact_ea68df8fc6786aa3667c GetIterSpecialized__artifact_ea68df8fc6786aa3667c.
From CRIS.cpython_get_iter.generated Require Import
  GetIterSelfExtracted__artifact_ea68df8fc6786aa3667c GetIterVirtualExtracted__artifact_ea68df8fc6786aa3667c.

Module GetIterCRISProof__artifact_ea68df8fc6786aa3667c. Section GetIterCRISProof__artifact_ea68df8fc6786aa3667c.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := GetIterGeneric__artifact_ea68df8fc6786aa3667c.t.
  Local Notation Specialized := GetIterSpecialized__artifact_ea68df8fc6786aa3667c.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_self :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid GetIterHdr.self).
  Proof.
    cStartFunSim.
    unfold GetIterGeneric__artifact_ea68df8fc6786aa3667c.run_self, GetIterSpecialized__artifact_ea68df8fc6786aa3667c.run_self.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite GetIterSpecialized__artifact_ea68df8fc6786aa3667c.run_self_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_virtual :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid GetIterHdr.virtual).
  Proof.
    cStartFunSim.
    unfold GetIterGeneric__artifact_ea68df8fc6786aa3667c.run_virtual, GetIterSpecialized__artifact_ea68df8fc6786aa3667c.run_virtual.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite GetIterSpecialized__artifact_ea68df8fc6786aa3667c.run_virtual_result_matches_generic.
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
End GetIterCRISProof__artifact_ea68df8fc6786aa3667c. End GetIterCRISProof__artifact_ea68df8fc6786aa3667c.

Print Assumptions GetIterCRISProof__artifact_ea68df8fc6786aa3667c.get_iter_ctx_refines.
