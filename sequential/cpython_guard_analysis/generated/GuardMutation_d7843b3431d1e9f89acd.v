From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_d7843b3431d1e9f89acd.
  Definition mutation_identity : string := "d7843b3431d1e9f89acd81e104e2295fecd13d8266a7bdce568c780e8a106099".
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
End GuardMutation_d7843b3431d1e9f89acd.

Print Assumptions GuardMutation_d7843b3431d1e9f89acd.guard_equivalent.
