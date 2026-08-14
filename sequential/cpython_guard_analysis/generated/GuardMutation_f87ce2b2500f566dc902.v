From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_f87ce2b2500f566dc902.
  Definition mutation_identity : string := "f87ce2b2500f566dc90251f309e0577bb592153dce1b3064bf47cfbd7cdb927f".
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
End GuardMutation_f87ce2b2500f566dc902.

Print Assumptions GuardMutation_f87ce2b2500f566dc902.guard_equivalent.
