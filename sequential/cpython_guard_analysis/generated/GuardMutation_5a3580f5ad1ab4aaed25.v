From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_5a3580f5ad1ab4aaed25.
  Definition mutation_identity : string := "5a3580f5ad1ab4aaed2527e4d11a8f256b7c00c3748834ca990e20a464d5612d".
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
End GuardMutation_5a3580f5ad1ab4aaed25.

Print Assumptions GuardMutation_5a3580f5ad1ab4aaed25.guard_equivalent.
