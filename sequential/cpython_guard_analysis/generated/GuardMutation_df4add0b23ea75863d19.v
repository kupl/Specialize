From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_df4add0b23ea75863d19.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "df4add0b23ea75863d19f00da5287471ea191226c02f62ea24e879efa6898c48".

  Theorem guard_necessary : direct_guard_necessary GuardSelfNull.
  Proof. exact self_null_guard_necessary. Qed.
End GuardMutation_df4add0b23ea75863d19.

Print Assumptions GuardMutation_df4add0b23ea75863d19.guard_necessary.
