From CRIS.common Require Import CRIS.
From CRIS.cpython_control_flow Require Import ControlFlow.
From CRIS.cpython_control_flow.generated Require Import
  ControlFlowConstructionExtracted__artifact_8022b1ff9fc73fc5e3c8.

Module ControlFlowHdr.
  Import CPythonControlFlow ControlFlowConstructionExtracted__artifact_8022b1ff9fc73fc5e3c8.

  Definition jump_no_jit :=
    fnsig "CPython.JUMP_BACKWARD_NO_JIT.dispatch"
      (fntyp (InstalledInput JumpBackwardNoJit) Outcome).
  Definition jump_jit :=
    fnsig "CPython.JUMP_BACKWARD_JIT.dispatch"
      (fntyp (InstalledInput JumpBackwardJit) Outcome).
  Definition resume_check :=
    fnsig "CPython.RESUME_CHECK.dispatch"
      (fntyp (InstalledInput ResumeCheck) Outcome).
  Definition resume_check_jit :=
    fnsig "CPython.RESUME_CHECK_JIT.dispatch"
      (fntyp (InstalledInput ResumeCheckJit) Outcome).
End ControlFlowHdr.
