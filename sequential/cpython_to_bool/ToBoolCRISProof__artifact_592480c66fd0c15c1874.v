From CRIS.common Require Import CRIS.
From CRIS.cpython_to_bool Require Import
  ToBoolHeader__artifact_592480c66fd0c15c1874 ToBoolGeneric__artifact_592480c66fd0c15c1874 ToBoolSpecialized__artifact_592480c66fd0c15c1874.
From CRIS.cpython_to_bool.generated Require Import
  ToBoolAlwaysTrueConstructionExtracted__artifact_592480c66fd0c15c1874 ToBoolAlwaysTrueExtracted__artifact_592480c66fd0c15c1874
  ToBoolBoolExtracted ToBoolIntExtracted ToBoolListExtracted
  ToBoolNoneExtracted ToBoolStrExtracted.

Module ToBoolCRISProof__artifact_592480c66fd0c15c1874. Section ToBoolCRISProof__artifact_592480c66fd0c15c1874.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := ToBoolGeneric__artifact_592480c66fd0c15c1874.t.
  Local Notation Specialized := ToBoolSpecialized__artifact_592480c66fd0c15c1874.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_always_true :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid ToBoolHdr.always_true).
  Proof.
    cStartFunSim.
    unfold ToBoolGeneric__artifact_592480c66fd0c15c1874.run_always_true,
      ToBoolSpecialized__artifact_592480c66fd0c15c1874.run_always_true.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ToBoolAlwaysTrueExtracted__artifact_592480c66fd0c15c1874.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_bool :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ToBoolHdr.bool).
  Proof.
    cStartFunSim.
    unfold ToBoolGeneric__artifact_592480c66fd0c15c1874.run, ToBoolSpecialized__artifact_592480c66fd0c15c1874.run_bool.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ToBoolBoolExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_int :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ToBoolHdr.int).
  Proof.
    cStartFunSim.
    unfold ToBoolGeneric__artifact_592480c66fd0c15c1874.run, ToBoolSpecialized__artifact_592480c66fd0c15c1874.run_int.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ToBoolIntExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_list :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ToBoolHdr.list).
  Proof.
    cStartFunSim.
    unfold ToBoolGeneric__artifact_592480c66fd0c15c1874.run, ToBoolSpecialized__artifact_592480c66fd0c15c1874.run_list.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ToBoolListExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_none :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ToBoolHdr.none).
  Proof.
    cStartFunSim.
    unfold ToBoolGeneric__artifact_592480c66fd0c15c1874.run, ToBoolSpecialized__artifact_592480c66fd0c15c1874.run_none.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ToBoolNoneExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_string :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid ToBoolHdr.string).
  Proof.
    cStartFunSim.
    unfold ToBoolGeneric__artifact_592480c66fd0c15c1874.run, ToBoolSpecialized__artifact_592480c66fd0c15c1874.run_string.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ToBoolStrExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    try (unfold Generic, ToBoolGeneric__artifact_592480c66fd0c15c1874.t, SMod.to_mod,
        ToBoolGeneric__artifact_592480c66fd0c15c1874.smod, ToBoolGeneric__artifact_592480c66fd0c15c1874.fnsems; mod_tac).
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_always_true.
    - iApply simF_bool.
    - iApply simF_int.
    - iApply simF_list.
    - iApply simF_none.
    - iApply simF_string.
  Qed.

  Theorem to_bool_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End ToBoolCRISProof__artifact_592480c66fd0c15c1874. End ToBoolCRISProof__artifact_592480c66fd0c15c1874.

Print Assumptions ToBoolCRISProof__artifact_592480c66fd0c15c1874.to_bool_ctx_refines.
