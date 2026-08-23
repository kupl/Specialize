From CRIS.common Require Import CRIS.
From CRIS.cpython_load_global Require Import
  LoadGlobalHeader__artifact_b13dfd7a14b93190aafe LoadGlobalGeneric__artifact_b13dfd7a14b93190aafe LoadGlobalSpecialized__artifact_b13dfd7a14b93190aafe.

Module LoadGlobalCRISProof__artifact_b13dfd7a14b93190aafe. Section LoadGlobalCRISProof__artifact_b13dfd7a14b93190aafe.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := LoadGlobalGeneric__artifact_b13dfd7a14b93190aafe.t.
  Local Notation Specialized := LoadGlobalSpecialized__artifact_b13dfd7a14b93190aafe.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_module :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadGlobalHdr.module).
  Proof.
    cStartFunSim.
    unfold LoadGlobalGeneric__artifact_b13dfd7a14b93190aafe.run_module,
      LoadGlobalSpecialized__artifact_b13dfd7a14b93190aafe.run_module.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadGlobalSpecialized__artifact_b13dfd7a14b93190aafe.run_module_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_builtin :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadGlobalHdr.builtin).
  Proof.
    cStartFunSim.
    unfold LoadGlobalGeneric__artifact_b13dfd7a14b93190aafe.run_builtin,
      LoadGlobalSpecialized__artifact_b13dfd7a14b93190aafe.run_builtin.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadGlobalSpecialized__artifact_b13dfd7a14b93190aafe.run_builtin_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_module.
    - iApply simF_builtin.
  Qed.

  Theorem load_global_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End LoadGlobalCRISProof__artifact_b13dfd7a14b93190aafe. End LoadGlobalCRISProof__artifact_b13dfd7a14b93190aafe.

Print Assumptions LoadGlobalCRISProof__artifact_b13dfd7a14b93190aafe.load_global_ctx_refines.
