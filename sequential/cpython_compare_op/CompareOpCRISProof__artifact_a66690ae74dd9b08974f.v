From CRIS.common Require Import CRIS.
From CRIS.cpython_compare_op Require Import
  CompareOpHeader CompareOpGeneric CompareOpSpecialized__artifact_a66690ae74dd9b08974f.
From CRIS.cpython_compare_op.generated Require Import
  CompareOpIntExtracted__artifact_a66690ae74dd9b08974f CompareOpFloatExtracted CompareOpStrExtracted.

Module CompareOpCRISProof__artifact_a66690ae74dd9b08974f. Section CompareOpCRISProof__artifact_a66690ae74dd9b08974f.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := CompareOpGeneric.t.
  Local Notation Specialized := CompareOpSpecialized__artifact_a66690ae74dd9b08974f.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_int :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.int).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric.run_int, CompareOpSpecialized__artifact_a66690ae74dd9b08974f.run_int.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpIntExtracted__artifact_a66690ae74dd9b08974f.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_float :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.float).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric.run_float, CompareOpSpecialized__artifact_a66690ae74dd9b08974f.run_float.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpFloatExtracted.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_string :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.string).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric.run_string, CompareOpSpecialized__artifact_a66690ae74dd9b08974f.run_string.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpStrExtracted.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    try (unfold Generic, CompareOpGeneric.t, SMod.to_mod,
        CompareOpGeneric.smod, CompareOpGeneric.fnsems; mod_tac).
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
End CompareOpCRISProof__artifact_a66690ae74dd9b08974f. End CompareOpCRISProof__artifact_a66690ae74dd9b08974f.

Print Assumptions CompareOpCRISProof__artifact_a66690ae74dd9b08974f.compare_op_ctx_refines.
