(** Generated from CPython's CONTAINS_OP installer, generic
    protocol dispatch, native container slots, and specialized uops in
    CPython 3.15.0rc1+dev (f20b504b17d1b35a1404b80ff3578dc9e4762660). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module ContainsOpConstructionExtracted__artifact_13ba7b5e4e1150c6f869.
  Import CPythonContainsOp.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition bytecode_source_file : string :=
    "Python/bytecodes.c".
  Definition installation_function : string :=
    "_Py_Specialize_ContainsOp".
  Definition generic_op : string := "_CONTAINS_OP".
  Definition generic_op_line : nat := 3376.
  Definition generic_helper_line : nat := 3380.
  Definition dict_fast_op : string := "_CONTAINS_OP_DICT".
  Definition dict_fast_line : nat := 3440.
  Definition dict_helper_line : nat := 3446.
  Definition set_fast_op : string := "_CONTAINS_OP_SET".
  Definition set_fast_line : nat := 3421.
  Definition set_helper_line : nat := 3428.
  Definition sequence_dispatch_line : nat :=
    2242.
  Definition dict_public_helper_line : nat :=
    5240.
  Definition set_direct_helper_line : nat :=
    2547.
  Definition dict_install_line : nat := 2945.
  Definition dict_branch_conditions : list string :=
    ["PyAnyDict_CheckExact ( value )"].
  Definition dict_branch_directions : list bool :=
    [true].
  Definition set_install_line : nat := 2949.
  Definition set_branch_conditions : list string :=
    ["PyAnyDict_CheckExact ( value )"; "PySet_CheckExact ( value ) || PyFrozenSet_CheckExact ( value )"].
  Definition set_branch_directions : list bool :=
    [false; true].
  Definition remaining_trusted_contracts : list string :=
    ["PyDict_Contains/dict_contains implements the modeled dict/frozendict membership result, including hash and equality callbacks"; "_PySet_Contains/set_contains implements the modeled set/frozenset membership result, including the unhashable-set conversion rule"; "reference ownership, allocation failure, free-threaded interference, tracing, profiling, Tier 2/JIT, and signals are outside the current profile"].

  Inductive SuccessfulSourcePath : ContainsKind -> Prop :=
  | source_dict_path : SuccessfulSourcePath ContainsDict
  | source_set_path : SuccessfulSourcePath ContainsSet.

  Record InstalledInput (kind : ContainsKind) : Type := {
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
  }.

  (** Emitted only after checking [PySequence_Contains]'s slot dispatch,
      exact dict/frozendict and set/frozenset sequence-table bindings, the
      direct helper/slot joins, ERROR_NO_POP, and result inversion. *)
  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      guard_contains kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_contains kind (installed_state kind input))
        (generic_contains (installed_state kind input)).
  Proof.
    intros kind input Hguard. apply contains_refinement. exact Hguard.
  Qed.
End ContainsOpConstructionExtracted__artifact_13ba7b5e4e1150c6f869.

Print Assumptions
  ContainsOpConstructionExtracted__artifact_13ba7b5e4e1150c6f869.source_generic_step_sound.
