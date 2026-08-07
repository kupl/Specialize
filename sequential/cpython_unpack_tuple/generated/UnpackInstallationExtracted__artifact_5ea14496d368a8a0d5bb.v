(** Generated from [_Py_Specialize_UnpackSequence] in Python/specialize.c.
    The checked fallthrough arity gates establish that TWO_TUPLE can only be
    installed with bytecode operand 2. 3.15.0rc1+dev
    (f20b504b17d1b35a1404b80ff3578dc9e4762660). Do not edit. *)
From Stdlib Require Import List String Bool Arith.

Import ListNotations.
Open Scope string_scope.

Module UnpackInstallationExtracted__artifact_5ea14496d368a8a0d5bb.
  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".
  Definition source_file : string := "Python/specialize.c".
  Definition construction_function : string := "_Py_Specialize_UnpackSequence".

  Definition tuple_install_line : nat := 2613.
  Definition tuple_exact_type_condition : string :=
    "PyTuple_CheckExact ( seq )".
  Definition tuple_arity_gate : string :=
    "PyTuple_GET_SIZE ( seq ) != oparg".

  Definition list_install_line : nat := 2622.
  Definition list_exact_type_condition : string :=
    "PyList_CheckExact ( seq )".
  Definition list_arity_gate : string :=
    "PyList_GET_SIZE ( seq ) != oparg".

  Definition two_tuple_install_line : nat := 2610.
  Definition two_tuple_branch_conditions : list string :=
    ["PyTuple_CheckExact ( seq )"; "PyTuple_GET_SIZE ( seq ) == 2"].
  Definition two_tuple_branch_directions : list bool :=
    [true; true].
  Definition two_tuple_arity_gate : string :=
    "PyTuple_GET_SIZE ( seq ) != oparg".
  Definition two_tuple_fixed_condition : string :=
    "PyTuple_GET_SIZE ( seq ) == 2".

  (** The generated opcode backend consumes this source-derived constant
      instead of accepting an arbitrary [oparg]. *)
  Definition two_tuple_installed_oparg : nat := 2.

  Theorem two_tuple_installed_oparg_is_two :
    two_tuple_installed_oparg = 2.
  Proof. reflexivity. Qed.
End UnpackInstallationExtracted__artifact_5ea14496d368a8a0d5bb.

Print Assumptions UnpackInstallationExtracted__artifact_5ea14496d368a8a0d5bb.two_tuple_installed_oparg_is_two.
