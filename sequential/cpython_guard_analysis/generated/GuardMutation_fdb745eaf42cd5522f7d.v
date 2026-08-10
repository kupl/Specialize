From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_fdb745eaf42cd5522f7d.
  Import CPythonToBool.

  Definition mutation_identity : string := "fdb745eaf42cd5522f7d62ed397c924bc69699e775fa6034b6d139e981dce746".

  Definition witness : State :=
    {| stack := [VCustom (Some true)]; ip := 7%nat; exc := None |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | item :: _ => true
    | [] => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | item :: rest => finish s rest false
      | [] => raise_without_pop s EInternalInvariant
      end
    else Deoptimized s.

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_to_bool KNone witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_to_bool witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_fdb745eaf42cd5522f7d.

Print Assumptions GuardMutation_fdb745eaf42cd5522f7d.guard_necessary.
