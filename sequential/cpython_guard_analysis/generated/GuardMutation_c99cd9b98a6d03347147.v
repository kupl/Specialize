From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_c99cd9b98a6d03347147.
  Definition mutation_identity : string := "c99cd9b98a6d033471477c6ab2dc99a204daf3a5f89009debb76b97ab9f83cf1".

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
End GuardMutation_c99cd9b98a6d03347147.

Print Assumptions GuardMutation_c99cd9b98a6d03347147.guard_equivalent.
