From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_for_iter Require Import ForIter.

Open Scope string_scope.

Module GuardMutation_967f1b9dbbcb361ea72f.
  Import CPythonForIter.

  Definition mutation_identity : string := "967f1b9dbbcb361ea72f38df849fda366b0093ba9dc2143539be05dd5dc519a8".
  Definition source_type_symbol : string := "PyRangeIter_Type".
  Definition source_contract_id : string := "cpython.type-finality.PyRangeIter_Type.3b617974.v1".

  Inductive CandidateRuntimeType : Type :=
  | ExactRuntimeType
  | ProperSubtypeRuntimeType.

  (** This predicate is the logical image of the reviewed C type-finality
      contract: absence of [Py_TPFLAGS_BASETYPE] makes the second constructor
      unreachable in the source runtime. *)
  Definition source_admissible (candidate : CandidateRuntimeType) : Prop :=
    match candidate with
    | ExactRuntimeType => True
    | ProperSubtypeRuntimeType => False
    end.

  Definition original_type_guard (candidate : CandidateRuntimeType) : bool :=
    match candidate with
    | ExactRuntimeType => true
    | ProperSubtypeRuntimeType => false
    end.

  Definition relaxed_type_guard (_ : CandidateRuntimeType) : bool := true.

  Definition original_mutation_guard
      (candidate : CandidateRuntimeType) (s : State) : bool :=
    andb (original_type_guard candidate) (guard_for_iter IterRange s).

  Definition relaxed_mutation_guard
      (candidate : CandidateRuntimeType) (s : State) : bool :=
    andb (relaxed_type_guard candidate) (guard_for_iter IterRange s).

  Theorem guard_equivalent : forall candidate s,
    source_admissible candidate ->
    original_mutation_guard candidate s =
      relaxed_mutation_guard candidate s.
  Proof. intros [] s Hadmissible; [reflexivity|contradiction]. Qed.
End GuardMutation_967f1b9dbbcb361ea72f.

Print Assumptions GuardMutation_967f1b9dbbcb361ea72f.guard_equivalent.
