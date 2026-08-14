From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_73aa4a06be88897753f5.
  Definition mutation_identity : string := "73aa4a06be88897753f5620f4333937ff5b12d36fe02d45e27b208d964313e59".
  Definition source_contract_id : string := "cris.proof-profile.guard-elision.store-subscr-list-lock-guard-equivalence.v1".
  Definition excluded_feature : string := "free-threaded-mode".
  Definition source_predicate : string :=
    "LOCK_OBJECT(list)".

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
End GuardMutation_73aa4a06be88897753f5.

Print Assumptions GuardMutation_73aa4a06be88897753f5.guard_equivalent.
