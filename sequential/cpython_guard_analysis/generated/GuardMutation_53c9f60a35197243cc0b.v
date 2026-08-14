From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_53c9f60a35197243cc0b.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "53c9f60a35197243cc0b408b7a5cb3b47eb546c19d1f2928b4f3b00e4019231a".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | (VExactInt index _ | VIntSubclass index) :: VList _ items :: _ :: _ =>
        lock_available s &&
        match normalized_index index (List.length items) with
        | Some _ => true
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VExactInt index compact :: VList identity items :: assigned :: rest =>
          if compact
          then list_store s rest identity items index assigned
          else raised s (stack s) EInternalInvariant
      | VIntSubclass _ :: _ => raised s (stack s) EInternalInvariant
      | _ => raised s (stack s) EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VExactInt 0 false; VList 7 [10]; VData 99];
       ip := 4; exc := None; lock_available := true |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_store_subscr StoreListInt witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_store_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_53c9f60a35197243cc0b.

Print Assumptions GuardMutation_53c9f60a35197243cc0b.guard_necessary.
