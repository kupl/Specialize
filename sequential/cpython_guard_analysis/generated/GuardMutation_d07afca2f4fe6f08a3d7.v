From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_d07afca2f4fe6f08a3d7.
  Definition mutation_identity : string := "d07afca2f4fe6f08a3d7b46009e369d8da850f16d03b77de2be165d5580fc5f8".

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
End GuardMutation_d07afca2f4fe6f08a3d7.

Print Assumptions GuardMutation_d07afca2f4fe6f08a3d7.guard_equivalent.
