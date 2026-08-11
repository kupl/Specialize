From CRIS.common Require Import CRIS.
From CRIS.cpython_subtract_int Require Import
  SubtractIntHeader SubtractIntGeneric SubtractIntSpecialized__artifact_5d268778aff896981b02.
From CRIS.cpython_subtract_int.generated Require Import
  BinaryOpSubtractIntExtracted__artifact_5d268778aff896981b02.

Module SubtractIntCRISProof__artifact_5d268778aff896981b02. Section SubtractIntCRISProof__artifact_5d268778aff896981b02.
  Import BinaryOpSubtractIntExtracted__artifact_5d268778aff896981b02.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := SubtractIntGeneric.t.
  Local Notation Specialized := SubtractIntSpecialized__artifact_5d268778aff896981b02.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_run :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid SubtractIntHdr.run).
  Proof.
    cStartFunSim.
    unfold SubtractIntGeneric.run, SubtractIntSpecialized__artifact_5d268778aff896981b02.run.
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
End SubtractIntCRISProof__artifact_5d268778aff896981b02. End SubtractIntCRISProof__artifact_5d268778aff896981b02.

Print Assumptions SubtractIntCRISProof__artifact_5d268778aff896981b02.subtract_int_ctx_refines.
