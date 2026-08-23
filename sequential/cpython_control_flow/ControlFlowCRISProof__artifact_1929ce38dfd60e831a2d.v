From CRIS.common Require Import CRIS.
From CRIS.cpython_control_flow Require Import
  ControlFlowHeader__artifact_1929ce38dfd60e831a2d ControlFlowGeneric__artifact_1929ce38dfd60e831a2d ControlFlowSpecialized__artifact_1929ce38dfd60e831a2d.

Module ControlFlowCRISProof__artifact_1929ce38dfd60e831a2d. Section ControlFlowCRISProof__artifact_1929ce38dfd60e831a2d.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := ControlFlowGeneric__artifact_1929ce38dfd60e831a2d.t.
  Local Notation Specialized := ControlFlowSpecialized__artifact_1929ce38dfd60e831a2d.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_jump_no_jit :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid ControlFlowHdr.jump_no_jit).
  Proof.
    cStartFunSim.
    unfold ControlFlowGeneric__artifact_1929ce38dfd60e831a2d.run_jump_no_jit,
      ControlFlowSpecialized__artifact_1929ce38dfd60e831a2d.run_jump_no_jit.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ControlFlowSpecialized__artifact_1929ce38dfd60e831a2d.run_jump_no_jit_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_jump_jit :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid ControlFlowHdr.jump_jit).
  Proof.
    cStartFunSim.
    unfold ControlFlowGeneric__artifact_1929ce38dfd60e831a2d.run_jump_jit,
      ControlFlowSpecialized__artifact_1929ce38dfd60e831a2d.run_jump_jit.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ControlFlowSpecialized__artifact_1929ce38dfd60e831a2d.run_jump_jit_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_resume_check :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid ControlFlowHdr.resume_check).
  Proof.
    cStartFunSim.
    unfold ControlFlowGeneric__artifact_1929ce38dfd60e831a2d.run_resume_check,
      ControlFlowSpecialized__artifact_1929ce38dfd60e831a2d.run_resume_check.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ControlFlowSpecialized__artifact_1929ce38dfd60e831a2d.run_resume_check_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_resume_check_jit :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid ControlFlowHdr.resume_check_jit).
  Proof.
    cStartFunSim.
    unfold ControlFlowGeneric__artifact_1929ce38dfd60e831a2d.run_resume_check_jit,
      ControlFlowSpecialized__artifact_1929ce38dfd60e831a2d.run_resume_check_jit.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ControlFlowSpecialized__artifact_1929ce38dfd60e831a2d.run_resume_check_jit_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    try (unfold Generic, ControlFlowGeneric__artifact_1929ce38dfd60e831a2d.t, SMod.to_mod,
        ControlFlowGeneric__artifact_1929ce38dfd60e831a2d.smod, ControlFlowGeneric__artifact_1929ce38dfd60e831a2d.fnsems; mod_tac).
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_jump_no_jit.
    - iApply simF_jump_jit.
    - iApply simF_resume_check.
    - iApply simF_resume_check_jit.
  Qed.

  Theorem control_flow_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End ControlFlowCRISProof__artifact_1929ce38dfd60e831a2d. End ControlFlowCRISProof__artifact_1929ce38dfd60e831a2d.

Print Assumptions ControlFlowCRISProof__artifact_1929ce38dfd60e831a2d.control_flow_ctx_refines.
