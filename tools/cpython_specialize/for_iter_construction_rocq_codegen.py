from __future__ import annotations

from .for_iter_construction import ForIterConstructionReport, EXPECTED_PATHS


class ForIterConstructionCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _bool_list(values: list[bool]) -> str:
    return "[" + "; ".join("true" if value else "false" for value in values) + "]"


def generate_for_iter_construction_rocq(
    report: ForIterConstructionReport,
) -> str:
    if report.schema_version != 1:
        raise ForIterConstructionCodegenError("FOR_ITER construction schema changed")
    paths = {path.target: path for path in report.installation_paths}
    if set(paths) != set(EXPECTED_PATHS):
        raise ForIterConstructionCodegenError("FOR_ITER installation targets changed")
    for target, expected in EXPECTED_PATHS.items():
        actual = tuple(
            (fact.condition, fact.branch_taken)
            for fact in paths[target].branch_facts
        )
        if actual != expected:
            raise ForIterConstructionCodegenError(
                f"{target} selector path changed"
            )
    helper = report.generic_next
    marker = report.marker_origin
    if (
        helper.function != "_PyForIter_VirtualIteratorNext"
        or not helper.updates_tagged_index
        or not helper.distinguishes_error_from_exhaustion
        or not helper.clears_stop_iteration
        or marker.function != "_PyEval_GetIter"
        or marker.virtual_selector != "tp -> _tp_iteritem != NULL"
        or marker.tagged_zero_assignment
        != "* index_or_null = PyStackRef_TagInt ( 0 )"
    ):
        raise ForIterConstructionCodegenError(
            "FOR_ITER generic/helper protocol evidence changed"
        )

    kind_by_target = {
        "FOR_ITER_LIST": "IterList",
        "FOR_ITER_TUPLE": "IterTuple",
        "FOR_ITER_RANGE": "IterRange",
        "FOR_ITER_GEN": "IterGen",
        "FOR_ITER_VIRTUAL": "IterVirtual",
    }
    path_defs = []
    for target in EXPECTED_PATHS:
        path = paths[target]
        suffix = target.removeprefix("FOR_ITER_").lower()
        path_defs.append(
            f'''  Definition {suffix}_install_line : nat := {path.source_line}.
  Definition {suffix}_branch_conditions : list string :=
    {_string_list([fact.condition for fact in path.branch_facts])}.
  Definition {suffix}_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in path.branch_facts])}.'''
        )
    constructors = "\n".join(
        f"  | source_{target.removeprefix('FOR_ITER_').lower()}_path : "
        f"SuccessfulSourcePath {kind}"
        for target, kind in kind_by_target.items()
    )

    return f'''(** Generated from [{report.installation_function}],
    [{helper.function}], and [{marker.function}] in CPython
    {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.

Module ForIterConstructionExtracted.
  Import CPythonForIter.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition installation_source_file : string :=
    {_rocq_string(report.installation_source_file)}.
  Definition installation_function : string :=
    {_rocq_string(report.installation_function)}.
  Definition generic_source_file : string :=
    {_rocq_string(helper.source_file)}.
  Definition generic_function : string := {_rocq_string(helper.function)}.
  Definition marker_origin_function : string :=
    {_rocq_string(marker.function)}.

{chr(10).join(path_defs)}

  Definition generic_next_line : nat := {helper.function_source_line}.
  Definition tagged_selector_line : nat := {helper.tagged_selector_line}.
  Definition get_iter_virtual_line : nat := {marker.virtual_branch_line}.

  Inductive SuccessfulSourcePath : ForIterKind -> Prop :=
{constructors}.

  Record InstalledInput (kind : ForIterKind) : Type := {{
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
    installed_protocol_relation :
      installation_precondition kind installed_state;
  }}.

  Theorem source_installation_sound :
    forall kind (input : InstalledInput kind),
      installation_precondition kind (installed_state kind input).
  Proof.
    intros kind input. exact (installed_protocol_relation kind input).
  Qed.

  (** Emitted only after checking the tagged/NULL selector, the virtual
      error-versus-exhaustion split, tagged-index update, tp_iternext call,
      StopIteration clearing, and the GET_ITER tagged-marker producer. *)
  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      guard_for_iter kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_for_iter kind (installed_state kind input))
        (generic_for_iter (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply for_iter_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End ForIterConstructionExtracted.

Print Assumptions ForIterConstructionExtracted.source_installation_sound.
Print Assumptions ForIterConstructionExtracted.source_generic_step_sound.
'''
