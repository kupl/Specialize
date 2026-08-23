From CRIS.common Require Import CRIS.
From CRIS.cpython_get_iter Require Import
  GetIterHeader__artifact_4d62514ab9db90c5771a GetIterGeneric__artifact_4d62514ab9db90c5771a GetIterSpecialized__artifact_4d62514ab9db90c5771a.
From CRIS.cpython_get_iter.generated Require Import
  GetIterSelfExtracted__artifact_4d62514ab9db90c5771a GetIterVirtualExtracted__artifact_4d62514ab9db90c5771a.

Module GetIterCRISProof__artifact_4d62514ab9db90c5771a. Section GetIterCRISProof__artifact_4d62514ab9db90c5771a.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := GetIterGeneric__artifact_4d62514ab9db90c5771a.t.
  Local Notation Specialized := GetIterSpecialized__artifact_4d62514ab9db90c5771a.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_self :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid GetIterHdr.self).
  Proof.
    cStartFunSim.
    unfold GetIterGeneric__artifact_4d62514ab9db90c5771a.run_self, GetIterSpecialized__artifact_4d62514ab9db90c5771a.run_self.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite GetIterSpecialized__artifact_4d62514ab9db90c5771a.run_self_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_virtual :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid GetIterHdr.virtual).
  Proof.
    cStartFunSim.
    unfold GetIterGeneric__artifact_4d62514ab9db90c5771a.run_virtual, GetIterSpecialized__artifact_4d62514ab9db90c5771a.run_virtual.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite GetIterSpecialized__artifact_4d62514ab9db90c5771a.run_virtual_result_matches_generic.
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
End GetIterCRISProof__artifact_4d62514ab9db90c5771a. End GetIterCRISProof__artifact_4d62514ab9db90c5771a.

Print Assumptions GetIterCRISProof__artifact_4d62514ab9db90c5771a.get_iter_ctx_refines.
