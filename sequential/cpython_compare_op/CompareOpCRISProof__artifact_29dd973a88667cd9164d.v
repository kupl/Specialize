From CRIS.common Require Import CRIS.
From CRIS.cpython_compare_op Require Import
  CompareOpHeader__artifact_29dd973a88667cd9164d CompareOpGeneric__artifact_29dd973a88667cd9164d CompareOpSpecialized__artifact_29dd973a88667cd9164d.
From CRIS.cpython_compare_op.generated Require Import
  CompareOpIntExtracted__artifact_29dd973a88667cd9164d CompareOpFloatExtracted__artifact_29dd973a88667cd9164d CompareOpStrExtracted__artifact_29dd973a88667cd9164d.

Module CompareOpCRISProof__artifact_29dd973a88667cd9164d. Section CompareOpCRISProof__artifact_29dd973a88667cd9164d.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := CompareOpGeneric__artifact_29dd973a88667cd9164d.t.
  Local Notation Specialized := CompareOpSpecialized__artifact_29dd973a88667cd9164d.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_int :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.int).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_29dd973a88667cd9164d.run_int, CompareOpSpecialized__artifact_29dd973a88667cd9164d.run_int.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpIntExtracted__artifact_29dd973a88667cd9164d.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_float :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.float).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_29dd973a88667cd9164d.run_float, CompareOpSpecialized__artifact_29dd973a88667cd9164d.run_float.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpFloatExtracted__artifact_29dd973a88667cd9164d.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_string :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.string).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_29dd973a88667cd9164d.run_string, CompareOpSpecialized__artifact_29dd973a88667cd9164d.run_string.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpStrExtracted__artifact_29dd973a88667cd9164d.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    try (unfold Generic, CompareOpGeneric__artifact_29dd973a88667cd9164d.t, SMod.to_mod,
        CompareOpGeneric__artifact_29dd973a88667cd9164d.smod, CompareOpGeneric__artifact_29dd973a88667cd9164d.fnsems; mod_tac).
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
End CompareOpCRISProof__artifact_29dd973a88667cd9164d. End CompareOpCRISProof__artifact_29dd973a88667cd9164d.

Print Assumptions CompareOpCRISProof__artifact_29dd973a88667cd9164d.compare_op_ctx_refines.
