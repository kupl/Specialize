From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_ed92d79645d8aa8ed9b8.
  Definition mutation_identity : string := "ed92d79645d8aa8ed9b8fcb4355fd362c81656bd3f06ef7d944aefcf72cebc41".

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
End GuardMutation_ed92d79645d8aa8ed9b8.

Print Assumptions GuardMutation_ed92d79645d8aa8ed9b8.guard_equivalent.
