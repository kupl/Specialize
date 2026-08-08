From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_300c19505c140229b22a.
  Import CPythonLoadAttrCallable.

  Definition mutation_identity : string := "300c19505c140229b22a12b5f7993769f636d5132ca713d1acc64922c0667c05".
  Definition cached_function_value : py_function :=
    {| function_id := 42; function_version := 7;
       function_arity := 1; function_result := 42 |}.
  Definition generic_function : py_function :=
    {| function_id := 99; function_version := 8;
       function_arity := 1; function_result := 99 |}.
  Definition witness_owner : owner :=
    {| owner_id := 5; owner_type_version := 7;
       owner_lookup_behavior := LookupProperty cached_function_value |}.
  Definition witness_cache : PropertyCodeShapeCache :=
    {| property_cached_type_version := 7;
       property_cached_function := cached_function_value |}.
  Definition witness_state : State :=
    {| stack := [VOwner witness_owner]; ip := 0; exc := None; events := [];
       pep523_hooked := false; frame_stack_space := true;
       attribute_name := 3;
       property_code_flags_valid := false;
       property_kwonly_zero := true |}.

  Definition mutated_guard
      (cache : PropertyCodeShapeCache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ => Nat.eqb (owner_type_version object)
          (property_cached_type_version cache) &&
        (negb (pep523_hooked s) &&
        (property_kwonly_zero s &&
        (property_frame_shape (property_cached_function cache) &&
        (frame_stack_space s))))
    | _ => false
    end.

  Definition mutated_specialized
      (cache : PropertyCodeShapeCache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest => if property_code_flags_valid s then
            trusted_property_code_shape_fast cache s rest object
          else raise_without_pop s EInternalInvariant
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\
    guard_property_code_shape witness_cache witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_300c19505c140229b22a.

Print Assumptions GuardMutation_300c19505c140229b22a.guard_necessary.
