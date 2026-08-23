From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallAllocInitHeader__artifact_be8c81ca12b655b7be9f CallAllocInitGeneric__artifact_be8c81ca12b655b7be9f CallAllocInitSpecialized__artifact_be8c81ca12b655b7be9f.
Module CallAllocInitCRISProof__artifact_be8c81ca12b655b7be9f. Section S.
  Context `{!crisG Γ Σ α β τ _S _I}.
  Local Notation Generic := CallAllocInitGeneric__artifact_be8c81ca12b655b7be9f.t.
  Local Notation Specialized := CallAllocInitSpecialized__artifact_be8c81ca12b655b7be9f.t.
  Local Definition IstFull := IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.
  Lemma simF : ⊢ ISim.sim_fun open Generic Specialized IstFull (fid CallAllocInitHdr.run).
  Proof.
    cStartFunSim. unfold CallAllocInitGeneric__artifact_be8c81ca12b655b7be9f.run, CallAllocInitSpecialized__artifact_be8c81ca12b655b7be9f.run.
    destruct Any.downcast; cStepsS; des_ifs. cStepsS. cStepsT.
    rewrite CallAllocInitSpecialized__artifact_be8c81ca12b655b7be9f.run_matches. cStep. iSplit; et.
  Qed.
  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof. cStartModSim. - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss. - iApply simF. Qed.
  Theorem call_alloc_and_enter_init_ctx_refines : ⊢ ctx_refines Specialized Generic.
  Proof. iApply main_adequacy. iApply sim. Qed.
End S. End CallAllocInitCRISProof__artifact_be8c81ca12b655b7be9f.
Print Assumptions CallAllocInitCRISProof__artifact_be8c81ca12b655b7be9f.call_alloc_and_enter_init_ctx_refines.
