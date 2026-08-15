From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_e7a5b32d4faf48b20d41.
  Definition mutation_identity : string := "e7a5b32d4faf48b20d4159cdfd7b5a692ffdef1b179a3c1102b2070fa7ac3588".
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
End GuardMutation_e7a5b32d4faf48b20d41.

Print Assumptions GuardMutation_e7a5b32d4faf48b20d41.guard_equivalent.
