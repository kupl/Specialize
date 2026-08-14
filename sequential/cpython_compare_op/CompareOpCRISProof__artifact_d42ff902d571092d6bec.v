From CRIS.common Require Import CRIS.
From CRIS.cpython_compare_op Require Import
  CompareOpHeader__artifact_d42ff902d571092d6bec CompareOpGeneric__artifact_d42ff902d571092d6bec CompareOpSpecialized__artifact_d42ff902d571092d6bec.
From CRIS.cpython_compare_op.generated Require Import
  CompareOpIntExtracted__artifact_d42ff902d571092d6bec CompareOpFloatExtracted__artifact_d42ff902d571092d6bec CompareOpStrExtracted__artifact_d42ff902d571092d6bec.

Module CompareOpCRISProof__artifact_d42ff902d571092d6bec. Section CompareOpCRISProof__artifact_d42ff902d571092d6bec.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := CompareOpGeneric__artifact_d42ff902d571092d6bec.t.
  Local Notation Specialized := CompareOpSpecialized__artifact_d42ff902d571092d6bec.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_int :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.int).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_d42ff902d571092d6bec.run_int, CompareOpSpecialized__artifact_d42ff902d571092d6bec.run_int.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpIntExtracted__artifact_d42ff902d571092d6bec.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_float :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.float).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_d42ff902d571092d6bec.run_float, CompareOpSpecialized__artifact_d42ff902d571092d6bec.run_float.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpFloatExtracted__artifact_d42ff902d571092d6bec.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_string :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.string).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_d42ff902d571092d6bec.run_string, CompareOpSpecialized__artifact_d42ff902d571092d6bec.run_string.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpStrExtracted__artifact_d42ff902d571092d6bec.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    try (unfold Generic, CompareOpGeneric__artifact_d42ff902d571092d6bec.t, SMod.to_mod,
        CompareOpGeneric__artifact_d42ff902d571092d6bec.smod, CompareOpGeneric__artifact_d42ff902d571092d6bec.fnsems; mod_tac).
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
End CompareOpCRISProof__artifact_d42ff902d571092d6bec. End CompareOpCRISProof__artifact_d42ff902d571092d6bec.

Print Assumptions CompareOpCRISProof__artifact_d42ff902d571092d6bec.compare_op_ctx_refines.
