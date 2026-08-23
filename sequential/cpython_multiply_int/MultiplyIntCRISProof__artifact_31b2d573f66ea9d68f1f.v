From CRIS.common Require Import CRIS.
From CRIS.cpython_multiply_int Require Import
  MultiplyIntHeader MultiplyIntGeneric MultiplyIntSpecialized__artifact_31b2d573f66ea9d68f1f.
From CRIS.cpython_multiply_int.generated Require Import
  BinaryOpMultiplyIntExtracted__artifact_31b2d573f66ea9d68f1f.

Module MultiplyIntCRISProof__artifact_31b2d573f66ea9d68f1f. Section MultiplyIntCRISProof__artifact_31b2d573f66ea9d68f1f.
  Import BinaryOpMultiplyIntExtracted__artifact_31b2d573f66ea9d68f1f.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := MultiplyIntGeneric.t.
  Local Notation Specialized := MultiplyIntSpecialized__artifact_31b2d573f66ea9d68f1f.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_run :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid MultiplyIntHdr.run).
  Proof.
    cStartFunSim.
    unfold MultiplyIntGeneric.run, MultiplyIntSpecialized__artifact_31b2d573f66ea9d68f1f.run.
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
End MultiplyIntCRISProof__artifact_31b2d573f66ea9d68f1f. End MultiplyIntCRISProof__artifact_31b2d573f66ea9d68f1f.

Print Assumptions MultiplyIntCRISProof__artifact_31b2d573f66ea9d68f1f.multiply_int_ctx_refines.
