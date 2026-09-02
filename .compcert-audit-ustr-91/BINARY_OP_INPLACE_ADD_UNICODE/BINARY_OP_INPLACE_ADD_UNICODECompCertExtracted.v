(** The specialization installation path was checked against Python/specialize.c:2365 (_Py_Specialize_BinaryOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [BINARY_OP_INPLACE_ADD_UNICODE] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  PyUnicode_Append and
    the guard-selected PyUnicode_Concat route are independently lowered from
    source to one post-STORE_FAST observation.  The generated fast Clight body
    retains the append-only resize/reuse strategy branch; the selected generic
    body does not.  Rocq proves these syntactically distinct bodies execution-
    equivalent under source-derived Boolean/input bindings.  Result addresses,
    allocation strategy, refcount order, and error-edge stack/local payloads
    are outside this quotient; logical character segments, OverflowError or
    resource-abstracted MemoryError, local publication, stack depth, control
    advance, and the selected typed character-cell trace/final memory/outcome
    plus one four-lane widening trace/final memory/outcome remain observable. *)
From Stdlib Require Import Bool List String ZArith Lia.
From compcert Require Import Clight ClightBigstep Ctypes Ctypesdefs Events
  Globalenvs Integers Memory Maps Values.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertUnicodeInplaceObservation.
From ClightGenerated Require Import UnicodeInplacePostStoreObservationClightCertificate.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  CPythonEffectBridges.ContractEstablishesActionDomain :: CPythonEffectBridges.ContractEstablishesActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.ExceptionObservationPreservation :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module BinaryOpInplaceAddUnicodeExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "f75944ed91fcba82b222b2b4e47473752a5e2b9a03a71418ed980f3ab02e94fa".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_INPLACE_ADD_UNICODE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "unicode-inplace-add-store-observation".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "03ea3aae1e3f8d9ed4d33d95c95ef6a3bae47859b31f2dca8147a5b683de974e".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "b81adcee9981d85e52a067c86ccf8181250037502dfe4c9b78cf5f9848c00cf4".
  Definition proof_binding_guard_facts_sha256 : string :=
    "769894543c4df06fc9b6d910b3c8ed54d642a349aa4c2d601d02129dfd185a0b".
  Definition proof_binding_macro_parts_sha256 : string :=
    "426341ccf79e272c3afe21d3c263335263e10e9d9bd2fdcb8553f469beeb4235".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "guard"; "fast-action-assert"; "fast-action-assert"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "908f8342852e26ae6dbfa8a075842dd9baaaa3f068b42d29d1a5f1a5af553182".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "123d110856b7c5eec8ec1b98c67362287dc25f71fa8d73906a1018418ba78671".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 1070.
  Definition opcode_name : string := "BINARY_OP_INPLACE_ADD_UNICODE".
  Definition opcode_number : nat := 3.
  Definition family_name : string := "BINARY_OP".
  Definition deopt_target : string := "BINARY_OP".
  Definition semantic_operation_source_label : string :=
    "unicode-inplace-add-store-observation".
  Definition logical_value_observation : string :=
    "unicode-segments(left,right)".
  Definition observable_semantic_sha256 : string :=
    "43fedf0255199948606e2fe8f1f0d80a8a7fadd56bda19989086ffa6a4afb870".
  Definition generic_path_semantic_sha256 : string :=
    "3b9c0dc55e155e0a1694da9c6aafe9092f877227556ee044a06aec360538bbf4".
  Definition generic_path_binding_sha256 : string :=
    "3e05ab8a8d3ae7f512b766de92748ae9754c8eba7d3632c3ef4365080b6a9a8c".
  Definition compcert_evidence_id : string :=
    "85f0c29f3ca04ddc0f18e4e9ba7b896f0ad69bd4c0a376c09389d48a5cdefab5".
  Definition compcert_common_proof_sha256 : string :=
    "0961771ab4730d6b6ae2961e0f2dd38e017217a1fb1f95486c9e6dee315800b6".
  Definition observation_model_id : string :=
    "cpython.exact-unicode-inplace-add.post-store-observable-quotient.v1".
  Definition resource_observation_policy : string :=
    "nonempty-unicode-allocation-may-succeed-or-raise-memory-error.v1".
  Definition error_observation_policy : string :=
    "exception-kind+error-control;error-edge-stack-local-and-refcount-erased".
  Definition resource_outcome_scope : string :=
    "source-derived-inductive-success-or-memory-error".
  Definition temporary_environment_observation_policy : string :=
    "final-temporaries-existentially-erased".
  Definition copy_cell_observation_policy : string :=
    "selected-kind-compcert-load-cast-store-trace-memory-outcome".
  Definition copy_four_observation_policy : string :=
    "selected-widening-kind-two-base-pointer-indexed-compcert-execution".
  Definition copy_four_pointer_profile : string :=
    "cpython.unicode-convert.four-lane.two-base-pointers+derived-compcert-oadd.v1".
  Definition copy_four_object_observation_policy : string :=
    "pyunicode-data-layout-field-loads+derived-base+indexed-copy".
  Definition copy_four_object_profile : string :=
    "cpython.unicode-convert.four-lane.pyunicode-data-three-layouts+inline-object-field-loads.v1".
  Definition unicode_data_layout_semantic_sha256 : string :=
    "743e6e0bea2076834fb3de8b30bb0c1e921f331651f29b4eaf19a53d990ebf11".
  Definition unicode_source_data_layout_semantic_sha256 : string :=
    "cce7b4987083a31a5c4a49916c1adf649e7dd05f41919cfa7c84e03dd6c9cda7".
  Definition unicode_host_abi_receipt_id : string :=
    "fd9f3c67280d19047796cf421d0d355414f742db7781e0785ede35e9e5f4344d".
  Definition unicode_host_abi_receipt_status : string :=
    "compiled-and-executed".
  Definition unicode_host_abi_profile : string :=
    "cpython.configured-host-compiler.unicode-object-sizeof+offsetof+bitfield-mask.v1".
  Definition unicode_host_abi_layout_semantic_sha256 : string :=
    "cce7b4987083a31a5c4a49916c1adf649e7dd05f41919cfa7c84e03dd6c9cda7".
  Definition unicode_host_abi_compiler_sha256 : string :=
    "1b99826121ae6682a634e5efe09bd3e3df58ce58e0b28f849114ab5b89139c26".
  Definition unicode_host_abi_compiler_target : string :=
    "x86_64-linux-gnu".
  Definition copy_loop_observation_policy : string :=
    "complete-unrolled-while+residual-tail-trace-memory-outcome".
  Definition copy_loop_profile : string :=
    "cpython.unicode-convert.complete-unrolled-while+residual-tail+object-data-layout+per-iteration-memory-trace.v2".
  Definition copy_same_kind_observation_policy : string :=
    "selected-same-kind-memcpy-external-call-trace-memory-outcome".
  Definition copy_same_kind_profile : string :=
    "cpython.unicode-copy.same-kind-memcpy+object-data-layout+compcert-external-call-memory-execution.v2".
  Definition resize_allocator_semantic_sha256 : string :=
    "29241e89980ad426b97543c3072f53383e8553fe671519ce08fd25e6016c6910".
  Definition resize_allocator_resource_outcome_status : string :=
    "source-control-closed-to-success-or-memory-error".
  Definition resize_allocator_raw_observation_status : string :=
    "source-routed-runtime-leaf-opaque-to-refinement".
  Definition resize_allocator_relational_external_call_policy : string :=
    "same-external-call-execution-witness-parametric".
  Definition resize_allocator_relational_external_call_scope : string :=
    "source-bound-object-realloc-callback".
  Definition resize_allocator_raw_realloc_wrapper : string :=
    "PyMem_RawRealloc".
  Definition resize_allocator_raw_callback : string :=
    "_PyMem_Raw.realloc".
  Definition resize_allocator_platform_realloc_leaf : string :=
    "realloc".
  Definition resize_allocator_replacement_api : string :=
    "PyMem_SetAllocator(PYMEM_DOMAIN_OBJ)".
  Definition source_normalization_profile : string :=
    "cpython.unicode-append+concat.source-buffer-effects-to-post-store.v4".
  Definition compiled_projection_profile : string :=
    "cpython.unicode-inplace.length+segment+copy-kernel+typed-memory-cell+typed-memory-four-lane-indexed-base+object-data-layout+complete-unrolled-loop+loop-object-memory-execution+same-kind-memcpy-external-call+same-kind-object-memory-execution+resize-allocator-source-control+allocator-result-classifier-execution+shared-external-call-parametricity+host-header-abi+clight-layout-certificate+resource-set-vs-canonical.v18".
  Definition length_projection_semantic_sha256 : string :=
    "eab7a8d585a5ad75f08c8b1799681d4f9db773b73925d912640c97954aae0915".
  Definition fast_length_projection_sha256 : string :=
    "c75a45948a71edf7e6e1b1474f4787e2728a132568e6007f0062b910cdf854b2".
  Definition generic_length_projection_sha256 : string :=
    "c67d2cadd1cba6af9db74f1cd51f995056eaa948e5e3e596f3a89a3c8ad1333f".
  Definition canonical_length_projection_sha256 : string :=
    "0a10563bdc8de5d181b5a01836ec3baa8e5a8e19b000f11dec48fe051c8af4e1".
  Definition segment_projection_semantic_sha256 : string :=
    "84b95742cc45d598ab4bc03ce65af786933dd836036be0be452b221f51d72e4f".
  Definition copy_kernel_semantic_sha256 : string :=
    "398605f9b92b6aaf27bf2d6c6b40f7a41c1a47b37f5ed906355853f9249953d3".
  Definition fast_segment_projection_sha256 : string :=
    "261e517610828b65c20011f7c981891aeb01ada1fa155cbb95c164cf4dfa8f61".
  Definition generic_segment_projection_sha256 : string :=
    "1da38e9aec83f4e9c1e622850fa76df3b5d76ae281be44576deaebaf7a800901".
  Definition canonical_segment_projection_sha256 : string :=
    "1f9329226ed455788011d85ed2f6c05785fa6b6530fc889eff20fce92b064e7a".
  Definition discharged_source_frontier : list string :=
    ["PyUnicode_Concat and PyUnicode_Append return the modeled character concatenation or the modeled Python exception"; "after the installer-certified STORE_FAST, PyUnicode_Append's resize/allocation choices preserve observable value and alias behavior in the current ownership abstraction"; "reference counting details, free-threaded interference, tracing, profiling, Tier 2/JIT, and signals are outside the current profile"].
  Definition installed_selector_cases : list string :=
    ["NB_ADD"; "NB_INPLACE_ADD"].

  Definition extracted_fast_clight_function : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_fast_function.
  Definition extracted_generic_clight_function : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_generic_function.
  Definition extracted_canonical_clight_function : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_canonical_function.
  Definition extracted_clight_bodies_distinct :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_fast_generic_clight_bodies_distinct.
  Definition extracted_fast_canonical_relational_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_fast_canonical_execution_agreement.
  Definition extracted_generic_canonical_identity :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_generic_canonical_clight_identity.
  Definition extracted_fast_layout_clight_function : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_fast_layout_function.
  Definition extracted_generic_layout_clight_function : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_generic_layout_function.
  Definition extracted_canonical_layout_clight_function : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_canonical_layout_function.
  Definition extracted_layout_clight_bodies_distinct :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_fast_generic_layout_bodies_distinct.
  Definition extracted_fast_layout_canonical_relational_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_fast_layout_canonical_execution_agreement.
  Definition extracted_generic_layout_canonical_identity :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_generic_layout_canonical_clight_identity.
  Definition extracted_layout_clight_relational_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_layout_execution_agreement.
  Definition extracted_copy_kernel_clight_function : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_kernel_function.
  Definition extracted_canonical_copy_kernel_clight_function : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_canonical_copy_kernel_function.
  Definition extracted_copy_kernel_clight_identity :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_kernel_clight_identity.
  Definition extracted_copy_kernel_clight_relational_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_kernel_execution_agreement.
  Definition CopyCellPair : Type :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_cell_pair.
  Definition extracted_copy_cell_clight_function
      (pair : CopyCellPair) : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_cell_function pair.
  Definition extracted_canonical_copy_cell_clight_function
      (pair : CopyCellPair) : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_canonical_copy_cell_function pair.
  Definition extracted_copy_cell_source_chunk
      (pair : CopyCellPair) : AST.memory_chunk :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_cell_source_chunk pair.
  Definition extracted_copy_cell_destination_chunk
      (pair : CopyCellPair) : AST.memory_chunk :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_cell_destination_chunk pair.
  Definition extracted_copy_cell_stored_value
      (pair : CopyCellPair) (value : Integers.Int.int) : Values.val :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_cell_stored_value pair value.
  Definition extracted_copy_cell_source_identifier : AST.ident :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_cell_source_identifier.
  Definition extracted_copy_cell_destination_identifier : AST.ident :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_cell_destination_identifier.
  Definition extracted_copy_cell_temporary_identifier : AST.ident :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_cell_temporary_identifier.
  Definition extracted_copy_cell_clight_relational_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_cell_execution_agreement.
  Definition extracted_copy_cell_clight_execution_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_cell_executes_load_cast_store.
  Definition CopyFourPair : Type :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_pair.
  Definition extracted_copy_four_clight_function
      (pair : CopyFourPair) : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_function pair.
  Definition extracted_canonical_copy_four_clight_function
      (pair : CopyFourPair) : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_canonical_copy_four_function pair.
  Definition extracted_copy_four_execution_precondition
      (pair : CopyFourPair) (ge : Clight.genv)
      (temporary_environment : Clight.temp_env)
      (initial_memory final_memory : Memory.Mem.mem) : Prop :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_execution_precondition
      pair ge temporary_environment initial_memory final_memory.
  Definition extracted_copy_four_clight_relational_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_execution_agreement.
  Definition extracted_copy_four_clight_execution_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_executes_load_cast_store.
  Definition extracted_copy_four_object_clight_function
      (pair : CopyFourPair) : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_object_function pair.
  Definition extracted_canonical_copy_four_object_clight_function
      (pair : CopyFourPair) : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_canonical_copy_four_object_function pair.
  Definition extracted_copy_four_object_source_identifier : AST.ident :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_object_source_identifier.
  Definition extracted_copy_four_object_destination_identifier : AST.ident :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_object_destination_identifier.
  Definition extracted_copy_four_object_clight_relational_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_object_execution_agreement.
  Definition extracted_copy_four_object_execution_precondition
      (pair : CopyFourPair) (temporary_environment : Clight.temp_env)
      (initial_memory final_memory : Memory.Mem.mem) : Prop :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_object_execution_precondition
      pair temporary_environment initial_memory final_memory.
  Definition extracted_copy_four_object_clight_execution_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_object_executes_from_memory.
  Definition extracted_copy_loop_object_clight_function
      (pair : CopyFourPair) : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_loop_object_function pair.
  Definition extracted_canonical_copy_loop_object_clight_function
      (pair : CopyFourPair) : Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_canonical_copy_loop_object_function pair.
  Definition extracted_copy_loop_from_start_identifier : AST.ident :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_loop_from_start_identifier.
  Definition extracted_copy_loop_to_start_identifier : AST.ident :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_loop_to_start_identifier.
  Definition extracted_copy_loop_how_many_identifier : AST.ident :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_loop_how_many_identifier.
  Definition extracted_copy_loop_object_clight_relational_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_loop_object_execution_agreement.
  Definition extracted_copy_loop_object_execution_precondition
      (pair : CopyFourPair) (environment : Clight.env)
      (temporary_environment : Clight.temp_env)
      (initial_memory final_memory : Memory.Mem.mem) : Prop :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_loop_object_execution_precondition
      pair environment temporary_environment initial_memory final_memory.
  Definition extracted_copy_loop_object_clight_execution_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_loop_object_executes_from_memory.
  Definition extracted_copy_same_kind_object_clight_function :
      Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_same_kind_object_function.
  Definition extracted_canonical_copy_same_kind_object_clight_function :
      Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_canonical_copy_same_kind_object_function.
  Definition extracted_copy_same_kind_object_clight_relational_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_same_kind_object_execution_agreement.
  Definition extracted_copy_same_kind_object_execution_precondition
      (environment : Clight.env) (temporary_environment : Clight.temp_env)
      (initial_memory final_memory : Memory.Mem.mem)
      (trace : Events.trace) : Prop :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_same_kind_object_execution_precondition
      environment temporary_environment initial_memory final_memory trace.
  Definition extracted_copy_same_kind_object_clight_execution_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_same_kind_object_executes_from_memory.
  Definition extracted_resize_allocator_classifier_clight_function :
      Clight.function :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_classifier_function.
  Definition extracted_resize_allocator_callback_identifier : AST.ident :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_callback_identifier.
  Definition extracted_resize_allocator_classifier_body_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_classifier_body.
  Definition extracted_resize_allocator_callback_globalenv_binding :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_callback_globalenv_binding.
  Definition extracted_resize_allocator_classifier_globalenv_binding :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_classifier_globalenv_binding.
  Definition extracted_resize_allocator_memory_error_execution_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_classifier_executes_memory_error.
  Definition extracted_resize_allocator_success_execution_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_classifier_executes_success.
  Definition extracted_resource_strategy_identifiers_distinct :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_resource_strategy_identifiers_distinct.
  Definition exact_unicode_inplace_clight_ge : genv :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_action_globalenv.
  Definition extracted_memcpy_identifier : AST.ident :=
    UnicodeInplacePostStoreObservationClight._memcpy.
  Definition extracted_memcpy_globalenv_binding :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_memcpy_globalenv_binding.
  Definition extracted_unicode_abi_sizes_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_unicode_abi_sizes.
  Definition extracted_unicode_abi_offsets_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_unicode_abi_offsets.
  Definition extracted_unicode_state_bit_layout_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_unicode_state_bit_layout.
  Definition extracted_clight_unicode_abi_adequacy : Prop :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_unicode_abi_layout_adequacy.
  Definition extracted_clight_unicode_abi_adequacy_witness :
      extracted_clight_unicode_abi_adequacy :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_unicode_abi_layout_adequate.
  Definition configured_host_unicode_abi_receipt : Prop :=
    unicode_host_abi_receipt_status = "compiled-and-executed" /\
    unicode_host_abi_layout_semantic_sha256 =
      unicode_source_data_layout_semantic_sha256.
  Theorem configured_host_unicode_abi_receipt_valid :
    configured_host_unicode_abi_receipt.
  Proof. split; reflexivity. Qed.
  Definition extracted_unicode_abi_adequacy : Prop :=
    configured_host_unicode_abi_receipt /\
    extracted_clight_unicode_abi_adequacy.
  Theorem extracted_unicode_abi_adequacy_valid :
    extracted_unicode_abi_adequacy.
  Proof.
    split.
    - exact configured_host_unicode_abi_receipt_valid.
    - exact extracted_clight_unicode_abi_adequacy_witness.
  Qed.
  Definition extracted_fast_wrapper_globalenv_binding :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_wrapper_globalenv_binding :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_generic_globalenv_binding.
  Definition extracted_clight_relational_witness :=
    UnicodeInplacePostStoreObservationClightCertificate.extracted_action_execution_agreement.

  Section RelationalSpecialization.
    Record CObservation : Type := {
      observed_trace : Events.trace;
      observed_memory : Memory.Mem.mem;
      observed_outcome : ClightBigstep.outcome;
      observed_layout_trace : Events.trace;
      observed_layout_memory : Memory.Mem.mem;
      observed_layout_outcome : ClightBigstep.outcome;
      observed_copy_trace : Events.trace;
      observed_copy_memory : Memory.Mem.mem;
      observed_copy_outcome : ClightBigstep.outcome;
      observed_copy_cell_trace : Events.trace;
      observed_copy_cell_memory : Memory.Mem.mem;
      observed_copy_cell_outcome : ClightBigstep.outcome;
      observed_copy_four_trace : Events.trace;
      observed_copy_four_memory : Memory.Mem.mem;
      observed_copy_four_outcome : ClightBigstep.outcome;
      observed_copy_four_object_trace : Events.trace;
      observed_copy_four_object_memory : Memory.Mem.mem;
      observed_copy_four_object_outcome : ClightBigstep.outcome;
      observed_copy_loop_trace : Events.trace;
      observed_copy_loop_memory : Memory.Mem.mem;
      observed_copy_loop_outcome : ClightBigstep.outcome;
      observed_copy_same_kind_trace : Events.trace;
      observed_copy_same_kind_memory : Memory.Mem.mem;
      observed_copy_same_kind_outcome : ClightBigstep.outcome;
    }.

    Definition Outcome : Type := CObservation -> Prop.
    Definition contextual_refinement (left right : Outcome) : Prop :=
      forall observation, left observation <-> right observation.

    Record State : Type := {
      runtime_guard : bool;
      initial_env : env;
      initial_temps : temp_env;
      initial_memory : Memory.Mem.mem;
      resize_allocator_context_value : Values.val;
      resize_allocator_pointer_block : Values.block;
      resize_allocator_pointer_offset : Integers.ptrofs;
      resize_allocator_size_value : Integers.Int64.int;
      left_length_value : Integers.Int64.int;
      right_length_value : Integers.Int64.int;
      maximum_length_value : Integers.Int64.int;
      append_strategy_value : Integers.Int.int;
      copy_cell_pair_value : CopyCellPair;
      copy_cell_source_block : Values.block;
      copy_cell_destination_block : Values.block;
      copy_cell_source_offset : Integers.ptrofs;
      copy_cell_destination_offset : Integers.ptrofs;
      copy_cell_character_value : Integers.Int.int;
      copy_cell_expected_memory : Memory.Mem.mem;
      copy_four_pair_value : CopyFourPair;
      copy_four_expected_memory : Memory.Mem.mem;
      copy_four_object_expected_memory : Memory.Mem.mem;
      copy_loop_expected_memory : Memory.Mem.mem;
      copy_same_kind_expected_trace : Events.trace;
      copy_same_kind_expected_memory : Memory.Mem.mem;
      left_length_bound :
        initial_temps !
          UnicodeInplacePostStoreObservationClightCertificate.extracted_left_length_identifier =
        Some (Values.Vlong left_length_value);
      right_length_bound :
        initial_temps !
          UnicodeInplacePostStoreObservationClightCertificate.extracted_right_length_identifier =
        Some (Values.Vlong right_length_value);
      maximum_length_bound :
        initial_temps !
          UnicodeInplacePostStoreObservationClightCertificate.extracted_maximum_length_identifier =
        Some (Values.Vlong maximum_length_value);
      append_strategy_bound :
        initial_temps ! UnicodeInplacePostStoreObservationClightCertificate.extracted_strategy_identifier =
        Some (Values.Vint append_strategy_value);
      copy_cell_source_bound :
        initial_temps ! extracted_copy_cell_source_identifier =
        Some (Values.Vptr copy_cell_source_block copy_cell_source_offset);
      copy_cell_destination_bound :
        initial_temps ! extracted_copy_cell_destination_identifier =
        Some (Values.Vptr
          copy_cell_destination_block copy_cell_destination_offset);
      copy_cell_load :
        Memory.Mem.load
          (extracted_copy_cell_source_chunk copy_cell_pair_value)
          initial_memory copy_cell_source_block
          (Integers.Ptrofs.unsigned copy_cell_source_offset) =
        Some (Values.Vint copy_cell_character_value);
      copy_cell_store :
        Memory.Mem.store
          (extracted_copy_cell_destination_chunk copy_cell_pair_value)
          initial_memory copy_cell_destination_block
          (Integers.Ptrofs.unsigned copy_cell_destination_offset)
          (extracted_copy_cell_stored_value
            copy_cell_pair_value copy_cell_character_value) =
        Some copy_cell_expected_memory;
      copy_four_execution_ready :
        extracted_copy_four_execution_precondition
          copy_four_pair_value exact_unicode_inplace_clight_ge
          initial_temps initial_memory
          copy_four_expected_memory;
      copy_four_object_execution_ready :
        extracted_copy_four_object_execution_precondition
          copy_four_pair_value initial_temps initial_memory
          copy_four_object_expected_memory;
      copy_loop_execution_ready :
        extracted_copy_loop_object_execution_precondition
          copy_four_pair_value initial_env initial_temps initial_memory
          copy_loop_expected_memory;
      copy_same_kind_execution_ready :
        extracted_copy_same_kind_object_execution_precondition
          initial_env initial_temps initial_memory
          copy_same_kind_expected_memory copy_same_kind_expected_trace;
      length_domain :
        (0 <= Integers.Int64.signed left_length_value /\
         0 <= Integers.Int64.signed right_length_value)%Z;
      maximum_length_is_py_ssize_t_max :
        Integers.Int64.signed maximum_length_value =
          Integers.Int64.max_signed;
      append_strategy_boolean :
        append_strategy_value = Integers.Int.zero \/
        append_strategy_value = Integers.Int.one;
      (** Generic behavior outside the exact-string/store-alias guard is
          intentionally opaque and was not parsed. *)
      opaque_generic_outside_guard : Outcome;
    }.

    Definition extracted_guard (s : State) : bool := runtime_guard s.
    Definition extracted_fast_path_precondition (s : State) : Prop :=
      extracted_unicode_abi_adequacy /\
      extracted_copy_four_object_execution_precondition
        (copy_four_pair_value s) (initial_temps s) (initial_memory s)
        (copy_four_object_expected_memory s) /\
      extracted_copy_loop_object_execution_precondition
        (copy_four_pair_value s) (initial_env s) (initial_temps s)
        (initial_memory s) (copy_loop_expected_memory s) /\
      extracted_copy_same_kind_object_execution_precondition
        (initial_env s) (initial_temps s) (initial_memory s)
        (copy_same_kind_expected_memory s)
        (copy_same_kind_expected_trace s).

    Definition ResourceOutcome : Type := unicode_resource_outcome.

    Definition resource_outcome_code
        (outcome : ResourceOutcome) : Integers.Int.int :=
      unicode_resource_outcome_code outcome.

    Lemma resource_outcome_code_is_boolean :
      forall outcome,
        resource_outcome_code outcome = Integers.Int.zero \/
        resource_outcome_code outcome = Integers.Int.one.
    Proof. exact unicode_resource_outcome_code_is_boolean. Qed.

    Definition resource_temps
        (s : State) (outcome : ResourceOutcome) : temp_env :=
      PTree.set UnicodeInplacePostStoreObservationClightCertificate.extracted_resource_failure_identifier
        (Values.Vint (resource_outcome_code outcome)) (initial_temps s).

    Definition resize_allocator_callback_values (s : State) :
        list Values.val :=
      unicode_realloc_callback_values
        (resize_allocator_context_value s)
        (resize_allocator_pointer_block s)
        (resize_allocator_pointer_offset s)
        (resize_allocator_size_value s).

    (** The callback address, trace, and private final memory are erased, but
        the actual external call must drive the source-compiled classifier.
        Thus the success/MemoryError bit cannot be supplied independently of
        the C call.  Fast and selected generic reuse this exact execution
        witness, so no unary realloc or CPython helper contract is a premise
        of guarded contextual refinement. *)
    Definition allocator_classifier_execution
        (s : State) (outcome : ResourceOutcome) : Prop :=
      exists classifier_environment classifier_initial_temps
        classifier_final_temps classifier_trace classifier_final_memory
        callback_result,
        classifier_environment !
          extracted_resize_allocator_callback_identifier = None /\
        Clight.eval_exprlist exact_unicode_inplace_clight_ge
          classifier_environment classifier_initial_temps
          (initial_memory s)
          (unicode_allocator_callback_arguments
            UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_context_identifier
            UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_pointer_identifier
            UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_size_identifier)
          unicode_allocator_callback_argument_types
          (resize_allocator_callback_values s) /\
        Events.external_call
          UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_external_function
          (Globalenvs.Genv.to_senv exact_unicode_inplace_clight_ge)
          (resize_allocator_callback_values s) (initial_memory s)
          classifier_trace callback_result classifier_final_memory /\
        ClightBigstep.exec_stmt Clight.function_entry2
          exact_unicode_inplace_clight_ge
          classifier_environment classifier_initial_temps
          (initial_memory s)
          (fn_body extracted_resize_allocator_classifier_clight_function)
          classifier_trace classifier_final_temps classifier_final_memory
          (ClightBigstep.Out_return
            (Some (Values.Vint (resource_outcome_code outcome),
              Ctypesdefs.tint))).

    Theorem allocator_classifier_execution_from_memory_error_callback :
      forall s classifier_environment classifier_initial_temps
        classifier_final_memory classifier_trace,
        classifier_environment !
          extracted_resize_allocator_callback_identifier = None ->
        Clight.eval_exprlist exact_unicode_inplace_clight_ge
          classifier_environment classifier_initial_temps
          (initial_memory s)
          (unicode_allocator_callback_arguments
            UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_context_identifier
            UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_pointer_identifier
            UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_size_identifier)
          unicode_allocator_callback_argument_types
          (resize_allocator_callback_values s) ->
        Events.external_call
          UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_external_function
          (Globalenvs.Genv.to_senv exact_unicode_inplace_clight_ge)
          (resize_allocator_callback_values s) (initial_memory s)
          classifier_trace Values.Vnullptr classifier_final_memory ->
        allocator_classifier_execution s UnicodeResourceMemoryError.
    Proof.
      intros s classifier_environment classifier_initial_temps.
      intros classifier_final_memory classifier_trace.
      intros Hnot_local Harguments Hexternal.
      unfold allocator_classifier_execution.
      exists classifier_environment, classifier_initial_temps.
      exists (unicode_allocator_classifier_temps
        UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_result_identifier
        UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_call_result_identifier
        Values.Vnullptr classifier_initial_temps).
      exists classifier_trace, classifier_final_memory, Values.Vnullptr.
      repeat split; try assumption.
      eapply extracted_resize_allocator_memory_error_execution_witness; eauto.
    Qed.

    Theorem allocator_classifier_execution_from_success_callback :
      forall s classifier_environment classifier_initial_temps
        classifier_final_memory classifier_trace
        result_block result_offset,
        classifier_environment !
          extracted_resize_allocator_callback_identifier = None ->
        Clight.eval_exprlist exact_unicode_inplace_clight_ge
          classifier_environment classifier_initial_temps
          (initial_memory s)
          (unicode_allocator_callback_arguments
            UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_context_identifier
            UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_pointer_identifier
            UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_size_identifier)
          unicode_allocator_callback_argument_types
          (resize_allocator_callback_values s) ->
        Events.external_call
          UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_external_function
          (Globalenvs.Genv.to_senv exact_unicode_inplace_clight_ge)
          (resize_allocator_callback_values s) (initial_memory s)
          classifier_trace (Values.Vptr result_block result_offset)
          classifier_final_memory ->
        Memory.Mem.valid_pointer classifier_final_memory result_block
          (Integers.Ptrofs.unsigned result_offset) = true ->
        allocator_classifier_execution s UnicodeResourceSuccess.
    Proof.
      intros s classifier_environment classifier_initial_temps.
      intros classifier_final_memory classifier_trace.
      intros result_block result_offset Hnot_local Harguments.
      intros Hexternal Hvalid.
      unfold allocator_classifier_execution.
      exists classifier_environment, classifier_initial_temps.
      exists (unicode_allocator_classifier_temps
        UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_result_identifier
        UnicodeInplacePostStoreObservationClightCertificate.extracted_resize_allocator_call_result_identifier
        (Values.Vptr result_block result_offset)
        classifier_initial_temps).
      exists classifier_trace, classifier_final_memory.
      exists (Values.Vptr result_block result_offset).
      repeat split; try assumption.
      eapply extracted_resize_allocator_success_execution_witness; eauto.
    Qed.

    Lemma resource_temps_strategy_bound :
      forall s choice,
        (resource_temps s choice) !
          UnicodeInplacePostStoreObservationClightCertificate.extracted_strategy_identifier =
        Some (Values.Vint (append_strategy_value s)).
    Proof.
      intros s choice. unfold resource_temps.
      rewrite PTree.gso.
      - exact (append_strategy_bound s).
      - exact (not_eq_sym
          UnicodeInplacePostStoreObservationClightCertificate.extracted_resource_strategy_identifiers_distinct).
    Qed.

    Definition execute_functions
        (action layout copy_kernel copy_cell copy_four
          copy_four_object copy_loop copy_same_kind : Clight.function)
        (s : State) : Outcome :=
      fun observation =>
        exists resource_outcome action_final_temps layout_final_temps
          copy_final_temps
          copy_cell_final_temps copy_four_final_temps
          copy_four_object_final_temps copy_loop_final_temps
          copy_same_kind_final_temps,
          allocator_classifier_execution s resource_outcome /\
          ClightBigstep.exec_stmt Clight.function_entry2
            exact_unicode_inplace_clight_ge
            (initial_env s) (resource_temps s resource_outcome)
            (initial_memory s)
            (fn_body action)
            (observed_trace observation) action_final_temps
            (observed_memory observation) (observed_outcome observation) /\
          ClightBigstep.exec_stmt Clight.function_entry2
            exact_unicode_inplace_clight_ge
            (initial_env s) (resource_temps s resource_outcome)
            (initial_memory s)
            (fn_body layout)
            (observed_layout_trace observation)
            layout_final_temps
            (observed_layout_memory observation)
            (observed_layout_outcome observation) /\
          ClightBigstep.exec_stmt Clight.function_entry2
            exact_unicode_inplace_clight_ge
            (initial_env s) (resource_temps s resource_outcome)
            (initial_memory s)
            (fn_body copy_kernel)
            (observed_copy_trace observation)
            copy_final_temps
            (observed_copy_memory observation)
            (observed_copy_outcome observation) /\
          ClightBigstep.exec_stmt Clight.function_entry2
            exact_unicode_inplace_clight_ge
            (initial_env s) (initial_temps s) (initial_memory s)
            (fn_body copy_cell)
            (observed_copy_cell_trace observation)
            copy_cell_final_temps
            (observed_copy_cell_memory observation)
            (observed_copy_cell_outcome observation) /\
          ClightBigstep.exec_stmt Clight.function_entry2
            exact_unicode_inplace_clight_ge
            (initial_env s) (initial_temps s) (initial_memory s)
            (fn_body copy_four)
            (observed_copy_four_trace observation)
            copy_four_final_temps
            (observed_copy_four_memory observation)
            (observed_copy_four_outcome observation) /\
          ClightBigstep.exec_stmt Clight.function_entry2
            exact_unicode_inplace_clight_ge
            (initial_env s) (initial_temps s) (initial_memory s)
            (fn_body copy_four_object)
            (observed_copy_four_object_trace observation)
            copy_four_object_final_temps
            (observed_copy_four_object_memory observation)
            (observed_copy_four_object_outcome observation) /\
          ClightBigstep.exec_stmt Clight.function_entry2
            exact_unicode_inplace_clight_ge
            (initial_env s) (initial_temps s) (initial_memory s)
            (fn_body copy_loop)
            (observed_copy_loop_trace observation)
            copy_loop_final_temps
            (observed_copy_loop_memory observation)
            (observed_copy_loop_outcome observation) /\
          ClightBigstep.exec_stmt Clight.function_entry2
            exact_unicode_inplace_clight_ge
            (initial_env s) (initial_temps s) (initial_memory s)
            (fn_body copy_same_kind)
            (observed_copy_same_kind_trace observation)
            copy_same_kind_final_temps
            (observed_copy_same_kind_memory observation)
            (observed_copy_same_kind_outcome observation).

    Definition extracted_specialized (s : State) : Outcome :=
      execute_functions
        extracted_fast_clight_function
        extracted_fast_layout_clight_function
        extracted_copy_kernel_clight_function
        (extracted_copy_cell_clight_function
          (copy_cell_pair_value s))
        (extracted_copy_four_clight_function
          (copy_four_pair_value s))
        (extracted_copy_four_object_clight_function
          (copy_four_pair_value s))
        (extracted_copy_loop_object_clight_function
          (copy_four_pair_value s))
        extracted_copy_same_kind_object_clight_function s.

    Definition extracted_selected_generic (s : State) : Outcome :=
      execute_functions
        extracted_generic_clight_function
        extracted_generic_layout_clight_function
        extracted_canonical_copy_kernel_clight_function
        (extracted_canonical_copy_cell_clight_function
          (copy_cell_pair_value s))
        (extracted_canonical_copy_four_clight_function
          (copy_four_pair_value s))
        (extracted_canonical_copy_four_object_clight_function
          (copy_four_pair_value s))
        (extracted_canonical_copy_loop_object_clight_function
          (copy_four_pair_value s))
        extracted_canonical_copy_same_kind_object_clight_function s.

    Definition extracted_generic (s : State) : Outcome :=
      if runtime_guard s
      then extracted_selected_generic s
      else opaque_generic_outside_guard s.

    Definition extracted_deopt (s : State) : State := s.

    Theorem extracted_guard_sufficient :
      forall s,
        extracted_guard s = true ->
        extracted_fast_path_precondition s.
    Proof.
      intros s _.
      split.
      - exact extracted_unicode_abi_adequacy_valid.
      - split.
        + exact (copy_four_object_execution_ready s).
        + split.
          * exact (copy_loop_execution_ready s).
          * exact (copy_same_kind_execution_ready s).
    Qed.

    Theorem extracted_guard_selected_generic_route :
      forall s,
        extracted_guard s = true ->
        contextual_refinement
          (extracted_selected_generic s) (extracted_generic s).
    Proof.
      intros s Hguard.
      unfold extracted_guard in Hguard.
      unfold extracted_generic. rewrite Hguard.
      unfold contextual_refinement. tauto.
    Qed.

    Theorem extracted_copy_cell_execution_is_concrete :
      forall s,
        ClightBigstep.exec_stmt Clight.function_entry2
          exact_unicode_inplace_clight_ge
          (initial_env s) (initial_temps s) (initial_memory s)
          (fn_body (extracted_copy_cell_clight_function
            (copy_cell_pair_value s)))
          Events.E0
          (PTree.set extracted_copy_cell_temporary_identifier
            (Values.Vint (copy_cell_character_value s))
            (initial_temps s))
          (copy_cell_expected_memory s) ClightBigstep.Out_normal.
    Proof.
      intros s.
      eapply UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_cell_executes_load_cast_store.
      - exact (copy_cell_source_bound s).
      - exact (copy_cell_destination_bound s).
      - exact (copy_cell_load s).
      - exact (copy_cell_store s).
    Qed.

    Theorem extracted_copy_four_execution_is_concrete :
      forall s,
        exists final_temporary_environment,
          ClightBigstep.exec_stmt Clight.function_entry2
            exact_unicode_inplace_clight_ge
            (initial_env s) (initial_temps s) (initial_memory s)
            (fn_body (extracted_copy_four_clight_function
              (copy_four_pair_value s)))
            Events.E0 final_temporary_environment
            (copy_four_expected_memory s) ClightBigstep.Out_normal.
    Proof.
      intros s.
      eapply UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_executes_load_cast_store.
      exact (copy_four_execution_ready s).
    Qed.

    Theorem extracted_copy_four_object_execution_is_concrete :
      forall s,
        exists final_temporary_environment,
          ClightBigstep.exec_stmt Clight.function_entry2
            exact_unicode_inplace_clight_ge
            (initial_env s) (initial_temps s) (initial_memory s)
            (fn_body (extracted_copy_four_object_clight_function
              (copy_four_pair_value s)))
            Events.E0 final_temporary_environment
            (copy_four_object_expected_memory s)
            ClightBigstep.Out_normal.
    Proof.
      intros s.
      eapply extracted_copy_four_object_clight_execution_witness.
      exact (copy_four_object_execution_ready s).
    Qed.

    Theorem extracted_copy_loop_object_execution_is_concrete :
      forall s,
        exists final_temporary_environment,
          ClightBigstep.exec_stmt Clight.function_entry2
            exact_unicode_inplace_clight_ge
            (initial_env s) (initial_temps s) (initial_memory s)
            (fn_body (extracted_copy_loop_object_clight_function
              (copy_four_pair_value s)))
            Events.E0 final_temporary_environment
            (copy_loop_expected_memory s)
            ClightBigstep.Out_normal.
    Proof.
      intros s.
      eapply extracted_copy_loop_object_clight_execution_witness.
      exact (copy_loop_execution_ready s).
    Qed.

    Theorem extracted_copy_same_kind_object_execution_is_concrete :
      forall s,
        exists final_temporary_environment,
          ClightBigstep.exec_stmt Clight.function_entry2
            exact_unicode_inplace_clight_ge
            (initial_env s) (initial_temps s) (initial_memory s)
            (fn_body extracted_copy_same_kind_object_clight_function)
            (copy_same_kind_expected_trace s)
            final_temporary_environment
            (copy_same_kind_expected_memory s)
            ClightBigstep.Out_normal.
    Proof.
      intros s.
      eapply extracted_copy_same_kind_object_clight_execution_witness.
      exact (copy_same_kind_execution_ready s).
    Qed.

    Theorem extracted_fast_selected_generic_execution_agreement :
      forall s,
        contextual_refinement
          (extracted_specialized s) (extracted_selected_generic s).
    Proof.
      intros s observation.
      unfold extracted_specialized, extracted_selected_generic,
        execute_functions.
      split.
      - intros (choice & action_final_temps & layout_final_temps &
          copy_final_temps & copy_cell_final_temps &
          copy_four_final_temps & copy_four_object_final_temps &
          copy_loop_final_temps & copy_same_kind_final_temps &
          Hallocator & Haction & Hlayout & Hcopy & Hcopy_cell & Hcopy_four &
          Hcopy_four_object & Hcopy_loop & Hcopy_same_kind).
        exists choice, action_final_temps, layout_final_temps,
          copy_final_temps, copy_cell_final_temps, copy_four_final_temps,
          copy_four_object_final_temps, copy_loop_final_temps,
          copy_same_kind_final_temps.
        split. { exact Hallocator. }
        split.
        + apply (proj1
            (UnicodeInplacePostStoreObservationClightCertificate.extracted_action_execution_agreement
              (append_strategy_value s) (append_strategy_boolean s)
              Clight.function_entry2 exact_unicode_inplace_clight_ge
              (initial_env s) (resource_temps s choice)
              (initial_memory s)
              (observed_trace observation) action_final_temps
              (observed_memory observation) (observed_outcome observation)
              (resource_temps_strategy_bound s choice))).
          exact Haction.
        + split.
          * apply (proj1
            (UnicodeInplacePostStoreObservationClightCertificate.extracted_layout_execution_agreement
              (append_strategy_value s) (append_strategy_boolean s)
              Clight.function_entry2 exact_unicode_inplace_clight_ge
              (initial_env s) (resource_temps s choice)
              (initial_memory s)
              (observed_layout_trace observation)
              layout_final_temps
              (observed_layout_memory observation)
              (observed_layout_outcome observation)
              (resource_temps_strategy_bound s choice))).
            exact Hlayout.
          * split.
            -- apply (proj1
                (UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_kernel_execution_agreement
                  Clight.function_entry2 exact_unicode_inplace_clight_ge
                  (initial_env s) (resource_temps s choice)
                  (initial_memory s)
                  (observed_copy_trace observation) copy_final_temps
                  (observed_copy_memory observation)
                  (observed_copy_outcome observation))).
               exact Hcopy.
            -- split.
               ++ apply (proj1
                    (UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_cell_execution_agreement
                      (copy_cell_pair_value s)
                      Clight.function_entry2 exact_unicode_inplace_clight_ge
                      (initial_env s) (initial_temps s) (initial_memory s)
                      (observed_copy_cell_trace observation)
                      copy_cell_final_temps
                      (observed_copy_cell_memory observation)
                      (observed_copy_cell_outcome observation))).
                  exact Hcopy_cell.
               ++ split.
                  ** apply (proj1
                       (UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_execution_agreement
                         (copy_four_pair_value s)
                         Clight.function_entry2 exact_unicode_inplace_clight_ge
                         (initial_env s) (initial_temps s) (initial_memory s)
                         (observed_copy_four_trace observation)
                         copy_four_final_temps
                         (observed_copy_four_memory observation)
                         (observed_copy_four_outcome observation))).
                     exact Hcopy_four.
                  ** split.
                     --- apply (proj1
                          (UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_object_execution_agreement
                            (copy_four_pair_value s)
                            Clight.function_entry2 exact_unicode_inplace_clight_ge
                            (initial_env s) (initial_temps s) (initial_memory s)
                            (observed_copy_four_object_trace observation)
                            copy_four_object_final_temps
                            (observed_copy_four_object_memory observation)
                            (observed_copy_four_object_outcome observation))).
                         exact Hcopy_four_object.
                     --- split.
                         +++ apply (proj1
                            (UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_loop_object_execution_agreement
                              (copy_four_pair_value s)
                              Clight.function_entry2 exact_unicode_inplace_clight_ge
                              (initial_env s) (initial_temps s) (initial_memory s)
                              (observed_copy_loop_trace observation)
                              copy_loop_final_temps
                              (observed_copy_loop_memory observation)
                              (observed_copy_loop_outcome observation))).
                           exact Hcopy_loop.
                         +++ apply (proj1
                            (UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_same_kind_object_execution_agreement
                              Clight.function_entry2 exact_unicode_inplace_clight_ge
                              (initial_env s) (initial_temps s) (initial_memory s)
                              (observed_copy_same_kind_trace observation)
                              copy_same_kind_final_temps
                              (observed_copy_same_kind_memory observation)
                              (observed_copy_same_kind_outcome observation))).
                           exact Hcopy_same_kind.
      - intros (choice & action_final_temps & layout_final_temps &
          copy_final_temps & copy_cell_final_temps &
          copy_four_final_temps & copy_four_object_final_temps &
          copy_loop_final_temps & copy_same_kind_final_temps &
          Hallocator & Haction & Hlayout & Hcopy & Hcopy_cell & Hcopy_four &
          Hcopy_four_object & Hcopy_loop & Hcopy_same_kind).
        exists choice, action_final_temps, layout_final_temps,
          copy_final_temps, copy_cell_final_temps, copy_four_final_temps,
          copy_four_object_final_temps, copy_loop_final_temps,
          copy_same_kind_final_temps.
        split. { exact Hallocator. }
        split.
        + apply (proj2
            (UnicodeInplacePostStoreObservationClightCertificate.extracted_action_execution_agreement
              (append_strategy_value s) (append_strategy_boolean s)
              Clight.function_entry2 exact_unicode_inplace_clight_ge
              (initial_env s) (resource_temps s choice)
              (initial_memory s)
              (observed_trace observation) action_final_temps
              (observed_memory observation) (observed_outcome observation)
              (resource_temps_strategy_bound s choice))).
          exact Haction.
        + split.
          * apply (proj2
            (UnicodeInplacePostStoreObservationClightCertificate.extracted_layout_execution_agreement
              (append_strategy_value s) (append_strategy_boolean s)
              Clight.function_entry2 exact_unicode_inplace_clight_ge
              (initial_env s) (resource_temps s choice)
              (initial_memory s)
              (observed_layout_trace observation)
              layout_final_temps
              (observed_layout_memory observation)
              (observed_layout_outcome observation)
              (resource_temps_strategy_bound s choice))).
            exact Hlayout.
          * split.
            -- apply (proj2
                (UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_kernel_execution_agreement
                  Clight.function_entry2 exact_unicode_inplace_clight_ge
                  (initial_env s) (resource_temps s choice)
                  (initial_memory s)
                  (observed_copy_trace observation) copy_final_temps
                  (observed_copy_memory observation)
                  (observed_copy_outcome observation))).
               exact Hcopy.
            -- split.
               ++ apply (proj2
                    (UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_cell_execution_agreement
                      (copy_cell_pair_value s)
                      Clight.function_entry2 exact_unicode_inplace_clight_ge
                      (initial_env s) (initial_temps s) (initial_memory s)
                      (observed_copy_cell_trace observation)
                      copy_cell_final_temps
                      (observed_copy_cell_memory observation)
                      (observed_copy_cell_outcome observation))).
                  exact Hcopy_cell.
               ++ split.
                  ** apply (proj2
                       (UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_execution_agreement
                         (copy_four_pair_value s)
                         Clight.function_entry2 exact_unicode_inplace_clight_ge
                         (initial_env s) (initial_temps s) (initial_memory s)
                         (observed_copy_four_trace observation)
                         copy_four_final_temps
                         (observed_copy_four_memory observation)
                         (observed_copy_four_outcome observation))).
                     exact Hcopy_four.
                  ** split.
                     --- apply (proj2
                          (UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_four_object_execution_agreement
                            (copy_four_pair_value s)
                            Clight.function_entry2 exact_unicode_inplace_clight_ge
                            (initial_env s) (initial_temps s) (initial_memory s)
                            (observed_copy_four_object_trace observation)
                            copy_four_object_final_temps
                            (observed_copy_four_object_memory observation)
                            (observed_copy_four_object_outcome observation))).
                         exact Hcopy_four_object.
                     --- split.
                         +++ apply (proj2
                            (UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_loop_object_execution_agreement
                              (copy_four_pair_value s)
                              Clight.function_entry2 exact_unicode_inplace_clight_ge
                              (initial_env s) (initial_temps s) (initial_memory s)
                              (observed_copy_loop_trace observation)
                              copy_loop_final_temps
                              (observed_copy_loop_memory observation)
                              (observed_copy_loop_outcome observation))).
                           exact Hcopy_loop.
                         +++ apply (proj2
                            (UnicodeInplacePostStoreObservationClightCertificate.extracted_copy_same_kind_object_execution_agreement
                              Clight.function_entry2 exact_unicode_inplace_clight_ge
                              (initial_env s) (initial_temps s) (initial_memory s)
                              (observed_copy_same_kind_trace observation)
                              copy_same_kind_final_temps
                              (observed_copy_same_kind_memory observation)
                              (observed_copy_same_kind_outcome observation))).
                           exact Hcopy_same_kind.
    Qed.

    Theorem extracted_guarded_refinement :
      forall s,
        extracted_guard s = true ->
        contextual_refinement
          (extracted_specialized s) (extracted_generic s).
    Proof.
      intros s Hguard observation.
      apply (iff_trans
        (extracted_fast_selected_generic_execution_agreement
          s observation)).
      exact (extracted_guard_selected_generic_route s Hguard observation).
    Qed.

    Theorem extracted_deopt_preservation :
      forall s,
        extracted_guard s = false ->
        contextual_refinement
          (extracted_generic (extracted_deopt s))
          (extracted_generic s).
    Proof. intros s _. unfold extracted_deopt, contextual_refinement; tauto. Qed.

    Definition extracted_semantics : CPythonSpecialization.Semantics :=
      {| CPythonSpecialization.State := State;
         CPythonSpecialization.Outcome := Outcome;
         CPythonSpecialization.guard := extracted_guard;
         CPythonSpecialization.fast_path_precondition :=
           extracted_fast_path_precondition;
         CPythonSpecialization.specialized := extracted_specialized;
         CPythonSpecialization.generic := extracted_generic;
         CPythonSpecialization.deopt := extracted_deopt;
         CPythonSpecialization.contextual_refinement :=
           contextual_refinement |}.

    Definition extracted_base_proof_obligations :
        CPythonSpecialization.ProofObligations extracted_semantics.
    Proof.
      constructor.
      - exact extracted_guard_sufficient.
      - exact extracted_guarded_refinement.
      - exact extracted_deopt_preservation.
    Defined.

    Definition extracted_proof_obligations :
        CPythonSpecialization.ProofObligations extracted_semantics :=
      CPythonEffectBridges.expose_selected_stage_obligations
        proof_binding_required_guard_obligations
        proof_binding_required_fast_obligations
        proof_binding_required_deopt_obligations
        extracted_base_proof_obligations.

    Definition extracted_dispatch (s : State) : Outcome :=
      CPythonSpecialization.dispatch extracted_semantics s.

    Theorem extracted_conditional_contextual_refinement :
      forall s,
        contextual_refinement
          (extracted_dispatch s) (extracted_generic s).
    Proof.
      intros s.
      exact (CPythonSpecialization.conditional_contextual_refinement
        extracted_semantics extracted_proof_obligations s).
    Qed.
  End RelationalSpecialization.
End BinaryOpInplaceAddUnicodeExtracted.

Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.configured_host_unicode_abi_receipt_valid.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.extracted_unicode_abi_adequacy_valid.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.extracted_guard_sufficient.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.extracted_copy_cell_execution_is_concrete.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.extracted_copy_four_execution_is_concrete.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.extracted_copy_four_object_execution_is_concrete.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.extracted_copy_loop_object_execution_is_concrete.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.extracted_copy_same_kind_object_execution_is_concrete.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.resource_outcome_code_is_boolean.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.allocator_classifier_execution_from_memory_error_callback.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.allocator_classifier_execution_from_success_callback.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.extracted_resize_allocator_memory_error_execution_witness.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.extracted_resize_allocator_success_execution_witness.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.extracted_fast_selected_generic_execution_agreement.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.extracted_guarded_refinement.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.extracted_deopt_preservation.
Print Assumptions
  BinaryOpInplaceAddUnicodeExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 543860fbcf42e3832b20f2e9895b0277e498c24d4ca494b4eebb37e7504aa47c *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "543860fbcf42e3832b20f2e9895b0277e498c24d4ca494b4eebb37e7504aa47c".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["13c977ed871a0d64c452afcc13aec7adf0c51520b484fbd4224b8c5b22c565c1"; "eaa42b452a8f1946b96941095f7706933e52f39000f41bcf4b4d67e5d80f78b7"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "f61e91537df4da45604364ec9e42a62f977a890b27184ef098dbb75194bd32ff"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain,contract-establishes-action-domain,guard-entails-action-domain,guard-entails-action-domain,guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=13c977ed871a0d64c452afcc13aec7adf0c51520b484fbd4224b8c5b22c565c1 *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation; schema=proof-bridge.capability-conjunction.v1; sha256=eaa42b452a8f1946b96941095f7706933e52f39000f41bcf4b4d67e5d80f78b7 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=f61e91537df4da45604364ec9e42a62f977a890b27184ef098dbb75194bd32ff *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 0d13357f9a08744338695e1d314739763bbda8e1d8e977f09fb6c302b1b3a1cb *)
(** adapter-effect-ir-sha256: 0ed0cb875736d1ffef8d9021e61df4e5f63fb94065df18fc0f1737986f671be3 *)
(** semantic-binding-ir-sha256: c754871e7cfab5586c9c849fde15dd7d56072febd7ecd7dfe5431d2f9dda7cea *)
(** typed-layout-ir-sha256: ac52e19eee44895cf3230f0b0c467a55d756a854df908631cf0c6960496f4307 *)
(** semantic-contract-id: structural-blueprint.c47411fe6721006136b6.v1 *)
(** semantic-contract-sha256: c47411fe6721006136b6888185a8f967e780cdd8fb944141061f67c95efb7cbb *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 51920e2ef8bb41d28e95befe43c92e6369e754fce359544f5cef208a07c7809b *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
