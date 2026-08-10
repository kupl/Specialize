From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_f82b75b2a93eadfc162f.
  Import CPythonLoadSuperAttr.

  Definition mutation_identity : string := "f82b75b2a93eadfc162f4ba4bb2c54dc8e6dcc1b2040d047226936ec2800aa0e".
  Definition kind : SuperAttrKind := SuperAttrPlain.
  Definition witness_self : self_object :=
    {| self_id := 20; self_uses_generic_getattro := true |}.
  Definition witness_state : State :=
    {| stack := [VShadowSuper; VType 10; VSelf witness_self];
       ip := 0; exc := None; events := [];
       requested_method := false;
       name_is_dunder_class := false;
       super_lookup_behavior := LookupValue 7;
       method_followed_by_call := false |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VType _ :: VSelf _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | _ :: _ :: VSelf object :: rest => trusted_direct_lookup kind false s rest object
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
End GuardMutation_f82b75b2a93eadfc162f.

Print Assumptions GuardMutation_f82b75b2a93eadfc162f.guard_necessary.
