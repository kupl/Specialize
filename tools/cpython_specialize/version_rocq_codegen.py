from __future__ import annotations

from .version_invalidation import VersionInvalidationReport


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _nat_list(values: list[int]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def generate_version_invalidation_rocq(report: VersionInvalidationReport) -> str:
    type_evidence = report.type_invalidation
    function_evidence = report.function_invalidation
    return f'''(** Generated from CPython type/function invalidation sources.
    {report.cpython_version} ({report.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrVersionInvalidationExtracted.
  Import CPythonLoadAttrCallable.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition type_source : string := {_rocq_string(type_evidence.source_file)}.
  Definition type_invalidator : string :=
    {_rocq_string(type_evidence.invalidator_function)}.
  Definition recursive_invalidation_lines : list nat :=
    {_nat_list([call.source_line for call in type_evidence.recursive_calls])}.
  Definition type_version_clear_lines : list nat :=
    {_nat_list([call.source_line for call in type_evidence.version_clear_calls])}.
  Definition lookup_version_return_lines : list nat :=
    {_nat_list([item.source_line for item in type_evidence.guarded_version_returns])}.

  Definition function_source : string :=
    {_rocq_string(function_evidence.source_file)}.
  Definition function_clearer : string :=
    {_rocq_string(function_evidence.clear_function)}.
  Definition function_clear_line : nat :=
    {function_evidence.cleared_assignment.source_line}.
  Definition versioned_mutators : list string :=
    {_string_list([mutator.function for mutator in function_evidence.mutators])}.
  Definition versioned_mutator_clear_lines : list nat :=
    {_nat_list([line for mutator in function_evidence.mutators for line in mutator.clear_version_lines])}.

  (** Source inspection proves where invalidation is implemented and guarded.
      Turning those C mechanisms into semantic stability is deliberately the
      one remaining hybrid premise. *)
  Definition remaining_invalidation_contract kind
      (construction : CallableConstruction kind) : Prop :=
    type_version_invalidation_contract kind construction
      (canonical_descriptor_analysis kind construction).

  Theorem remaining_boundary_is_explicit :
    forall kind (construction : CallableConstruction kind),
      remaining_invalidation_contract kind construction ->
      type_version_invalidation_contract kind construction
        (canonical_descriptor_analysis kind construction).
  Proof. auto. Qed.
End LoadAttrVersionInvalidationExtracted.

Print Assumptions
  LoadAttrVersionInvalidationExtracted.remaining_boundary_is_explicit.
'''
