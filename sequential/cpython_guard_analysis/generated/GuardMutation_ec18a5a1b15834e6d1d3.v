From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_ec18a5a1b15834e6d1d3.
  Definition mutation_identity : string := "ec18a5a1b15834e6d1d36ff4e07710d2bd4de7280e01f4a587134069f04921dd".
  Definition source_contract_id : string := "cris.proof-profile.guard-elision.store-attr-instance-lock-guard-equivalence.v1".
  Definition excluded_feature : string := "free-threaded-mode".
  Definition source_predicate : string :=
    "LOCK_OBJECT(value)".

  Record ProfileGuardState : Type := {
    retained_guard : bool;
    excluded_guard : bool;
  }.

  Definition profile_admissible (s : ProfileGuardState) : Prop :=
    excluded_guard s = true.

  Definition original_guard (s : ProfileGuardState) : bool :=
    retained_guard s && excluded_guard s.

  Definition relaxed_guard (s : ProfileGuardState) : bool :=
    retained_guard s.

  Theorem guard_equivalent : forall s,
    profile_admissible s -> original_guard s = relaxed_guard s.
  Proof.
    intros [retained excluded] Hadmissible.
    unfold profile_admissible in Hadmissible. simpl in Hadmissible.
    subst excluded. now destruct retained.
  Qed.
End GuardMutation_ec18a5a1b15834e6d1d3.

Print Assumptions GuardMutation_ec18a5a1b15834e6d1d3.guard_equivalent.
