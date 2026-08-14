From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_7a9ea38450aed2233406.
  Definition mutation_identity : string := "7a9ea38450aed223340689e4a0be18e66d9c57170b54fac4eca22a4d4e1e5dad".
  Definition source_contract_id : string := "cris.proof-profile.guard-elision.call-list-append-lock-guard-equivalence.v1".
  Definition excluded_feature : string := "free-threaded-mode".
  Definition source_predicate : string :=
    "LOCK_OBJECT(self_o)".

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
End GuardMutation_7a9ea38450aed2233406.

Print Assumptions GuardMutation_7a9ea38450aed2233406.guard_equivalent.
