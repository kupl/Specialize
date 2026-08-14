From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_b53b0f367a8a48286daa.
  Definition mutation_identity : string := "b53b0f367a8a48286daabda0c352d0e3a6c06cf88bf994733ab75fa55b2811ee".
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
End GuardMutation_b53b0f367a8a48286daa.

Print Assumptions GuardMutation_b53b0f367a8a48286daa.guard_equivalent.
