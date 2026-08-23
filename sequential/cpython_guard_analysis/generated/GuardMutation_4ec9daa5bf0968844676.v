From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_4ec9daa5bf0968844676.
  Import CPythonLoadAttrCallable.

  Definition mutation_identity : string := "4ec9daa5bf0968844676541f3d64f3c10ccd68c9449d49b9987318cd2ed67907".
  Definition kind : call_kind := KGetAttribute.
  Definition cached_function_value : py_function :=
    {| function_id := 42; function_version := 7;
       function_arity := 2; function_result := 42 |}.
  Definition generic_function : py_function := cached_function_value.
  Definition witness_owner : owner :=
    {| owner_id := 5; owner_type_version := 7;
       owner_lookup_behavior := LookupGetAttribute generic_function |}.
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
End GuardMutation_4ec9daa5bf0968844676.

Print Assumptions GuardMutation_4ec9daa5bf0968844676.guard_necessary.
