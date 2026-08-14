From CRIS.common Require Import CRIS.
From CRIS.cpython_get_iter Require Import
  GetIterHeader__artifact_375a8c3e544f05f15851 GetIterGeneric__artifact_375a8c3e544f05f15851 GetIterSpecialized__artifact_375a8c3e544f05f15851.
From CRIS.cpython_get_iter.generated Require Import
  GetIterSelfExtracted__artifact_375a8c3e544f05f15851 GetIterVirtualExtracted__artifact_375a8c3e544f05f15851.

Module GetIterCRISProof__artifact_375a8c3e544f05f15851. Section GetIterCRISProof__artifact_375a8c3e544f05f15851.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := GetIterGeneric__artifact_375a8c3e544f05f15851.t.
  Local Notation Specialized := GetIterSpecialized__artifact_375a8c3e544f05f15851.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_self :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid GetIterHdr.self).
  Proof.
    cStartFunSim.
    unfold GetIterGeneric__artifact_375a8c3e544f05f15851.run_self, GetIterSpecialized__artifact_375a8c3e544f05f15851.run_self.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite GetIterSpecialized__artifact_375a8c3e544f05f15851.run_self_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_virtual :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid GetIterHdr.virtual).
  Proof.
    cStartFunSim.
    unfold GetIterGeneric__artifact_375a8c3e544f05f15851.run_virtual, GetIterSpecialized__artifact_375a8c3e544f05f15851.run_virtual.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite GetIterSpecialized__artifact_375a8c3e544f05f15851.run_virtual_result_matches_generic.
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
End GetIterCRISProof__artifact_375a8c3e544f05f15851. End GetIterCRISProof__artifact_375a8c3e544f05f15851.

Print Assumptions GetIterCRISProof__artifact_375a8c3e544f05f15851.get_iter_ctx_refines.
