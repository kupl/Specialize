From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import
  CallKwHeader CallKwGeneric CallKwSpecialized.

Module CallKwCRISProof. Section CallKwCRISProof.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := CallKwGeneric.t.
  Local Notation Specialized := CallKwSpecialized.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_py :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid CallKwHdr.py).
  Proof.
    cStartFunSim.
    unfold CallKwGeneric.run_py, CallKwSpecialized.run_py.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallKwSpecialized.run_py_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_non_py :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid CallKwHdr.non_py).
  Proof.
    cStartFunSim.
    unfold CallKwGeneric.run_non_py, CallKwSpecialized.run_non_py.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallKwSpecialized.run_non_py_result_matches_generic.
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
End CallKwCRISProof. End CallKwCRISProof.

Print Assumptions CallKwCRISProof.call_kw_validated_ctx_refines.
