(** Generated from CPython's TO_BOOL_ALWAYS_TRUE validation,
    cache construction, execution guard, and type invalidation sources.
    3.15.0rc1+dev (f20b504b17d1b35a1404b80ff3578dc9e4762660).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope string_scope.

Module ToBoolAlwaysTrueConstructionExtracted__artifact_ffa204e7c5d6564b34d4.
  Import CPythonToBool.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".

  Definition validator_source : string := "Python/specialize.c".
  Definition validator_function : string := "check_type_always_true".
  Definition validator_line : nat := 2846.
  Definition checked_truth_slots : list string :=
    ["nb_bool"; "mp_length"; "sq_length"].
  Definition truth_slot_check_lines : list nat :=
    [2849; 2853; 2857].
  Definition truth_slot_rejections : list string :=
    ["SPEC_FAIL_TO_BOOL_NUMBER"; "SPEC_FAIL_TO_BOOL_MAPPING"; "SPEC_FAIL_TO_BOOL_SEQUENCE"].
  Definition validator_accept_line : nat := 2860.

  Definition type_validate_source : string :=
    "Objects/typeobject.c".
  Definition type_validate_function : string :=
    "_PyType_Validate".
  Definition type_validate_line : nat := 6465.
  Definition type_validate_version_write_line : nat :=
    6472.
  Definition type_validate_lock_lines : list nat :=
    [6468; 6478].

  Definition installation_source : string :=
    "Python/specialize.c".
  Definition installation_function : string :=
    "_Py_Specialize_ToBool".
  Definition validation_call_line : nat := 2893.
  Definition version_initializer_line : nat :=
    2892.
  Definition cache_write_line : nat := 2905.
  Definition target_assignment_line : nat :=
    2906.
  Definition install_call_line : nat := 2915.
  Definition validation_failure_conditions : list string :=
    ["err < 0"; "err > 0"].

  Definition execution_source : string := "Python/bytecodes.c".
  Definition execution_line : nat := 597.
  Definition execution_macro_parts : list string :=
    ["unused/1"; "_RECORD_TOS_TYPE"; "_GUARD_TYPE_VERSION"; "_REPLACE_WITH_TRUE"; "_POP_TOP"].
  Definition execution_guard_line : nat := 2903.
  Definition execution_guard_condition : string :=
    "FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version".
  Definition execution_protocol_variant : string :=
    "validated-heap-type-always-true".

  Definition invalidation_source : string :=
    "Objects/typeobject.c".
  Definition invalidator_function : string :=
    "type_modified_unlocked".
  Definition recursive_invalidation_lines : list nat :=
    [1206].
  Definition version_clear_lines : list nat :=
    [1233].

  (** The Boolean interpretation is generated only after the extractor has
      checked that [check_type_always_true] rejects exactly [nb_bool],
      [mp_length], and [sq_length], and returns zero otherwise. *)
  Definition source_validator_accepts (type : heap_type_snapshot) : bool :=
    negb (heap_has_nb_bool type) &&
      (negb (heap_has_mp_length type) &&
       negb (heap_has_sq_length type)).

  Theorem source_validator_acceptance_implies_slots_absent :
    forall type,
      source_validator_accepts type = true ->
      truth_slots_absent type = true.
  Proof. auto. Qed.

  (** This record is the typed image of the successful source path:
      [_PyType_Validate] returned zero, assigned a nonzero tag, the tag was
      written to [cache->version], and TO_BOOL_ALWAYS_TRUE was installed. *)
  Record ValidatedInstallation : Type := {
    installed_truth_type : heap_type_snapshot;
    installed_version_nonzero : heap_type_version installed_truth_type <> 0;
    installed_validator_accepted :
      source_validator_accepts installed_truth_type = true;
  }.

  Definition certify_construction
      (installation : ValidatedInstallation) : AlwaysTrueConstruction :=
    {| captured_truth_type := installed_truth_type installation;
       captured_truth_version_nonzero :=
         installed_version_nonzero installation;
       captured_validator_accepts :=
         source_validator_acceptance_implies_slots_absent
           (installed_truth_type installation)
           (installed_validator_accepted installation) |}.

  (** Source inspection locates recursive invalidation and version clearing,
      but its semantic adequacy remains an explicit hybrid premise. *)
  Definition remaining_invalidation_contract
      (installation : ValidatedInstallation) : Prop :=
    truth_type_version_invalidation_contract
      (certify_construction installation).

  Record InstalledInput : Type := {
    installed_input_validation : ValidatedInstallation;
    installed_input_state : State;
    installed_input_invalidation :
      remaining_invalidation_contract installed_input_validation;
  }.

  Definition certify_input (input : InstalledInput) : AlwaysTrueCertifiedInput :=
    {| always_true_input_construction :=
          certify_construction (installed_input_validation input);
       always_true_input_state := installed_input_state input;
       always_true_input_invalidation := installed_input_invalidation input |}.

  Theorem certified_state_preserved :
    forall input,
      always_true_input_state (certify_input input) = installed_input_state input.
  Proof. reflexivity. Qed.

  Theorem certified_cache_version_is_validated_version :
    forall installation,
      cached_truth_type_version
        (install_always_true_cache (certify_construction installation)) =
      heap_type_version (installed_truth_type installation).
  Proof. reflexivity. Qed.

  Theorem remaining_boundary_is_explicit :
    forall installation,
      remaining_invalidation_contract installation ->
      truth_type_version_invalidation_contract
        (certify_construction installation).
  Proof. auto. Qed.
End ToBoolAlwaysTrueConstructionExtracted__artifact_ffa204e7c5d6564b34d4.

Print Assumptions
  ToBoolAlwaysTrueConstructionExtracted__artifact_ffa204e7c5d6564b34d4.source_validator_acceptance_implies_slots_absent.
Print Assumptions
  ToBoolAlwaysTrueConstructionExtracted__artifact_ffa204e7c5d6564b34d4.certified_state_preserved.
Print Assumptions
  ToBoolAlwaysTrueConstructionExtracted__artifact_ffa204e7c5d6564b34d4.remaining_boundary_is_explicit.
