From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_0f9b433a58107fe144e7.
  Import CPythonUnicodeAdd.

  Definition mutation_identity : string := "0f9b433a58107fe144e7ff22ec435626e435ae51806a17d87eaf669b6d6da862".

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
    | rhs :: lhs :: _ => (exact_unicode lhs && unicode_including_subclasses rhs) && target_aliases_left s
    | _ => false
    end.

  Definition mutated_fast_step (s : State) : Outcome :=
    match stack s with
    | rhs :: lhs :: rest =>
        match raw_unicode lhs, raw_unicode rhs with
        | Some lhs_chars, Some rhs_chars =>
            finish UnicodeAddInplace s rest
              (VExactUnicode (lhs_chars ++ rhs_chars))
        | _, _ => raise_error s EInternalInvariant
        end
    | _ => raise_error s EInternalInvariant
    end.

  Definition witness : State :=
    {| stack := [VUnicodeSubclass [2%nat] 99%nat; VExactUnicode [1%nat]];
       target_local := VExactUnicode [1%nat];
       target_aliases_left := true;
       next_is_store_fast := true;
       binary_oparg := OpInplaceAdd;
       ip := 10%nat;
       exc := None;
       concat_fails := false |}.

  Theorem guard_necessary :
    mutated_guard witness = true /\
    runtime_guard UnicodeAddInplace witness = false /\
    ~ contextual_refinement
        (mutated_fast_step witness)
        (generic_binary_add UnicodeAddInplace witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_0f9b433a58107fe144e7.

Print Assumptions GuardMutation_0f9b433a58107fe144e7.guard_necessary.
