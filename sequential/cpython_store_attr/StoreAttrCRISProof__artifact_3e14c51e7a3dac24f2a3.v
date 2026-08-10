From CRIS.common Require Import CRIS.
From CRIS.cpython_store_attr Require Import
  StoreAttrHeader__artifact_3e14c51e7a3dac24f2a3 StoreAttrGeneric__artifact_3e14c51e7a3dac24f2a3 StoreAttrSpecialized__artifact_3e14c51e7a3dac24f2a3.
From CRIS.cpython_store_attr.generated Require Import
  StoreAttrInstanceValueExtracted__artifact_3e14c51e7a3dac24f2a3 StoreAttrSlotExtracted__artifact_3e14c51e7a3dac24f2a3
  StoreAttrWithHintExtracted__artifact_3e14c51e7a3dac24f2a3.

Module StoreAttrCRISProof__artifact_3e14c51e7a3dac24f2a3. Section StoreAttrCRISProof__artifact_3e14c51e7a3dac24f2a3.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := StoreAttrGeneric__artifact_3e14c51e7a3dac24f2a3.t.
  Local Notation Specialized := StoreAttrSpecialized__artifact_3e14c51e7a3dac24f2a3.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_run :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid StoreAttrHdr.run).
  Proof.
    cStartFunSim.
    unfold StoreAttrGeneric__artifact_3e14c51e7a3dac24f2a3.run, StoreAttrSpecialized__artifact_3e14c51e7a3dac24f2a3.run.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite StoreAttrSlotExtracted__artifact_3e14c51e7a3dac24f2a3.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_instance_value :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid StoreAttrHdr.instance_value).
  Proof.
    cStartFunSim.
    unfold StoreAttrGeneric__artifact_3e14c51e7a3dac24f2a3.run_instance_value,
      StoreAttrSpecialized__artifact_3e14c51e7a3dac24f2a3.run_instance_value.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite StoreAttrInstanceValueExtracted__artifact_3e14c51e7a3dac24f2a3.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_with_hint :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid StoreAttrHdr.with_hint).
  Proof.
    cStartFunSim.
    unfold StoreAttrGeneric__artifact_3e14c51e7a3dac24f2a3.run_with_hint,
      StoreAttrSpecialized__artifact_3e14c51e7a3dac24f2a3.run_with_hint.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite StoreAttrWithHintExtracted__artifact_3e14c51e7a3dac24f2a3.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_run.
    - iApply simF_instance_value.
    - iApply simF_with_hint.
  Qed.

  (** One CRIS contextual-refinement theorem covers SLOT, managed-inline, and
      materialized-dict-hint dispatch, each conditional on its extracted
      installation certificate's explicit hybrid routing contract. *)
  Theorem store_attr_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End StoreAttrCRISProof__artifact_3e14c51e7a3dac24f2a3. End StoreAttrCRISProof__artifact_3e14c51e7a3dac24f2a3.

Print Assumptions StoreAttrCRISProof__artifact_3e14c51e7a3dac24f2a3.store_attr_ctx_refines.
