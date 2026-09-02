From Stdlib Require Import ZArith List Lia.
From compcert Require Import AST Clight ClightBigstep Ctypesdefs Events
  Integers Maps Memory Values.

Import ListNotations.
Open Scope Z_scope.

(** A source-derived quotient of CPython's function-version lifecycle.

    The concrete source receipt establishes that an installer-observed field
    is either still at its constructor value or was changed only after the
    live version was cleared.  This common theorem contains no CPython helper,
    opcode, field, or source name. *)
Inductive version_cache_history
    (cached cleared : Z) (installed_fields : list Z)
    : Z -> list Z -> Prop :=
| version_cache_unchanged :
    version_cache_history cached cleared installed_fields
      cached installed_fields
| version_cache_invalidated :
    forall current_fields,
      version_cache_history cached cleared installed_fields
        cleared current_fields.

(** A cache state that can only be constructed by the two lifecycle events
    accepted by the source extractor: installing a valid snapshot, or
    clearing the live version before mutating an installer-observed field.

    This is deliberately data, rather than a proposition stored alongside an
    otherwise arbitrary state.  A client therefore cannot combine a live
    cached version with mutated fields and repair the inconsistency by
    supplying a separate [version_cache_history] proof. *)
Inductive reachable_version_cache
    (cleared first_valid : Z) (installed_fields : list Z) : Type :=
| reachable_version_cache_installed :
    forall cached,
      first_valid <= cached ->
      reachable_version_cache cleared first_valid installed_fields
| reachable_version_cache_invalidated :
    forall cached (current_fields : list Z),
      first_valid <= cached ->
      reachable_version_cache cleared first_valid installed_fields.

Arguments reachable_version_cache_installed
  {cleared first_valid installed_fields} cached _.
Arguments reachable_version_cache_invalidated
  {cleared first_valid installed_fields} cached current_fields _.

Definition reachable_version_cache_cached
    {cleared first_valid installed_fields}
    (state : reachable_version_cache
      cleared first_valid installed_fields) : Z :=
  match state with
  | reachable_version_cache_installed cached _ => cached
  | reachable_version_cache_invalidated cached _ _ => cached
  end.

Definition reachable_version_cache_live
    {cleared first_valid installed_fields}
    (state : reachable_version_cache
      cleared first_valid installed_fields) : Z :=
  match state with
  | reachable_version_cache_installed cached _ => cached
  | reachable_version_cache_invalidated _ _ _ => cleared
  end.

Definition reachable_version_cache_current_fields
    {cleared first_valid installed_fields}
    (state : reachable_version_cache
      cleared first_valid installed_fields) : list Z :=
  match state with
  | reachable_version_cache_installed _ _ => installed_fields
  | reachable_version_cache_invalidated _ current_fields _ =>
      current_fields
  end.

(** A concrete CompCert heap witness for a reachable cache value.

    The abstract lifecycle remains the convenient proof quotient, but it is
    now paired with the four actual loads that represent it: cached version
    and installed field in the cache object, live version and current field
    in the function object.  The generated certificate constructs this
    record only from executions of its source-derived install or
    clear-before-mutation Clight functions. *)
Definition version_cache_field_fingerprint (fields : list Z) : Z :=
  hd 0 fields.

Record concrete_reachable_version_cache
    (cleared first_valid : Z) (installed_fields : list Z) : Type := {
  concrete_cache_abstract :
    reachable_version_cache cleared first_valid installed_fields;
  concrete_cache_memory : Memory.Mem.mem;
  concrete_cache_state_block : Values.block;
  concrete_cache_state_offset : Integers.ptrofs;
  concrete_cache_block : Values.block;
  concrete_cache_offset : Integers.ptrofs;
  concrete_cache_blocks_distinct :
    concrete_cache_state_block <> concrete_cache_block;
  concrete_cache_cached_range :
    0 <= reachable_version_cache_cached concrete_cache_abstract <=
      Integers.Int.max_unsigned;
  concrete_cache_live_range :
    0 <= reachable_version_cache_live concrete_cache_abstract <=
      Integers.Int.max_unsigned;
  concrete_cache_cached_load :
    Memory.Mem.load AST.Mint32 concrete_cache_memory
      concrete_cache_block
      (Integers.Ptrofs.unsigned concrete_cache_offset) =
    Some (Values.Vint (Integers.Int.repr
      (reachable_version_cache_cached concrete_cache_abstract)));
  concrete_cache_installed_field_load :
    Memory.Mem.load AST.Mint64 concrete_cache_memory
      concrete_cache_block
      (Integers.Ptrofs.unsigned
        (Integers.Ptrofs.add concrete_cache_offset
          (Integers.Ptrofs.repr 8))) =
    Some (Values.Vlong (Integers.Int64.repr
      (version_cache_field_fingerprint installed_fields)));
  concrete_cache_live_load :
    Memory.Mem.load AST.Mint32 concrete_cache_memory
      concrete_cache_state_block
      (Integers.Ptrofs.unsigned concrete_cache_state_offset) =
    Some (Values.Vint (Integers.Int.repr
      (reachable_version_cache_live concrete_cache_abstract)));
  concrete_cache_current_field_load :
    Memory.Mem.load AST.Mint64 concrete_cache_memory
      concrete_cache_state_block
      (Integers.Ptrofs.unsigned
        (Integers.Ptrofs.add concrete_cache_state_offset
          (Integers.Ptrofs.repr 8))) =
    Some (Values.Vlong (Integers.Int64.repr
      (version_cache_field_fingerprint
        (reachable_version_cache_current_fields concrete_cache_abstract))));
}.

Arguments concrete_cache_abstract
  {cleared first_valid installed_fields} _.
Arguments concrete_cache_memory
  {cleared first_valid installed_fields} _.
Arguments concrete_cache_state_block
  {cleared first_valid installed_fields} _.
Arguments concrete_cache_state_offset
  {cleared first_valid installed_fields} _.
Arguments concrete_cache_block
  {cleared first_valid installed_fields} _.
Arguments concrete_cache_offset
  {cleared first_valid installed_fields} _.

Definition concrete_reachable_version_cache_cached
    {cleared first_valid installed_fields}
    (state : concrete_reachable_version_cache
      cleared first_valid installed_fields) : Z :=
  reachable_version_cache_cached (concrete_cache_abstract state).

Definition concrete_reachable_version_cache_live
    {cleared first_valid installed_fields}
    (state : concrete_reachable_version_cache
      cleared first_valid installed_fields) : Z :=
  reachable_version_cache_live (concrete_cache_abstract state).

Definition concrete_reachable_version_cache_current_fields
    {cleared first_valid installed_fields}
    (state : concrete_reachable_version_cache
      cleared first_valid installed_fields) : list Z :=
  reachable_version_cache_current_fields (concrete_cache_abstract state).

(** Name- and family-independent Clight shape for a two-field version cache.
    A generated certificate supplies only identifiers and its computed
    composite layout; all symbolic execution below is shared. *)
Record version_cache_clight_descriptor : Type := {
  vccd_state_identifier : AST.ident;
  vccd_cache_identifier : AST.ident;
  vccd_new_field_identifier : AST.ident;
  vccd_version_temporary : AST.ident;
  vccd_field_temporary : AST.ident;
  vccd_state_struct : AST.ident;
  vccd_cache_struct : AST.ident;
  vccd_version_field : AST.ident;
  vccd_state_selected_field : AST.ident;
  vccd_cache_installed_field : AST.ident;
  vccd_version_temporary_not_state :
    vccd_version_temporary <> vccd_state_identifier;
  vccd_version_temporary_not_cache :
    vccd_version_temporary <> vccd_cache_identifier;
  vccd_field_temporary_not_cache :
    vccd_field_temporary <> vccd_cache_identifier;
}.

Definition version_cache_struct_pointer_type (struct : AST.ident) :
    Ctypes.type :=
  Ctypes.Tpointer (Ctypes.Tstruct struct Ctypes.noattr) Ctypes.noattr.

Definition version_cache_struct_field
    (pointer_identifier struct field : AST.ident)
    (field_type : Ctypes.type) : Clight.expr :=
  Clight.Efield
    (Clight.Ederef
      (Clight.Etempvar pointer_identifier
        (version_cache_struct_pointer_type struct))
      (Ctypes.Tstruct struct Ctypes.noattr))
    field field_type.

Definition version_cache_state_version_expr
    (descriptor : version_cache_clight_descriptor) : Clight.expr :=
  version_cache_struct_field
    (vccd_state_identifier descriptor)
    (vccd_state_struct descriptor)
    (vccd_version_field descriptor) tuint.

Definition version_cache_state_field_expr
    (descriptor : version_cache_clight_descriptor) : Clight.expr :=
  version_cache_struct_field
    (vccd_state_identifier descriptor)
    (vccd_state_struct descriptor)
    (vccd_state_selected_field descriptor) tulong.

Definition version_cache_cache_version_expr
    (descriptor : version_cache_clight_descriptor) : Clight.expr :=
  version_cache_struct_field
    (vccd_cache_identifier descriptor)
    (vccd_cache_struct descriptor)
    (vccd_version_field descriptor) tuint.

Definition version_cache_cache_field_expr
    (descriptor : version_cache_clight_descriptor) : Clight.expr :=
  version_cache_struct_field
    (vccd_cache_identifier descriptor)
    (vccd_cache_struct descriptor)
    (vccd_cache_installed_field descriptor) tulong.

Definition version_cache_install_body
    (descriptor : version_cache_clight_descriptor) : Clight.statement :=
  Clight.Ssequence
    (Clight.Ssequence
      (Clight.Sset (vccd_version_temporary descriptor)
        (version_cache_state_version_expr descriptor))
      (Clight.Sassign (version_cache_cache_version_expr descriptor)
        (Clight.Etempvar (vccd_version_temporary descriptor) tuint)))
    (Clight.Ssequence
      (Clight.Sset (vccd_field_temporary descriptor)
        (version_cache_state_field_expr descriptor))
      (Clight.Sassign (version_cache_cache_field_expr descriptor)
        (Clight.Etempvar (vccd_field_temporary descriptor) tulong))).

Definition version_cache_clear_and_mutate_body
    (descriptor : version_cache_clight_descriptor) (cleared : Z) :
    Clight.statement :=
  Clight.Ssequence
    (Clight.Sassign (version_cache_state_version_expr descriptor)
      (Clight.Econst_int (Integers.Int.repr cleared) tuint))
    (Clight.Sassign (version_cache_state_field_expr descriptor)
      (Clight.Etempvar (vccd_new_field_identifier descriptor) tulong)).

Definition version_cache_clight_layout
    (ge : Clight.genv) (descriptor : version_cache_clight_descriptor) :
    Prop :=
  exists (state_composite cache_composite : Ctypes.composite),
    (Clight.genv_cenv ge) ! (vccd_state_struct descriptor) =
      Some state_composite /\
    (Clight.genv_cenv ge) ! (vccd_cache_struct descriptor) =
      Some cache_composite /\
    Ctypes.field_offset (Clight.genv_cenv ge)
      (vccd_version_field descriptor)
      (Ctypes.co_members state_composite) =
      Errors.OK (0, Ctypes.Full) /\
    Ctypes.field_offset (Clight.genv_cenv ge)
      (vccd_state_selected_field descriptor)
      (Ctypes.co_members state_composite) =
      Errors.OK (8, Ctypes.Full) /\
    Ctypes.field_offset (Clight.genv_cenv ge)
      (vccd_version_field descriptor)
      (Ctypes.co_members cache_composite) =
      Errors.OK (0, Ctypes.Full) /\
    Ctypes.field_offset (Clight.genv_cenv ge)
      (vccd_cache_installed_field descriptor)
      (Ctypes.co_members cache_composite) =
      Errors.OK (8, Ctypes.Full).

Lemma version_cache_eval_tempvar_from_lookup :
  forall ge environment temporary_environment memory identifier type
      expected value,
    temporary_environment ! identifier = Some expected ->
    Clight.eval_expr ge environment temporary_environment memory
      (Clight.Etempvar identifier type) value ->
    value = expected.
Proof.
  intros ge environment temporary_environment memory identifier type
    expected value Hlookup Heval.
  inversion Heval; subst; try congruence.
  match goal with
  | Hlvalue : Clight.eval_lvalue _ _ _ _
      (Clight.Etempvar _ _) _ _ _ |- _ => inversion Hlvalue
  end.
Qed.

Lemma version_cache_eval_const_int_value :
  forall ge environment temporary_environment memory integer type value,
    Clight.eval_expr ge environment temporary_environment memory
      (Clight.Econst_int integer type) value ->
    value = Values.Vint integer.
Proof.
  intros ge environment temporary_environment memory integer type value
    Heval.
  inversion Heval; subst; try reflexivity.
  match goal with
  | Hlvalue : Clight.eval_lvalue _ _ _ _
      (Clight.Econst_int _ _) _ _ _ |- _ => inversion Hlvalue
  end.
Qed.

Lemma version_cache_eval_uint_field_from_memory :
  forall ge environment temporary_environment memory pointer_identifier
      struct_identifier field_identifier block offset composite delta
      version value,
    temporary_environment ! pointer_identifier =
      Some (Values.Vptr block offset) ->
    (Clight.genv_cenv ge) ! struct_identifier = Some composite ->
    Ctypes.field_offset (Clight.genv_cenv ge) field_identifier
      (Ctypes.co_members composite) = Errors.OK (delta, Ctypes.Full) ->
    Memory.Mem.load AST.Mint32 memory block
      (Integers.Ptrofs.unsigned
        (Integers.Ptrofs.add offset (Integers.Ptrofs.repr delta))) =
      Some (Values.Vint version) ->
    Clight.eval_expr ge environment temporary_environment memory
      (version_cache_struct_field pointer_identifier struct_identifier
        field_identifier tuint) value ->
    value = Values.Vint version.
Proof.
  intros ge environment temporary_environment memory pointer_identifier
    struct_identifier field_identifier block offset composite delta
    version value Hpointer Hcomposite Hfield Hload Heval.
  unfold version_cache_struct_field in Heval.
  repeat match goal with
  | H : Clight.eval_expr _ _ _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : Clight.eval_lvalue _ _ _ _ _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : Clight.deref_loc _ _ _ _ _ _ |- _ =>
      inversion H; subst; clear H
  end; cbn in *; try discriminate; try congruence.
  all: match goal with
  | Hstruct : Ctypes.Tstruct _ _ = Ctypes.Tstruct _ _ |- _ =>
      inversion Hstruct; subst
  end.
  all: match goal with
  | Hlookup : _ ! _ = Some ?found |- _ =>
      let FoundType := type of found in
      unify FoundType Ctypes.composite;
      assert (found = composite) by congruence; subst found
  end.
  all: match goal with
  | Hoffset : Ctypes.field_offset _ _ _ =
      Errors.OK (?found, ?bitfield) |- _ =>
      let Hequality := fresh "Hequality" in
      assert (Hequality : found = delta /\ bitfield = Ctypes.Full)
        by congruence;
      destruct Hequality as [-> ->]
  end.
  all: match goal with
  | Hmode : Ctypes.By_value AST.Mint32 = Ctypes.By_value ?chunk |- _ =>
      inversion Hmode; subst chunk
  end.
  all: match goal with
  | Hlookup : _ ! _ =
      Some (Values.Vptr ?found_block ?found_offset) |- _ =>
      let Hequality := fresh "Hequality" in
      assert (Hequality :
        found_block = block /\ found_offset = offset) by congruence;
      destruct Hequality as [-> ->]
  end.
  all: match goal with
  | Hmemory : Memory.Mem.load AST.Mint32 _ _ _ = Some value |- _ =>
      assert (value = Values.Vint version) by congruence; assumption
  end.
Qed.

Lemma version_cache_eval_ulong_field_from_memory :
  forall ge environment temporary_environment memory pointer_identifier
      struct_identifier field_identifier block offset composite delta
      fields value,
    temporary_environment ! pointer_identifier =
      Some (Values.Vptr block offset) ->
    (Clight.genv_cenv ge) ! struct_identifier = Some composite ->
    Ctypes.field_offset (Clight.genv_cenv ge) field_identifier
      (Ctypes.co_members composite) = Errors.OK (delta, Ctypes.Full) ->
    Memory.Mem.load AST.Mint64 memory block
      (Integers.Ptrofs.unsigned
        (Integers.Ptrofs.add offset (Integers.Ptrofs.repr delta))) =
      Some (Values.Vlong fields) ->
    Clight.eval_expr ge environment temporary_environment memory
      (version_cache_struct_field pointer_identifier struct_identifier
        field_identifier tulong) value ->
    value = Values.Vlong fields.
Proof.
  intros ge environment temporary_environment memory pointer_identifier
    struct_identifier field_identifier block offset composite delta
    fields value Hpointer Hcomposite Hfield Hload Heval.
  unfold version_cache_struct_field in Heval.
  repeat match goal with
  | H : Clight.eval_expr _ _ _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : Clight.eval_lvalue _ _ _ _ _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : Clight.deref_loc _ _ _ _ _ _ |- _ =>
      inversion H; subst; clear H
  end; cbn in *; try discriminate; try congruence.
  all: match goal with
  | Hstruct : Ctypes.Tstruct _ _ = Ctypes.Tstruct _ _ |- _ =>
      inversion Hstruct; subst
  end.
  all: match goal with
  | Hlookup : _ ! _ = Some ?found |- _ =>
      let FoundType := type of found in
      unify FoundType Ctypes.composite;
      assert (found = composite) by congruence; subst found
  end.
  all: match goal with
  | Hoffset : Ctypes.field_offset _ _ _ =
      Errors.OK (?found, ?bitfield) |- _ =>
      let Hequality := fresh "Hequality" in
      assert (Hequality : found = delta /\ bitfield = Ctypes.Full)
        by congruence;
      destruct Hequality as [-> ->]
  end.
  all: match goal with
  | Hmode : Ctypes.By_value AST.Mint64 = Ctypes.By_value ?chunk |- _ =>
      inversion Hmode; subst chunk
  end.
  all: match goal with
  | Hlookup : _ ! _ =
      Some (Values.Vptr ?found_block ?found_offset) |- _ =>
      let Hequality := fresh "Hequality" in
      assert (Hequality :
        found_block = block /\ found_offset = offset) by congruence;
      destruct Hequality as [-> ->]
  end.
  all: match goal with
  | Hmemory : Memory.Mem.load AST.Mint64 _ _ _ = Some value |- _ =>
      assert (value = Values.Vlong fields) by congruence; assumption
  end.
Qed.

Lemma version_cache_eval_field_lvalue :
  forall ge environment temporary_environment memory pointer_identifier
      struct_identifier field_identifier field_type block offset composite
      delta field_block field_offset bitfield,
    temporary_environment ! pointer_identifier =
      Some (Values.Vptr block offset) ->
    (Clight.genv_cenv ge) ! struct_identifier = Some composite ->
    Ctypes.field_offset (Clight.genv_cenv ge) field_identifier
      (Ctypes.co_members composite) = Errors.OK (delta, Ctypes.Full) ->
    Clight.eval_lvalue ge environment temporary_environment memory
      (version_cache_struct_field pointer_identifier struct_identifier
        field_identifier field_type)
      field_block field_offset bitfield ->
    field_block = block /\
    field_offset = Integers.Ptrofs.add offset
      (Integers.Ptrofs.repr delta) /\
    bitfield = Ctypes.Full.
Proof.
  intros ge environment temporary_environment memory pointer_identifier
    struct_identifier field_identifier field_type block offset composite
    delta field_block field_offset bitfield Hpointer Hcomposite Hfield
    Hlvalue.
  unfold version_cache_struct_field in Hlvalue.
  repeat match goal with
  | H : Clight.eval_lvalue _ _ _ _ _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : Clight.eval_expr _ _ _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : Clight.deref_loc _ _ _ _ _ _ |- _ =>
      inversion H; subst; clear H
  end; cbn in *; try discriminate; try congruence.
  all: match goal with
  | Hstruct : Ctypes.Tstruct _ _ = Ctypes.Tstruct _ _ |- _ =>
      inversion Hstruct; subst
  end.
  all: match goal with
  | Hlookup : _ ! _ = Some ?found |- _ =>
      let FoundType := type of found in
      unify FoundType Ctypes.composite;
      assert (found = composite) by congruence; subst found
  end.
  all: assert (Hdelta : delta0 = delta) by congruence; subst delta0.
  all: assert (Hbitfield : bitfield = Ctypes.Full) by congruence;
    subst bitfield.
  all: assert (Hblock : field_block = block) by congruence;
    subst field_block.
  all: assert (Hoffset : ofs = offset) by congruence; subst ofs.
  all: repeat split; reflexivity.
Qed.

Lemma version_cache_assign_uint_inv :
  forall composite_environment memory block offset value after,
    Clight.assign_loc composite_environment tuint memory
      block offset Ctypes.Full (Values.Vint value) after ->
    Memory.Mem.store AST.Mint32 memory block
      (Integers.Ptrofs.unsigned offset)
      (Values.Vint value) = Some after.
Proof.
  intros composite_environment memory block offset value after Hassign.
  inversion Hassign; subst; cbn in *; try discriminate.
  match goal with
  | Hmode : Ctypes.By_value AST.Mint32 = Ctypes.By_value ?chunk |- _ =>
      inversion Hmode; subst chunk
  end.
  assumption.
Qed.

Lemma version_cache_assign_ulong_inv :
  forall composite_environment memory block offset value after,
    Clight.assign_loc composite_environment tulong memory
      block offset Ctypes.Full (Values.Vlong value) after ->
    Memory.Mem.store AST.Mint64 memory block
      (Integers.Ptrofs.unsigned offset)
      (Values.Vlong value) = Some after.
Proof.
  intros composite_environment memory block offset value after Hassign.
  inversion Hassign; subst; cbn in *; try discriminate.
  match goal with
  | Hmode : Ctypes.By_value AST.Mint64 = Ctypes.By_value ?chunk |- _ =>
      inversion Hmode; subst chunk
  end.
  assumption.
Qed.

Lemma version_cache_two_store_roundtrip :
  forall memory after_version after_fields block base version fields,
    Memory.Mem.store AST.Mint32 memory block
      (Integers.Ptrofs.unsigned base)
      (Values.Vint version) = Some after_version ->
    Memory.Mem.store AST.Mint64 after_version block
      (Integers.Ptrofs.unsigned
        (Integers.Ptrofs.add base (Integers.Ptrofs.repr 8)))
      (Values.Vlong fields) = Some after_fields ->
    Memory.Mem.load AST.Mint32 after_fields block
      (Integers.Ptrofs.unsigned base) = Some (Values.Vint version) /\
    Memory.Mem.load AST.Mint64 after_fields block
      (Integers.Ptrofs.unsigned
        (Integers.Ptrofs.add base (Integers.Ptrofs.repr 8))) =
      Some (Values.Vlong fields).
Proof.
  intros memory after_version after_fields block base version fields
    Hstore_version Hstore_fields.
  pose proof (Integers.Ptrofs.no_overlap_sound
    (Integers.Ptrofs.repr 0) 4 (Integers.Ptrofs.repr 8) 8 base)
    as Hseparation.
  assert (Hpositive_four : 4 > 0) by lia.
  assert (Hpositive_eight : 8 > 0) by lia.
  assert (Hno_overlap :
    Integers.Ptrofs.no_overlap
      (Integers.Ptrofs.repr 0) 4
      (Integers.Ptrofs.repr 8) 8 = true) by reflexivity.
  specialize (Hseparation Hpositive_four Hpositive_eight Hno_overlap).
  change (Integers.Ptrofs.repr 0) with Integers.Ptrofs.zero
    in Hseparation.
  rewrite Integers.Ptrofs.add_zero in Hseparation.
  split.
  - transitivity (Memory.Mem.load AST.Mint32 after_version block
      (Integers.Ptrofs.unsigned base)).
    + apply (Memory.Mem.load_store_other AST.Mint64 after_version block
        (Integers.Ptrofs.unsigned
          (Integers.Ptrofs.add base (Integers.Ptrofs.repr 8)))
        (Values.Vlong fields) after_fields Hstore_fields
        AST.Mint32 block (Integers.Ptrofs.unsigned base)).
      destruct Hseparation as [Hbefore | Hafter].
      * right; left; exact Hbefore.
      * right; right; exact Hafter.
    + pose proof (Memory.Mem.load_store_same AST.Mint32 memory block
        (Integers.Ptrofs.unsigned base) (Values.Vint version)
        after_version Hstore_version) as Hload.
      cbn in Hload. exact Hload.
  - pose proof (Memory.Mem.load_store_same AST.Mint64 after_version block
      (Integers.Ptrofs.unsigned
        (Integers.Ptrofs.add base (Integers.Ptrofs.repr 8)))
      (Values.Vlong fields) after_fields Hstore_fields) as Hload.
    cbn in Hload. exact Hload.
Qed.

Lemma version_cache_two_store_preserves_other_block :
  forall memory after_first after_second written_block first_offset
      first_value second_offset second_value read_chunk read_block
      read_offset,
    Memory.Mem.store AST.Mint32 memory written_block first_offset
      (Values.Vint first_value) = Some after_first ->
    Memory.Mem.store AST.Mint64 after_first written_block second_offset
      (Values.Vlong second_value) = Some after_second ->
    read_block <> written_block ->
    Memory.Mem.load read_chunk after_second read_block read_offset =
      Memory.Mem.load read_chunk memory read_block read_offset.
Proof.
  intros memory after_first after_second written_block first_offset
    first_value second_offset second_value read_chunk read_block
    read_offset Hfirst Hsecond Hdifferent.
  transitivity
    (Memory.Mem.load read_chunk after_first read_block read_offset).
  - apply (Memory.Mem.load_store_other AST.Mint64 after_first
      written_block second_offset (Values.Vlong second_value)
      after_second Hsecond read_chunk read_block read_offset).
    left. exact Hdifferent.
  - apply (Memory.Mem.load_store_other AST.Mint32 memory
      written_block first_offset (Values.Vint first_value)
      after_first Hfirst read_chunk read_block read_offset).
    left. exact Hdifferent.
Qed.

Theorem version_cache_install_body_writes_snapshot :
  forall ge descriptor,
    version_cache_clight_layout ge descriptor ->
    forall function_entry environment temporary_environment initial_memory
      final_temporary_environment final_memory outcome trace
      state_block cache_block state_offset cache_offset version fields,
      state_block <> cache_block ->
      temporary_environment ! (vccd_state_identifier descriptor) =
        Some (Values.Vptr state_block state_offset) ->
      temporary_environment ! (vccd_cache_identifier descriptor) =
        Some (Values.Vptr cache_block cache_offset) ->
      Memory.Mem.load AST.Mint32 initial_memory state_block
        (Integers.Ptrofs.unsigned state_offset) =
        Some (Values.Vint version) ->
      Memory.Mem.load AST.Mint64 initial_memory state_block
        (Integers.Ptrofs.unsigned
          (Integers.Ptrofs.add state_offset (Integers.Ptrofs.repr 8))) =
        Some (Values.Vlong fields) ->
      ClightBigstep.exec_stmt function_entry ge environment
        temporary_environment initial_memory
        (version_cache_install_body descriptor)
        trace final_temporary_environment final_memory outcome ->
      (Memory.Mem.load AST.Mint32 final_memory cache_block
         (Integers.Ptrofs.unsigned cache_offset) =
         Some (Values.Vint version) /\
       Memory.Mem.load AST.Mint64 final_memory cache_block
         (Integers.Ptrofs.unsigned
           (Integers.Ptrofs.add cache_offset (Integers.Ptrofs.repr 8))) =
         Some (Values.Vlong fields)) /\
      (Memory.Mem.load AST.Mint32 final_memory state_block
         (Integers.Ptrofs.unsigned state_offset) =
         Some (Values.Vint version) /\
       Memory.Mem.load AST.Mint64 final_memory state_block
         (Integers.Ptrofs.unsigned
           (Integers.Ptrofs.add state_offset (Integers.Ptrofs.repr 8))) =
         Some (Values.Vlong fields)).
Proof.
  intros ge descriptor Hlayout function_entry environment
    temporary_environment initial_memory final_temporary_environment
    final_memory outcome trace state_block cache_block state_offset
    cache_offset version fields Hblocks Hstate Hcache Hversion Hfields Hexec.
  destruct Hlayout as
    (state_composite & cache_composite & Hstate_composite & Hcache_composite &
      Hstate_version_offset & Hstate_field_offset & Hcache_version_offset &
      Hcache_field_offset).
  unfold version_cache_install_body in Hexec.
  cbn in Hexec.
  repeat match goal with
  | H : ClightBigstep.exec_stmt _ _ _ _ _
      (Clight.Ssequence _ _) _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : ClightBigstep.exec_stmt _ _ _ _ _
      (Clight.Sset _ _) _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : ClightBigstep.exec_stmt _ _ _ _ _
      (Clight.Sassign _ _) _ _ _ _ |- _ =>
      inversion H; subst; clear H
  end; try contradiction.
  assert (Hversion_zero :
    Memory.Mem.load AST.Mint32 m2 state_block
      (Integers.Ptrofs.unsigned
        (Integers.Ptrofs.add state_offset (Integers.Ptrofs.repr 0))) =
      Some (Values.Vint version)).
  { change (Integers.Ptrofs.repr 0) with Integers.Ptrofs.zero.
    rewrite Integers.Ptrofs.add_zero. exact Hversion. }
  assert (Hv : v = Values.Vint version).
  { eapply version_cache_eval_uint_field_from_memory with
      (composite := state_composite) (delta := 0).
    - exact Hstate.
    - exact Hstate_composite.
    - exact Hstate_version_offset.
    - exact Hversion_zero.
    - unfold version_cache_state_version_expr in H9. exact H9. }
  subst v.
  assert (Htversion_cache :
    (PTree.set (vccd_version_temporary descriptor)
      (Values.Vint version) temporary_environment) !
      (vccd_cache_identifier descriptor) =
      Some (Values.Vptr cache_block cache_offset)).
  { rewrite PTree.gso.
    - exact Hcache.
    - apply not_eq_sym.
      exact (vccd_version_temporary_not_cache descriptor). }
  destruct (version_cache_eval_field_lvalue ge environment
    (PTree.set (vccd_version_temporary descriptor)
      (Values.Vint version) temporary_environment)
    m2 (vccd_cache_identifier descriptor)
    (vccd_cache_struct descriptor) (vccd_version_field descriptor)
    tuint cache_block cache_offset cache_composite 0 loc ofs bf
    Htversion_cache Hcache_composite Hcache_version_offset H1)
    as [Hloc [Hofs Hbf]].
  change (Integers.Ptrofs.repr 0) with Integers.Ptrofs.zero in Hofs.
  rewrite Integers.Ptrofs.add_zero in Hofs.
  subst loc ofs bf.
  assert (Hv2 : v2 = Values.Vint version).
  { eapply version_cache_eval_tempvar_from_lookup;
      [apply PTree.gss | exact H2]. }
  subst v2.
  cbn in H6. inversion H6; subst v1.
  pose proof (version_cache_assign_uint_inv ge m2 cache_block cache_offset
    version m0 H14) as Hstore_version.

  assert (Hstate_fields_after_version :
    Memory.Mem.load AST.Mint64 m0 state_block
      (Integers.Ptrofs.unsigned
        (Integers.Ptrofs.add state_offset (Integers.Ptrofs.repr 8))) =
      Some (Values.Vlong fields)).
  { transitivity (Memory.Mem.load AST.Mint64 m2 state_block
      (Integers.Ptrofs.unsigned
        (Integers.Ptrofs.add state_offset (Integers.Ptrofs.repr 8))));
      [|exact Hfields].
    apply (Memory.Mem.load_store_other AST.Mint32 m2 cache_block
      (Integers.Ptrofs.unsigned cache_offset) (Values.Vint version) m0
      Hstore_version AST.Mint64 state_block
      (Integers.Ptrofs.unsigned
        (Integers.Ptrofs.add state_offset (Integers.Ptrofs.repr 8)))).
    left. exact Hblocks. }
  assert (Htversion_state :
    (PTree.set (vccd_version_temporary descriptor)
      (Values.Vint version) temporary_environment) !
      (vccd_state_identifier descriptor) =
      Some (Values.Vptr state_block state_offset)).
  { rewrite PTree.gso.
    - exact Hstate.
    - apply not_eq_sym.
      exact (vccd_version_temporary_not_state descriptor). }
  assert (Hv0 : v0 = Values.Vlong fields).
  { eapply version_cache_eval_ulong_field_from_memory with
      (composite := state_composite) (delta := 8).
    - exact Htversion_state.
    - exact Hstate_composite.
    - exact Hstate_field_offset.
    - exact Hstate_fields_after_version.
    - unfold version_cache_state_field_expr in H8. exact H8. }
  subst v0.

  assert (Htfield_cache :
    (PTree.set (vccd_field_temporary descriptor) (Values.Vlong fields)
      (PTree.set (vccd_version_temporary descriptor)
        (Values.Vint version) temporary_environment)) !
      (vccd_cache_identifier descriptor) =
      Some (Values.Vptr cache_block cache_offset)).
  { rewrite PTree.gso.
    - exact Htversion_cache.
    - apply not_eq_sym.
      exact (vccd_field_temporary_not_cache descriptor). }
  destruct (version_cache_eval_field_lvalue ge environment
    (PTree.set (vccd_field_temporary descriptor) (Values.Vlong fields)
      (PTree.set (vccd_version_temporary descriptor)
        (Values.Vint version) temporary_environment))
    m0 (vccd_cache_identifier descriptor) (vccd_cache_struct descriptor)
    (vccd_cache_installed_field descriptor) tulong cache_block cache_offset
    cache_composite 8 loc0 ofs0 bf0 Htfield_cache Hcache_composite
    Hcache_field_offset H3) as [Hloc [Hofs Hbf]].
  subst loc0 ofs0 bf0.
  assert (Hv3 : v3 = Values.Vlong fields).
  { eapply version_cache_eval_tempvar_from_lookup;
      [apply PTree.gss | exact H4]. }
  subst v3.
  cbn in H12. inversion H12; subst v4.
  pose proof (version_cache_assign_ulong_inv ge m0 cache_block
    (Integers.Ptrofs.add cache_offset (Integers.Ptrofs.repr 8)) fields
    final_memory H18) as Hstore_fields.
  split.
  - exact (version_cache_two_store_roundtrip m2 m0 final_memory cache_block
      cache_offset version fields Hstore_version Hstore_fields).
  - split.
    + transitivity (Memory.Mem.load AST.Mint32 m2 state_block
        (Integers.Ptrofs.unsigned state_offset)); [|exact Hversion].
      eapply version_cache_two_store_preserves_other_block;
        eassumption.
    + transitivity (Memory.Mem.load AST.Mint64 m2 state_block
        (Integers.Ptrofs.unsigned
          (Integers.Ptrofs.add state_offset (Integers.Ptrofs.repr 8))));
        [|exact Hfields].
      eapply version_cache_two_store_preserves_other_block;
        eassumption.
Qed.

Theorem version_cache_clear_body_writes_invalidated_state :
  forall ge descriptor cleared,
    version_cache_clight_layout ge descriptor ->
    forall function_entry environment temporary_environment initial_memory
      final_temporary_environment final_memory outcome trace
      state_block cache_block state_offset cache_offset
      cached installed_fields fields,
      state_block <> cache_block ->
      temporary_environment ! (vccd_state_identifier descriptor) =
        Some (Values.Vptr state_block state_offset) ->
      temporary_environment ! (vccd_new_field_identifier descriptor) =
        Some (Values.Vlong fields) ->
      Memory.Mem.load AST.Mint32 initial_memory cache_block
        (Integers.Ptrofs.unsigned cache_offset) =
        Some (Values.Vint cached) ->
      Memory.Mem.load AST.Mint64 initial_memory cache_block
        (Integers.Ptrofs.unsigned
          (Integers.Ptrofs.add cache_offset (Integers.Ptrofs.repr 8))) =
        Some (Values.Vlong installed_fields) ->
      ClightBigstep.exec_stmt function_entry ge environment
        temporary_environment initial_memory
        (version_cache_clear_and_mutate_body descriptor cleared)
        trace final_temporary_environment final_memory outcome ->
      (Memory.Mem.load AST.Mint32 final_memory state_block
         (Integers.Ptrofs.unsigned state_offset) =
         Some (Values.Vint (Integers.Int.repr cleared)) /\
       Memory.Mem.load AST.Mint64 final_memory state_block
         (Integers.Ptrofs.unsigned
           (Integers.Ptrofs.add state_offset (Integers.Ptrofs.repr 8))) =
         Some (Values.Vlong fields)) /\
      (Memory.Mem.load AST.Mint32 final_memory cache_block
         (Integers.Ptrofs.unsigned cache_offset) =
         Some (Values.Vint cached) /\
       Memory.Mem.load AST.Mint64 final_memory cache_block
         (Integers.Ptrofs.unsigned
           (Integers.Ptrofs.add cache_offset (Integers.Ptrofs.repr 8))) =
         Some (Values.Vlong installed_fields)).
Proof.
  intros ge descriptor cleared Hlayout function_entry environment
    temporary_environment initial_memory final_temporary_environment
    final_memory outcome trace state_block cache_block state_offset
    cache_offset cached installed_fields fields Hblocks Hstate Hnew
    Hcache_version Hcache_fields Hexec.
  destruct Hlayout as
    (state_composite & cache_composite & Hstate_composite & Hcache_composite &
      Hstate_version_offset & Hstate_field_offset & Hcache_version_offset &
      Hcache_field_offset).
  unfold version_cache_clear_and_mutate_body in Hexec.
  cbn in Hexec.
  repeat match goal with
  | H : ClightBigstep.exec_stmt _ _ _ _ _
      (Clight.Ssequence _ _) _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : ClightBigstep.exec_stmt _ _ _ _ _
      (Clight.Sassign _ _) _ _ _ _ |- _ =>
      inversion H; subst; clear H
  end; try contradiction.
  destruct (version_cache_eval_field_lvalue ge environment
    final_temporary_environment initial_memory
    (vccd_state_identifier descriptor) (vccd_state_struct descriptor)
    (vccd_version_field descriptor) tuint state_block state_offset
    state_composite 0 loc0 ofs0 bf0 Hstate Hstate_composite
    Hstate_version_offset H3) as [Hloc [Hofs Hbf]].
  change (Integers.Ptrofs.repr 0) with Integers.Ptrofs.zero in Hofs.
  rewrite Integers.Ptrofs.add_zero in Hofs.
  subst loc0 ofs0 bf0.
  assert (Hv0 : v0 = Values.Vint (Integers.Int.repr cleared)).
  { eapply version_cache_eval_const_int_value; exact H5. }
  subst v0.
  cbn in H10. inversion H10; subst v1.
  pose proof (version_cache_assign_uint_inv ge initial_memory state_block
    state_offset (Integers.Int.repr cleared) m1 H15) as Hstore_version.

  destruct (version_cache_eval_field_lvalue ge environment
    final_temporary_environment m1 (vccd_state_identifier descriptor)
    (vccd_state_struct descriptor) (vccd_state_selected_field descriptor)
    tulong state_block state_offset state_composite 8 loc ofs bf
    Hstate Hstate_composite Hstate_field_offset H1)
    as [Hloc [Hofs Hbf]].
  subst loc ofs bf.
  assert (Hv2 : v2 = Values.Vlong fields).
  { eapply version_cache_eval_tempvar_from_lookup;
      [exact Hnew | exact H2]. }
  subst v2.
  cbn in H7. inversion H7; subst v.
  pose proof (version_cache_assign_ulong_inv ge m1 state_block
    (Integers.Ptrofs.add state_offset (Integers.Ptrofs.repr 8)) fields
    final_memory H13) as Hstore_fields.
  split.
  - exact (version_cache_two_store_roundtrip initial_memory m1 final_memory
      state_block state_offset (Integers.Int.repr cleared) fields
      Hstore_version Hstore_fields).
  - split.
    + transitivity (Memory.Mem.load AST.Mint32 initial_memory cache_block
        (Integers.Ptrofs.unsigned cache_offset)); [|exact Hcache_version].
      eapply version_cache_two_store_preserves_other_block;
        try eassumption; congruence.
    + transitivity (Memory.Mem.load AST.Mint64 initial_memory cache_block
        (Integers.Ptrofs.unsigned
          (Integers.Ptrofs.add cache_offset (Integers.Ptrofs.repr 8))));
        [|exact Hcache_fields].
      eapply version_cache_two_store_preserves_other_block;
        try eassumption; congruence.
Qed.

(** Executing the extracted installer is the only bridge needed to construct
    an installed concrete cache witness.  In particular, callers provide the
    source memory and execution derivation, not a separately asserted cache
    lifecycle proposition. *)
Theorem version_cache_install_execution_constructs_concrete_state :
  forall ge descriptor cleared first_valid installed_fields cached
      function_entry environment temporary_environment initial_memory
      final_temporary_environment final_memory outcome trace
      state_block cache_block state_offset cache_offset,
    version_cache_clight_layout ge descriptor ->
    state_block <> cache_block ->
    first_valid <= cached ->
    0 <= cached <= Integers.Int.max_unsigned ->
    temporary_environment ! (vccd_state_identifier descriptor) =
      Some (Values.Vptr state_block state_offset) ->
    temporary_environment ! (vccd_cache_identifier descriptor) =
      Some (Values.Vptr cache_block cache_offset) ->
    Memory.Mem.load AST.Mint32 initial_memory state_block
      (Integers.Ptrofs.unsigned state_offset) =
      Some (Values.Vint (Integers.Int.repr cached)) ->
    Memory.Mem.load AST.Mint64 initial_memory state_block
      (Integers.Ptrofs.unsigned
        (Integers.Ptrofs.add state_offset (Integers.Ptrofs.repr 8))) =
      Some (Values.Vlong (Integers.Int64.repr
        (version_cache_field_fingerprint installed_fields))) ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory
      (version_cache_install_body descriptor)
      trace final_temporary_environment final_memory outcome ->
    concrete_reachable_version_cache
      cleared first_valid installed_fields.
Proof.
  intros ge descriptor cleared first_valid installed_fields cached
    function_entry environment temporary_environment initial_memory
    final_temporary_environment final_memory outcome trace state_block
    cache_block state_offset cache_offset Hlayout Hblocks Hvalid Hrange
    Hstate Hcache Hversion Hfields Hexec.
  pose proof (version_cache_install_body_writes_snapshot ge descriptor
    Hlayout function_entry environment temporary_environment initial_memory
    final_temporary_environment final_memory outcome trace state_block
    cache_block state_offset cache_offset (Integers.Int.repr cached)
    (Integers.Int64.repr
      (version_cache_field_fingerprint installed_fields))
    Hblocks Hstate Hcache Hversion Hfields Hexec) as Hloads.
  destruct Hloads as
    [[Hcache_version Hcache_fields] [Hstate_version Hstate_fields]].
  refine {|
    concrete_cache_abstract :=
      reachable_version_cache_installed cached Hvalid;
    concrete_cache_memory := final_memory;
    concrete_cache_state_block := state_block;
    concrete_cache_state_offset := state_offset;
    concrete_cache_block := cache_block;
    concrete_cache_offset := cache_offset
  |}; cbn.
  - exact Hblocks.
  - exact Hrange.
  - exact Hrange.
  - exact Hcache_version.
  - exact Hcache_fields.
  - exact Hstate_version.
  - exact Hstate_fields.
Qed.

(** Executing clear-before-mutation advances an existing concrete cache
    witness to the invalidated state.  The cached snapshot is preserved in
    the other block, while the live state is forced to [cleared] before its
    selected field changes. *)
Theorem version_cache_clear_execution_constructs_concrete_state :
  forall ge descriptor cleared first_valid installed_fields
      (prior : concrete_reachable_version_cache
        cleared first_valid installed_fields)
      current_fields function_entry environment temporary_environment
      final_temporary_environment final_memory outcome trace,
    version_cache_clight_layout ge descriptor ->
    0 <= cleared <= Integers.Int.max_unsigned ->
    temporary_environment ! (vccd_state_identifier descriptor) =
      Some (Values.Vptr
        (concrete_cache_state_block prior)
        (concrete_cache_state_offset prior)) ->
    temporary_environment ! (vccd_new_field_identifier descriptor) =
      Some (Values.Vlong (Integers.Int64.repr
        (version_cache_field_fingerprint current_fields))) ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment (concrete_cache_memory prior)
      (version_cache_clear_and_mutate_body descriptor cleared)
      trace final_temporary_environment final_memory outcome ->
    concrete_reachable_version_cache
      cleared first_valid installed_fields.
Proof.
  intros ge descriptor cleared first_valid installed_fields prior
    current_fields function_entry environment temporary_environment
    final_temporary_environment final_memory outcome trace Hlayout
    Hcleared_range Hstate Hnew Hexec.
  assert (Hcached_valid :
    first_valid <= concrete_reachable_version_cache_cached prior).
  { unfold concrete_reachable_version_cache_cached.
    destruct (concrete_cache_abstract prior); cbn; assumption. }
  pose proof (version_cache_clear_body_writes_invalidated_state
    ge descriptor cleared Hlayout function_entry environment
    temporary_environment (concrete_cache_memory prior)
    final_temporary_environment final_memory outcome trace
    (concrete_cache_state_block prior) (concrete_cache_block prior)
    (concrete_cache_state_offset prior) (concrete_cache_offset prior)
    (Integers.Int.repr
      (concrete_reachable_version_cache_cached prior))
    (Integers.Int64.repr
      (version_cache_field_fingerprint installed_fields))
    (Integers.Int64.repr
      (version_cache_field_fingerprint current_fields))
    (concrete_cache_blocks_distinct _ _ _ prior) Hstate Hnew
    (concrete_cache_cached_load _ _ _ prior)
    (concrete_cache_installed_field_load _ _ _ prior) Hexec) as Hloads.
  destruct Hloads as
    [[Hstate_version Hstate_fields] [Hcache_version Hcache_fields]].
  refine {|
    concrete_cache_abstract :=
      reachable_version_cache_invalidated
        (concrete_reachable_version_cache_cached prior)
        current_fields
        Hcached_valid;
    concrete_cache_memory := final_memory;
    concrete_cache_state_block := concrete_cache_state_block prior;
    concrete_cache_state_offset := concrete_cache_state_offset prior;
    concrete_cache_block := concrete_cache_block prior;
    concrete_cache_offset := concrete_cache_offset prior
  |}; cbn.
  - exact (concrete_cache_blocks_distinct _ _ _ prior).
  - exact (concrete_cache_cached_range _ _ _ prior).
  - exact Hcleared_range.
  - exact Hcache_version.
  - exact Hcache_fields.
  - exact Hstate_version.
  - exact Hstate_fields.
Qed.

Theorem reachable_version_cache_cached_valid :
  forall cleared first_valid installed_fields
      (state : reachable_version_cache
        cleared first_valid installed_fields),
    first_valid <= reachable_version_cache_cached state.
Proof. intros; destruct state; assumption. Qed.

Theorem reachable_version_cache_has_history :
  forall cleared first_valid installed_fields
      (state : reachable_version_cache
        cleared first_valid installed_fields),
    version_cache_history
      (reachable_version_cache_cached state) cleared installed_fields
      (reachable_version_cache_live state)
      (reachable_version_cache_current_fields state).
Proof.
  intros; destruct state; cbn.
  - apply version_cache_unchanged.
  - apply version_cache_invalidated.
Qed.

Definition version_cache_guard
    (cached live : Z) : bool :=
  Z.eqb live cached.

Theorem cleared_version_rejects_valid_cache :
  forall first_valid cleared cached,
    cleared < first_valid ->
    first_valid <= cached ->
    version_cache_guard cached cleared = false.
Proof.
  intros first_valid cleared cached Hcleared Hcached.
  unfold version_cache_guard.
  apply Z.eqb_neq. lia.
Qed.

Theorem version_guard_implies_selected_fields_preserved :
  forall first_valid cleared cached installed_fields live current_fields,
    cleared < first_valid ->
    first_valid <= cached ->
    version_cache_history cached cleared installed_fields
      live current_fields ->
    version_cache_guard cached live = true ->
    current_fields = installed_fields.
Proof.
  intros first_valid cleared cached installed_fields live current_fields
    Hcleared Hcached Hhistory Hguard.
  inversion Hhistory; subst.
  - reflexivity.
  - exfalso.
    unfold version_cache_guard in Hguard.
    apply Z.eqb_eq in Hguard. lia.
Qed.

Theorem reachable_version_guard_implies_selected_fields_preserved :
  forall cleared first_valid installed_fields
      (state : reachable_version_cache
        cleared first_valid installed_fields),
    cleared < first_valid ->
    version_cache_guard
      (reachable_version_cache_cached state)
      (reachable_version_cache_live state) = true ->
    reachable_version_cache_current_fields state = installed_fields.
Proof.
  intros cleared first_valid installed_fields state Hcleared Hguard.
  eapply (version_guard_implies_selected_fields_preserved
    first_valid cleared
    (reachable_version_cache_cached state) installed_fields
    (reachable_version_cache_live state)
    (reachable_version_cache_current_fields state)).
  - exact Hcleared.
  - exact (reachable_version_cache_cached_valid
      cleared first_valid installed_fields state).
  - exact (reachable_version_cache_has_history
      cleared first_valid installed_fields state).
  - exact Hguard.
Qed.

Theorem concrete_reachable_version_cache_cached_valid :
  forall cleared first_valid installed_fields
      (state : concrete_reachable_version_cache
        cleared first_valid installed_fields),
    first_valid <= concrete_reachable_version_cache_cached state.
Proof.
  intros cleared first_valid installed_fields state.
  exact (reachable_version_cache_cached_valid
    cleared first_valid installed_fields (concrete_cache_abstract state)).
Qed.

Theorem concrete_reachable_version_guard_implies_selected_fields_preserved :
  forall cleared first_valid installed_fields
      (state : concrete_reachable_version_cache
        cleared first_valid installed_fields),
    cleared < first_valid ->
    version_cache_guard
      (concrete_reachable_version_cache_cached state)
      (concrete_reachable_version_cache_live state) = true ->
    concrete_reachable_version_cache_current_fields state =
      installed_fields.
Proof.
  intros cleared first_valid installed_fields state Hcleared Hguard.
  exact (reachable_version_guard_implies_selected_fields_preserved
    cleared first_valid installed_fields (concrete_cache_abstract state)
    Hcleared Hguard).
Qed.

(** The logical version guard is exactly equality of the two concrete heap
    loads carried by a reachable state.  The unsigned range facts rule out
    equality caused only by modular [Int.repr] wrapping. *)
Theorem concrete_version_cache_guard_iff_heap_version_loads_equal :
  forall cleared first_valid installed_fields
      (state : concrete_reachable_version_cache
        cleared first_valid installed_fields),
    version_cache_guard
      (concrete_reachable_version_cache_cached state)
      (concrete_reachable_version_cache_live state) = true <->
    Memory.Mem.load AST.Mint32 (concrete_cache_memory state)
      (concrete_cache_block state)
      (Integers.Ptrofs.unsigned (concrete_cache_offset state)) =
    Memory.Mem.load AST.Mint32 (concrete_cache_memory state)
      (concrete_cache_state_block state)
      (Integers.Ptrofs.unsigned (concrete_cache_state_offset state)).
Proof.
  intros cleared first_valid installed_fields state.
  rewrite (concrete_cache_cached_load _ _ _ state).
  rewrite (concrete_cache_live_load _ _ _ state).
  unfold version_cache_guard,
    concrete_reachable_version_cache_cached,
    concrete_reachable_version_cache_live.
  rewrite Z.eqb_eq.
  split.
  - intro Hequal. rewrite Hequal. reflexivity.
  - intro Hloads.
    assert (Hrepresented :
      Integers.Int.repr (reachable_version_cache_cached
        (concrete_cache_abstract state)) =
      Integers.Int.repr (reachable_version_cache_live
        (concrete_cache_abstract state))) by congruence.
    apply (f_equal Integers.Int.unsigned) in Hrepresented.
    rewrite (Integers.Int.unsigned_repr _
      (concrete_cache_cached_range _ _ _ state)) in Hrepresented.
    rewrite (Integers.Int.unsigned_repr _
      (concrete_cache_live_range _ _ _ state)) in Hrepresented.
    symmetry. exact Hrepresented.
Qed.

Print Assumptions cleared_version_rejects_valid_cache.
Print Assumptions version_guard_implies_selected_fields_preserved.
Print Assumptions reachable_version_cache_cached_valid.
Print Assumptions reachable_version_cache_has_history.
Print Assumptions
  reachable_version_guard_implies_selected_fields_preserved.
Print Assumptions concrete_reachable_version_cache_cached_valid.
Print Assumptions
  concrete_reachable_version_guard_implies_selected_fields_preserved.
Print Assumptions
  concrete_version_cache_guard_iff_heap_version_loads_equal.
Print Assumptions
  version_cache_install_execution_constructs_concrete_state.
Print Assumptions
  version_cache_clear_execution_constructs_concrete_state.
