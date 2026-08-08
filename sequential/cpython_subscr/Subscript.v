From Stdlib Require Import List Bool ZArith.

Import ListNotations.
Open Scope Z_scope.

(** Shared logical semantics for CPython 3.15.0b4's direct
    [BINARY_OP_SUBSCR_*] specializations.  The generic operation retains
    subclass and helper behavior; exact/direct fast paths are selected only
    by the extracted guards.  Reference counting, allocation failure,
    free-threaded retries, tracing, Tier 2/JIT, and signals remain outside the
    current profile. *)
Module CPythonSubscript.
  Inductive subscript_kind : Type :=
  | KListInt
  | KTupleInt
  | KStrInt
  | KUstrInt
  | KDict
  | KListSlice
  | KListNonnegativeInt
  | KUnicodeInt
  | KExactDict.

  Inductive exception : Type :=
  | ETypeError
  | EIndexError
  | EKeyError
  | EHelperError
  | EStackUnderflow
  | EInternalInvariant.

  Inductive event : Type :=
  | EDictMissing
  | ECustomLookup
  | ESliceHelper.

  (** The boolean on sequence values is exact-type identity.  The boolean on
      dictionaries states that [tp_as_mapping->mp_subscript] is precisely
      [_PyDict_Subscript], which intentionally permits compatible subclasses. *)
  Inductive value : Type :=
  | VInt (payload : Z) (exact : bool)
  | VList (items : list value) (exact : bool)
  | VTuple (items : list value) (exact : bool)
  | VString (codepoints : list nat) (exact : bool)
  | VDict (dict_id : nat) (native_subscript : bool)
  | VSlice (slice_id : nat)
  | VOther (tag : nat).

  Inductive helper_result : Type :=
  | HelperValue (result : value) (trace : list event)
  | HelperException (error : exception) (trace : list event).

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    events : list event;
    dict_subscript_result : nat -> value -> helper_result;
    list_slice_result : list value -> nat -> helper_result;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition finish
      (s : State) (rest : list value) (result : value) (trace : list event)
      : Outcome :=
    Normal
      {| stack := result :: rest;
         ip := S (ip s);
         exc := None;
         events := events s ++ trace;
         dict_subscript_result := dict_subscript_result s;
         list_slice_result := list_slice_result s |}.

  Definition raise_without_pop
      (s : State) (error : exception) (trace : list event) : Outcome :=
    Raised
      {| stack := stack s;
         ip := ip s;
         exc := Some error;
         events := events s ++ trace;
         dict_subscript_result := dict_subscript_result s;
         list_slice_result := list_slice_result s |}.

  Definition apply_helper
      (s : State) (rest : list value) (result : helper_result) : Outcome :=
    match result with
    | HelperValue value trace => finish s rest value trace
    | HelperException error trace => raise_without_pop s error trace
    end.

  Definition compact_limit : Z := 2 ^ 30.

  Definition is_compact_payload (z : Z) : bool :=
    Z.ltb (- compact_limit) z && Z.ltb z compact_limit.

  Definition adjusted_index (length : nat) (index : Z) : Z :=
    if Z.ltb index 0 then index + Z.of_nat length else index.

  Definition sequence_lookup (items : list value) (index : Z)
      : option value :=
    let adjusted := adjusted_index (List.length items) index in
    if Z.ltb adjusted 0 then None else nth_error items (Z.to_nat adjusted).

  Definition all_ascii (codepoints : list nat) : bool :=
    forallb (fun codepoint => Nat.ltb codepoint 128) codepoints.

  Definition singleton_character (codepoint : nat) : value :=
    VString [codepoint] true.

  Definition generic_subscript_result
      (s : State) (container subscript : value) : helper_result :=
    match container, subscript with
    | VList _ false, _ =>
        HelperValue (VOther 999) [ECustomLookup]
    | VList items true, VInt index _ =>
        match sequence_lookup items index with
        | Some result => HelperValue result []
        | None => HelperException EIndexError []
        end
    | VList items true, VSlice slice_id =>
        list_slice_result s items slice_id
    | VTuple _ false, _ =>
        HelperValue (VOther 999) [ECustomLookup]
    | VTuple items true, VInt index _ =>
        match sequence_lookup items index with
        | Some result => HelperValue result []
        | None => HelperException EIndexError []
        end
    | VString _ false, _ =>
        HelperValue (VOther 999) [ECustomLookup]
    | VString codepoints true, VInt index _ =>
        match sequence_lookup
          (map singleton_character codepoints) index with
        | Some result => HelperValue result []
        | None => HelperException EIndexError []
        end
    | VDict _ false, _ =>
        HelperValue (VOther 999) [ECustomLookup]
    | VDict dict_id true, _ => dict_subscript_result s dict_id subscript
    | _, _ => HelperException ETypeError []
    end.

  Definition generic_binary_subscr (s : State) : Outcome :=
    match stack s with
    | subscript :: container :: rest =>
        apply_helper s rest (generic_subscript_result s container subscript)
    | _ => raise_without_pop s EStackUnderflow []
    end.

  (** [Some result] means that every runtime guard in the selected macro
      succeeds and records the direct uop's abstract result.  Dict and slice
      helpers retain both successful and Python-exception outcomes. *)
  Definition fast_subscript_result
      (kind : subscript_kind) (s : State)
      (container subscript : value) : option helper_result :=
    match kind, container, subscript with
    | KListInt, VList items true, VInt index true =>
        if is_compact_payload index then
          match sequence_lookup items index with
          | Some result => Some (HelperValue result [])
          | None => None
          end
        else None
    | KTupleInt, VTuple items true, VInt index true =>
        if is_compact_payload index && negb (Z.ltb index 0) then
          match sequence_lookup items index with
          | Some result => Some (HelperValue result [])
          | None => None
          end
        else None
    | KStrInt, VString codepoints true, VInt index true =>
        if is_compact_payload index &&
             (negb (Z.ltb index 0) && all_ascii codepoints) then
          match sequence_lookup (map singleton_character codepoints) index with
          | Some result => Some (HelperValue result [])
          | None => None
          end
        else None
    | KUstrInt, VString codepoints true, VInt index true =>
        if is_compact_payload index && negb (Z.ltb index 0) then
          match nth_error codepoints (Z.to_nat index) with
          | Some codepoint =>
              if Nat.leb codepoint 127
              then Some (HelperValue (singleton_character codepoint) [])
              else None
          | None => None
          end
        else None
    | KDict, VDict dict_id true, _ =>
        Some (dict_subscript_result s dict_id subscript)
    | KListSlice, VList items true, VSlice slice_id =>
        Some (list_slice_result s items slice_id)
    | KListNonnegativeInt, VList items true, VInt index true =>
        if is_compact_payload index && negb (Z.ltb index 0) then
          match sequence_lookup items index with
          | Some result => Some (HelperValue result [])
          | None => None
          end
        else None
    | KUnicodeInt, VString codepoints true, VInt index true =>
        if is_compact_payload index && negb (Z.ltb index 0) then
          match nth_error codepoints (Z.to_nat index) with
          | Some codepoint =>
              if Nat.leb codepoint 127
              then Some (HelperValue (singleton_character codepoint) [])
              else None
          | None => None
          end
        else None
    | KExactDict, VDict dict_id true, _ =>
        Some (dict_subscript_result s dict_id subscript)
    | _, _, _ => None
    end.

  Definition guard_subscript (kind : subscript_kind) (s : State) : bool :=
    match stack s with
    | subscript :: container :: _ =>
        match fast_subscript_result kind s container subscript with
        | Some _ => true
        | None => false
        end
    | _ => false
    end.

  Definition fast_path_precondition
      (kind : subscript_kind) (s : State) : Prop :=
    exists subscript container rest result,
      stack s = subscript :: container :: rest /\
      fast_subscript_result kind s container subscript = Some result.

  Lemma ustr_lookup_agrees :
    forall codepoints index codepoint,
      Z.ltb index 0 = false ->
      nth_error codepoints (Z.to_nat index) = Some codepoint ->
      sequence_lookup (map singleton_character codepoints) index =
        Some (singleton_character codepoint).
  Proof.
    intros codepoints index codepoint Hnonnegative Hlookup.
    unfold sequence_lookup, adjusted_index.
    rewrite Hnonnegative, Hnonnegative.
    rewrite nth_error_map, Hlookup. reflexivity.
  Qed.

  Lemma fast_subscript_result_agrees :
    forall kind s container subscript result,
      fast_subscript_result kind s container subscript = Some result ->
      generic_subscript_result s container subscript = result.
  Proof.
    intros kind s container subscript result Hfast.
    destruct kind.
    - destruct container as [z exact|items exact|items exact|codes exact|
        dict_id native|slice_id|tag].
      all: (cbn in Hfast; try discriminate).
      destruct exact.
      all: (cbn in Hfast; try discriminate).
      destruct subscript as [index index_exact|subitems subexact|
        subitems subexact|subcodes subexact|subdict subnative|subslice|subtag].
      all: (cbn in Hfast; try discriminate).
      destruct index_exact.
      all: (cbn in Hfast; try discriminate).
      destruct (is_compact_payload index).
      all: (cbn in Hfast; try discriminate).
      destruct (sequence_lookup items index) eqn:Hlookup;
        cbn in Hfast.
      all: try discriminate.
      inversion Hfast; subst.
      unfold generic_subscript_result; rewrite Hlookup; reflexivity.
    - destruct container as [z exact|items exact|items exact|codes exact|
        dict_id native|slice_id|tag].
      all: (cbn in Hfast; try discriminate).
      destruct exact.
      all: (cbn in Hfast; try discriminate).
      destruct subscript as [index index_exact|subitems subexact|
        subitems subexact|subcodes subexact|subdict subnative|subslice|subtag].
      all: (cbn in Hfast; try discriminate).
      destruct index_exact.
      all: (cbn in Hfast; try discriminate).
      destruct (is_compact_payload index && negb (index <? 0)) eqn:Hguard.
      all: (cbn in Hfast; try discriminate).
      destruct (sequence_lookup items index) eqn:Hlookup;
        cbn in Hfast.
      all: try discriminate.
      inversion Hfast; subst.
      unfold generic_subscript_result; rewrite Hlookup; reflexivity.
    - destruct container as [z exact|items exact|items exact|codes exact|
        dict_id native|slice_id|tag].
      all: (cbn in Hfast; try discriminate).
      destruct exact.
      all: (cbn in Hfast; try discriminate).
      destruct subscript as [index index_exact|subitems subexact|
        subitems subexact|subcodes subexact|subdict subnative|subslice|subtag].
      all: (cbn in Hfast; try discriminate).
      destruct index_exact.
      all: (cbn in Hfast; try discriminate).
      destruct
        (is_compact_payload index &&
          (negb (index <? 0) && all_ascii codes)) eqn:Hguard.
      all: (cbn in Hfast; try discriminate).
      destruct (sequence_lookup (map singleton_character codes) index)
        eqn:Hlookup; cbn in Hfast.
      all: try discriminate.
      inversion Hfast; subst.
      unfold generic_subscript_result; rewrite Hlookup; reflexivity.
    - destruct container as [z exact|items exact|items exact|codes exact|
        dict_id native|slice_id|tag].
      all: (cbn in Hfast; try discriminate).
      destruct exact.
      all: (cbn in Hfast; try discriminate).
      destruct subscript as [index index_exact|subitems subexact|
        subitems subexact|subcodes subexact|subdict subnative|subslice|subtag].
      all: (cbn in Hfast; try discriminate).
      destruct index_exact.
      all: (cbn in Hfast; try discriminate).
      destruct (is_compact_payload index && negb (index <? 0)) eqn:Hguard.
      all: (cbn in Hfast; try discriminate).
      apply andb_true_iff in Hguard as [_ Hnonnegative].
      apply negb_true_iff in Hnonnegative.
      destruct (nth_error codes (Z.to_nat index)) as [codepoint|]
        eqn:Hlookup; cbn in Hfast.
      all: try discriminate.
      destruct (codepoint <=? 127)%nat eqn:Hascii; cbn in Hfast.
      all: try discriminate.
      inversion Hfast; subst.
      unfold generic_subscript_result.
      rewrite (ustr_lookup_agrees codes index codepoint Hnonnegative Hlookup).
      reflexivity.
    - destruct container as [z exact|items exact|items exact|codes exact|
        dict_id native|slice_id|tag].
      all: (cbn in Hfast; try discriminate).
      destruct native.
      all: (cbn in Hfast; try discriminate).
      inversion Hfast; reflexivity.
    - destruct container as [z exact|items exact|items exact|codes exact|
        dict_id native|slice_id|tag].
      all: (cbn in Hfast; try discriminate).
      destruct exact.
      all: (cbn in Hfast; try discriminate).
      destruct subscript as [index index_exact|subitems subexact|
        subitems subexact|subcodes subexact|subdict subnative|subslice|subtag].
      all: (cbn in Hfast; try discriminate).
      inversion Hfast; reflexivity.
    - destruct container as [z exact|items exact|items exact|codes exact|
        dict_id native|slice_id|tag].
      all: (cbn in Hfast; try discriminate).
      destruct exact.
      all: (cbn in Hfast; try discriminate).
      destruct subscript as [index index_exact|subitems subexact|
        subitems subexact|subcodes subexact|subdict subnative|subslice|subtag].
      all: (cbn in Hfast; try discriminate).
      destruct index_exact.
      all: (cbn in Hfast; try discriminate).
      destruct (is_compact_payload index && negb (index <? 0)) eqn:Hguard.
      all: (cbn in Hfast; try discriminate).
      destruct (sequence_lookup items index) eqn:Hlookup;
        cbn in Hfast.
      all: try discriminate.
      inversion Hfast; subst.
      unfold generic_subscript_result; rewrite Hlookup; reflexivity.
    - destruct container as [z exact|items exact|items exact|codes exact|
        dict_id native|slice_id|tag].
      all: (cbn in Hfast; try discriminate).
      destruct exact.
      all: (cbn in Hfast; try discriminate).
      destruct subscript as [index index_exact|subitems subexact|
        subitems subexact|subcodes subexact|subdict subnative|subslice|subtag].
      all: (cbn in Hfast; try discriminate).
      destruct index_exact.
      all: (cbn in Hfast; try discriminate).
      destruct (is_compact_payload index && negb (index <? 0)) eqn:Hguard.
      all: (cbn in Hfast; try discriminate).
      apply andb_true_iff in Hguard as [_ Hnonnegative].
      apply negb_true_iff in Hnonnegative.
      destruct (nth_error codes (Z.to_nat index)) as [codepoint|]
        eqn:Hlookup; cbn in Hfast.
      all: try discriminate.
      destruct (codepoint <=? 127)%nat eqn:Hascii; cbn in Hfast.
      all: try discriminate.
      inversion Hfast; subst.
      unfold generic_subscript_result.
      rewrite (ustr_lookup_agrees codes index codepoint Hnonnegative Hlookup).
      reflexivity.
    - destruct container as [z exact|items exact|items exact|codes exact|
        dict_id native|slice_id|tag].
      all: (cbn in Hfast; try discriminate).
      destruct native.
      all: (cbn in Hfast; try discriminate).
      inversion Hfast; reflexivity.
  Qed.

  Definition deopt (s : State) : State := s.

  Definition specialized_subscript
      (kind : subscript_kind) (s : State) : Outcome :=
    if guard_subscript kind s then
      match stack s with
      | subscript :: container :: rest =>
          match fast_subscript_result kind s container subscript with
          | Some result => apply_helper s rest result
          | None => raise_without_pop s EInternalInvariant []
          end
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  (** The direct integer-index helpers only read the inherited [PyLong]
      payload after checking compactness.  CPython's generic list/tuple/string
      indexing likewise consumes an int subclass's inherited payload rather
      than dispatching its overridden [__index__].  This state transformer is
      therefore the semantic candidate for deleting exactness while retaining
      the compact-payload guard. *)
  Definition relax_top_int_exactness (s : State) : State :=
    match stack s with
    | VInt payload _ :: rest =>
        {| stack := VInt payload true :: rest;
           ip := ip s; exc := exc s; events := events s;
           dict_subscript_result := dict_subscript_result s;
           list_slice_result := list_slice_result s |}
    | _ => s
    end.

  Definition relaxed_index_exactness_guard
      (kind : subscript_kind) (s : State) : bool :=
    guard_subscript kind (relax_top_int_exactness s).

  Definition relaxed_index_exactness_specialized
      (kind : subscript_kind) (s : State) : Outcome :=
    specialized_subscript kind (relax_top_int_exactness s).

  Definition relaxed_index_exactness_supported
      (kind : subscript_kind) : bool :=
    match kind with
    | KListInt | KTupleInt | KStrInt | KUstrInt
    | KListNonnegativeInt | KUnicodeInt => true
    | _ => false
    end.

  Lemma relax_top_int_exactness_VInt :
    forall payload exact rest pc pending trace dict_result slice_result,
      relax_top_int_exactness
        {| stack := VInt payload exact :: rest;
           ip := pc; exc := pending; events := trace;
           dict_subscript_result := dict_result;
           list_slice_result := slice_result |} =
        {| stack := VInt payload true :: rest;
           ip := pc; exc := pending; events := trace;
           dict_subscript_result := dict_result;
           list_slice_result := slice_result |}.
  Proof. reflexivity. Qed.

  Lemma generic_relax_top_int_exactness :
    forall kind s,
      relaxed_index_exactness_supported kind = true ->
      relaxed_index_exactness_guard kind s = true ->
      generic_binary_subscr (relax_top_int_exactness s) =
      generic_binary_subscr s.
  Proof.
    intros kind [stk pc pending trace dict_result slice_result]
      Hkind Hguard.
    unfold relaxed_index_exactness_guard, guard_subscript in Hguard.
    destruct kind; cbn in Hkind; try discriminate;
      destruct stk as [|top tail]; cbn in Hguard; try discriminate;
      destruct tail as [|container rest]; cbn in Hguard; try discriminate;
      destruct top; cbn in Hguard; try discriminate;
      destruct container; cbn in Hguard; try discriminate;
      unfold fast_subscript_result in Hguard; cbn in Hguard;
      repeat match goal with
        | flag : bool |- _ => destruct flag
      end; cbn in Hguard; try discriminate;
      repeat first
        [ match goal with
          | hypothesis : context [if ?condition then _ else _] |- _ =>
              destruct condition eqn:?; cbn in *; try discriminate
          end
        | match goal with
          | hypothesis : context [match ?scrutinee with _ => _ end] |- _ =>
              destruct scrutinee eqn:?; cbn in *; try discriminate
          end ];
      try rewrite relax_top_int_exactness_VInt;
      cbn [generic_binary_subscr generic_subscript_result];
      repeat match goal with
        | equation : ?expression = _ |- context [?expression] =>
            rewrite equation
      end;
      try match goal with
        | compact : is_compact_payload ?payload &&
              negb (Z.ltb ?payload 0) = true,
          lookup : nth_error ?codepoints (Z.to_nat ?payload) =
              Some ?codepoint |- _ =>
            apply andb_true_iff in compact as [_ nonnegative];
            apply negb_true_iff in nonnegative;
            rewrite (ustr_lookup_agrees codepoints payload codepoint
              nonnegative lookup)
      end; reflexivity.
  Qed.

  Theorem subscript_guard_sufficient :
    forall kind s,
      guard_subscript kind s = true ->
      fast_path_precondition kind s.
  Proof.
    intros kind [stk pc pending trace dict_result slice_result] Hguard.
    destruct stk as [|subscript tail]; try discriminate.
    destruct tail as [|container rest]; try discriminate.
    unfold guard_subscript in Hguard. cbn in Hguard.
    destruct (fast_subscript_result kind
      {| stack := subscript :: container :: rest;
         ip := pc; exc := pending; events := trace;
         dict_subscript_result := dict_result;
         list_slice_result := slice_result |}
      container subscript) as [result|] eqn:Hfast; try discriminate.
    exists subscript, container, rest, result. split.
    - reflexivity.
    - exact Hfast.
  Qed.

  Theorem subscript_refinement :
    forall kind s,
      guard_subscript kind s = true ->
      contextual_refinement
        (specialized_subscript kind s)
        (generic_binary_subscr s).
  Proof.
    intros kind s Hguard.
    destruct (subscript_guard_sufficient kind s Hguard)
      as (subscript & container & rest & result & Hstack & Hfast).
    pose proof
      (fast_subscript_result_agrees
        kind s container subscript result Hfast) as Hagree.
    unfold contextual_refinement, specialized_subscript.
    rewrite Hguard, Hstack, Hfast.
    unfold generic_binary_subscr. rewrite Hstack, Hagree.
    reflexivity.
  Qed.

  Theorem relaxed_index_exactness_refinement :
    forall kind s,
      relaxed_index_exactness_supported kind = true ->
      relaxed_index_exactness_guard kind s = true ->
      contextual_refinement
        (relaxed_index_exactness_specialized kind s)
        (generic_binary_subscr s).
  Proof.
    intros kind s Hkind Hguard.
    unfold relaxed_index_exactness_specialized.
    pose proof
      (subscript_refinement kind (relax_top_int_exactness s) Hguard)
      as Hrefinement.
    unfold contextual_refinement in Hrefinement |- *.
    rewrite Hrefinement.
    apply (generic_relax_top_int_exactness kind s Hkind Hguard).
  Qed.

  Theorem subscript_deopt_preservation :
    forall kind s,
      guard_subscript kind s = false ->
      contextual_refinement
        (generic_binary_subscr (deopt s)) (generic_binary_subscr s).
  Proof. reflexivity. Qed.

  Definition dispatch (kind : subscript_kind) (s : State) : Outcome :=
    match specialized_subscript kind s with
    | Deoptimized s' => generic_binary_subscr s'
    | outcome => outcome
    end.

  Theorem dispatch_matches_generic :
    forall kind s, dispatch kind s = generic_binary_subscr s.
  Proof.
    intros kind s.
    destruct (guard_subscript kind s) eqn:Hguard.
    - unfold dispatch.
      pose proof (subscript_refinement kind s Hguard) as Hrefinement.
      unfold contextual_refinement in Hrefinement. rewrite Hrefinement.
      unfold generic_binary_subscr.
      destruct (stack s) as [|subscript [|container rest]]; try reflexivity.
      destruct (generic_subscript_result s container subscript); reflexivity.
    - unfold dispatch, specialized_subscript. rewrite Hguard. reflexivity.
  Qed.
End CPythonSubscript.

Print Assumptions CPythonSubscript.subscript_guard_sufficient.
Print Assumptions CPythonSubscript.subscript_refinement.
Print Assumptions CPythonSubscript.relaxed_index_exactness_refinement.
Print Assumptions CPythonSubscript.subscript_deopt_preservation.
Print Assumptions CPythonSubscript.dispatch_matches_generic.
