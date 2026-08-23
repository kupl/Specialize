From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_9e7f04ec590cd5ccb8bc.
  Definition mutation_identity : string := "9e7f04ec590cd5ccb8bc9bdc27d1c2777f1539c9d62bb712b28549a2b7be04d6".

  Inductive CandidateRuntimeType : Type :=
  | ExactGenerator
  | ExactCoroutine
  | ProperGeneratorSubtype
  | ProperCoroutineSubtype.

  Definition source_admissible (candidate : CandidateRuntimeType) : Prop :=
    match candidate with
    | ExactGenerator | ExactCoroutine => True
    | ProperGeneratorSubtype | ProperCoroutineSubtype => False
    end.

  Definition original_type_guard
      (candidate : CandidateRuntimeType) : bool :=
    match candidate with
    | ExactGenerator | ExactCoroutine => true
    | ProperGeneratorSubtype | ProperCoroutineSubtype => false
    end.

  Definition relaxed_type_guard (_ : CandidateRuntimeType) : bool := true.

  Theorem guard_equivalent : forall candidate,
    source_admissible candidate ->
    original_type_guard candidate = relaxed_type_guard candidate.
  Proof. intros [] Hadmissible; try reflexivity; contradiction. Qed.
End GuardMutation_9e7f04ec590cd5ccb8bc.

Print Assumptions GuardMutation_9e7f04ec590cd5ccb8bc.guard_equivalent.
