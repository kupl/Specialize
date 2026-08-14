From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_cc33e12eafba8bdfb596.
  Definition mutation_identity : string := "cc33e12eafba8bdfb59642a1353841147b69239bda2b932145fc1de1e04647f9".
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
End GuardMutation_cc33e12eafba8bdfb596.

Print Assumptions GuardMutation_cc33e12eafba8bdfb596.guard_equivalent.
