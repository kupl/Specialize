From CRIS.common Require Import CRIS.
From CRIS.cpython_get_iter Require Import
  GetIterHeader GetIterGeneric GetIterSpecialized__artifact_6d51b1aa4cc5a21fc973.
From CRIS.cpython_get_iter.generated Require Import
  GetIterSelfExtracted__artifact_6d51b1aa4cc5a21fc973 GetIterVirtualExtracted.

Module GetIterCRISProof__artifact_6d51b1aa4cc5a21fc973. Section GetIterCRISProof__artifact_6d51b1aa4cc5a21fc973.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := GetIterGeneric.t.
  Local Notation Specialized := GetIterSpecialized__artifact_6d51b1aa4cc5a21fc973.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_self :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid GetIterHdr.self).
  Proof.
    cStartFunSim.
    unfold GetIterGeneric.run_self, GetIterSpecialized__artifact_6d51b1aa4cc5a21fc973.run_self.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite GetIterSpecialized__artifact_6d51b1aa4cc5a21fc973.run_self_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_virtual :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid GetIterHdr.virtual).
  Proof.
    cStartFunSim.
    unfold GetIterGeneric.run_virtual, GetIterSpecialized__artifact_6d51b1aa4cc5a21fc973.run_virtual.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite GetIterSpecialized__artifact_6d51b1aa4cc5a21fc973.run_virtual_result_matches_generic.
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
End GetIterCRISProof__artifact_6d51b1aa4cc5a21fc973. End GetIterCRISProof__artifact_6d51b1aa4cc5a21fc973.

Print Assumptions GetIterCRISProof__artifact_6d51b1aa4cc5a21fc973.get_iter_ctx_refines.
