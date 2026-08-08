From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_1acf41a2c900043a3c5c.
  Definition mutation_identity : string := "1acf41a2c900043a3c5c8c671b9394751221621aa6bad14feb379aece049feba".

  Inductive CandidateRuntimeType : Type :=
  | ExactAsyncGenASend
  | ProperAsyncGenASendSubtype.

  Definition source_admissible (candidate : CandidateRuntimeType) : Prop :=
    match candidate with
    | ExactAsyncGenASend => True
    | ProperAsyncGenASendSubtype => False
    end.

  Definition original_type_guard
      (candidate : CandidateRuntimeType) : bool :=
    match candidate with
    | ExactAsyncGenASend => true
    | ProperAsyncGenASendSubtype => false
    end.

  Definition relaxed_type_guard (_ : CandidateRuntimeType) : bool := true.

  Theorem guard_equivalent : forall candidate,
    source_admissible candidate ->
    original_type_guard candidate = relaxed_type_guard candidate.
  Proof. intros [] Hadmissible; try reflexivity; contradiction. Qed.
End GuardMutation_1acf41a2c900043a3c5c.

Print Assumptions GuardMutation_1acf41a2c900043a3c5c.guard_equivalent.
