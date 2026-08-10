(** Generated from CPython's unicode-add installation,
    generic number/sequence protocol, exact-unicode slots, and fast uops in
    CPython 3.16.0a0 (8ed1479619a3487af72a7c44bf61c9711370d4da). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.

Import ListNotations.
Open Scope string_scope.

Module UnicodeAddConstructionExtracted__artifact_f6b3818005a38bc08d7e.
  Import CPythonUnicodeAdd.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "8ed1479619a3487af72a7c44bf61c9711370d4da".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition installation_function : string :=
    "_Py_Specialize_BinaryOp".
  Definition generic_op_line : nat := 5915.
  Definition generic_success_cleanup_protocol : string :=
    "retained-inputs+cleanup-uops".
  Definition add_dispatch_line : nat := 318.
  Definition inplace_dispatch_line : nat := 331.
  Definition add_protocol_line : nat := 1140.
  Definition inplace_protocol_line : nat := 1309.
  Definition concat_helper_line : nat := 11690.
  Definition append_helper_line : nat := 11739.
  Definition plain_fast_line : nat := 946.
  Definition plain_error_primitive : string :=
    "ERROR_NO_POP".
  Definition plain_preserves_inputs_until_error : bool :=
    true.
  Definition plain_output_arity : nat := 3.
  Definition inplace_fast_line : nat := 969.
  Definition inplace_output_arity : nat := 1.
  Definition inplace_guard_exit_primitive : string :=
    "EXIT_IF".
  Definition plain_install_line : nat := 2368.
  Definition plain_branch_conditions : list string :=
    ["! Py_IS_TYPE ( lhs , Py_TYPE ( rhs ) )"; "PyUnicode_CheckExact ( lhs )"; "to_store && PyStackRef_AsPyObjectBorrow ( locals [ next . op . arg ] ) == lhs"].
  Definition plain_branch_directions : list bool :=
    [false; true; false].
  Definition inplace_install_line : nat := 2365.
  Definition inplace_branch_conditions : list string :=
    ["! Py_IS_TYPE ( lhs , Py_TYPE ( rhs ) )"; "PyUnicode_CheckExact ( lhs )"; "to_store && PyStackRef_AsPyObjectBorrow ( locals [ next . op . arg ] ) == lhs"].
  Definition inplace_branch_directions : list bool :=
    [false; true; true].
  Definition remaining_trusted_contracts : list string :=
    ["PyUnicode_Concat and PyUnicode_Append return the modeled character concatenation or the modeled Python exception"; "after the installer-certified STORE_FAST, PyUnicode_Append's resize/allocation choices preserve observable value and alias behavior in the current ownership abstraction"; "reference counting details, free-threaded interference, tracing, profiling, Tier 2/JIT, and signals are outside the current profile"].

  Inductive SuccessfulSourcePath : UnicodeAddKind -> Prop :=
  | source_plain_path : SuccessfulSourcePath UnicodeAddPlain
  | source_inplace_path : SuccessfulSourcePath UnicodeAddInplace.

  Record InstalledInput (kind : UnicodeAddKind) : Type := {
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
    installed_precondition : installation_precondition kind installed_state;
  }.

  (** The in-place case is a two-instruction theorem.  Source extraction
      proves that the selected fast opcode is followed by [STORE_FAST] for
      the same local; the remaining helper behavior is the explicit contract
      listed above. *)
  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      runtime_guard kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_unicode_add kind (installed_state kind input))
        (generic_binary_add kind (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply unicode_add_refinement.
    - exact (installed_precondition kind input).
    - exact Hguard.
  Qed.
End UnicodeAddConstructionExtracted__artifact_f6b3818005a38bc08d7e.

Print Assumptions
  UnicodeAddConstructionExtracted__artifact_f6b3818005a38bc08d7e.source_generic_step_sound.
