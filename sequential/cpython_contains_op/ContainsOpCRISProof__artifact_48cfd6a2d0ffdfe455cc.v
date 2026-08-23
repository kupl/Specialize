From CRIS.common Require Import CRIS.
From CRIS.cpython_contains_op Require Import
  ContainsOpHeader__artifact_48cfd6a2d0ffdfe455cc ContainsOpGeneric__artifact_48cfd6a2d0ffdfe455cc ContainsOpSpecialized__artifact_48cfd6a2d0ffdfe455cc.

Module ContainsOpCRISProof__artifact_48cfd6a2d0ffdfe455cc. Section ContainsOpCRISProof__artifact_48cfd6a2d0ffdfe455cc.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := ContainsOpGeneric__artifact_48cfd6a2d0ffdfe455cc.t.
  Local Notation Specialized := ContainsOpSpecialized__artifact_48cfd6a2d0ffdfe455cc.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_dict :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid ContainsOpHdr.dict).
  Proof.
    cStartFunSim.
    unfold ContainsOpGeneric__artifact_48cfd6a2d0ffdfe455cc.run_dict,
      ContainsOpSpecialized__artifact_48cfd6a2d0ffdfe455cc.run_dict.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ContainsOpSpecialized__artifact_48cfd6a2d0ffdfe455cc.run_dict_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_set :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid ContainsOpHdr.set).
  Proof.
    cStartFunSim.
    unfold ContainsOpGeneric__artifact_48cfd6a2d0ffdfe455cc.run_set,
      ContainsOpSpecialized__artifact_48cfd6a2d0ffdfe455cc.run_set.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ContainsOpSpecialized__artifact_48cfd6a2d0ffdfe455cc.run_set_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    try (unfold Generic, ContainsOpGeneric__artifact_48cfd6a2d0ffdfe455cc.t, SMod.to_mod,
        ContainsOpGeneric__artifact_48cfd6a2d0ffdfe455cc.smod, ContainsOpGeneric__artifact_48cfd6a2d0ffdfe455cc.fnsems; mod_tac).
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_dict.
    - iApply simF_set.
  Qed.

  Theorem contains_op_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End ContainsOpCRISProof__artifact_48cfd6a2d0ffdfe455cc. End ContainsOpCRISProof__artifact_48cfd6a2d0ffdfe455cc.

Print Assumptions ContainsOpCRISProof__artifact_48cfd6a2d0ffdfe455cc.contains_op_ctx_refines.
