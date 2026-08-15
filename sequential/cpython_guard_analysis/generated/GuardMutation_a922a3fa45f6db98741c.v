From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_a922a3fa45f6db98741c.
  Import CPythonUnicodeAdd.

  Definition mutation_identity : string := "a922a3fa45f6db98741ca71897cd1f8da82962b77841a15737b9968ffa90cbf6".

  Definition unicode_including_subclasses (item : value) : bool :=
    match item with
    | VExactUnicode _ | VUnicodeSubclass _ _ => true
    | _ => false
    end.

  Definition raw_unicode (item : value) : option (list nat) :=
    match item with
    | VExactUnicode chars | VUnicodeSubclass chars _ => Some chars
    | _ => None
    end.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => exact_unicode lhs && unicode_including_subclasses rhs
    | _ => false
    end.

  Definition mutated_fast_step (s : State) : Outcome :=
    match stack s with
    | rhs :: lhs :: rest =>
        match raw_unicode lhs, raw_unicode rhs with
        | Some lhs_chars, Some rhs_chars =>
            finish UnicodeAddPlain s rest
              (VExactUnicode (lhs_chars ++ rhs_chars))
        | _, _ => raise_error s EInternalInvariant
        end
    | _ => raise_error s EInternalInvariant
    end.

  Definition witness : State :=
    {| stack := [VUnicodeSubclass [2%nat] 99%nat; VExactUnicode [1%nat]];
       target_local := VNull;
       target_aliases_left := false;
       next_is_store_fast := false;
       binary_oparg := OpAdd;
       ip := 10%nat;
       exc := None;
       concat_fails := false |}.

  Theorem guard_necessary :
    mutated_guard witness = true /\
    runtime_guard UnicodeAddPlain witness = false /\
    ~ contextual_refinement
        (mutated_fast_step witness)
        (generic_binary_add UnicodeAddPlain witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_a922a3fa45f6db98741c.

Print Assumptions GuardMutation_a922a3fa45f6db98741c.guard_necessary.
