From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_874622c6caa85abd026a.
  Definition mutation_identity : string := "874622c6caa85abd026a8b01539f3771a4d630e4fab1a6dbe672136c923a3d7c".
  Definition source_contract_id : string := "cris.proof-profile.guard-elision.store-attr-hint-lock-guard-equivalence.v1".
  Definition excluded_feature : string := "free-threaded-mode".
  Definition source_predicate : string :=
    "LOCK_OBJECT(dict)".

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
End GuardMutation_874622c6caa85abd026a.

Print Assumptions GuardMutation_874622c6caa85abd026a.guard_equivalent.
