From CRIS.common Require Import CRIS.
From CRIS.cpython_load_global Require Import
  LoadGlobalHeader__artifact_241de3c80f968474c6a2 LoadGlobalGeneric__artifact_241de3c80f968474c6a2 LoadGlobalSpecialized__artifact_241de3c80f968474c6a2.

Module LoadGlobalCRISProof__artifact_241de3c80f968474c6a2. Section LoadGlobalCRISProof__artifact_241de3c80f968474c6a2.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := LoadGlobalGeneric__artifact_241de3c80f968474c6a2.t.
  Local Notation Specialized := LoadGlobalSpecialized__artifact_241de3c80f968474c6a2.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_module :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadGlobalHdr.module).
  Proof.
    cStartFunSim.
    unfold LoadGlobalGeneric__artifact_241de3c80f968474c6a2.run_module,
      LoadGlobalSpecialized__artifact_241de3c80f968474c6a2.run_module.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadGlobalSpecialized__artifact_241de3c80f968474c6a2.run_module_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_builtin :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadGlobalHdr.builtin).
  Proof.
    cStartFunSim.
    unfold LoadGlobalGeneric__artifact_241de3c80f968474c6a2.run_builtin,
      LoadGlobalSpecialized__artifact_241de3c80f968474c6a2.run_builtin.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadGlobalSpecialized__artifact_241de3c80f968474c6a2.run_builtin_result_matches_generic.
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
End LoadGlobalCRISProof__artifact_241de3c80f968474c6a2. End LoadGlobalCRISProof__artifact_241de3c80f968474c6a2.

Print Assumptions LoadGlobalCRISProof__artifact_241de3c80f968474c6a2.load_global_ctx_refines.
