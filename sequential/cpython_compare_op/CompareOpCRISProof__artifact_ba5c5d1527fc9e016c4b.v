From CRIS.common Require Import CRIS.
From CRIS.cpython_compare_op Require Import
  CompareOpHeader__artifact_ba5c5d1527fc9e016c4b CompareOpGeneric__artifact_ba5c5d1527fc9e016c4b CompareOpSpecialized__artifact_ba5c5d1527fc9e016c4b.
From CRIS.cpython_compare_op.generated Require Import
  CompareOpIntExtracted__artifact_ba5c5d1527fc9e016c4b CompareOpFloatExtracted__artifact_ba5c5d1527fc9e016c4b CompareOpStrExtracted__artifact_ba5c5d1527fc9e016c4b.

Module CompareOpCRISProof__artifact_ba5c5d1527fc9e016c4b. Section CompareOpCRISProof__artifact_ba5c5d1527fc9e016c4b.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := CompareOpGeneric__artifact_ba5c5d1527fc9e016c4b.t.
  Local Notation Specialized := CompareOpSpecialized__artifact_ba5c5d1527fc9e016c4b.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_int :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.int).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_ba5c5d1527fc9e016c4b.run_int, CompareOpSpecialized__artifact_ba5c5d1527fc9e016c4b.run_int.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpIntExtracted__artifact_ba5c5d1527fc9e016c4b.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_float :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.float).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_ba5c5d1527fc9e016c4b.run_float, CompareOpSpecialized__artifact_ba5c5d1527fc9e016c4b.run_float.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpFloatExtracted__artifact_ba5c5d1527fc9e016c4b.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_string :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.string).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_ba5c5d1527fc9e016c4b.run_string, CompareOpSpecialized__artifact_ba5c5d1527fc9e016c4b.run_string.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpStrExtracted__artifact_ba5c5d1527fc9e016c4b.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    try (unfold Generic, CompareOpGeneric__artifact_ba5c5d1527fc9e016c4b.t, SMod.to_mod,
        CompareOpGeneric__artifact_ba5c5d1527fc9e016c4b.smod, CompareOpGeneric__artifact_ba5c5d1527fc9e016c4b.fnsems; mod_tac).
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
End CompareOpCRISProof__artifact_ba5c5d1527fc9e016c4b. End CompareOpCRISProof__artifact_ba5c5d1527fc9e016c4b.

Print Assumptions CompareOpCRISProof__artifact_ba5c5d1527fc9e016c4b.compare_op_ctx_refines.
