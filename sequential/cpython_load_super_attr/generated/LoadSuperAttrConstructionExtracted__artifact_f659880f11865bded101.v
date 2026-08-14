(** Generated from CPython's LOAD_SUPER_ATTR compiler lowering,
    installer, generic bytecode, specialized uops, and super lookup protocol
    in CPython 3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.

Import ListNotations.
Open Scope string_scope.

Module LoadSuperAttrConstructionExtracted__artifact_f659880f11865bded101.
  Import CPythonLoadSuperAttr.

  Definition source_version : string := "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition bytecode_source_file : string :=
    "Python/bytecodes.c".
  Definition compiler_source_file : string :=
    "Python/codegen.c".
  Definition protocol_source_file : string :=
    "Python/bytecodes.c".
  Definition installation_function : string :=
    "_Py_Specialize_LoadSuperAttr".
  Definition compiler_exclusion_line : nat :=
    3737.
  Definition compiler_method_line : nat := 3944.
  Definition compiler_encoding_line : nat := 354.
  Definition generic_op_line : nat := 2172.
  Definition push_null_line : nat := 1775.
  Definition attr_guard_line : nat := 2221.
  Definition attr_action_line : nat := 2221.
  Definition method_guard_line : nat := 2237.
  Definition method_action_line : nat := 2237.
  Definition super_lookup_line : nat := 2221.
  Definition do_super_lookup_line : nat := 2221.
  Definition super_getattro_line : nat := 2172.
  Definition attr_install_line : nat := 843.
  Definition attr_branch_conditions : list string :=
    ["global_super != ( PyObject * ) & PySuper_Type"; "! PyType_Check ( cls )"; "load_method"].
  Definition attr_branch_directions : list bool :=
    [false; false; false].
  Definition method_install_line : nat := 843.
  Definition method_branch_conditions : list string :=
    ["global_super != ( PyObject * ) & PySuper_Type"; "! PyType_Check ( cls )"; "load_method"].
  Definition method_branch_directions : list bool :=
    [false; false; true].
  Definition remaining_trusted_contracts : list string :=
    ["for compiler-certified names other than __class__, exact super construction plus generic attribute lookup has the same value, descriptor events, and Python exception as the reviewed super-lookup boundary"; "method-descriptor deferred binding (callable,self) and eager binding (bound_callable,NULL) have the same behavior in the compiler-certified following CALL or CALL_KW context"; "supercheck, MRO lifetime, descriptor implementation details, allocation failure, reference counting, free-threaded interference, tracing, profiling, Tier 2/JIT, signals, and C stack exhaustion are outside the current profile"].

  Inductive SuccessfulSourcePath : SuperAttrKind -> Prop :=
  | source_attr_path : SuccessfulSourcePath SuperAttrPlain
  | source_method_path : SuccessfulSourcePath SuperAttrMethod.

  Record InstalledInput (kind : SuperAttrKind) : Type := {
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
    installed_precondition : installation_precondition kind installed_state;
  }.

  Theorem source_installation_sound :
    forall kind (input : InstalledInput kind),
      installation_precondition kind (installed_state kind input).
  Proof. intros kind input. exact (installed_precondition kind input). Qed.

  (** Emitted only after checking the compiler's [__class__] exclusion,
      method/CALL adjacency, low-bit encoding, exact-super/type guards,
      direct lookup protocol, descriptor branch, exception edge, and the
      generic construction/getattr route. *)
  Theorem source_generic_context_sound :
    forall kind (input : InstalledInput kind),
      guard_super_attr kind (installed_state kind input) = true ->
      contextual_refinement kind
        (specialized_super_attr kind (installed_state kind input))
        (generic_load_super_attr kind (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply super_attr_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End LoadSuperAttrConstructionExtracted__artifact_f659880f11865bded101.

Print Assumptions
  LoadSuperAttrConstructionExtracted__artifact_f659880f11865bded101.source_installation_sound.
Print Assumptions
  LoadSuperAttrConstructionExtracted__artifact_f659880f11865bded101.source_generic_context_sound.
