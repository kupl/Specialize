From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_2862a9f53017f84b3e0e.
  Definition mutation_identity : string := "2862a9f53017f84b3e0e41b69e4cc308f57f0d04e84b1f397362586896abc59e".
  Definition source_contract_id : string := "cris.proof-profile.guard-elision.store-attr-slot-lock-guard-equivalence.v1".
  Definition excluded_feature : string := "free-threaded-mode".
  Definition source_predicate : string :=
    "LOCK_OBJECT(owner_o)".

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
End GuardMutation_2862a9f53017f84b3e0e.

Print Assumptions GuardMutation_2862a9f53017f84b3e0e.guard_equivalent.
