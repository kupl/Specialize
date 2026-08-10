From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_b2d74fc8479d79fc2627.
  Import CPythonLoadSuperAttr.

  Definition mutation_identity : string := "b2d74fc8479d79fc262758c8cee7c5888297901fbd4cf6f9db8f6482f4995458".
  Definition kind : SuperAttrKind := SuperAttrMethod.
  Definition witness_self : self_object :=
    {| self_id := 20; self_uses_generic_getattro := true |}.
  Definition witness_state : State :=
    {| stack := [VExactSuper; VNonType; VSelf witness_self];
       ip := 0; exc := None; events := [];
       requested_method := true;
       name_is_dunder_class := false;
       super_lookup_behavior := LookupMethodDescriptor 30 40;
       method_followed_by_call := true |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VExactSuper :: _ :: VSelf _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | _ :: _ :: VSelf object :: rest => trusted_direct_lookup kind
            (self_uses_generic_getattro object) s rest object
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_super_attr kind witness_state = false /\
    ~ contextual_refinement kind
        (mutated_specialized witness_state)
        (generic_load_super_attr kind witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_b2d74fc8479d79fc2627.

Print Assumptions GuardMutation_b2d74fc8479d79fc2627.guard_necessary.
