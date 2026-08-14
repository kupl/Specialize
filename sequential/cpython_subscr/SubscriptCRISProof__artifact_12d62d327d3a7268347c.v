From CRIS.common Require Import CRIS.
From CRIS.cpython_subscr Require Import
  SubscriptHeader__artifact_12d62d327d3a7268347c SubscriptGeneric__artifact_12d62d327d3a7268347c SubscriptSpecialized__artifact_12d62d327d3a7268347c.
From CRIS.cpython_subscr.generated Require Import
  BinaryOpSubscrDictExtracted
  BinaryOpSubscrListIntExtracted
  BinaryOpSubscrListSliceExtracted
  BinaryOpSubscrStrIntExtracted
  BinaryOpSubscrTupleIntExtracted
  BinaryOpSubscrUstrIntExtracted.

Module SubscriptCRISProof__artifact_12d62d327d3a7268347c. Section SubscriptCRISProof__artifact_12d62d327d3a7268347c.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := SubscriptGeneric__artifact_12d62d327d3a7268347c.t.
  Local Notation Specialized := SubscriptSpecialized__artifact_12d62d327d3a7268347c.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_list_int :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid SubscriptHdr.list_int).
  Proof.
    cStartFunSim.
    unfold SubscriptGeneric__artifact_12d62d327d3a7268347c.run, SubscriptSpecialized__artifact_12d62d327d3a7268347c.run_list_int.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite BinaryOpSubscrListIntExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_tuple_int :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid SubscriptHdr.tuple_int).
  Proof.
    cStartFunSim.
    unfold SubscriptGeneric__artifact_12d62d327d3a7268347c.run, SubscriptSpecialized__artifact_12d62d327d3a7268347c.run_tuple_int.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite BinaryOpSubscrTupleIntExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_str_int :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid SubscriptHdr.str_int).
  Proof.
    cStartFunSim.
    unfold SubscriptGeneric__artifact_12d62d327d3a7268347c.run, SubscriptSpecialized__artifact_12d62d327d3a7268347c.run_str_int.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite BinaryOpSubscrStrIntExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_ustr_int :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid SubscriptHdr.ustr_int).
  Proof.
    cStartFunSim.
    unfold SubscriptGeneric__artifact_12d62d327d3a7268347c.run, SubscriptSpecialized__artifact_12d62d327d3a7268347c.run_ustr_int.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite BinaryOpSubscrUstrIntExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_dict :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid SubscriptHdr.dict).
  Proof.
    cStartFunSim.
    unfold SubscriptGeneric__artifact_12d62d327d3a7268347c.run, SubscriptSpecialized__artifact_12d62d327d3a7268347c.run_dict.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite BinaryOpSubscrDictExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_list_slice :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid SubscriptHdr.list_slice).
  Proof.
    cStartFunSim.
    unfold SubscriptGeneric__artifact_12d62d327d3a7268347c.run, SubscriptSpecialized__artifact_12d62d327d3a7268347c.run_list_slice.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite BinaryOpSubscrListSliceExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_getitem :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid SubscriptHdr.getitem).
  Proof.
    cStartFunSim.
    unfold SubscriptGeneric__artifact_12d62d327d3a7268347c.run_getitem, SubscriptSpecialized__artifact_12d62d327d3a7268347c.run_getitem.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite SubscriptSpecialized__artifact_12d62d327d3a7268347c.run_getitem_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - mod_tac.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_list_int.
    - iApply simF_tuple_int.
    - iApply simF_str_int.
    - iApply simF_ustr_int.
    - iApply simF_dict.
    - iApply simF_list_slice.
    - iApply simF_getitem.
  Qed.

  (** One CRIS contextual-refinement theorem covers the six direct subscript
      specializations and the hybrid Python-[__getitem__] frame specialization
      whose source construction and invalidation boundaries are checked by
      generated certificates. *)
  Theorem subscript_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End SubscriptCRISProof__artifact_12d62d327d3a7268347c. End SubscriptCRISProof__artifact_12d62d327d3a7268347c.

Print Assumptions SubscriptCRISProof__artifact_12d62d327d3a7268347c.subscript_ctx_refines.
