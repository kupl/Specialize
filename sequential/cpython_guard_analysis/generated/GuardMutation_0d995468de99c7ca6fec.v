From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import CallPyExactArgs.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_0d995468de99c7ca6fec.
  Import CPythonCallPyExactArgs.

  Definition mutation_identity : string := "0d995468de99c7ca6fec023868e0de108ae3b1f18a6120cea85585886b2016dd".

  Definition witness_function : py_function :=
    {| function_id := 17;
       function_exact := true;
       function_version := 7;
       function_arity := 2;
       function_generic_completion := CallReturned 10;
       function_frame_completion := CallReturned 10;
       function_default_vectorcall := true |}.

  Definition witness_state : State :=
    {| stack := [VArgument 5; VArgument 88; VExactBoundMethod witness_function 23];
       ip := 3;
       exc := None;
       events := [];
       oparg := 1;
       cached_function_version := 7;
       pep523_hooked := false;
       frame_stack_space := true;
       recursion_remaining := 2 |}.

  Definition is_null (value : value) : bool :=
    match value with VNull => true | _ => false end.

  Definition raw_callable_projection (callable : value)
      : option (py_function * nat) :=
    match callable with
    | VExactBoundMethod function receiver_payload =>
        Some (function, receiver_payload)
    | VOther 99 => Some (witness_function, 23)
    | _ => None
    end.


  Definition mutated_guard (s : State) : bool :=
    match decode_call s with
    | Some view =>
        match raw_callable_projection (view_callable view) with
        | Some (function, _) =>
            (true) &&
              (negb (pep523_hooked s)) &&
              (function_exact function) &&
              (Nat.eqb (function_version function) (cached_function_version s)) &&
              (Nat.eqb (function_arity function) (oparg s + 1)) &&
              (frame_stack_space s) &&
              (Nat.ltb 1 (recursion_remaining s))
        | None => false
        end
    | None => false
    end.

  Definition fast_projection (s : State) : Outcome :=
    match decode_call s with
    | Some view =>
        match view_self view, view_callable view with
        | VNull, VExactBoundMethod function receiver_payload =>
            if (function_exact function) && (Nat.eqb (function_arity function) (oparg s + 1)) && (frame_stack_space s) then
              trusted_exact_args_frame s
                (expand_bound_method_view view function receiver_payload)
                function
            else raise_without_pop s EInternalInvariant
        | _, _ => raise_without_pop s EInternalInvariant
        end
    | None => raise_without_pop s EInternalInvariant
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      fast_projection s
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_call_bound_method_exact_args witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_call witness_state).
  Proof.
    split; [reflexivity|]. split; [reflexivity|]. discriminate.
  Qed.
End GuardMutation_0d995468de99c7ca6fec.

Print Assumptions GuardMutation_0d995468de99c7ca6fec.guard_necessary.
