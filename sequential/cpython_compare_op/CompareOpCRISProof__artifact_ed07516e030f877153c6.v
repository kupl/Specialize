From CRIS.common Require Import CRIS.
From CRIS.cpython_compare_op Require Import
  CompareOpHeader__artifact_ed07516e030f877153c6 CompareOpGeneric__artifact_ed07516e030f877153c6 CompareOpSpecialized__artifact_ed07516e030f877153c6.
From CRIS.cpython_compare_op.generated Require Import
  CompareOpIntExtracted__artifact_ed07516e030f877153c6 CompareOpFloatExtracted__artifact_ed07516e030f877153c6 CompareOpStrExtracted__artifact_ed07516e030f877153c6.

Module CompareOpCRISProof__artifact_ed07516e030f877153c6. Section CompareOpCRISProof__artifact_ed07516e030f877153c6.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := CompareOpGeneric__artifact_ed07516e030f877153c6.t.
  Local Notation Specialized := CompareOpSpecialized__artifact_ed07516e030f877153c6.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_int :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.int).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_ed07516e030f877153c6.run_int, CompareOpSpecialized__artifact_ed07516e030f877153c6.run_int.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpIntExtracted__artifact_ed07516e030f877153c6.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_float :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.float).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_ed07516e030f877153c6.run_float, CompareOpSpecialized__artifact_ed07516e030f877153c6.run_float.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpFloatExtracted__artifact_ed07516e030f877153c6.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_string :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.string).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_ed07516e030f877153c6.run_string, CompareOpSpecialized__artifact_ed07516e030f877153c6.run_string.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpStrExtracted__artifact_ed07516e030f877153c6.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    try (unfold Generic, CompareOpGeneric__artifact_ed07516e030f877153c6.t, SMod.to_mod,
        CompareOpGeneric__artifact_ed07516e030f877153c6.smod, CompareOpGeneric__artifact_ed07516e030f877153c6.fnsems; mod_tac).
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_int.
    - iApply simF_float.
    - iApply simF_string.
  Qed.

  (** The three source-extracted COMPARE_OP dispatches contextually refine
      their shared generic semantics.  [CString] inputs also carry the
      selector invariant imposed by CPython's specialization installer. *)
  Theorem compare_op_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End CompareOpCRISProof__artifact_ed07516e030f877153c6. End CompareOpCRISProof__artifact_ed07516e030f877153c6.

Print Assumptions CompareOpCRISProof__artifact_ed07516e030f877153c6.compare_op_ctx_refines.
