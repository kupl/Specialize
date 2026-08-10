From CRIS.common Require Import CRIS.
From CRIS.cpython_load_global Require Import
  LoadGlobalHeader__artifact_28d25fd13b8d494d21e9 LoadGlobalGeneric__artifact_28d25fd13b8d494d21e9 LoadGlobalSpecialized__artifact_28d25fd13b8d494d21e9.

Module LoadGlobalCRISProof__artifact_28d25fd13b8d494d21e9. Section LoadGlobalCRISProof__artifact_28d25fd13b8d494d21e9.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := LoadGlobalGeneric__artifact_28d25fd13b8d494d21e9.t.
  Local Notation Specialized := LoadGlobalSpecialized__artifact_28d25fd13b8d494d21e9.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_module :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadGlobalHdr.module).
  Proof.
    cStartFunSim.
    unfold LoadGlobalGeneric__artifact_28d25fd13b8d494d21e9.run_module,
      LoadGlobalSpecialized__artifact_28d25fd13b8d494d21e9.run_module.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadGlobalSpecialized__artifact_28d25fd13b8d494d21e9.run_module_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_builtin :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadGlobalHdr.builtin).
  Proof.
    cStartFunSim.
    unfold LoadGlobalGeneric__artifact_28d25fd13b8d494d21e9.run_builtin,
      LoadGlobalSpecialized__artifact_28d25fd13b8d494d21e9.run_builtin.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadGlobalSpecialized__artifact_28d25fd13b8d494d21e9.run_builtin_result_matches_generic.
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
End LoadGlobalCRISProof__artifact_28d25fd13b8d494d21e9. End LoadGlobalCRISProof__artifact_28d25fd13b8d494d21e9.

Print Assumptions LoadGlobalCRISProof__artifact_28d25fd13b8d494d21e9.load_global_ctx_refines.
