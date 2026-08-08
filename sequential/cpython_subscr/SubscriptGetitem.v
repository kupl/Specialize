From Stdlib Require Import List Bool Arith.

Import ListNotations.

(** Hybrid logical model for CPython 3.15.0b4's
    [BINARY_OP_SUBSCR_GETITEM].  Unlike the direct subscript uops, this
    specialization reads a Python function from the current heap type's
    specialization cache and transfers control to a newly pushed frame.

    The model keeps reference counting, allocation failure, free-threaded
    execution, tracing/profiling, Tier 2/JIT, signals, and the concrete frame
    representation outside its profile.  The observable function call is the
    imaginary specification for [_PyFrame_PushUnchecked] followed by
    [_PUSH_FRAME]. *)
Module CPythonSubscriptGetitem.
  Record py_function : Type := {
    function_id : nat;
    function_version : nat;
    function_arity : nat;
    function_result : nat;
  }.

  (** This is a snapshot of the fields that the generic lookup and the
      specialized opcode observe.  The cache belongs to the current type; it
      is not an inline bytecode cache. *)
  Record heap_type_snapshot : Type := {
    heap_type_id : nat;
    heap_type_is_heap : bool;
    heap_lookup_getitem : option py_function;
    heap_cached_getitem : option py_function;
    heap_cached_getitem_version : nat;
  }.

  Record object : Type := {
    object_id : nat;
    object_type : heap_type_snapshot;
  }.

  Inductive value : Type :=
  | VObject (payload : object)
  | VIndex (payload : nat)
  | VResult (payload : nat)
  | VOther (tag : nat).

  Inductive exception : Type :=
  | ETypeError
  | EStackUnderflow
  | EInternalInvariant.

  Inductive event : Type :=
  | EGetitemCall (function object : nat) (subscript : value)
  | EPep523Hook (function object : nat) (subscript : value).

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    events : list event;
    pep523_hooked : bool;
    frame_stack_space : bool;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition finish_call
      (s : State) (rest : list value) (container : object)
      (subscript : value) (getitem : py_function) : Outcome :=
    Normal
      {| stack := VResult (function_result getitem) :: rest;
         ip := S (ip s);
         exc := None;
         events := events s ++
           [EGetitemCall
              (function_id getitem) (object_id container) subscript];
         pep523_hooked := pep523_hooked s;
         frame_stack_space := frame_stack_space s |}.

  Definition raise_without_pop (s : State) (error : exception) : Outcome :=
    Raised
      {| stack := stack s;
         ip := ip s;
         exc := Some error;
         events := events s;
         pep523_hooked := pep523_hooked s;
         frame_stack_space := frame_stack_space s |}.

  Definition finish_hooked_call
      (s : State) (rest : list value) (container : object)
      (subscript : value) (getitem : py_function) : Outcome :=
    Normal
      {| stack := VResult (function_result getitem) :: rest;
         ip := S (ip s);
         exc := None;
         events := events s ++
           [EPep523Hook
              (function_id getitem) (object_id container) subscript;
            EGetitemCall
              (function_id getitem) (object_id container) subscript];
         pep523_hooked := pep523_hooked s;
         frame_stack_space := frame_stack_space s |}.

  (** [PyObject_GetItem] eventually selects the current type's
      [__getitem__] descriptor.  The supported installation case is an exact
      Python function with two positional parameters. *)
  Definition generic_binary_subscr_getitem (s : State) : Outcome :=
    match stack s with
    | subscript :: VObject container :: rest =>
        match heap_lookup_getitem (object_type container) with
        | Some getitem =>
            if Nat.eqb (function_arity getitem) 2 then
              if pep523_hooked s
              then finish_hooked_call s rest container subscript getitem
              else finish_call s rest container subscript getitem
            else raise_without_pop s ETypeError
        | None => raise_without_pop s ETypeError
        end
    | _ :: _ :: _ => raise_without_pop s ETypeError
    | _ => raise_without_pop s EStackUnderflow
    end.

  (** Source order is retained: PEP 523, heap-type identity, cached pointer,
      function version, and frame stack space.  [co_argcount == 2] is an
      assertion justified by cache construction rather than a runtime exit. *)
  Definition guard_getitem (s : State) : bool :=
    match stack s with
    | _ :: VObject container :: _ =>
        negb (pep523_hooked s) &&
        (heap_type_is_heap (object_type container) &&
         match heap_cached_getitem (object_type container) with
         | Some getitem =>
             Nat.eqb
               (function_version getitem)
               (heap_cached_getitem_version (object_type container)) &&
             frame_stack_space s
         | None => false
         end)
    | _ => false
    end.

  Definition fast_path_precondition (s : State) : Prop :=
    exists subscript container rest getitem,
      stack s = subscript :: VObject container :: rest /\
      pep523_hooked s = false /\
      heap_type_is_heap (object_type container) = true /\
      heap_cached_getitem (object_type container) = Some getitem /\
      Nat.eqb
        (function_version getitem)
        (heap_cached_getitem_version (object_type container)) = true /\
      frame_stack_space s = true.

  (** This is the semantic form of the specialization-cache contract.  It is
      established initially by [_PyType_LookupRefAndVersion] plus
      [_PyType_CacheGetItemForSpecialization], and must be preserved by type
      and function invalidation. *)
  Definition getitem_cache_invariant (type : heap_type_snapshot) : Prop :=
    forall getitem,
      heap_cached_getitem type = Some getitem ->
      Nat.eqb
        (function_version getitem)
        (heap_cached_getitem_version type) = true ->
      heap_lookup_getitem type = Some getitem /\
      function_arity getitem = 2.

  Definition getitem_cache_sound (s : State) : Prop :=
    forall subscript container rest getitem,
      stack s = subscript :: VObject container :: rest ->
      heap_cached_getitem (object_type container) = Some getitem ->
      Nat.eqb
        (function_version getitem)
        (heap_cached_getitem_version (object_type container)) = true ->
      heap_lookup_getitem (object_type container) = Some getitem /\
      function_arity getitem = 2.

  (** Imaginary specification for frame initialization and execution. *)
  Definition trusted_getitem_frame_fast
      (s : State) (rest : list value) (container : object)
      (subscript : value) (getitem : py_function) : Outcome :=
    finish_call s rest container subscript getitem.

  Definition deopt (s : State) : State := s.

  Definition specialized_getitem (s : State) : Outcome :=
    if guard_getitem s then
      match stack s with
      | subscript :: VObject container :: rest =>
          match heap_cached_getitem (object_type container) with
          | Some getitem =>
              trusted_getitem_frame_fast
                s rest container subscript getitem
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem getitem_guard_sufficient :
    forall s,
      guard_getitem s = true ->
      fast_path_precondition s.
  Proof.
    intros s Hguard.
    destruct s as [stk pc pending trace pep space].
    destruct stk as [|subscript stk]; try discriminate.
    destruct stk as [|container rest]; try discriminate.
    destruct container as [container|index|result|tag]; try discriminate.
    cbn in Hguard.
    apply andb_true_iff in Hguard as [Hpep Htype_cache].
    apply negb_true_iff in Hpep.
    apply andb_true_iff in Htype_cache as [Hheap Hcache].
    destruct (heap_cached_getitem (object_type container)) as [getitem|]
      eqn:Hcached; try discriminate.
    apply andb_true_iff in Hcache as [Hversion Hspace].
    exists subscript, container, rest, getitem.
    repeat split; assumption || reflexivity.
  Qed.

  Theorem getitem_refinement :
    forall s,
      getitem_cache_sound s ->
      guard_getitem s = true ->
      contextual_refinement
        (specialized_getitem s)
        (generic_binary_subscr_getitem s).
  Proof.
    intros s Hsound Hguard.
    destruct (getitem_guard_sufficient s Hguard)
      as (subscript & container & rest & getitem & Hstack & Hpep & Hheap &
          Hcached & Hversion & Hspace).
    pose proof
      (Hsound subscript container rest getitem
        Hstack Hcached Hversion) as [Hlookup Harity].
    unfold contextual_refinement, specialized_getitem.
    rewrite Hguard, Hstack, Hcached.
    unfold generic_binary_subscr_getitem.
    rewrite Hstack, Hlookup.
    rewrite Harity, Hpep. reflexivity.
  Qed.

  Theorem getitem_deopt_preservation :
    forall s,
      guard_getitem s = false ->
      contextual_refinement
        (generic_binary_subscr_getitem (deopt s))
        (generic_binary_subscr_getitem s).
  Proof. reflexivity. Qed.

  Definition dispatch_getitem (s : State) : Outcome :=
    match specialized_getitem s with
    | Deoptimized s' => generic_binary_subscr_getitem s'
    | out => out
    end.

  Theorem dispatch_getitem_matches_generic :
    forall s,
      getitem_cache_sound s ->
      dispatch_getitem s = generic_binary_subscr_getitem s.
  Proof.
    intros s Hsound.
    destruct (guard_getitem s) eqn:Hguard.
    - unfold dispatch_getitem.
      pose proof (getitem_refinement s Hsound Hguard) as Hrefinement.
      unfold contextual_refinement in Hrefinement.
      rewrite Hrefinement.
      unfold generic_binary_subscr_getitem.
      destruct (stack s) as [|subscript stk]; try reflexivity.
      destruct stk as [|container rest]; try reflexivity.
      destruct container as [object|index|result|tag]; try reflexivity.
      destruct (heap_lookup_getitem (object_type object)); try reflexivity.
      destruct (Nat.eqb (function_arity p) 2); try reflexivity.
      destruct (pep523_hooked s); reflexivity.
    - unfold dispatch_getitem, specialized_getitem.
      rewrite Hguard. reflexivity.
  Qed.

  (** Typed image of the successful source construction path. *)
  Record GetitemCacheConstruction : Type := {
    captured_type_id : nat;
    captured_type_version : nat;
    captured_descriptor : py_function;
    captured_type_version_nonzero : captured_type_version <> 0;
    captured_descriptor_exact_function : bool;
    captured_descriptor_exact_function_valid :
      captured_descriptor_exact_function = true;
    captured_simple_function : bool;
    captured_simple_function_valid : captured_simple_function = true;
    captured_specialization_enabled : bool;
    captured_specialization_enabled_valid :
      captured_specialization_enabled = true;
    captured_descriptor_arity : function_arity captured_descriptor = 2;
    captured_descriptor_version_valid :
      function_version captured_descriptor <> 0;
  }.

  Definition install_getitem_type
      (construction : GetitemCacheConstruction) : heap_type_snapshot :=
    {| heap_type_id := captured_type_id construction;
       heap_type_is_heap := true;
       heap_lookup_getitem := Some (captured_descriptor construction);
       heap_cached_getitem := Some (captured_descriptor construction);
       heap_cached_getitem_version :=
         function_version (captured_descriptor construction) |}.

  Theorem installed_getitem_cache_invariant :
    forall construction,
      getitem_cache_invariant (install_getitem_type construction).
  Proof.
    intros construction getitem Hcached Hversion.
    cbn in Hcached. inversion Hcached; subst.
    split; cbn; auto using captured_descriptor_arity.
  Qed.

  (** CPython may execute the already-specialized opcode on any *reachable*
      heap type, not merely the type that first installed it.  The explicit
      world predicate avoids the unsound and generally uninhabited statement
      that every syntactically constructible Rocq record is a valid runtime
      type. *)
  Record RuntimeWorld : Type := {
    reachable_type : heap_type_snapshot -> Prop;
  }.

  Definition runtime_getitem_cache_contract
      (world : RuntimeWorld) : Prop :=
    forall type,
      reachable_type world type ->
      getitem_cache_invariant type.

  Record CertifiedInput : Type := {
    input_world : RuntimeWorld;
    input_state : State;
    input_container_type_reachable :
      forall subscript container rest,
        stack input_state = subscript :: VObject container :: rest ->
        reachable_type input_world (object_type container);
    input_cache_contract : runtime_getitem_cache_contract input_world;
  }.

  Theorem input_cache_sound :
    forall input,
      getitem_cache_sound (input_state input).
  Proof.
    intros [world s Hreachable Hcontract]
      subscript container rest getitem Hstack Hcached Hversion.
    pose proof
      (Hcontract (object_type container)
        (Hreachable subscript container rest Hstack)) as Hinvariant.
    apply (Hinvariant getitem Hcached Hversion).
  Qed.

  (** A concrete proof that function-version and frame guards alone do not
      establish refinement: the cached function may have the right version
      while not being the function selected by generic lookup. *)
  Definition generic_function : py_function :=
    {| function_id := 1; function_version := 7;
       function_arity := 2; function_result := 10 |}.

  Definition unrelated_cached_function : py_function :=
    {| function_id := 2; function_version := 7;
       function_arity := 2; function_result := 20 |}.

  Definition provenance_counterexample_type : heap_type_snapshot :=
    {| heap_type_id := 3;
       heap_type_is_heap := true;
       heap_lookup_getitem := Some generic_function;
       heap_cached_getitem := Some unrelated_cached_function;
       heap_cached_getitem_version := 7 |}.

  Definition provenance_counterexample : State :=
    {| stack :=
         [VIndex 4;
          VObject
            {| object_id := 5;
               object_type := provenance_counterexample_type |}];
       ip := 6;
       exc := None;
       events := [];
       pep523_hooked := false;
       frame_stack_space := true |}.

  Theorem runtime_guards_accept_without_provenance :
    guard_getitem provenance_counterexample = true.
  Proof. reflexivity. Qed.

  Theorem runtime_guards_alone_are_unsound :
    ~ contextual_refinement
        (specialized_getitem provenance_counterexample)
        (generic_binary_subscr_getitem provenance_counterexample).
  Proof. intros H; discriminate H. Qed.
End CPythonSubscriptGetitem.

Print Assumptions CPythonSubscriptGetitem.getitem_guard_sufficient.
Print Assumptions CPythonSubscriptGetitem.getitem_refinement.
Print Assumptions CPythonSubscriptGetitem.getitem_deopt_preservation.
Print Assumptions CPythonSubscriptGetitem.installed_getitem_cache_invariant.
Print Assumptions CPythonSubscriptGetitem.runtime_guards_alone_are_unsound.
