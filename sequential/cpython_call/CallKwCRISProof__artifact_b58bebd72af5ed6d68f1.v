From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import
  CallKwHeader CallKwGeneric__artifact_b58bebd72af5ed6d68f1 CallKwSpecialized__artifact_b58bebd72af5ed6d68f1.

Module CallKwCRISProof__artifact_b58bebd72af5ed6d68f1. Section CallKwCRISProof__artifact_b58bebd72af5ed6d68f1.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := CallKwGeneric__artifact_b58bebd72af5ed6d68f1.t.
  Local Notation Specialized := CallKwSpecialized__artifact_b58bebd72af5ed6d68f1.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_py :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid CallKwHdr.py).
  Proof.
    cStartFunSim.
    unfold CallKwGeneric__artifact_b58bebd72af5ed6d68f1.run_py, CallKwSpecialized__artifact_b58bebd72af5ed6d68f1.run_py.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallKwSpecialized__artifact_b58bebd72af5ed6d68f1.run_py_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_non_py :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid CallKwHdr.non_py).
  Proof.
    cStartFunSim.
    unfold CallKwGeneric__artifact_b58bebd72af5ed6d68f1.run_non_py, CallKwSpecialized__artifact_b58bebd72af5ed6d68f1.run_non_py.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallKwSpecialized__artifact_b58bebd72af5ed6d68f1.run_non_py_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_py.
    - iApply simF_non_py.
  Qed.

  (** End-to-end CRIS theorem for the two CALL_KW rules whose extracted
      conditions discharge conditional contextual refinement.  The third
      family member, CALL_KW_BOUND_METHOD, is intentionally absent: its
      source-linked counterexample is compiled in
      [CallKwConstructionExtracted.source_call_kw_bound_method_refinement_refuted]. *)
  Theorem call_kw_validated_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End CallKwCRISProof__artifact_b58bebd72af5ed6d68f1. End CallKwCRISProof__artifact_b58bebd72af5ed6d68f1.

Print Assumptions CallKwCRISProof__artifact_b58bebd72af5ed6d68f1.call_kw_validated_ctx_refines.
