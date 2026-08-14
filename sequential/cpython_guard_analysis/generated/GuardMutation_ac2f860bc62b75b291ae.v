From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_for_iter Require Import ForIter.

Open Scope string_scope.

Module GuardMutation_ac2f860bc62b75b291ae.
  Import CPythonForIter.

  Definition mutation_identity : string := "ac2f860bc62b75b291ae55aaf6b6307960e9f7746c006eee055f4550640eec79".
  Definition source_type_symbol : string := "PyGen_Type".
  Definition source_contract_id : string := "cpython.type-finality.PyGen_Type.98c7ca7b.v1".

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
    andb (original_type_guard candidate) (guard_for_iter IterGen s).

  Definition relaxed_mutation_guard
      (candidate : CandidateRuntimeType) (s : State) : bool :=
    andb (relaxed_type_guard candidate) (guard_for_iter IterGen s).

  Theorem guard_equivalent : forall candidate s,
    source_admissible candidate ->
    original_mutation_guard candidate s =
      relaxed_mutation_guard candidate s.
  Proof. intros [] s Hadmissible; [reflexivity|contradiction]. Qed.
End GuardMutation_ac2f860bc62b75b291ae.

Print Assumptions GuardMutation_ac2f860bc62b75b291ae.guard_equivalent.
