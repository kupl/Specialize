From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_3b9d44b40570e52a4bfa.
  Definition mutation_identity : string := "3b9d44b40570e52a4bfaefd754b5e81a9a0205dcd70ed6152bb4c45752d13847".
  Definition source_contract_id : string := "cris.proof-profile.guard-elision.unpack-list-lock-guard-equivalence.v1".
  Definition excluded_feature : string := "free-threaded-mode".
  Definition source_predicate : string :=
    "LOCK_OBJECT(seq_o)".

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
End GuardMutation_3b9d44b40570e52a4bfa.

Print Assumptions GuardMutation_3b9d44b40570e52a4bfa.guard_equivalent.
