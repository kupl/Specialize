From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import CallPyExactArgs.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_2512040de5a94fb41e4f.
  Import CPythonCallPyExactArgs.

  Definition mutation_identity : string := "2512040de5a94fb41e4f6ff8d7059879db778b897f6520efb66d4bf7fd79caf7".

  Definition mutated_guard (s : State) : bool :=
    match decode_call s with
    | Some view =>
        match view_callable view with
        | VExactFunction function =>
            negb (pep523_hooked s) &&
            (Nat.eqb (function_version function) (cached_function_version s) &&
             (Nat.eqb (function_arity function)
                (oparg s + has_self (view_self view)) &&
              frame_stack_space s))
        | _ => false
        end
    | None => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match decode_call s with
      | Some view =>
          match view_callable view with
          | VExactFunction function => trusted_exact_args_frame s view function
          | _ => raise_without_pop s EInternalInvariant
          end
      | None => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem safe_relaxation : forall s,
    call_cache_sound s ->
    mutated_guard s = true ->
    contextual_refinement (mutated_specialized s) (generic_call s).
  Proof.
    intros s Hsound Hguard.
    pose proof Hguard as Hmutated.
    unfold mutated_guard in Hguard.
    destruct (decode_call s) as [view|] eqn:Hdecode; try discriminate.
    destruct (view_callable view) as
      [function|method_function receiver_payload|argument| |result|tag]
      eqn:Hcallable; try discriminate.
    apply andb_true_iff in Hguard as [Hpep Hrest].
    apply negb_true_iff in Hpep.
    apply andb_true_iff in Hrest as [Hversion Hrest].
    apply andb_true_iff in Hrest as [Harity Hspace].
    pose proof
      (Hsound view view function Hdecode ltac:(
        unfold normalize_call_view; rewrite Hcallable; reflexivity) Hversion)
      as [Hvectorcall Hresult].
    unfold contextual_refinement, mutated_specialized.
    rewrite Hmutated, Hdecode, Hcallable.
    unfold generic_call. rewrite Hdecode.
    unfold normalize_call_view. rewrite Hcallable.
    unfold trusted_exact_args_frame. rewrite Hresult. reflexivity.
  Qed.
End GuardMutation_2512040de5a94fb41e4f.

Print Assumptions GuardMutation_2512040de5a94fb41e4f.safe_relaxation.
