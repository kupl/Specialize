From CRIS.common Require Import CRIS.
From CRIS.cpython_compare_op Require Import
  CompareOpHeader__artifact_13a363fbc9a416da5bfe CompareOpGeneric__artifact_13a363fbc9a416da5bfe CompareOpSpecialized__artifact_13a363fbc9a416da5bfe.
From CRIS.cpython_compare_op.generated Require Import
  CompareOpIntExtracted__artifact_13a363fbc9a416da5bfe CompareOpFloatExtracted__artifact_13a363fbc9a416da5bfe CompareOpStrExtracted__artifact_13a363fbc9a416da5bfe.

Module CompareOpCRISProof__artifact_13a363fbc9a416da5bfe. Section CompareOpCRISProof__artifact_13a363fbc9a416da5bfe.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := CompareOpGeneric__artifact_13a363fbc9a416da5bfe.t.
  Local Notation Specialized := CompareOpSpecialized__artifact_13a363fbc9a416da5bfe.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_int :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.int).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_13a363fbc9a416da5bfe.run_int, CompareOpSpecialized__artifact_13a363fbc9a416da5bfe.run_int.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpIntExtracted__artifact_13a363fbc9a416da5bfe.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_float :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.float).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_13a363fbc9a416da5bfe.run_float, CompareOpSpecialized__artifact_13a363fbc9a416da5bfe.run_float.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpFloatExtracted__artifact_13a363fbc9a416da5bfe.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_string :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid CompareOpHdr.string).
  Proof.
    cStartFunSim.
    unfold CompareOpGeneric__artifact_13a363fbc9a416da5bfe.run_string, CompareOpSpecialized__artifact_13a363fbc9a416da5bfe.run_string.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      CompareOpStrExtracted__artifact_13a363fbc9a416da5bfe.extracted_installed_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    try (unfold Generic, CompareOpGeneric__artifact_13a363fbc9a416da5bfe.t, SMod.to_mod,
        CompareOpGeneric__artifact_13a363fbc9a416da5bfe.smod, CompareOpGeneric__artifact_13a363fbc9a416da5bfe.fnsems; mod_tac).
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
End CompareOpCRISProof__artifact_13a363fbc9a416da5bfe. End CompareOpCRISProof__artifact_13a363fbc9a416da5bfe.

Print Assumptions CompareOpCRISProof__artifact_13a363fbc9a416da5bfe.compare_op_ctx_refines.
