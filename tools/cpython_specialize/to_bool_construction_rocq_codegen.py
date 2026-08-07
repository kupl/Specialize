from __future__ import annotations

from .to_bool_construction import ToBoolAlwaysTrueConstructionReport


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _nat_list(values: list[int]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def generate_to_bool_always_true_construction_rocq(
    report: ToBoolAlwaysTrueConstructionReport,
) -> str:
    validator = report.validator
    type_validate = report.type_validate
    installation = report.installation
    execution = report.execution
    invalidation = report.invalidation
    return f'''(** Generated from CPython's TO_BOOL_ALWAYS_TRUE validation,
    cache construction, execution guard, and type invalidation sources.
    {report.cpython_version} ({report.commit}).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope string_scope.

Module ToBoolAlwaysTrueConstructionExtracted.
  Import CPythonToBool.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.

  Definition validator_source : string := {_rocq_string(validator.source_file)}.
  Definition validator_function : string := {_rocq_string(validator.function)}.
  Definition validator_line : nat := {validator.source_line}.
  Definition checked_truth_slots : list string :=
    {_string_list([check.slot for check in validator.slot_checks])}.
  Definition truth_slot_check_lines : list nat :=
    {_nat_list([check.source_line for check in validator.slot_checks])}.
  Definition truth_slot_rejections : list string :=
    {_string_list([check.rejection_code for check in validator.slot_checks])}.
  Definition validator_accept_line : nat := {validator.accepted_return_line}.

  Definition type_validate_source : string :=
    {_rocq_string(type_validate.source_file)}.
  Definition type_validate_function : string :=
    {_rocq_string(type_validate.function)}.
  Definition type_validate_line : nat := {type_validate.source_line}.
  Definition type_validate_version_write_line : nat :=
    {type_validate.version_assignment_line}.
  Definition type_validate_lock_lines : list nat :=
    [{type_validate.lock_begin_line}; {type_validate.lock_end_line}].

  Definition installation_source : string :=
    {_rocq_string(installation.source_file)}.
  Definition installation_function : string :=
    {_rocq_string(installation.function)}.
  Definition validation_call_line : nat := {installation.validation_call_line}.
  Definition version_initializer_line : nat :=
    {installation.version_initializer_line}.
  Definition cache_write_line : nat := {installation.cache_write_line}.
  Definition target_assignment_line : nat :=
    {installation.target_assignment_line}.
  Definition install_call_line : nat := {installation.install_call_line}.
  Definition validation_failure_conditions : list string :=
    {_string_list(list(installation.failure_conditions))}.

  Definition execution_source : string := {_rocq_string(execution.source_file)}.
  Definition execution_line : nat := {execution.source_line}.
  Definition execution_macro_parts : list string :=
    {_string_list(list(execution.macro_parts))}.
  Definition execution_guard_line : nat := {execution.guard_line}.
  Definition execution_guard_condition : string :=
    {_rocq_string(execution.guard_condition)}.
  Definition execution_protocol_variant : string :=
    {_rocq_string(execution.protocol_variant)}.

  Definition invalidation_source : string :=
    {_rocq_string(invalidation.source_file)}.
  Definition invalidator_function : string :=
    {_rocq_string(invalidation.invalidator_function)}.
  Definition recursive_invalidation_lines : list nat :=
    {_nat_list(list(invalidation.recursive_invalidation_lines))}.
  Definition version_clear_lines : list nat :=
    {_nat_list(list(invalidation.version_clear_lines))}.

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
  Record ValidatedInstallation : Type := {{
    installed_truth_type : heap_type_snapshot;
    installed_version_nonzero : heap_type_version installed_truth_type <> 0;
    installed_validator_accepted :
      source_validator_accepts installed_truth_type = true;
  }}.

  Definition certify_construction
      (installation : ValidatedInstallation) : AlwaysTrueConstruction :=
    {{| captured_truth_type := installed_truth_type installation;
       captured_truth_version_nonzero :=
         installed_version_nonzero installation;
       captured_validator_accepts :=
         source_validator_acceptance_implies_slots_absent
           (installed_truth_type installation)
           (installed_validator_accepted installation) |}}.

  (** Source inspection locates recursive invalidation and version clearing,
      but its semantic adequacy remains an explicit hybrid premise. *)
  Definition remaining_invalidation_contract
      (installation : ValidatedInstallation) : Prop :=
    truth_type_version_invalidation_contract
      (certify_construction installation).

  Record InstalledInput : Type := {{
    installed_input_validation : ValidatedInstallation;
    installed_input_state : State;
    installed_input_invalidation :
      remaining_invalidation_contract installed_input_validation;
  }}.

  Definition certify_input (input : InstalledInput) : AlwaysTrueCertifiedInput :=
    {{| always_true_input_construction :=
          certify_construction (installed_input_validation input);
       always_true_input_state := installed_input_state input;
       always_true_input_invalidation := installed_input_invalidation input |}}.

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
End ToBoolAlwaysTrueConstructionExtracted.

Print Assumptions
  ToBoolAlwaysTrueConstructionExtracted.source_validator_acceptance_implies_slots_absent.
Print Assumptions
  ToBoolAlwaysTrueConstructionExtracted.certified_state_preserved.
Print Assumptions
  ToBoolAlwaysTrueConstructionExtracted.remaining_boundary_is_explicit.
'''
