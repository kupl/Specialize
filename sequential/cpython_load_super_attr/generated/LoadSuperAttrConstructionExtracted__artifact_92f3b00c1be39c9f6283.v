(** Generated from CPython's LOAD_SUPER_ATTR compiler lowering,
    installer, generic bytecode, specialized uops, and super lookup protocol
    in CPython 3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.

Import ListNotations.
Open Scope string_scope.

Module LoadSuperAttrConstructionExtracted__artifact_92f3b00c1be39c9f6283.
  Import CPythonLoadSuperAttr.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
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
    3835.
  Definition compiler_method_line : nat := 4060.
  Definition compiler_encoding_line : nat := 377.
  Definition generic_op_line : nat := 2733.
  Definition push_null_line : nat := 2329.
  Definition attr_guard_line : nat := 2786.
  Definition attr_action_line : nat := 2786.
  Definition method_guard_line : nat := 2802.
  Definition method_action_line : nat := 2802.
  Definition super_lookup_line : nat := 2786.
  Definition do_super_lookup_line : nat := 2786.
  Definition super_getattro_line : nat := 2733.
  Definition attr_install_line : nat := 484.
  Definition attr_branch_conditions : list string :=
    ["global_super != ( PyObject * ) & PySuper_Type"; "! PyType_Check ( cls )"; "load_method"].
  Definition attr_branch_directions : list bool :=
    [false; false; false].
  Definition method_install_line : nat := 484.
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
End LoadSuperAttrConstructionExtracted__artifact_92f3b00c1be39c9f6283.

Print Assumptions
  LoadSuperAttrConstructionExtracted__artifact_92f3b00c1be39c9f6283.source_installation_sound.
Print Assumptions
  LoadSuperAttrConstructionExtracted__artifact_92f3b00c1be39c9f6283.source_generic_context_sound.
