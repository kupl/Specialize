(** Generated from [_Py_Specialize_UnpackSequence] in Python/specialize.c.
    The checked fallthrough arity gates establish that TWO_TUPLE can only be
    installed with bytecode operand 2. 3.16.0a0
    (8ed1479619a3487af72a7c44bf61c9711370d4da). Do not edit. *)
From Stdlib Require Import List String Bool Arith.

Import ListNotations.
Open Scope string_scope.

Module UnpackInstallationExtracted__artifact_c00d1901370f6384339b.
  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "8ed1479619a3487af72a7c44bf61c9711370d4da".
  Definition source_file : string := "Python/specialize.c".
  Definition construction_function : string := "_Py_Specialize_UnpackSequence".

  Definition tuple_install_line : nat := 2591.
  Definition tuple_exact_type_condition : string :=
    "PyTuple_CheckExact ( seq )".
  Definition tuple_arity_gate : string :=
    "PyTuple_GET_SIZE ( seq ) != oparg".

  Definition list_install_line : nat := 2600.
  Definition list_exact_type_condition : string :=
    "PyList_CheckExact ( seq )".
  Definition list_arity_gate : string :=
    "PyList_GET_SIZE ( seq ) != oparg".

  Definition two_tuple_install_line : nat := 2588.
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
End UnpackInstallationExtracted__artifact_c00d1901370f6384339b.

Print Assumptions UnpackInstallationExtracted__artifact_c00d1901370f6384339b.two_tuple_installed_oparg_is_two.
