From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import CallPyExactArgs.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_c4027b03a92079c0e003.
  Import CPythonCallPyExactArgs.

  Definition mutation_identity : string := "c4027b03a92079c0e0038cb3e733cce12c2d28e93cab3d897660f2978e74ccf5".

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
       pep523_hooked := true;
       frame_stack_space := true;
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
            (true) &&
              (Nat.eqb (function_version function) (cached_function_version s)) &&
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
            trusted_general_frame s view function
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
    guard_call_py_general witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_call witness_state).
  Proof.
    split; [reflexivity|]. split; [reflexivity|]. discriminate.
  Qed.
End GuardMutation_c4027b03a92079c0e003.

Print Assumptions GuardMutation_c4027b03a92079c0e003.guard_necessary.
