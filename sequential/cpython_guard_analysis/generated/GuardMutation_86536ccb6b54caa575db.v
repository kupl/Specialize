From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_86536ccb6b54caa575db.
  Definition mutation_identity : string := "86536ccb6b54caa575db6e6ecf6720996aceeb54d999738b79fec75bad4a56fe".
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
End GuardMutation_86536ccb6b54caa575db.

Print Assumptions GuardMutation_86536ccb6b54caa575db.guard_equivalent.
