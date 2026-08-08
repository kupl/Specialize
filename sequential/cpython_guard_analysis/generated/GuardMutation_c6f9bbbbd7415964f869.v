From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallBuiltinFast.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_c6f9bbbbd7415964f869.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallBuiltinFast.

  Definition mutation_identity : string := "c6f9bbbbd7415964f869eb52633c22b1ac1e20874897742a69d61394d0005460".
  Definition witness_machine_state : State :=
    {| stack := [VArgument 5; VNull; VOther 7];
       ip := 3; exc := None; events := []; oparg := 1;
       cached_function_version := 0; pep523_hooked := false;
       frame_stack_space := true; recursion_remaining := 2 |}.
  Definition witness : BuiltinState :=
    {| builtin_non_py_state :=
         {| machine_state := witness_machine_state;
            generic_vectorcall_completion := CallReturned 10;
            raw_vectorcall_completion := CallReturned 10;
            periodic_exception := None |};
       builtin_callable_tag := 7;
       builtin_exact_cfunction := true;
       builtin_convention := MethOther;
       builtin_direct_completion := CallReturned 20 |}.

  Definition mutated_guard (input : BuiltinState) : bool :=
    match decode_call (builtin_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther tag =>
            Nat.eqb tag (builtin_callable_tag input) &&
            builtin_exact_cfunction input
        | _ => false
        end
    | None => false
    end.

  Definition mutated_specialized (input : BuiltinState) : Outcome :=
    if mutated_guard input then
      match decode_call (builtin_machine_state input) with
      | Some view =>
          apply_periodic
            (periodic_exception (builtin_non_py_state input))
            (complete_external_call (builtin_machine_state input) view
              (builtin_direct_completion input))
      | None => raise_without_pop
          (builtin_machine_state input) EInternalInvariant
      end
    else Deoptimized (builtin_machine_state input).

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_builtin BuiltinFast witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_builtin_call witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_c6f9bbbbd7415964f869.

Print Assumptions GuardMutation_c6f9bbbbd7415964f869.guard_necessary.
