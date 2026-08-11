From CRIS.common Require Import CRIS.
From CRIS.cpython_get_iter Require Import
  GetIterHeader__artifact_ed80d5fcded75199a2db GetIterGeneric__artifact_ed80d5fcded75199a2db GetIterSpecialized__artifact_ed80d5fcded75199a2db.
From CRIS.cpython_get_iter.generated Require Import
  GetIterSelfExtracted__artifact_ed80d5fcded75199a2db GetIterVirtualExtracted__artifact_ed80d5fcded75199a2db.

Module GetIterCRISProof__artifact_ed80d5fcded75199a2db. Section GetIterCRISProof__artifact_ed80d5fcded75199a2db.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := GetIterGeneric__artifact_ed80d5fcded75199a2db.t.
  Local Notation Specialized := GetIterSpecialized__artifact_ed80d5fcded75199a2db.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_self :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid GetIterHdr.self).
  Proof.
    cStartFunSim.
    unfold GetIterGeneric__artifact_ed80d5fcded75199a2db.run_self, GetIterSpecialized__artifact_ed80d5fcded75199a2db.run_self.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite GetIterSpecialized__artifact_ed80d5fcded75199a2db.run_self_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_virtual :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid GetIterHdr.virtual).
  Proof.
    cStartFunSim.
    unfold GetIterGeneric__artifact_ed80d5fcded75199a2db.run_virtual, GetIterSpecialized__artifact_ed80d5fcded75199a2db.run_virtual.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite GetIterSpecialized__artifact_ed80d5fcded75199a2db.run_virtual_result_matches_generic.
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
End GetIterCRISProof__artifact_ed80d5fcded75199a2db. End GetIterCRISProof__artifact_ed80d5fcded75199a2db.

Print Assumptions GetIterCRISProof__artifact_ed80d5fcded75199a2db.get_iter_ctx_refines.
