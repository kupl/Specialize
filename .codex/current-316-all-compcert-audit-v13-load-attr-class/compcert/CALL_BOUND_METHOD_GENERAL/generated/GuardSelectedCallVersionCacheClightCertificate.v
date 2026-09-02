From Stdlib Require Import ZArith List Lia.
From compcert Require Import Clight ClightBigstep Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From CRISCompCert Require Import CompCertVersionedCacheObservation.
From ClightGenerated Require Import GuardSelectedCallVersionCacheClight.

Import ListNotations.
Open Scope Z_scope.

Definition extracted_guard_selected_call_version_cache_globalenv :
    Clight.genv :=
  Clight.globalenv GuardSelectedCallVersionCacheClight.prog.

Definition extracted_call_version_cache_install_function :
    Clight.function := GuardSelectedCallVersionCacheClight.f__CRISInstallCallVersionCache.
Definition extracted_call_version_cache_clear_function :
    Clight.function := GuardSelectedCallVersionCacheClight.f__CRISClearAndMutateCallSelectedField.
Definition extracted_fast_call_version_guard_function :
    Clight.function := GuardSelectedCallVersionCacheClight.f__CRISFastCallVersionGuard.
Definition extracted_generic_call_version_guard_function :
    Clight.function := GuardSelectedCallVersionCacheClight.f__CRISGenericCallVersionGuard.

(** The generated Clight identifiers and computed x86-64 composite layout are
    supplied to one name-independent cache execution theorem. *)
Definition extracted_call_version_cache_clight_descriptor :
    version_cache_clight_descriptor.
Proof.
  refine {|
    vccd_state_identifier :=
      GuardSelectedCallVersionCacheClight._state;
    vccd_cache_identifier :=
      GuardSelectedCallVersionCacheClight._cache;
    vccd_new_field_identifier :=
      GuardSelectedCallVersionCacheClight._new_fingerprint;
    vccd_version_temporary :=
      GuardSelectedCallVersionCacheClight._t'2;
    vccd_field_temporary :=
      GuardSelectedCallVersionCacheClight._t'1;
    vccd_state_struct := GuardSelectedCallVersionCacheClight.__93;
    vccd_cache_struct := GuardSelectedCallVersionCacheClight.__95;
    vccd_version_field := GuardSelectedCallVersionCacheClight._version;
    vccd_state_selected_field :=
      GuardSelectedCallVersionCacheClight._selected_fields_fingerprint;
    vccd_cache_installed_field :=
      GuardSelectedCallVersionCacheClight._installed_fields_fingerprint;
  |}; vm_compute; discriminate.
Defined.

Definition extracted_call_version_cache_clight_layout :
    version_cache_clight_layout
      extracted_guard_selected_call_version_cache_globalenv
      extracted_call_version_cache_clight_descriptor.
Proof. repeat eexists; vm_compute; reflexivity. Defined.

Theorem extracted_call_version_cache_install_body_binding :
  Clight.fn_body extracted_call_version_cache_install_function =
  version_cache_install_body
    extracted_call_version_cache_clight_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_call_version_cache_clear_body_binding :
  Clight.fn_body extracted_call_version_cache_clear_function =
  version_cache_clear_and_mutate_body
    extracted_call_version_cache_clight_descriptor 1%Z.
Proof. reflexivity. Qed.

Definition extracted_call_version_cache_install_heap_execution :=
  @version_cache_install_body_writes_snapshot
    extracted_guard_selected_call_version_cache_globalenv
    extracted_call_version_cache_clight_descriptor
    extracted_call_version_cache_clight_layout.

Definition extracted_call_version_cache_clear_heap_execution :=
  @version_cache_clear_body_writes_invalidated_state
    extracted_guard_selected_call_version_cache_globalenv
    extracted_call_version_cache_clight_descriptor 1%Z
    extracted_call_version_cache_clight_layout.

Definition extracted_call_version_cache_install_constructs_reachable_state :=
  @version_cache_install_execution_constructs_concrete_state
    extracted_guard_selected_call_version_cache_globalenv
    extracted_call_version_cache_clight_descriptor
    1%Z 2%Z [1%Z].

Definition extracted_call_version_cache_clear_constructs_reachable_state :=
  @version_cache_clear_execution_constructs_concrete_state
    extracted_guard_selected_call_version_cache_globalenv
    extracted_call_version_cache_clight_descriptor
    1%Z 2%Z [1%Z].

(** The cache state is a concrete CompCert heap witness, not four independent
    logical values plus a lifecycle premise.  It contains the source-derived
    reachable quotient together with the cache/state blocks, offsets, and
    four checked [Mem.load] facts.  The install/clear execution theorems above
    construct exactly these facts from the actual Clight bodies. *)
Definition extracted_call_version_cache_reachable_state : Type :=
  concrete_reachable_version_cache 1%Z 2%Z [1%Z].

Definition extracted_call_version_cache_cached
    (state : extracted_call_version_cache_reachable_state) : Z :=
  concrete_reachable_version_cache_cached state.

Definition extracted_call_version_cache_live
    (state : extracted_call_version_cache_reachable_state) : Z :=
  concrete_reachable_version_cache_live state.

Definition extracted_call_version_cache_current_fields
    (state : extracted_call_version_cache_reachable_state) : list Z :=
  concrete_reachable_version_cache_current_fields state.

Definition extracted_call_version_cache_memory
    (state : extracted_call_version_cache_reachable_state) : Memory.Mem.mem :=
  concrete_cache_memory state.

Definition extracted_call_version_cache_guard_heap_equivalence :=
  @concrete_version_cache_guard_iff_heap_version_loads_equal
    1%Z 2%Z [1%Z].

Theorem extracted_call_version_cache_reachable_cached_valid :
  forall state : extracted_call_version_cache_reachable_state,
    2%Z <= extracted_call_version_cache_cached state.
Proof.
  exact (concrete_reachable_version_cache_cached_valid
    1%Z 2%Z [1%Z]).
Qed.

Theorem extracted_call_version_cache_reachable_lifecycle :
  forall state : extracted_call_version_cache_reachable_state,
    version_cache_guard
      (extracted_call_version_cache_cached state)
      (extracted_call_version_cache_live state) = true ->
    extracted_call_version_cache_current_fields state = [1%Z].
Proof.
  intros state Hguard.
  eapply (concrete_reachable_version_guard_implies_selected_fields_preserved
    1%Z 2%Z [1%Z] state).
  - lia.
  - exact Hguard.
Qed.

Theorem extracted_call_version_guard_bodies_distinct :
  Clight.fn_body GuardSelectedCallVersionCacheClight.f__CRISFastCallVersionGuard <> Clight.fn_body GuardSelectedCallVersionCacheClight.f__CRISGenericCallVersionGuard.
Proof. unfold GuardSelectedCallVersionCacheClight.f__CRISFastCallVersionGuard, GuardSelectedCallVersionCacheClight.f__CRISGenericCallVersionGuard; simpl; discriminate. Qed.

Theorem extracted_call_version_guard_projection :
  statement_execution_agreement
    (Clight.fn_body GuardSelectedCallVersionCacheClight.f__CRISFastCallVersionGuard)
    (Clight.fn_body GuardSelectedCallVersionCacheClight.f__CRISGenericCallVersionGuard).
Proof.
  unfold GuardSelectedCallVersionCacheClight.f__CRISFastCallVersionGuard, GuardSelectedCallVersionCacheClight.f__CRISGenericCallVersionGuard; simpl.
  apply constant_true_branch_execution_agreement.
Qed.

Theorem extracted_call_version_cache_lifecycle :
  forall cached installed_fields live current_fields,
    2%Z <= cached ->
    version_cache_history cached 1%Z installed_fields
      live current_fields ->
    version_cache_guard cached live = true ->
    current_fields = installed_fields.
Proof.
  intros cached installed_fields live current_fields
    Hvalid Hhistory Hguard.
  eapply (version_guard_implies_selected_fields_preserved
    2%Z 1%Z cached installed_fields
    live current_fields).
  - lia.
  - exact Hvalid.
  - exact Hhistory.
  - exact Hguard.
Qed.

Theorem extracted_call_version_cache_install_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_guard_selected_call_version_cache_globalenv
      GuardSelectedCallVersionCacheClight.__CRISInstallCallVersionCache =
      Some block /\
    Genv.find_def extracted_guard_selected_call_version_cache_globalenv block =
      Some (AST.Gfun (Ctypes.Internal GuardSelectedCallVersionCacheClight.f__CRISInstallCallVersionCache)).
Proof.
  unfold extracted_guard_selected_call_version_cache_globalenv.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Theorem extracted_call_version_cache_clear_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_guard_selected_call_version_cache_globalenv
      GuardSelectedCallVersionCacheClight.__CRISClearAndMutateCallSelectedField =
      Some block /\
    Genv.find_def extracted_guard_selected_call_version_cache_globalenv block =
      Some (AST.Gfun (Ctypes.Internal GuardSelectedCallVersionCacheClight.f__CRISClearAndMutateCallSelectedField)).
Proof.
  unfold extracted_guard_selected_call_version_cache_globalenv.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Theorem extracted_fast_call_version_guard_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_guard_selected_call_version_cache_globalenv
      GuardSelectedCallVersionCacheClight.__CRISFastCallVersionGuard = Some block /\
    Genv.find_def extracted_guard_selected_call_version_cache_globalenv block =
      Some (AST.Gfun (Ctypes.Internal GuardSelectedCallVersionCacheClight.f__CRISFastCallVersionGuard)).
Proof.
  unfold extracted_guard_selected_call_version_cache_globalenv.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Theorem extracted_generic_call_version_guard_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_guard_selected_call_version_cache_globalenv
      GuardSelectedCallVersionCacheClight.__CRISGenericCallVersionGuard =
      Some block /\
    Genv.find_def extracted_guard_selected_call_version_cache_globalenv block =
      Some (AST.Gfun (Ctypes.Internal GuardSelectedCallVersionCacheClight.f__CRISGenericCallVersionGuard)).
Proof.
  unfold extracted_guard_selected_call_version_cache_globalenv.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Theorem extracted_guard_selected_call_version_cache_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body GuardSelectedCallVersionCacheClight.f__CRISFastCallVersionGuard)
    (Clight.fn_body GuardSelectedCallVersionCacheClight.f__CRISGenericCallVersionGuard) /\
  forall cached installed_fields live current_fields,
    2%Z <= cached ->
    version_cache_history cached 1%Z installed_fields
      live current_fields ->
    version_cache_guard cached live = true ->
    current_fields = installed_fields.
Proof.
  split.
  - exact extracted_call_version_guard_projection.
  - exact extracted_call_version_cache_lifecycle.
Qed.

Print Assumptions extracted_call_version_guard_bodies_distinct.
Print Assumptions extracted_call_version_guard_projection.
Print Assumptions extracted_call_version_cache_lifecycle.
Print Assumptions extracted_call_version_cache_reachable_cached_valid.
Print Assumptions extracted_call_version_cache_reachable_lifecycle.
Print Assumptions extracted_call_version_cache_install_body_binding.
Print Assumptions extracted_call_version_cache_clear_body_binding.
Print Assumptions extracted_call_version_cache_install_heap_execution.
Print Assumptions extracted_call_version_cache_clear_heap_execution.
Print Assumptions
  extracted_call_version_cache_install_constructs_reachable_state.
Print Assumptions
  extracted_call_version_cache_clear_constructs_reachable_state.
Print Assumptions extracted_call_version_cache_guard_heap_equivalence.
Print Assumptions extracted_call_version_cache_install_globalenv_binding.
Print Assumptions extracted_call_version_cache_clear_globalenv_binding.
Print Assumptions extracted_fast_call_version_guard_globalenv_binding.
Print Assumptions extracted_generic_call_version_guard_globalenv_binding.
Print Assumptions
  extracted_guard_selected_call_version_cache_execution_agreement.
