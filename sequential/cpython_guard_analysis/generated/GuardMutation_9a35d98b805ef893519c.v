From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_9a35d98b805ef893519c.
  Import CPythonLoadAttrCallable.

  Definition mutation_identity : string := "9a35d98b805ef893519c69510e3e326b59ad9c26454e1219feb36dcccddf7cd7".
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
       pep523_hooked := false; frame_stack_space := false;
       attribute_name := 3; property_code_flags_valid := true;
       property_kwonly_zero := true |}.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ => Nat.eqb (owner_type_version object)
          (cached_type_version cache) &&
        (negb (pep523_hooked s) &&
         Nat.eqb (function_version (cached_function cache))
           (cached_func_version cache))
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest => if frame_stack_space s then
            trusted_callable_fast kind cache s rest object
          else raise_without_pop s EInternalInvariant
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
End GuardMutation_9a35d98b805ef893519c.

Print Assumptions GuardMutation_9a35d98b805ef893519c.guard_necessary.
