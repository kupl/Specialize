From CRIS.common Require Import CRIS.
From CRIS.cpython_multiply_int Require Import
  MultiplyIntHeader MultiplyIntGeneric MultiplyIntSpecialized__artifact_31b2f78e890e6aab36db.
From CRIS.cpython_multiply_int.generated Require Import
  BinaryOpMultiplyIntExtracted__artifact_31b2f78e890e6aab36db.

Module MultiplyIntCRISProof__artifact_31b2f78e890e6aab36db. Section MultiplyIntCRISProof__artifact_31b2f78e890e6aab36db.
  Import BinaryOpMultiplyIntExtracted__artifact_31b2f78e890e6aab36db.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := MultiplyIntGeneric.t.
  Local Notation Specialized := MultiplyIntSpecialized__artifact_31b2f78e890e6aab36db.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_run :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid MultiplyIntHdr.run).
  Proof.
    cStartFunSim.
    unfold MultiplyIntGeneric.run, MultiplyIntSpecialized__artifact_31b2f78e890e6aab36db.run.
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
End MultiplyIntCRISProof__artifact_31b2f78e890e6aab36db. End MultiplyIntCRISProof__artifact_31b2f78e890e6aab36db.

Print Assumptions MultiplyIntCRISProof__artifact_31b2f78e890e6aab36db.multiply_int_ctx_refines.
