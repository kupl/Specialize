From CRIS.common Require Import CRIS.
From CRIS.cpython_control_flow Require Import
  ControlFlowHeader__artifact_69c0994388c31dde5557 ControlFlowGeneric__artifact_69c0994388c31dde5557 ControlFlowSpecialized__artifact_69c0994388c31dde5557.

Module ControlFlowCRISProof__artifact_69c0994388c31dde5557. Section ControlFlowCRISProof__artifact_69c0994388c31dde5557.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := ControlFlowGeneric__artifact_69c0994388c31dde5557.t.
  Local Notation Specialized := ControlFlowSpecialized__artifact_69c0994388c31dde5557.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_jump_no_jit :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid ControlFlowHdr.jump_no_jit).
  Proof.
    cStartFunSim.
    unfold ControlFlowGeneric__artifact_69c0994388c31dde5557.run_jump_no_jit,
      ControlFlowSpecialized__artifact_69c0994388c31dde5557.run_jump_no_jit.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ControlFlowSpecialized__artifact_69c0994388c31dde5557.run_jump_no_jit_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_jump_jit :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid ControlFlowHdr.jump_jit).
  Proof.
    cStartFunSim.
    unfold ControlFlowGeneric__artifact_69c0994388c31dde5557.run_jump_jit,
      ControlFlowSpecialized__artifact_69c0994388c31dde5557.run_jump_jit.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ControlFlowSpecialized__artifact_69c0994388c31dde5557.run_jump_jit_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_resume_check :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid ControlFlowHdr.resume_check).
  Proof.
    cStartFunSim.
    unfold ControlFlowGeneric__artifact_69c0994388c31dde5557.run_resume_check,
      ControlFlowSpecialized__artifact_69c0994388c31dde5557.run_resume_check.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ControlFlowSpecialized__artifact_69c0994388c31dde5557.run_resume_check_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_resume_check_jit :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid ControlFlowHdr.resume_check_jit).
  Proof.
    cStartFunSim.
    unfold ControlFlowGeneric__artifact_69c0994388c31dde5557.run_resume_check_jit,
      ControlFlowSpecialized__artifact_69c0994388c31dde5557.run_resume_check_jit.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite ControlFlowSpecialized__artifact_69c0994388c31dde5557.run_resume_check_jit_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    try (unfold Generic, ControlFlowGeneric__artifact_69c0994388c31dde5557.t, SMod.to_mod,
        ControlFlowGeneric__artifact_69c0994388c31dde5557.smod, ControlFlowGeneric__artifact_69c0994388c31dde5557.fnsems; mod_tac).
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
End ControlFlowCRISProof__artifact_69c0994388c31dde5557. End ControlFlowCRISProof__artifact_69c0994388c31dde5557.

Print Assumptions ControlFlowCRISProof__artifact_69c0994388c31dde5557.control_flow_ctx_refines.
