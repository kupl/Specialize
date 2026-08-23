From CRIS.common Require Import CRIS.
From CRIS.cpython_for_iter Require Import
  ForIterHeader__artifact_d22b7a94ad9acc59b22f ForIterGeneric__artifact_d22b7a94ad9acc59b22f ForIterSpecialized__artifact_d22b7a94ad9acc59b22f.

Module ForIterCRISProof__artifact_d22b7a94ad9acc59b22f. Section ForIterCRISProof__artifact_d22b7a94ad9acc59b22f.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := ForIterGeneric__artifact_d22b7a94ad9acc59b22f.t.
  Local Notation Specialized := ForIterSpecialized__artifact_d22b7a94ad9acc59b22f.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_list :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ForIterHdr.list).
  Proof.
    cStartFunSim.
    unfold ForIterGeneric__artifact_d22b7a94ad9acc59b22f.run_list, ForIterSpecialized__artifact_d22b7a94ad9acc59b22f.run_list.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ForIterSpecialized__artifact_d22b7a94ad9acc59b22f.run_list_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_tuple :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ForIterHdr.tuple).
  Proof.
    cStartFunSim.
    unfold ForIterGeneric__artifact_d22b7a94ad9acc59b22f.run_tuple, ForIterSpecialized__artifact_d22b7a94ad9acc59b22f.run_tuple.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ForIterSpecialized__artifact_d22b7a94ad9acc59b22f.run_tuple_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_range :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ForIterHdr.range).
  Proof.
    cStartFunSim.
    unfold ForIterGeneric__artifact_d22b7a94ad9acc59b22f.run_range, ForIterSpecialized__artifact_d22b7a94ad9acc59b22f.run_range.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ForIterSpecialized__artifact_d22b7a94ad9acc59b22f.run_range_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_gen :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ForIterHdr.gen).
  Proof.
    cStartFunSim.
    unfold ForIterGeneric__artifact_d22b7a94ad9acc59b22f.run_gen, ForIterSpecialized__artifact_d22b7a94ad9acc59b22f.run_gen.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ForIterSpecialized__artifact_d22b7a94ad9acc59b22f.run_gen_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_virtual :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ForIterHdr.virtual).
  Proof.
    cStartFunSim.
    unfold ForIterGeneric__artifact_d22b7a94ad9acc59b22f.run_virtual, ForIterSpecialized__artifact_d22b7a94ad9acc59b22f.run_virtual.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ForIterSpecialized__artifact_d22b7a94ad9acc59b22f.run_virtual_result_matches_generic.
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
End ForIterCRISProof__artifact_d22b7a94ad9acc59b22f. End ForIterCRISProof__artifact_d22b7a94ad9acc59b22f.

Print Assumptions ForIterCRISProof__artifact_d22b7a94ad9acc59b22f.for_iter_ctx_refines.
