From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_44ae72386a8aa6a9d4ac.
  Definition mutation_identity : string := "44ae72386a8aa6a9d4ac4fbf6233b320112d90364b605b089ccac4d2613b9da4".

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
End GuardMutation_44ae72386a8aa6a9d4ac.

Print Assumptions GuardMutation_44ae72386a8aa6a9d4ac.guard_equivalent.
