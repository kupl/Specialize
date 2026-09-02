From compcert Require Import AST Clight Clightdefs ClightBigstep Ctypes Events
  Integers Maps Values.
From ClightGenerated Require Import GuardSelectedTypeFeatureClight.

Theorem cris_guard_selected_type_feature_returns_zero_without_rhs :
  forall function_entry ge environment temporary_environment memory,
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory
      (Clight.fn_body GuardSelectedTypeFeatureClight.f_cris_guard_selected_type_feature)
      Events.E0
      (Maps.PTree.set GuardSelectedTypeFeatureClight._t'1
        (Values.Vint Integers.Int.zero) temporary_environment)
      memory
      (ClightBigstep.Out_return
        (Some (Values.Vint Integers.Int.zero, tint))).
Proof.
  intros.
  cbn.
  replace Events.E0 with (Events.E0 ** Events.E0) by reflexivity.
  eapply ClightBigstep.exec_Sseq_1.
  - eapply ClightBigstep.exec_Sifthenelse
      with (v1 := Values.Vint Integers.Int.zero) (b := false).
    + repeat first
        [ eapply Clight.eval_Ebinop
        | eapply Clight.eval_Eunop
        | eapply Clight.eval_Ecast
        | apply Clight.eval_Econst_int
        | apply Clight.eval_Econst_long ].
      all: reflexivity.
    + reflexivity.
    + apply ClightBigstep.exec_Sset.
      apply Clight.eval_Econst_int.
  - apply ClightBigstep.exec_Sreturn_some.
    apply Clight.eval_Etempvar.
    apply Maps.PTree.gss.
Qed.

Print Assumptions cris_guard_selected_type_feature_returns_zero_without_rhs.
