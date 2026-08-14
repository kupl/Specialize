From CRIS.common Require Import CRIS.
From CRIS.cpython_subtract_int Require Import
  SubtractIntHeader SubtractIntGeneric SubtractIntSpecialized__artifact_16aa2c70d83068cf136d.
From CRIS.cpython_subtract_int.generated Require Import
  BinaryOpSubtractIntExtracted__artifact_16aa2c70d83068cf136d.

Module SubtractIntCRISProof__artifact_16aa2c70d83068cf136d. Section SubtractIntCRISProof__artifact_16aa2c70d83068cf136d.
  Import BinaryOpSubtractIntExtracted__artifact_16aa2c70d83068cf136d.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := SubtractIntGeneric.t.
  Local Notation Specialized := SubtractIntSpecialized__artifact_16aa2c70d83068cf136d.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_run :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid SubtractIntHdr.run).
  Proof.
    cStartFunSim.
    unfold SubtractIntGeneric.run, SubtractIntSpecialized__artifact_16aa2c70d83068cf136d.run.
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

  Theorem subtract_int_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End SubtractIntCRISProof__artifact_16aa2c70d83068cf136d. End SubtractIntCRISProof__artifact_16aa2c70d83068cf136d.

Print Assumptions SubtractIntCRISProof__artifact_16aa2c70d83068cf136d.subtract_int_ctx_refines.
