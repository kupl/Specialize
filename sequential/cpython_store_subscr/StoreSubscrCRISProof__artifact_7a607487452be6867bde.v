From CRIS.common Require Import CRIS.
From CRIS.cpython_store_subscr Require Import
  StoreSubscrHeader__artifact_7a607487452be6867bde StoreSubscrGeneric__artifact_7a607487452be6867bde StoreSubscrSpecialized__artifact_7a607487452be6867bde.

Module StoreSubscrCRISProof__artifact_7a607487452be6867bde. Section StoreSubscrCRISProof__artifact_7a607487452be6867bde.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := StoreSubscrGeneric__artifact_7a607487452be6867bde.t.
  Local Notation Specialized := StoreSubscrSpecialized__artifact_7a607487452be6867bde.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_list_int :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid StoreSubscrHdr.list_int).
  Proof.
    cStartFunSim.
    unfold StoreSubscrGeneric__artifact_7a607487452be6867bde.run_list_int,
      StoreSubscrSpecialized__artifact_7a607487452be6867bde.run_list_int.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite StoreSubscrSpecialized__artifact_7a607487452be6867bde.run_list_int_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_dict :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid StoreSubscrHdr.dict).
  Proof.
    cStartFunSim.
    unfold StoreSubscrGeneric__artifact_7a607487452be6867bde.run_dict,
      StoreSubscrSpecialized__artifact_7a607487452be6867bde.run_dict.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite StoreSubscrSpecialized__artifact_7a607487452be6867bde.run_dict_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_list_int.
    - iApply simF_dict.
  Qed.

  Theorem store_subscr_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End StoreSubscrCRISProof__artifact_7a607487452be6867bde. End StoreSubscrCRISProof__artifact_7a607487452be6867bde.

Print Assumptions StoreSubscrCRISProof__artifact_7a607487452be6867bde.store_subscr_ctx_refines.
