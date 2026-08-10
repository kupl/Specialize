From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_f2350f8e58e54dcd2218.
  Definition mutation_identity : string := "f2350f8e58e54dcd2218e8a59ef44850574ce1e9df71176a6b3887ad49435a36".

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
End GuardMutation_f2350f8e58e54dcd2218.

Print Assumptions GuardMutation_f2350f8e58e54dcd2218.guard_equivalent.
