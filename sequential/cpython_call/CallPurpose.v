From Stdlib Require Import List Bool Arith.PeanoNat.
From CRIS.cpython_call Require Import CallPyExactArgs CallNonPyGeneral.

Import ListNotations.

(** Logical semantics for three CPython 3.14/3.15 fixed-purpose CALL
    specializations.  Heap contents are observed so [CALL_LIST_APPEND]
    cannot be justified by result equality alone. *)
Module CPythonCallPurpose.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Inductive PurposeKind : Type :=
  | CallBuiltinClass
  | CallIsInstance
  | CallListAppend.

  Inductive PurposeCompletion : Type :=
  | PurposeReturned (payload : nat) (heap_after : list nat)
  | PurposeRaised (error : exception) (heap_after : list nat).

  Record PurposeState : Type := {
    purpose_machine_state : State;
    purpose_callable_cache_tag : nat;
    purpose_callable_is_type : bool;
    purpose_type_vectorcall : bool;
    purpose_type_immutable : bool;
    purpose_self_list_compatible : bool;
    purpose_lock_acquired : bool;
    purpose_heap : list nat;
    purpose_generic_completion : PurposeCompletion;
    purpose_fast_completion : PurposeCompletion;
    purpose_periodic_exception : option exception;
  }.

  Inductive PurposeOutcome : Type :=
  | PurposeNormal (state : State) (heap : list nat)
  | PurposeException (state : State) (heap : list nat)
  | PurposeDeoptimized (state : State) (heap : list nat).

  Definition physical_isinstance_view (s : State) : option call_view :=
    match stack s with
    | cls :: instance :: VNull :: callable :: rest =>
        Some
          {| view_args := [cls; instance];
             view_self := VNull;
             view_callable := callable;
             view_rest := rest |}
    | _ => None
    end.

  Definition physical_list_append_view (s : State) : option call_view :=
    match stack s with
    | argument :: self :: callable :: rest =>
        Some
          {| view_args := [argument];
             view_self := self;
             view_callable := callable;
             view_rest := rest |}
    | _ => None
    end.

  Definition call_view_total_args (view : call_view) : nat :=
    length (view_args view) +
    match view_self view with
    | VNull => 0
    | _ => 1
    end.

  Lemma physical_isinstance_matches_call :
    forall s view,
      oparg s = 2 ->
      physical_isinstance_view s = Some view ->
      decode_call s = Some view.
  Proof.
    intros [values next_ip pending observed arg version pep space recursion]
      view Harity Hphysical.
    simpl in Harity, Hphysical |- *. subst arg.
    unfold physical_isinstance_view in Hphysical.
    destruct values as [|cls values]; simpl in Hphysical; try discriminate.
    destruct values as [|instance values]; simpl in Hphysical; try discriminate.
    destruct values as [|null values]; simpl in Hphysical; try discriminate.
    destruct values as [|callable rest]; simpl in Hphysical; try discriminate.
    assert (Hnull : null = VNull).
    { destruct null.
      all: try discriminate Hphysical. }
    subst null. simpl in Hphysical.
    unfold decode_call. simpl.
    exact Hphysical.
    all: unfold decode_call; simpl.
    all: destruct null; simpl in Hphysical |- *; try discriminate.
    all: inversion Hphysical; reflexivity.
  Qed.

  Lemma physical_list_append_matches_call :
    forall s view,
      oparg s = 1 ->
      physical_list_append_view s = Some view ->
      decode_call s = Some view.
  Proof.
    intros [values next_ip pending observed arg version pep space recursion]
      view Harity Hphysical.
    simpl in Harity, Hphysical |- *. subst arg.
    unfold physical_list_append_view in Hphysical.
    destruct values as [|argument values]; simpl in Hphysical; try discriminate.
    destruct values as [|self values]; simpl in Hphysical; try discriminate.
    destruct values as [|callable rest]; simpl in Hphysical; try discriminate.
    unfold decode_call. simpl. exact Hphysical.
  Qed.

  Definition guard_purpose
      (kind : PurposeKind) (input : PurposeState) : bool :=
    let s := purpose_machine_state input in
    match kind with
    | CallBuiltinClass =>
        match decode_call s with
        | Some view =>
            match view_callable view with
            | VOther _ =>
                purpose_callable_is_type input &&
                purpose_type_vectorcall input
            | _ => false
            end
        | None => false
        end
    | CallIsInstance =>
        match decode_call s with
        | Some view =>
            match view_callable view with
            | VOther tag =>
                Nat.eqb (call_view_total_args view) 2 &&
                Nat.eqb tag (purpose_callable_cache_tag input)
            | _ => false
            end
        | None => false
        end
    | CallListAppend =>
        match physical_list_append_view s with
        | Some view =>
            match view_callable view, view_self view with
            | VOther tag, VOther _ =>
                Nat.eqb tag (purpose_callable_cache_tag input) &&
                (purpose_self_list_compatible input &&
                 purpose_lock_acquired input)
            | _, _ => false
            end
        | None => false
        end
    end.

  Definition source_precondition
      (kind : PurposeKind) (input : PurposeState) : Prop :=
    match kind with
    | CallBuiltinClass => purpose_type_immutable input = true
    | CallIsInstance =>
        exists view,
          decode_call (purpose_machine_state input) = Some view /\
          call_view_total_args view = 2
    | CallListAppend => oparg (purpose_machine_state input) = 1
    end.

  Definition purpose_fast_path_precondition
      (kind : PurposeKind) (input : PurposeState) : Prop :=
    let s := purpose_machine_state input in
    match kind with
    | CallBuiltinClass =>
        exists view tag,
          decode_call s = Some view /\
          view_callable view = VOther tag /\
          purpose_callable_is_type input = true /\
          purpose_type_vectorcall input = true /\
          purpose_type_immutable input = true
    | CallIsInstance =>
        exists view tag,
          decode_call s = Some view /\
          view_callable view = VOther tag /\
          Nat.eqb (call_view_total_args view) 2 = true /\
          Nat.eqb tag (purpose_callable_cache_tag input) = true /\
          call_view_total_args view = 2
    | CallListAppend =>
        exists view callable_tag self_tag,
          physical_list_append_view s = Some view /\
          view_callable view = VOther callable_tag /\
          view_self view = VOther self_tag /\
          Nat.eqb callable_tag (purpose_callable_cache_tag input) = true /\
          purpose_self_list_compatible input = true /\
          purpose_lock_acquired input = true /\
          oparg s = 1
    end.

  Definition complete_purpose
      (s : State) (view : call_view) (completion : PurposeCompletion)
      : PurposeOutcome :=
    let observed_events := events s ++
      [EExternalCall
         (view_callable view) (view_self view) (view_args view)] in
    match completion with
    | PurposeReturned result heap_after =>
        PurposeNormal
          {| stack := VResult result :: view_rest view;
             ip := S (ip s);
             exc := None;
             events := observed_events;
             oparg := oparg s;
             cached_function_version := cached_function_version s;
             pep523_hooked := pep523_hooked s;
             frame_stack_space := frame_stack_space s;
             recursion_remaining := recursion_remaining s |}
          heap_after
    | PurposeRaised error heap_after =>
        PurposeException
          {| stack := view_rest view;
             ip := ip s;
             exc := Some error;
             events := observed_events;
             oparg := oparg s;
             cached_function_version := cached_function_version s;
             pep523_hooked := pep523_hooked s;
             frame_stack_space := frame_stack_space s;
             recursion_remaining := recursion_remaining s |}
          heap_after
    end.

  Definition apply_purpose_periodic
      (pending : option exception) (outcome : PurposeOutcome)
      : PurposeOutcome :=
    match outcome with
    | PurposeNormal completed heap_after =>
        match pending with
        | Some error =>
            PurposeException (raise_periodic completed error) heap_after
        | None => PurposeNormal completed heap_after
        end
    | PurposeException failed heap_after =>
        PurposeException failed heap_after
    | PurposeDeoptimized state heap => PurposeDeoptimized state heap
    end.

  Definition generic_view
      (kind : PurposeKind) (input : PurposeState) : option call_view :=
    decode_call (purpose_machine_state input).

  Definition fast_view
      (kind : PurposeKind) (input : PurposeState) : option call_view :=
    match kind with
    | CallBuiltinClass => decode_call (purpose_machine_state input)
    | CallIsInstance =>
        decode_call (purpose_machine_state input)
    | CallListAppend =>
        physical_list_append_view (purpose_machine_state input)
    end.

  Definition malformed_purpose (input : PurposeState) : PurposeOutcome :=
    PurposeException
      (match raise_without_pop
        (purpose_machine_state input) EInternalInvariant with
       | Raised s => s
       | _ => purpose_machine_state input
       end)
      (purpose_heap input).

  Definition generic_purpose_call
      (kind : PurposeKind) (input : PurposeState) : PurposeOutcome :=
    match generic_view kind input with
    | Some view =>
        apply_purpose_periodic (purpose_periodic_exception input)
          (complete_purpose (purpose_machine_state input) view
            (purpose_generic_completion input))
    | None => malformed_purpose input
    end.

  Definition specialized_purpose_call
      (kind : PurposeKind) (input : PurposeState) : PurposeOutcome :=
    if guard_purpose kind input then
      match fast_view kind input with
      | Some view =>
          let completed :=
            complete_purpose (purpose_machine_state input) view
              (purpose_fast_completion input) in
          match kind with
          | CallBuiltinClass =>
              apply_purpose_periodic
                (purpose_periodic_exception input) completed
          | CallIsInstance | CallListAppend => completed
          end
      | None => malformed_purpose input
      end
    else PurposeDeoptimized
      (purpose_machine_state input) (purpose_heap input).

  Definition purpose_contract
      (kind : PurposeKind) (input : PurposeState) : Prop :=
    purpose_fast_completion input = purpose_generic_completion input /\
    match kind with
    | CallBuiltinClass => True
    | CallIsInstance | CallListAppend =>
        purpose_periodic_exception input = None
    end.

  Definition contextual_refinement
      (implementation specification : PurposeOutcome) : Prop :=
    implementation = specification.

  (** RQ2 model for the strictly wider 3.15 [CALL_LIST_APPEND] receiver
      guard.  [purpose_self_list_compatible] in the embedded source state
      continues to denote the original exact-list check, while this separate
      bit denotes the layout-compatible [PyList_Check] region.  Keeping both
      facts prevents a positive proof from silently identifying the original
      and relaxed predicates. *)
  Record ListAppendSubtypeState : Type := {
    list_append_purpose_input : PurposeState;
    list_append_receiver_compatible : bool;
  }.

  Definition guard_list_append_subtype
      (input : ListAppendSubtypeState) : bool :=
    let purpose := list_append_purpose_input input in
    let s := purpose_machine_state purpose in
    match physical_list_append_view s with
    | Some view =>
        match view_callable view, view_self view with
        | VOther callable_tag, VOther _ =>
            Nat.eqb callable_tag (purpose_callable_cache_tag purpose) &&
            (list_append_receiver_compatible input &&
             purpose_lock_acquired purpose)
        | _, _ => false
        end
    | None => false
    end.

  Definition list_append_subtype_fast_path_precondition
      (input : ListAppendSubtypeState) : Prop :=
    let purpose := list_append_purpose_input input in
    let s := purpose_machine_state purpose in
    exists view callable_tag self_tag,
      physical_list_append_view s = Some view /\
      view_callable view = VOther callable_tag /\
      view_self view = VOther self_tag /\
      Nat.eqb callable_tag (purpose_callable_cache_tag purpose) = true /\
      list_append_receiver_compatible input = true /\
      purpose_lock_acquired purpose = true /\
      oparg s = 1.

  Definition specialized_list_append_subtype
      (input : ListAppendSubtypeState) : PurposeOutcome :=
    let purpose := list_append_purpose_input input in
    if guard_list_append_subtype input then
      match physical_list_append_view (purpose_machine_state purpose) with
      | Some view =>
          complete_purpose (purpose_machine_state purpose) view
            (purpose_fast_completion purpose)
      | None => malformed_purpose purpose
      end
    else PurposeDeoptimized
      (purpose_machine_state purpose) (purpose_heap purpose).

  Definition list_append_subtype_contract
      (input : ListAppendSubtypeState) : Prop :=
    let purpose := list_append_purpose_input input in
    source_precondition CallListAppend purpose /\
    purpose_contract CallListAppend purpose.

  Theorem list_append_subtype_guard_sufficient :
    forall input,
      list_append_subtype_contract input ->
      guard_list_append_subtype input = true ->
      list_append_subtype_fast_path_precondition input.
  Proof.
    intros [purpose compatible] [Hsource Hcontract] Hguard.
    unfold guard_list_append_subtype in Hguard.
    simpl in Hguard.
    unfold list_append_subtype_fast_path_precondition.
    simpl.
    destruct (physical_list_append_view (purpose_machine_state purpose))
      as [view|] eqn:Hview; try discriminate.
    destruct (view_callable view) as
      [call_function|bound_function bound_receiver|call_argument| |
       call_result|callable_tag] eqn:Hcallable;
      try discriminate.
    destruct (view_self view) as
      [self_function|bound_function bound_receiver|self_argument| |
       self_result|self_tag] eqn:Hself;
      try discriminate.
    repeat rewrite andb_true_iff in Hguard.
    destruct Hguard as [Htag [Hcompatible Hlock]].
    exists view, callable_tag, self_tag.
    repeat split; assumption.
  Qed.

  Theorem list_append_subtype_refinement :
    forall input,
      list_append_subtype_contract input ->
      guard_list_append_subtype input = true ->
      contextual_refinement
        (specialized_list_append_subtype input)
        (generic_purpose_call CallListAppend
          (list_append_purpose_input input)).
  Proof.
    intros [purpose compatible] [Hsource [Hcompletion Hperiodic]] Hguard.
    simpl in Hsource, Hcompletion, Hperiodic.
    unfold contextual_refinement, specialized_list_append_subtype,
      generic_purpose_call, generic_view.
    simpl in Hguard |- *.
    rewrite Hguard.
    destruct (physical_list_append_view (purpose_machine_state purpose))
      as [view|] eqn:Hphysical.
    - pose proof
        (physical_list_append_matches_call
          (purpose_machine_state purpose) view Hsource Hphysical) as Hgeneric.
      rewrite Hgeneric, Hcompletion, Hperiodic.
      destruct (purpose_generic_completion purpose); reflexivity.
    - unfold guard_list_append_subtype in Hguard. simpl in Hguard.
      rewrite Hphysical in Hguard. discriminate.
  Qed.

  Definition deopt_purpose (input : PurposeState) : PurposeState := input.

  Theorem purpose_guard_sufficient :
    forall kind input,
      source_precondition kind input ->
      guard_purpose kind input = true ->
      purpose_fast_path_precondition kind input.
  Proof.
    intros kind input Hsource Hguard.
    destruct kind.
    - simpl in Hsource, Hguard |- *.
      destruct (decode_call (purpose_machine_state input)) as [view|]
        eqn:Hview; try discriminate.
      destruct (view_callable view) as
        [f|f receiver|argument| |result|tag] eqn:Hcallable;
        try discriminate.
      apply andb_true_iff in Hguard as [Htype Hvectorcall].
      exists view, tag. repeat split; assumption.
    - simpl in Hsource, Hguard |- *.
      destruct (decode_call (purpose_machine_state input))
        as [view|] eqn:Hview; try discriminate.
      destruct (view_callable view) as
        [f|f receiver|argument| |result|tag] eqn:Hcallable;
        try discriminate.
      apply andb_true_iff in Hguard as [Harity Htag].
      exists view, tag. repeat split; try assumption.
      now apply Nat.eqb_eq in Harity.
    - simpl in Hsource, Hguard |- *.
      destruct (physical_list_append_view (purpose_machine_state input))
        as [view|] eqn:Hview; try discriminate.
      destruct (view_callable view) as
        [f|f receiver|argument| |result|callable_tag] eqn:Hcallable;
        try discriminate.
      destruct (view_self view) as
        [f|f receiver|argument| |result|self_tag] eqn:Hself;
        try discriminate.
      repeat rewrite andb_true_iff in Hguard.
      destruct Hguard as [Htag [Hexact Hlock]].
      exists view, callable_tag, self_tag. repeat split; assumption.
  Qed.

  Theorem purpose_refinement :
    forall kind input,
      source_precondition kind input ->
      purpose_contract kind input ->
      guard_purpose kind input = true ->
      contextual_refinement
        (specialized_purpose_call kind input)
        (generic_purpose_call kind input).
  Proof.
    intros kind input Hsource [Hcompletion Hperiodic] Hguard.
    destruct kind.
    - unfold specialized_purpose_call, generic_purpose_call,
        fast_view, generic_view.
      rewrite Hguard.
      destruct (decode_call (purpose_machine_state input)); simpl.
      + rewrite Hcompletion. reflexivity.
      + reflexivity.
    - unfold specialized_purpose_call, generic_purpose_call,
        fast_view, generic_view.
      rewrite Hguard.
      destruct (decode_call (purpose_machine_state input))
        as [view|] eqn:Hview.
      + rewrite Hcompletion, Hperiodic.
        destruct (purpose_generic_completion input); reflexivity.
      + unfold guard_purpose in Hguard. simpl in Hguard.
        rewrite Hview in Hguard. discriminate.
    - unfold specialized_purpose_call, generic_purpose_call,
        fast_view, generic_view.
      rewrite Hguard.
      destruct (physical_list_append_view (purpose_machine_state input))
        as [view|] eqn:Hphysical.
      + pose proof
          (physical_list_append_matches_call
            (purpose_machine_state input) view Hsource Hphysical) as Hgeneric.
        rewrite Hgeneric, Hcompletion, Hperiodic.
        destruct (purpose_generic_completion input); reflexivity.
      + unfold guard_purpose in Hguard. simpl in Hguard.
        rewrite Hphysical in Hguard. discriminate.
  Qed.

  Theorem purpose_deopt_preservation :
    forall kind input,
      guard_purpose kind input = false ->
      contextual_refinement
        (generic_purpose_call kind (deopt_purpose input))
        (generic_purpose_call kind input).
  Proof. reflexivity. Qed.

  Definition dispatch_purpose
      (kind : PurposeKind) (input : PurposeState) : PurposeOutcome :=
    if guard_purpose kind input
    then specialized_purpose_call kind input
    else generic_purpose_call kind (deopt_purpose input).

  Theorem dispatch_purpose_matches_generic :
    forall kind input,
      source_precondition kind input ->
      purpose_contract kind input ->
      dispatch_purpose kind input = generic_purpose_call kind input.
  Proof.
    intros kind input Hsource Hcontract.
    unfold dispatch_purpose.
    destruct (guard_purpose kind input) eqn:Hguard.
    - apply purpose_refinement; assumption.
    - reflexivity.
  Qed.

  (** A missing periodic quiescence premise is a verification-failure region,
      not a CPython bug classification. *)
  Definition periodic_counterexample_state : State :=
    {| stack := [VArgument 2; VArgument 1; VNull; VOther 9];
       ip := 0;
       exc := None;
       events := [];
       oparg := 2;
       cached_function_version := 0;
       pep523_hooked := false;
       frame_stack_space := true;
       recursion_remaining := 2 |}.

  Definition periodic_counterexample : PurposeState :=
    {| purpose_machine_state := periodic_counterexample_state;
       purpose_callable_cache_tag := 9;
       purpose_callable_is_type := false;
       purpose_type_vectorcall := false;
       purpose_type_immutable := false;
       purpose_self_list_compatible := false;
       purpose_lock_acquired := true;
       purpose_heap := [];
       purpose_generic_completion := PurposeReturned 1 [];
       purpose_fast_completion := PurposeReturned 1 [];
       purpose_periodic_exception := Some ETypeError |}.

  Theorem isinstance_without_periodic_quiescence_is_refuted :
    source_precondition CallIsInstance periodic_counterexample /\
    guard_purpose CallIsInstance periodic_counterexample = true /\
    ~ contextual_refinement
        (specialized_purpose_call CallIsInstance periodic_counterexample)
        (generic_purpose_call CallIsInstance periodic_counterexample).
  Proof.
    split.
    - simpl. eexists. split; reflexivity.
    - split.
      + reflexivity.
      + simpl. intros H. discriminate H.
  Qed.

  Definition list_append_periodic_counterexample_state : State :=
    {| stack := [VArgument 1; VOther 4; VOther 9];
       ip := 0;
       exc := None;
       events := [];
       oparg := 1;
       cached_function_version := 0;
       pep523_hooked := false;
       frame_stack_space := true;
       recursion_remaining := 2 |}.

  Definition list_append_periodic_counterexample : PurposeState :=
    {| purpose_machine_state := list_append_periodic_counterexample_state;
       purpose_callable_cache_tag := 9;
       purpose_callable_is_type := false;
       purpose_type_vectorcall := false;
       purpose_type_immutable := false;
       purpose_self_list_compatible := true;
       purpose_lock_acquired := true;
       purpose_heap := [];
       purpose_generic_completion := PurposeReturned 0 [1];
       purpose_fast_completion := PurposeReturned 0 [1];
       purpose_periodic_exception := Some ETypeError |}.

  Theorem list_append_without_periodic_quiescence_is_refuted :
    source_precondition CallListAppend list_append_periodic_counterexample /\
    guard_purpose CallListAppend list_append_periodic_counterexample = true /\
    ~ contextual_refinement
        (specialized_purpose_call
          CallListAppend list_append_periodic_counterexample)
        (generic_purpose_call
          CallListAppend list_append_periodic_counterexample).
  Proof. repeat split; simpl; intros H; discriminate H. Qed.
End CPythonCallPurpose.

Print Assumptions CPythonCallPurpose.purpose_guard_sufficient.
Print Assumptions CPythonCallPurpose.purpose_refinement.
Print Assumptions CPythonCallPurpose.list_append_subtype_guard_sufficient.
Print Assumptions CPythonCallPurpose.list_append_subtype_refinement.
Print Assumptions CPythonCallPurpose.purpose_deopt_preservation.
Print Assumptions CPythonCallPurpose.dispatch_purpose_matches_generic.
Print Assumptions
  CPythonCallPurpose.isinstance_without_periodic_quiescence_is_refuted.
Print Assumptions
  CPythonCallPurpose.list_append_without_periodic_quiescence_is_refuted.
