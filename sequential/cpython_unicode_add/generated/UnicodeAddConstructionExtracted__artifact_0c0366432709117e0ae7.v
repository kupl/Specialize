(** Generated from CPython's unicode-add installation,
    generic number/sequence protocol, exact-unicode slots, and fast uops in
    CPython 3.14.6+ (8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.

Import ListNotations.
Open Scope string_scope.

Module UnicodeAddConstructionExtracted__artifact_0c0366432709117e0ae7.
  Import CPythonUnicodeAdd.

  Definition source_version : string := "3.14.6+".
  Definition source_commit : string := "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition installation_function : string :=
    "_Py_Specialize_BinaryOp".
  Definition generic_op_line : nat := 5066.
  Definition generic_success_cleanup_protocol : string :=
    "consuming-decref-inputs".
  Definition add_dispatch_line : nat := 630.
  Definition inplace_dispatch_line : nat := 643.
  Definition add_protocol_line : nat := 1130.
  Definition inplace_protocol_line : nat := 1299.
  Definition concat_helper_line : nat := 11636.
  Definition append_helper_line : nat := 11685.
  Definition plain_fast_line : nat := 739.
  Definition plain_error_primitive : string :=
    "ERROR_IF".
  Definition plain_preserves_inputs_until_error : bool :=
    false.
  Definition plain_output_arity : nat := 1.
  Definition inplace_fast_line : nat := 763.
  Definition inplace_output_arity : nat := 0.
  Definition inplace_guard_exit_primitive : string :=
    "DEOPT_IF".
  Definition plain_install_line : nat := 2604.
  Definition plain_branch_conditions : list string :=
    ["! Py_IS_TYPE ( lhs , Py_TYPE ( rhs ) )"; "PyUnicode_CheckExact ( lhs )"; "to_store && PyStackRef_AsPyObjectBorrow ( locals [ next . op . arg ] ) == lhs"].
  Definition plain_branch_directions : list bool :=
    [false; true; false].
  Definition inplace_install_line : nat := 2601.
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
End UnicodeAddConstructionExtracted__artifact_0c0366432709117e0ae7.

Print Assumptions
  UnicodeAddConstructionExtracted__artifact_0c0366432709117e0ae7.source_generic_step_sound.
