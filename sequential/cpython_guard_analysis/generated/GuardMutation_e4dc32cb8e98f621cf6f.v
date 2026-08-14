From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import CallPyExactArgs.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_e4dc32cb8e98f621cf6f.
  Import CPythonCallPyExactArgs.

  Definition mutation_identity : string := "e4dc32cb8e98f621cf6fdec2e0fff1a94d3cf3706d5335ce0757cbc0f51f83f0".

  Definition witness_function : py_function :=
    {| function_id := 17;
       function_exact := true;
       function_version := 7;
       function_arity := 1;
       function_generic_completion := CallReturned 10;
       function_frame_completion := CallReturned 10;
       function_default_vectorcall := true |}.

  Definition witness_state : State :=
    {| stack := [VArgument 5; VNull; VExactFunction witness_function];
       ip := 3;
       exc := None;
       events := [];
       oparg := 1;
       cached_function_version := 7;
       pep523_hooked := false;
       frame_stack_space := false;
       recursion_remaining := 2 |}.

  Definition is_null (value : value) : bool :=
    match value with VNull => true | _ => false end.

  Definition raw_callable_projection (callable : value)
      : option py_function :=
    match callable with
    | VExactFunction function => Some function
    | VOther 99 => Some witness_function
    | _ => None
    end.


  Definition mutated_guard (s : State) : bool :=
    match decode_call s with
    | Some view =>
        match raw_callable_projection (view_callable view) with
        | Some function =>
            (negb (pep523_hooked s)) &&
              (Nat.eqb (function_version function) (cached_function_version s)) &&
              (Nat.eqb (function_arity function)
                  (oparg s + has_self (view_self view))) &&
              (true) &&
              (Nat.ltb 1 (recursion_remaining s))
        | None => false
        end
    | None => false
    end.

  Definition fast_projection (s : State) : Outcome :=
    match decode_call s with
    | Some view =>
        match view_callable view with
        | VExactFunction function =>
            if (Nat.eqb (function_arity function)
               (oparg s + has_self (view_self view))) &&
             (frame_stack_space s) then
              trusted_exact_args_frame s view function
            else raise_without_pop s EInternalInvariant
        | _ => raise_without_pop s EInternalInvariant
        end
    | None => raise_without_pop s EInternalInvariant
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      fast_projection s
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_call_py_exact_args witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_call witness_state).
  Proof.
    split; [reflexivity|]. split; [reflexivity|]. discriminate.
  Qed.
End GuardMutation_e4dc32cb8e98f621cf6f.

Print Assumptions GuardMutation_e4dc32cb8e98f621cf6f.guard_necessary.
