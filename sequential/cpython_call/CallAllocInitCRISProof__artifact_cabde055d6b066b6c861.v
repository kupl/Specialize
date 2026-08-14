From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallAllocInitHeader__artifact_cabde055d6b066b6c861 CallAllocInitGeneric__artifact_cabde055d6b066b6c861 CallAllocInitSpecialized__artifact_cabde055d6b066b6c861.
Module CallAllocInitCRISProof__artifact_cabde055d6b066b6c861. Section S.
  Context `{!crisG Γ Σ α β τ _S _I}.
  Local Notation Generic := CallAllocInitGeneric__artifact_cabde055d6b066b6c861.t.
  Local Notation Specialized := CallAllocInitSpecialized__artifact_cabde055d6b066b6c861.t.
  Local Definition IstFull := IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.
  Lemma simF : ⊢ ISim.sim_fun open Generic Specialized IstFull (fid CallAllocInitHdr.run).
  Proof.
    cStartFunSim. unfold CallAllocInitGeneric__artifact_cabde055d6b066b6c861.run, CallAllocInitSpecialized__artifact_cabde055d6b066b6c861.run.
    destruct Any.downcast; cStepsS; des_ifs. cStepsS. cStepsT.
    rewrite CallAllocInitSpecialized__artifact_cabde055d6b066b6c861.run_matches. cStep. iSplit; et.
  Qed.
  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof. cStartModSim. - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss. - iApply simF. Qed.
  Theorem call_alloc_and_enter_init_ctx_refines : ⊢ ctx_refines Specialized Generic.
  Proof. iApply main_adequacy. iApply sim. Qed.
End S. End CallAllocInitCRISProof__artifact_cabde055d6b066b6c861.
Print Assumptions CallAllocInitCRISProof__artifact_cabde055d6b066b6c861.call_alloc_and_enter_init_ctx_refines.
