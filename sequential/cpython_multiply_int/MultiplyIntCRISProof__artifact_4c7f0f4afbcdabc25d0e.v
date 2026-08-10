From CRIS.common Require Import CRIS.
From CRIS.cpython_multiply_int Require Import
  MultiplyIntHeader MultiplyIntGeneric MultiplyIntSpecialized__artifact_4c7f0f4afbcdabc25d0e.
From CRIS.cpython_multiply_int.generated Require Import
  BinaryOpMultiplyIntExtracted__artifact_4c7f0f4afbcdabc25d0e.

Module MultiplyIntCRISProof__artifact_4c7f0f4afbcdabc25d0e. Section MultiplyIntCRISProof__artifact_4c7f0f4afbcdabc25d0e.
  Import BinaryOpMultiplyIntExtracted__artifact_4c7f0f4afbcdabc25d0e.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := MultiplyIntGeneric.t.
  Local Notation Specialized := MultiplyIntSpecialized__artifact_4c7f0f4afbcdabc25d0e.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_run :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid MultiplyIntHdr.run).
  Proof.
    cStartFunSim.
    unfold MultiplyIntGeneric.run, MultiplyIntSpecialized__artifact_4c7f0f4afbcdabc25d0e.run.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_run.
  Qed.

  Theorem multiply_int_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End MultiplyIntCRISProof__artifact_4c7f0f4afbcdabc25d0e. End MultiplyIntCRISProof__artifact_4c7f0f4afbcdabc25d0e.

Print Assumptions MultiplyIntCRISProof__artifact_4c7f0f4afbcdabc25d0e.multiply_int_ctx_refines.
