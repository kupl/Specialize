From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_62bf491c0b09d2800c23.
  Definition mutation_identity : string := "62bf491c0b09d2800c234483857b946d60fcd305e1e26b3f2a6bc61fb92ecb22".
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
End GuardMutation_62bf491c0b09d2800c23.

Print Assumptions GuardMutation_62bf491c0b09d2800c23.guard_equivalent.
