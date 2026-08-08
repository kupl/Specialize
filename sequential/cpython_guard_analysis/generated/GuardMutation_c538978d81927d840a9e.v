From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_c538978d81927d840a9e.
  Import CPythonLoadSuperAttr.

  Definition mutation_identity : string := "c538978d81927d840a9e87e010876786ae2af5ebc3c7e49537200ba93bee296d".
  Definition kind : SuperAttrKind := SuperAttrMethod.
  Definition witness_self : self_object :=
    {| self_id := 20; self_uses_generic_getattro := true |}.
  Definition witness_state : State :=
    {| stack := [VShadowSuper; VType 10; VSelf witness_self];
       ip := 0; exc := None; events := [];
       requested_method := true;
       name_is_dunder_class := false;
       super_lookup_behavior := LookupMethodDescriptor 30 40;
       method_followed_by_call := true |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VType _ :: VSelf _ :: _ => true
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
End GuardMutation_c538978d81927d840a9e.

Print Assumptions GuardMutation_c538978d81927d840a9e.guard_necessary.
