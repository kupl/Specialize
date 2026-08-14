From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_a4ee25ec3ab8084bac8c.
  Definition mutation_identity : string := "a4ee25ec3ab8084bac8c7f431a17e837ba15b4c5613750fbcf2d212d703178ba".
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
End GuardMutation_a4ee25ec3ab8084bac8c.

Print Assumptions GuardMutation_a4ee25ec3ab8084bac8c.guard_equivalent.
