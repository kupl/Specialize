From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallAllocInitHeader CallAllocInitGeneric CallAllocInitSpecialized__artifact_8fc117501f04b3b7bb12.
Module CallAllocInitCRISProof__artifact_8fc117501f04b3b7bb12. Section S.
  Context `{!crisG Γ Σ α β τ _S _I}.
  Local Notation Generic := CallAllocInitGeneric.t.
  Local Notation Specialized := CallAllocInitSpecialized__artifact_8fc117501f04b3b7bb12.t.
  Local Definition IstFull := IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.
  Lemma simF : ⊢ ISim.sim_fun open Generic Specialized IstFull (fid CallAllocInitHdr.run).
  Proof.
    cStartFunSim. unfold CallAllocInitGeneric.run, CallAllocInitSpecialized__artifact_8fc117501f04b3b7bb12.run.
    destruct Any.downcast; cStepsS; des_ifs. cStepsS. cStepsT.
    rewrite CallAllocInitSpecialized__artifact_8fc117501f04b3b7bb12.run_matches. cStep. iSplit; et.
  Qed.
  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof. cStartModSim. - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss. - iApply simF. Qed.
  Theorem call_alloc_and_enter_init_ctx_refines : ⊢ ctx_refines Specialized Generic.
  Proof. iApply main_adequacy. iApply sim. Qed.
End S. End CallAllocInitCRISProof__artifact_8fc117501f04b3b7bb12.
Print Assumptions CallAllocInitCRISProof__artifact_8fc117501f04b3b7bb12.call_alloc_and_enter_init_ctx_refines.
