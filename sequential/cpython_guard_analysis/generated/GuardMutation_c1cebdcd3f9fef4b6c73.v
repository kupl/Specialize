From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_c1cebdcd3f9fef4b6c73.
  Definition mutation_identity : string := "c1cebdcd3f9fef4b6c73c81c91b3a3af008df45799228150b1a00415adc79c95".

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
End GuardMutation_c1cebdcd3f9fef4b6c73.

Print Assumptions GuardMutation_c1cebdcd3f9fef4b6c73.guard_equivalent.
