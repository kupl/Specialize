From CRIS.common Require Import CRIS.
From CRIS.cpython_contains_op Require Import
  ContainsOpHeader__artifact_4e59e6c7e1153cbb903f ContainsOpGeneric__artifact_4e59e6c7e1153cbb903f ContainsOpSpecialized__artifact_4e59e6c7e1153cbb903f.

Module ContainsOpCRISProof__artifact_4e59e6c7e1153cbb903f. Section ContainsOpCRISProof__artifact_4e59e6c7e1153cbb903f.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := ContainsOpGeneric__artifact_4e59e6c7e1153cbb903f.t.
  Local Notation Specialized := ContainsOpSpecialized__artifact_4e59e6c7e1153cbb903f.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_dict :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid ContainsOpHdr.dict).
  Proof.
    cStartFunSim.
    unfold ContainsOpGeneric__artifact_4e59e6c7e1153cbb903f.run_dict,
      ContainsOpSpecialized__artifact_4e59e6c7e1153cbb903f.run_dict.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ContainsOpSpecialized__artifact_4e59e6c7e1153cbb903f.run_dict_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_set :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid ContainsOpHdr.set).
  Proof.
    cStartFunSim.
    unfold ContainsOpGeneric__artifact_4e59e6c7e1153cbb903f.run_set,
      ContainsOpSpecialized__artifact_4e59e6c7e1153cbb903f.run_set.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ContainsOpSpecialized__artifact_4e59e6c7e1153cbb903f.run_set_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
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
End ContainsOpCRISProof__artifact_4e59e6c7e1153cbb903f. End ContainsOpCRISProof__artifact_4e59e6c7e1153cbb903f.

Print Assumptions ContainsOpCRISProof__artifact_4e59e6c7e1153cbb903f.contains_op_ctx_refines.
