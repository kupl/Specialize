From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_2d3142a51aa076e657f1.
  Definition mutation_identity : string := "2d3142a51aa076e657f101990ff959fa5c8f05d4f62542aa9ba73258f570ed6d".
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
End GuardMutation_2d3142a51aa076e657f1.

Print Assumptions GuardMutation_2d3142a51aa076e657f1.guard_equivalent.
