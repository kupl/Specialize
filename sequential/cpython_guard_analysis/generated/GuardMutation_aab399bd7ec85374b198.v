From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_aab399bd7ec85374b198.
  Definition mutation_identity : string := "aab399bd7ec85374b198ee70bd5e41a5466f920e28adea59d758458b085064f6".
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
End GuardMutation_aab399bd7ec85374b198.

Print Assumptions GuardMutation_aab399bd7ec85374b198.guard_equivalent.
