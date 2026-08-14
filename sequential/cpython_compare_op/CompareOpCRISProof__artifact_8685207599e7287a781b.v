From CRIS.common Require Import CRIS.
From CRIS.cpython_compare_op Require Import
  CompareOpHeader__artifact_8685207599e7287a781b CompareOpGeneric__artifact_8685207599e7287a781b CompareOpSpecialized__artifact_8685207599e7287a781b.
From CRIS.cpython_compare_op.generated Require Import
  CompareOpIntExtracted__artifact_8685207599e7287a781b CompareOpFloatExtracted__artifact_8685207599e7287a781b CompareOpStrExtracted__artifact_8685207599e7287a781b.

Module CompareOpCRISProof__artifact_8685207599e7287a781b. Section CompareOpCRISProof__artifact_8685207599e7287a781b.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := CompareOpGeneric__artifact_8685207599e7287a781b.t.
  Local Notation Specialized := CompareOpSpecialized__artifact_8685207599e7287a781b.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_int :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.int).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_8685207599e7287a781b.run_int, CompareOpSpecialized__artifact_8685207599e7287a781b.run_int.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpIntExtracted__artifact_8685207599e7287a781b.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_float :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.float).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_8685207599e7287a781b.run_float, CompareOpSpecialized__artifact_8685207599e7287a781b.run_float.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpFloatExtracted__artifact_8685207599e7287a781b.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_string :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.string).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_8685207599e7287a781b.run_string, CompareOpSpecialized__artifact_8685207599e7287a781b.run_string.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpStrExtracted__artifact_8685207599e7287a781b.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    try (unfold Generic, CompareOpGeneric__artifact_8685207599e7287a781b.t, SMod.to_mod,
        CompareOpGeneric__artifact_8685207599e7287a781b.smod, CompareOpGeneric__artifact_8685207599e7287a781b.fnsems; mod_tac).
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
End CompareOpCRISProof__artifact_8685207599e7287a781b. End CompareOpCRISProof__artifact_8685207599e7287a781b.

Print Assumptions CompareOpCRISProof__artifact_8685207599e7287a781b.compare_op_ctx_refines.
