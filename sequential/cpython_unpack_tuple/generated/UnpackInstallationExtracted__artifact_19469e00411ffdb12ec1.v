(** Generated from [_Py_Specialize_UnpackSequence] in Python/specialize.c.
    The checked fallthrough arity gates establish that TWO_TUPLE can only be
    installed with bytecode operand 2. 3.14.6+
    (8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d). Do not edit. *)
From Stdlib Require Import List String Bool Arith.

Import ListNotations.
Open Scope string_scope.

Module UnpackInstallationExtracted__artifact_19469e00411ffdb12ec1.
  Definition source_version : string := "3.14.6+".
  Definition source_commit : string := "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d".
  Definition source_file : string := "Python/specialize.c".
  Definition construction_function : string := "_Py_Specialize_UnpackSequence".

  Definition tuple_install_line : nat := 2820.
  Definition tuple_exact_type_condition : string :=
    "PyTuple_CheckExact ( seq )".
  Definition tuple_arity_gate : string :=
    "PyTuple_GET_SIZE ( seq ) != oparg".

  Definition list_install_line : nat := 2829.
  Definition list_exact_type_condition : string :=
    "PyList_CheckExact ( seq )".
  Definition list_arity_gate : string :=
    "PyList_GET_SIZE ( seq ) != oparg".

  Definition two_tuple_install_line : nat := 2817.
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
End UnpackInstallationExtracted__artifact_19469e00411ffdb12ec1.

Print Assumptions UnpackInstallationExtracted__artifact_19469e00411ffdb12ec1.two_tuple_installed_oparg_is_two.
