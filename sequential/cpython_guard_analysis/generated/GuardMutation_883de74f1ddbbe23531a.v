From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_883de74f1ddbbe23531a.
  Definition mutation_identity : string := "883de74f1ddbbe23531ae0d4c42351a06e85b01cfaf371a2110c275a35bc6a34".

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
End GuardMutation_883de74f1ddbbe23531a.

Print Assumptions GuardMutation_883de74f1ddbbe23531a.guard_equivalent.
