(** Generated from CPython's BINARY_OP_SUBSCR_GETITEM
    installation, per-type cache construction, execution, and invalidation
    sources.  3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_subscr Require Import SubscriptGetitem.

Import ListNotations.
Open Scope string_scope.

Module SubscriptGetitemConstructionExtracted__artifact_99fdcef8eaf8e78e8a5f.
  Import CPythonSubscriptGetitem.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".

  Definition installation_source : string :=
    "Python/specialize.c".
  Definition installation_function : string :=
    "_Py_Specialize_BinaryOp".
  Definition installation_function_line : nat :=
    2342.
  Definition descriptor_lookup_line : nat :=
    2440.
  Definition function_kind_line : nat :=
    2446.
  Definition specialization_enabled_line : nat :=
    2450.
  Definition specialization_gate_protocol : string :=
    "specialization-enabled-api".
  Definition cache_constructor_call_line : nat :=
    2451.
  Definition install_call_line : nat := 2453.
  Definition installation_switch_cases : list string :=
    ["NB_SUBSCR"].
  Definition installation_conditions : list string :=
    ["descriptor && Py_TYPE ( descriptor ) == & PyFunction_Type && container_type -> tp_flags & Py_TPFLAGS_HEAPTYPE"; "kind == SIMPLE_FUNCTION && fcode -> co_argcount == 2 && _PyInterpreterState_IsSpecializationEnabled ( _PyInterpreterState_GET ( ) ) && _PyType_CacheGetItemForSpecialization ( ht , descriptor , ( uint32_t ) tp_version )"].

  Definition cache_constructor_source : string :=
    "Objects/typeobject.c".
  Definition cache_constructor_function : string :=
    "_PyType_CacheGetItemForSpecialization".
  Definition cache_constructor_function_line : nat :=
    6266.
  Definition rejection_condition : string :=
    "! descriptor || ! tp_version".
  Definition rejection_return : string :=
    "0".
  Definition rejection_source_line : nat :=
    6268.
  Definition cache_constructor_lock_lines : list nat :=
    [6272; 6286].
  Definition function_version_getter_line : nat :=
    6277.
  Definition function_version_validator_line : nat :=
    6278.
  Definition getitem_pointer_write_line : nat :=
    6283.
  Definition getitem_version_write_line : nat :=
    6284.
  Definition cache_write_guard : string :=
    "can_cache".
  Definition cache_write_guard_line : nat :=
    6282.
  Definition cache_constructor_return : string :=
    "can_cache".
  Definition cache_constructor_return_line : nat :=
    6287.
  Definition excluded_feature_condition : string :=
    "Py_GIL_DISABLED".
  Definition excluded_feature_context : list string :=
    ["defined(Py_GIL_DISABLED)"].

  Definition execution_source : string := "Python/bytecodes.c".
  Definition execution_line : nat := 1368.
  Definition execution_macro_parts : list string :=
    ["_RECORD_NOS"; "unused/5"; "_CHECK_PEP_523"; "_BINARY_OP_SUBSCR_CHECK_FUNC"; "_BINARY_OP_SUBSCR_INIT_CALL"; "_PUSH_FRAME"].
  Definition execution_guard_uops : list string :=
    ["_CHECK_PEP_523"; "_BINARY_OP_SUBSCR_CHECK_FUNC"; "_BINARY_OP_SUBSCR_CHECK_FUNC"; "_BINARY_OP_SUBSCR_CHECK_FUNC"; "_BINARY_OP_SUBSCR_CHECK_FUNC"].
  Definition execution_guard_conditions : list string :=
    ["IS_PEP523_HOOKED ( tstate )"; "! PyType_HasFeature ( tp , Py_TPFLAGS_HEAPTYPE )"; "getitem_o == NULL"; "( ( PyFunctionObject * ) getitem_o ) -> func_version != cached_version"; "! _PyThreadState_HasStackSpace ( tstate , code -> co_framesize )"].
  Definition getitem_pointer_read_line : nat :=
    1347.
  Definition getitem_version_read_line : nat :=
    1350.
  Definition execution_assertions : list string :=
    ["PyFunction_Check ( getitem_o )"; "code -> co_argcount == 2"].
  Definition frame_contract : string :=
    "trusted:macro:BINARY_OP_SUBSCR_GETITEM".
  Definition execution_protocol : string :=
    "python-frame-entry-two-positional".

  Definition type_invalidation_source : string :=
    "Objects/typeobject.c".
  Definition type_invalidation_functions : list string :=
    ["_PyType_Modified_Unlocked"; "type_mro_modified"].
  Definition type_version_clear_lines : list nat :=
    [1161; 1245].
  Definition getitem_pointer_clear_lines : list nat :=
    [1166; 1251].
  Definition getitem_pointer_clear_guards : list string :=
    ["PyType_HasFeature ( type , Py_TPFLAGS_HEAPTYPE )"; "PyType_HasFeature ( type , Py_TPFLAGS_HEAPTYPE )"].
  Definition getitem_pointer_clear_guard_lines : list nat :=
    [1163; 1248].
  Definition recursive_subclass_clear_lines : list nat :=
    [1134].

  Definition function_invalidation_source : string :=
    "Objects/funcobject.c".
  Definition function_version_clearer : string :=
    "func_clear_version".
  Definition function_version_clear_line : nat :=
    349.
  Definition function_version_mutators : list string :=
    ["PyFunction_SetDefaults"; "PyFunction_SetVectorcall"; "PyFunction_SetKwDefaults"; "PyFunction_SetClosure"; "func_set_code"; "func_set_defaults"; "func_set_kwdefaults"; "func_clear"].
  Definition function_mutator_clear_lines : list nat :=
    [441; 455; 491; 530; 700; 852; 900; 1184].

  (** A typed successful source path.  The Python extractor creates this
      interface only after checking exact-Python-function selection,
      SIMPLE_FUNCTION, arity two, specialization enablement, nonzero type
      version, valid function version, and both per-type cache writes. *)
  Record SuccessfulSourcePath : Type := {
    source_type_id : nat;
    source_type_version : nat;
    source_descriptor : py_function;
    source_type_version_nonzero : source_type_version <> 0;
    source_exact_python_function : bool;
    source_exact_python_function_valid :
      source_exact_python_function = true;
    source_simple_function : bool;
    source_simple_function_valid : source_simple_function = true;
    source_specialization_enabled : bool;
    source_specialization_enabled_valid :
      source_specialization_enabled = true;
    source_two_argument_code : function_arity source_descriptor = 2;
    source_function_version_valid : function_version source_descriptor <> 0;
  }.

  Definition certify_initial_construction
      (path : SuccessfulSourcePath) : GetitemCacheConstruction :=
    {| captured_type_id := source_type_id path;
       captured_type_version := source_type_version path;
       captured_descriptor := source_descriptor path;
       captured_type_version_nonzero := source_type_version_nonzero path;
       captured_descriptor_exact_function :=
         source_exact_python_function path;
       captured_descriptor_exact_function_valid :=
         source_exact_python_function_valid path;
       captured_simple_function := source_simple_function path;
       captured_simple_function_valid := source_simple_function_valid path;
       captured_specialization_enabled :=
         source_specialization_enabled path;
       captured_specialization_enabled_valid :=
         source_specialization_enabled_valid path;
       captured_descriptor_arity := source_two_argument_code path;
       captured_descriptor_version_valid :=
         source_function_version_valid path |}.

  Theorem source_initial_cache_is_sound :
    forall path,
      getitem_cache_invariant
        (install_getitem_type (certify_initial_construction path)).
  Proof.
    intros path.
    apply installed_getitem_cache_invariant.
  Qed.

  (** The extractor locates both type-cache pointer clears, recursive
      subclass invalidation, and all critical function-version mutators.  The
      semantic adequacy of those C mechanisms remains the explicit hybrid
      premise, universally quantified because the opcode may later see a
      different heap type. *)
  Definition remaining_runtime_contract (world : RuntimeWorld) : Prop :=
    runtime_getitem_cache_contract world.

  Record InstalledInput : Type := {
    installed_source_path : SuccessfulSourcePath;
    installed_world : RuntimeWorld;
    installed_state : State;
    installed_container_type_reachable :
      forall subscript container rest,
        stack installed_state = subscript :: VObject container :: rest ->
        reachable_type installed_world (object_type container);
    installed_runtime_contract : remaining_runtime_contract installed_world;
  }.

  Definition certify_input (input : InstalledInput) : CertifiedInput :=
    {| input_world := installed_world input;
       input_state := installed_state input;
       input_container_type_reachable :=
         installed_container_type_reachable input;
       input_cache_contract := installed_runtime_contract input |}.

  Theorem certified_state_preserved :
    forall input,
      input_state (certify_input input) = installed_state input.
  Proof. reflexivity. Qed.

  Theorem source_runtime_cache_sound :
    forall input,
      getitem_cache_sound (installed_state input).
  Proof.
    intros input.
    rewrite <- (certified_state_preserved input).
    apply input_cache_sound.
  Qed.

  Definition remaining_trusted_contracts : list string :=
    ["type modification and MRO invalidation preserve the semantic invariant that every non-null matching-version getitem cache pointer equals current generic __getitem__ lookup"; "matching function versions preserve the exact two-positional-argument call behavior selected at cache construction"; "the _PyFrame_PushUnchecked/_PUSH_FRAME sequence observes the same Python call outcome as generic descriptor invocation"].
End SubscriptGetitemConstructionExtracted__artifact_99fdcef8eaf8e78e8a5f.

Print Assumptions
  SubscriptGetitemConstructionExtracted__artifact_99fdcef8eaf8e78e8a5f.source_initial_cache_is_sound.
Print Assumptions
  SubscriptGetitemConstructionExtracted__artifact_99fdcef8eaf8e78e8a5f.source_runtime_cache_sound.
