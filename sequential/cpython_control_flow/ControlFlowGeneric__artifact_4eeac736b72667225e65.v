From CRIS.common Require Import CRIS.
From CRIS.cpython_control_flow Require Import ControlFlow ControlFlowHeader__artifact_4eeac736b72667225e65.
From CRIS.cpython_control_flow.generated Require Import
  ControlFlowConstructionExtracted__artifact_4eeac736b72667225e65.

Module ControlFlowGeneric__artifact_4eeac736b72667225e65. Section ControlFlowGeneric__artifact_4eeac736b72667225e65.
  Import CPythonControlFlow ControlFlowConstructionExtracted__artifact_4eeac736b72667225e65.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_jump_no_jit
      (input : InstalledInput JumpBackwardNoJit) : itree crisE Outcome :=
    Ret (generic_control JumpBackwardNoJit
      (installed_state JumpBackwardNoJit input)).
  Definition run_jump_jit
      (input : InstalledInput JumpBackwardJit) : itree crisE Outcome :=
    Ret (generic_control JumpBackwardJit
      (installed_state JumpBackwardJit input)).
  Definition run_resume_check
      (input : InstalledInput ResumeCheck) : itree crisE Outcome :=
    Ret (generic_control ResumeCheck
      (installed_state ResumeCheck input)).
  Definition run_resume_check_jit
      (input : InstalledInput ResumeCheckJit) : itree crisE Outcome :=
    Ret (generic_control ResumeCheckJit
      (installed_state ResumeCheckJit input)).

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
End ControlFlowGeneric__artifact_4eeac736b72667225e65. End ControlFlowGeneric__artifact_4eeac736b72667225e65.
