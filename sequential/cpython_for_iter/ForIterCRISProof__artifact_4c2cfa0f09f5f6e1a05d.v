From CRIS.common Require Import CRIS.
From CRIS.cpython_for_iter Require Import
  ForIterHeader__artifact_4c2cfa0f09f5f6e1a05d ForIterGeneric__artifact_4c2cfa0f09f5f6e1a05d ForIterSpecialized__artifact_4c2cfa0f09f5f6e1a05d.

Module ForIterCRISProof__artifact_4c2cfa0f09f5f6e1a05d. Section ForIterCRISProof__artifact_4c2cfa0f09f5f6e1a05d.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := ForIterGeneric__artifact_4c2cfa0f09f5f6e1a05d.t.
  Local Notation Specialized := ForIterSpecialized__artifact_4c2cfa0f09f5f6e1a05d.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_list :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ForIterHdr.list).
  Proof.
    cStartFunSim.
    unfold ForIterGeneric__artifact_4c2cfa0f09f5f6e1a05d.run_list, ForIterSpecialized__artifact_4c2cfa0f09f5f6e1a05d.run_list.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ForIterSpecialized__artifact_4c2cfa0f09f5f6e1a05d.run_list_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_tuple :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ForIterHdr.tuple).
  Proof.
    cStartFunSim.
    unfold ForIterGeneric__artifact_4c2cfa0f09f5f6e1a05d.run_tuple, ForIterSpecialized__artifact_4c2cfa0f09f5f6e1a05d.run_tuple.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ForIterSpecialized__artifact_4c2cfa0f09f5f6e1a05d.run_tuple_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_range :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ForIterHdr.range).
  Proof.
    cStartFunSim.
    unfold ForIterGeneric__artifact_4c2cfa0f09f5f6e1a05d.run_range, ForIterSpecialized__artifact_4c2cfa0f09f5f6e1a05d.run_range.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ForIterSpecialized__artifact_4c2cfa0f09f5f6e1a05d.run_range_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_gen :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ForIterHdr.gen).
  Proof.
    cStartFunSim.
    unfold ForIterGeneric__artifact_4c2cfa0f09f5f6e1a05d.run_gen, ForIterSpecialized__artifact_4c2cfa0f09f5f6e1a05d.run_gen.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ForIterSpecialized__artifact_4c2cfa0f09f5f6e1a05d.run_gen_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_virtual :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ForIterHdr.virtual).
  Proof.
    cStartFunSim.
    unfold ForIterGeneric__artifact_4c2cfa0f09f5f6e1a05d.run_virtual, ForIterSpecialized__artifact_4c2cfa0f09f5f6e1a05d.run_virtual.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ForIterSpecialized__artifact_4c2cfa0f09f5f6e1a05d.run_virtual_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_list.
    - iApply simF_tuple.
    - iApply simF_range.
    - iApply simF_gen.
    - iApply simF_virtual.
  Qed.

  Theorem for_iter_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End ForIterCRISProof__artifact_4c2cfa0f09f5f6e1a05d. End ForIterCRISProof__artifact_4c2cfa0f09f5f6e1a05d.

Print Assumptions ForIterCRISProof__artifact_4c2cfa0f09f5f6e1a05d.for_iter_ctx_refines.
