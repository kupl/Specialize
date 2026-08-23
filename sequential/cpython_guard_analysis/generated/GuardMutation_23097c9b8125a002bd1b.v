From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_23097c9b8125a002bd1b.
  Import CPythonUnicodeAdd.

  Definition mutation_identity : string := "23097c9b8125a002bd1be725455d71262c3adc4b7b4ee8831d48394a0f926ac4".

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
    | rhs :: lhs :: _ => (unicode_including_subclasses lhs && exact_unicode rhs) && target_aliases_left s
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
    {| stack := [VExactUnicode [2%nat]; VUnicodeSubclass [1%nat] 99%nat];
       target_local := VUnicodeSubclass [1%nat] 99%nat;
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
End GuardMutation_23097c9b8125a002bd1b.

Print Assumptions GuardMutation_23097c9b8125a002bd1b.guard_necessary.
