From CRIS.common Require Import CRIS.
From CRIS.cpython_control_flow Require Import ControlFlow ControlFlowHeader__artifact_f37342e393c3ba29dd8f.
From CRIS.cpython_control_flow.generated Require Import
  ControlFlowConstructionExtracted__artifact_f37342e393c3ba29dd8f JumpBackwardNoJitExtracted__artifact_f37342e393c3ba29dd8f
  JumpBackwardJitExtracted__artifact_f37342e393c3ba29dd8f ResumeCheckExtracted__artifact_f37342e393c3ba29dd8f ResumeCheckJitExtracted__artifact_f37342e393c3ba29dd8f.
From CRIS.cpython_common Require Import Specialization.

Module ControlFlowSpecialized__artifact_f37342e393c3ba29dd8f. Section ControlFlowSpecialized__artifact_f37342e393c3ba29dd8f.
  Import CPythonControlFlow ControlFlowConstructionExtracted__artifact_f37342e393c3ba29dd8f.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_jump_no_jit
      (input : InstalledInput JumpBackwardNoJit) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      JumpBackwardNoJitExtracted__artifact_f37342e393c3ba29dd8f.extracted_semantics input).
  Definition run_jump_jit
      (input : InstalledInput JumpBackwardJit) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      JumpBackwardJitExtracted__artifact_f37342e393c3ba29dd8f.extracted_semantics input).
  Definition run_resume_check
      (input : InstalledInput ResumeCheck) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      ResumeCheckExtracted__artifact_f37342e393c3ba29dd8f.extracted_semantics input).
  Definition run_resume_check_jit
      (input : InstalledInput ResumeCheckJit) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      ResumeCheckJitExtracted__artifact_f37342e393c3ba29dd8f.extracted_semantics input).

  Lemma run_jump_no_jit_result_matches_generic input :
    CPythonSpecialization.dispatch
        JumpBackwardNoJitExtracted__artifact_f37342e393c3ba29dd8f.extracted_semantics input =
      generic_control JumpBackwardNoJit
        (installed_state JumpBackwardNoJit input).
  Proof. apply JumpBackwardNoJitExtracted__artifact_f37342e393c3ba29dd8f.extracted_dispatch_matches_generic. Qed.
  Lemma run_jump_jit_result_matches_generic input :
    CPythonSpecialization.dispatch
        JumpBackwardJitExtracted__artifact_f37342e393c3ba29dd8f.extracted_semantics input =
      generic_control JumpBackwardJit
        (installed_state JumpBackwardJit input).
  Proof. apply JumpBackwardJitExtracted__artifact_f37342e393c3ba29dd8f.extracted_dispatch_matches_generic. Qed.
  Lemma run_resume_check_result_matches_generic input :
    CPythonSpecialization.dispatch
        ResumeCheckExtracted__artifact_f37342e393c3ba29dd8f.extracted_semantics input =
      generic_control ResumeCheck
        (installed_state ResumeCheck input).
  Proof. apply ResumeCheckExtracted__artifact_f37342e393c3ba29dd8f.extracted_dispatch_matches_generic. Qed.
  Lemma run_resume_check_jit_result_matches_generic input :
    CPythonSpecialization.dispatch
        ResumeCheckJitExtracted__artifact_f37342e393c3ba29dd8f.extracted_semantics input =
      generic_control ResumeCheckJit
        (installed_state ResumeCheckJit input).
  Proof. apply ResumeCheckJitExtracted__artifact_f37342e393c3ba29dd8f.extracted_dispatch_matches_generic. Qed.

  Definition fnsems : fnsemmap :=
    {[fid ControlFlowHdr.jump_no_jit #
        (msk_scp scopes msk_true,
          (None, cfunU ControlFlowHdr.jump_no_jit run_jump_no_jit));
      fid ControlFlowHdr.jump_jit #
        (msk_scp scopes msk_true,
          (None, cfunU ControlFlowHdr.jump_jit run_jump_jit));
      fid ControlFlowHdr.resume_check #
        (msk_scp scopes msk_true,
          (None, cfunU ControlFlowHdr.resume_check run_resume_check));
      fid ControlFlowHdr.resume_check_jit #
        (msk_scp scopes msk_true,
          (None, cfunU ControlFlowHdr.resume_check_jit run_resume_check_jit))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End ControlFlowSpecialized__artifact_f37342e393c3ba29dd8f. End ControlFlowSpecialized__artifact_f37342e393c3ba29dd8f.
