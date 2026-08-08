From CRIS.common Require Import CRIS.
From CRIS.cpython_add_int Require Import
  AddIntHeader AddIntGeneric AddIntSpecialized__artifact_c21234b71bdfaf410f56.
From CRIS.cpython_add_int.generated Require Import BinaryOpAddIntExtracted__artifact_c21234b71bdfaf410f56.

Module AddIntCRISProof__artifact_c21234b71bdfaf410f56. Section AddIntCRISProof__artifact_c21234b71bdfaf410f56.
  Import BinaryOpAddIntExtracted__artifact_c21234b71bdfaf410f56.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := AddIntGeneric.t.
  Local Notation Specialized := AddIntSpecialized__artifact_c21234b71bdfaf410f56.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_run :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid AddIntHdr.run).
  Proof.
    cStartFunSim.
    unfold AddIntGeneric.run, AddIntSpecialized__artifact_c21234b71bdfaf410f56.run.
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

  (** Actual CRIS contextual refinement, in implementation/specification
      order.  The generated guard hit and deoptimization obligations are
      discharged before this module-level adequacy theorem. *)
  Theorem add_int_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End AddIntCRISProof__artifact_c21234b71bdfaf410f56. End AddIntCRISProof__artifact_c21234b71bdfaf410f56.

Print Assumptions AddIntCRISProof__artifact_c21234b71bdfaf410f56.add_int_ctx_refines.
