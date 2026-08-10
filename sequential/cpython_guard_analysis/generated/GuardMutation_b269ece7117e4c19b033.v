From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_b269ece7117e4c19b033.
  Import CPythonLoadAttrCallable.

  Definition mutation_identity : string := "b269ece7117e4c19b033f50b27ba9c6d5892debf6bd02946fa239ca8cc987d3f".
  Definition kind : call_kind := KProperty.
  Definition cached_function_value : py_function :=
    {| function_id := 42; function_version := 7;
       function_arity := 1; function_result := 42 |}.
  Definition generic_function : py_function := cached_function_value.
  Definition witness_owner : owner :=
    {| owner_id := 5; owner_type_version := 7;
       owner_lookup_behavior := LookupProperty generic_function |}.
  Definition witness_cache : Cache :=
    {| cached_type_version := 7; cached_func_version := 7;
       cached_function := cached_function_value |}.
  Definition witness_state : State :=
    {| stack := [VOwner witness_owner]; ip := 0; exc := None; events := [];
       pep523_hooked := true; frame_stack_space := true;
       attribute_name := 3; property_code_flags_valid := true;
       property_kwonly_zero := true |}.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ => Nat.eqb (owner_type_version object)
          (cached_type_version cache) &&
        (Nat.eqb (function_version (cached_function cache))
           (cached_func_version cache) && frame_stack_space s)
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest => trusted_callable_fast kind cache s rest object
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\
    guard_callable witness_cache witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_b269ece7117e4c19b033.

Print Assumptions GuardMutation_b269ece7117e4c19b033.guard_necessary.
