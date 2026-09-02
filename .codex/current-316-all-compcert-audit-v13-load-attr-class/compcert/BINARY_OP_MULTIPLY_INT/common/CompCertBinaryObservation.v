From Stdlib Require Import String List ZArith Lia.
From compcert Require Import Coqlib Integers AST Ctypes Cop Clight Clightdefs
  ClightBigstep Events Globalenvs Memory Values Maps.

Import ListNotations.
Import Clightdefs.ClightNotations.
Local Open Scope Z_scope.
Local Open Scope clight_scope.

(** The helper-specific part of a compact binary operation is deliberately
    separated from reusable CPython runtime behavior.  The guard-scoped
    signed-[stwodigits] observer and the boxer are C identifiers here, not
    names assigned a helper-specific mathematical meaning.  Generated
    certificates bind both to internal functions in concrete program global
    environments. *)
Inductive compact_binary_operation : Type :=
| CBAdd
| CBSubtract
| CBMultiply.

Definition denote_compact_binary
    (op : compact_binary_operation) (left right : Z) : Z :=
  match op with
  | CBAdd => left + right
  | CBSubtract => left - right
  | CBMultiply => left * right
  end.

Definition clight_binary_operator
    (op : compact_binary_operation) : binary_operation :=
  match op with
  | CBAdd => Oadd
  | CBSubtract => Osub
  | CBMultiply => Omul
  end.

Definition eval_compcert_int64
    (op : compact_binary_operation) (left right : int64) : int64 :=
  match op with
  | CBAdd => Int64.add left right
  | CBSubtract => Int64.sub left right
  | CBMultiply => Int64.mul left right
  end.

Definition compact_limit : Z := 1073741824. (* 2^30 *)

Definition compact_two_digit_limit : Z :=
  compact_limit * compact_limit. (* 2^60 *)

Definition compact_payload (value : Z) : Prop :=
  -compact_limit < value < compact_limit.

(** These booleans are the Rocq image of the source-bound normalized
    [_CRIS_is_small_int] and [_CRIS_is_medium_int] functions.  They are common
    runtime classifiers, not fields supplied by an opcode instance. *)
Definition compact_is_small (value : Z) : bool :=
  Z.leb (-5) value && Z.ltb value 1025.

Definition compact_is_medium (value : Z) : bool :=
  Z.ltb (-compact_limit) value && Z.ltb value compact_limit.

Lemma compact_is_small_spec :
  forall value,
    compact_is_small value = true <-> -5 <= value < 1025.
Proof.
  intros value. unfold compact_is_small.
  rewrite Bool.andb_true_iff, Z.leb_le, Z.ltb_lt. tauto.
Qed.

Lemma compact_is_medium_spec :
  forall value,
    compact_is_medium value = true <-> compact_payload value.
Proof.
  intros value. unfold compact_is_medium, compact_payload.
  rewrite Bool.andb_true_iff, !Z.ltb_lt. tauto.
Qed.

(** Exact machine-level boolean computed by the source-normalized
    [_CRIS_is_medium_int]. *)
Definition compact_medium_classifier_machine_test (machine : int64) : bool :=
  Int64.ltu
    (Int64.add machine (Int64.repr 1073741823))
    (Int64.repr 2147483647).

Lemma compact_medium_classifier_machine_spec :
  forall machine,
    compact_medium_classifier_machine_test machine = true <->
    compact_payload (Int64.signed machine).
Proof.
  intros machine.
  pose proof (Int64.signed_range machine) as Hsigned_range.
  change (-9223372036854775808 <= Int64.signed machine <=
    9223372036854775807) in Hsigned_range.
  unfold compact_medium_classifier_machine_test, Int64.ltu, Int64.add.
  rewrite !Int64.unsigned_repr_eq.
  replace (1073741823 mod Int64.modulus) with 1073741823 by
    (symmetry; apply Z.mod_small;
     change (0 <= 1073741823 < 18446744073709551616); lia).
  replace (2147483647 mod Int64.modulus) with 2147483647 by
    (symmetry; apply Z.mod_small;
     change (0 <= 2147483647 < 18446744073709551616); lia).
  rewrite Int64.unsigned_signed.
  unfold Int64.lt.
  rewrite Int64.signed_zero.
  destruct (Coqlib.zlt (Int64.signed machine) 0)
    as [Hnegative | Hnonnegative].
  - replace
      ((Int64.signed machine + Int64.modulus + 1073741823) mod
        Int64.modulus)
      with ((Int64.signed machine + 1073741823) mod Int64.modulus).
    2: {
      replace (Int64.signed machine + Int64.modulus + 1073741823)
        with
          ((Int64.signed machine + 1073741823) + 1 * Int64.modulus)
        by ring.
      symmetry. apply Z.mod_add. discriminate.
    }
    destruct (Z_lt_ge_dec (Int64.signed machine + 1073741823) 0)
      as [Hbelow | Hinrange].
    + assert (Hmod :
        (Int64.signed machine + 1073741823) mod Int64.modulus =
        Int64.signed machine + 1073741823 + Int64.modulus).
      { symmetry. apply Z.mod_unique with (q := -1).
        - left. change
            (0 <= Int64.signed machine + 1073741823 +
               18446744073709551616 < 18446744073709551616).
          lia.
        - change
            (Int64.signed machine + 1073741823 =
             18446744073709551616 * -1 +
             (Int64.signed machine + 1073741823 +
               18446744073709551616)).
          ring. }
      rewrite Hmod.
      change Int64.modulus with 18446744073709551616.
      destruct (Coqlib.zlt
        (Int64.signed machine + 1073741823 + 18446744073709551616)
        2147483647) as [Hcomparison | Hcomparison].
      * cbn. unfold compact_payload, compact_limit. lia.
      * cbn. unfold compact_payload, compact_limit. lia.
    + rewrite Z.mod_small by
        (change (0 <= Int64.signed machine + 1073741823 <
          18446744073709551616); lia).
      destruct (Coqlib.zlt
        (Int64.signed machine + 1073741823) 2147483647);
        cbn; unfold compact_payload, compact_limit; lia.
  - rewrite Z.mod_small by
      (change (0 <= Int64.signed machine + 1073741823 <
        18446744073709551616); lia).
    destruct (Coqlib.zlt
      (Int64.signed machine + 1073741823) 2147483647);
      cbn; unfold compact_payload, compact_limit; lia.
Qed.

(** Canonical Clight functions emitted by the source normalizer for the two
    range classifiers.  Generated certificates instantiate only identifiers;
    the constants and operations are fixed here and checked by reflexivity
    against clightgen output. *)
Record compact_small_classifier_descriptor : Type := {
  cscd_value : ident;
  cscd_result : ident;
}.

(** Source-normalized image of [get_small_int].  Its semantic result is the
    address of the source-bound small-int table entry, not a handwritten
    arithmetic-helper denotation. *)
Record compact_small_provider_descriptor : Type := {
  cspd_object_struct : ident;
  cspd_table : ident;
  cspd_value : ident;
}.

Definition compact_small_provider_object_type
    (descriptor : compact_small_provider_descriptor) : type :=
  Tstruct (cspd_object_struct descriptor) noattr.

Definition compact_small_provider_pointer_type
    (descriptor : compact_small_provider_descriptor) : type :=
  tptr (compact_small_provider_object_type descriptor).

Definition compact_small_provider_expression
    (descriptor : compact_small_provider_descriptor) : expr :=
  let object_type := compact_small_provider_object_type descriptor in
  let pointer_type := compact_small_provider_pointer_type descriptor in
  Ebinop Oadd
    (Evar (cspd_table descriptor) (tarray object_type 1030))
    (Ebinop Oadd
      (Econst_int (Int.repr 5) tint)
      (Etempvar (cspd_value descriptor) tlong) tlong)
    pointer_type.

Definition compact_small_provider_function
    (descriptor : compact_small_provider_descriptor) : function :=
  let pointer_type := compact_small_provider_pointer_type descriptor in
  {| fn_return := pointer_type;
     fn_callconv := cc_default;
     fn_params := [(cspd_value descriptor, tlong)];
     fn_vars := [];
     fn_temps := [];
     fn_body :=
       Sreturn (Some (compact_small_provider_expression descriptor)) |}.

Definition compact_small_classifier_function
    (descriptor : compact_small_classifier_descriptor) : function :=
  {| fn_return := tint;
     fn_callconv := cc_default;
     fn_params := [(cscd_value descriptor, tlong)];
     fn_vars := [];
     fn_temps := [(cscd_result descriptor, tint)];
     fn_body :=
       Ssequence
         (Sifthenelse
           (Ebinop Ole
             (Eunop Oneg (Econst_int (Int.repr 5) tint) tint)
             (Etempvar (cscd_value descriptor) tlong) tint)
           (Sset (cscd_result descriptor)
             (Ecast
               (Ebinop Olt
                 (Etempvar (cscd_value descriptor) tlong)
                 (Econst_int (Int.repr 1025) tint) tint)
               tbool))
           (Sset (cscd_result descriptor)
             (Econst_int (Int.repr 0) tint)))
         (Sreturn
           (Some (Etempvar (cscd_result descriptor) tint))) |}.

Record compact_medium_classifier_descriptor : Type := {
  cmcd_value : ident;
  cmcd_value_plus_mask : ident;
}.

Definition compact_medium_classifier_function
    (descriptor : compact_medium_classifier_descriptor) : function :=
  {| fn_return := tint;
     fn_callconv := cc_default;
     fn_params := [(cmcd_value descriptor, tlong)];
     fn_vars := [];
     fn_temps := [(cmcd_value_plus_mask descriptor, tulong)];
     fn_body :=
       Ssequence
         (Sset (cmcd_value_plus_mask descriptor)
           (Ebinop Oadd
             (Ecast (Etempvar (cmcd_value descriptor) tlong) tulong)
             (Econst_long (Int64.repr 1073741823) tulong) tulong))
         (Sreturn
           (Some
             (Ebinop Olt
               (Etempvar (cmcd_value_plus_mask descriptor) tulong)
               (Econst_long (Int64.repr 2147483647) tulong) tint))) |}.

(** Canonical Clight image of the source-normalized medium [PyLongObject]
    writer.  The descriptor contains only clightgen-renamed identifiers; the
    control, arithmetic, field stores, and C types are fixed here. *)
Record compact_medium_writer_descriptor : Type := {
  cmwd_object_struct : ident;
  cmwd_value_struct : ident;
  cmwd_value : ident;
  cmwd_payload : ident;
  cmwd_sign : ident;
  cmwd_t1 : ident;
  cmwd_t2 : ident;
  cmwd_long_value_field : ident;
  cmwd_tag_field : ident;
  cmwd_digit_field : ident;
}.

Definition compact_medium_writer_pointer_type
    (descriptor : compact_medium_writer_descriptor) : type :=
  tptr (Tstruct (cmwd_object_struct descriptor) noattr).

Definition compact_medium_writer_object
    (descriptor : compact_medium_writer_descriptor) : expr :=
  Ederef
    (Etempvar (cmwd_value descriptor)
      (compact_medium_writer_pointer_type descriptor))
    (Tstruct (cmwd_object_struct descriptor) noattr).

Definition compact_medium_writer_value
    (descriptor : compact_medium_writer_descriptor) : expr :=
  Efield (compact_medium_writer_object descriptor)
    (cmwd_long_value_field descriptor)
    (Tstruct (cmwd_value_struct descriptor) noattr).

Definition compact_medium_writer_tag
    (descriptor : compact_medium_writer_descriptor) : expr :=
  Efield (compact_medium_writer_value descriptor)
    (cmwd_tag_field descriptor) tulong.

Definition compact_medium_writer_digit_array
    (descriptor : compact_medium_writer_descriptor) : expr :=
  Efield (compact_medium_writer_value descriptor)
    (cmwd_digit_field descriptor) (tarray tuint 1).

Definition compact_medium_writer_digit
    (descriptor : compact_medium_writer_descriptor) : expr :=
  Ederef
    (Ebinop Oadd (compact_medium_writer_digit_array descriptor)
      (Econst_int (Int.repr 0) tint) (tptr tuint)) tuint.

Definition compact_medium_writer_function
    (descriptor : compact_medium_writer_descriptor) : function :=
  {| fn_return := tvoid;
     fn_callconv := cc_default;
     fn_params :=
       [(cmwd_value descriptor,
          compact_medium_writer_pointer_type descriptor);
        (cmwd_payload descriptor, tlong)];
     fn_vars := [];
     fn_temps :=
       [(cmwd_sign descriptor, tint);
        (cmwd_t2 descriptor, tuint);
        (cmwd_t1 descriptor, tint)];
     fn_body :=
       Ssequence
         (Ssequence
           (Sifthenelse
             (Ebinop Olt
               (Etempvar (cmwd_payload descriptor) tlong)
               (Econst_int (Int.repr 0) tint) tint)
             (Sset (cmwd_t1 descriptor)
               (Ecast
                 (Eunop Oneg (Econst_int (Int.repr 1) tint) tint)
                 tint))
             (Sset (cmwd_t1 descriptor)
               (Ecast (Econst_int (Int.repr 1) tint) tint)))
           (Sset (cmwd_sign descriptor)
             (Etempvar (cmwd_t1 descriptor) tint)))
         (Ssequence
           (Sassign
             (compact_medium_writer_tag descriptor)
             (Ebinop Oor
               (Ecast
                 (Ebinop Osub (Econst_int (Int.repr 1) tint)
                   (Etempvar (cmwd_sign descriptor) tint) tint)
                 tulong)
               (Ebinop Oshl (Econst_long (Int64.repr 1) tulong)
                 (Econst_int (Int.repr 3) tint) tulong)
               tulong))
           (Ssequence
             (Sifthenelse
               (Ebinop Olt
                 (Etempvar (cmwd_payload descriptor) tlong)
                 (Econst_int (Int.repr 0) tint) tint)
               (Sset (cmwd_t2 descriptor)
                 (Ecast
                   (Ecast
                     (Eunop Oneg
                       (Etempvar (cmwd_payload descriptor) tlong) tlong)
                     tuint)
                   tuint))
               (Sset (cmwd_t2 descriptor)
                 (Ecast
                   (Ecast (Etempvar (cmwd_payload descriptor) tlong)
                     tuint)
                   tuint)))
             (Sassign
               (compact_medium_writer_digit descriptor)
               (Etempvar (cmwd_t2 descriptor) tuint)))) |}.

(** Canonical two-digit writer reached from [_PyLong_FromLarge] when the
    operands satisfy the compact specialization guard.  The independent
    result-bound theorem guarantees that no third digit is reachable. *)
Record compact_large_writer_descriptor : Type := {
  clwd_object_struct : ident;
  clwd_value_struct : ident;
  clwd_value : ident;
  clwd_payload : ident;
  clwd_magnitude : ident;
  clwd_t1 : ident;
  clwd_t2 : ident;
  clwd_long_value_field : ident;
  clwd_tag_field : ident;
  clwd_digit_field : ident;
}.

Definition compact_large_writer_pointer_type
    (descriptor : compact_large_writer_descriptor) : type :=
  tptr (Tstruct (clwd_object_struct descriptor) noattr).

Definition compact_large_writer_medium_view
    (descriptor : compact_large_writer_descriptor)
    : compact_medium_writer_descriptor :=
  {| cmwd_object_struct := clwd_object_struct descriptor;
     cmwd_value_struct := clwd_value_struct descriptor;
     cmwd_value := clwd_value descriptor;
     cmwd_payload := clwd_payload descriptor;
     cmwd_sign := clwd_magnitude descriptor;
     cmwd_t1 := clwd_t1 descriptor;
     cmwd_t2 := clwd_t2 descriptor;
     cmwd_long_value_field := clwd_long_value_field descriptor;
     cmwd_tag_field := clwd_tag_field descriptor;
     cmwd_digit_field := clwd_digit_field descriptor |}.

Definition compact_large_writer_tag
    (descriptor : compact_large_writer_descriptor) : expr :=
  compact_medium_writer_tag (compact_large_writer_medium_view descriptor).

Definition compact_large_writer_digit
    (descriptor : compact_large_writer_descriptor) (index : Z) : expr :=
  Ederef
    (Ebinop Oadd
      (compact_medium_writer_digit_array
        (compact_large_writer_medium_view descriptor))
      (Econst_int (Int.repr index) tint) (tptr tuint)) tuint.

Definition compact_large_writer_function
    (descriptor : compact_large_writer_descriptor) : function :=
  {| fn_return := tvoid;
     fn_callconv := cc_default;
     fn_params :=
       [(clwd_value descriptor,
          compact_large_writer_pointer_type descriptor);
        (clwd_payload descriptor, tlong)];
     fn_vars := [];
     fn_temps :=
       [(clwd_magnitude descriptor, tulong);
        (clwd_t2 descriptor, tulong);
        (clwd_t1 descriptor, tulong)];
     fn_body :=
       Ssequence
         (Ssequence
           (Sifthenelse
             (Ebinop Olt
               (Etempvar (clwd_payload descriptor) tlong)
               (Econst_int (Int.repr 0) tint) tint)
             (Sset (clwd_t1 descriptor)
               (Ecast
                 (Ecast
                   (Eunop Oneg
                     (Etempvar (clwd_payload descriptor) tlong) tlong)
                   tulong)
                 tulong))
             (Sset (clwd_t1 descriptor)
               (Ecast
                 (Ecast (Etempvar (clwd_payload descriptor) tlong) tulong)
                 tulong)))
           (Sset (clwd_magnitude descriptor)
             (Etempvar (clwd_t1 descriptor) tulong)))
         (Ssequence
           (Ssequence
             (Sifthenelse
               (Ebinop Olt
                 (Etempvar (clwd_payload descriptor) tlong)
                 (Econst_int (Int.repr 0) tint) tint)
               (Sset (clwd_t2 descriptor)
                 (Ecast (Econst_long (Int64.repr 18) tulong) tulong))
               (Sset (clwd_t2 descriptor)
                 (Ecast (Econst_long (Int64.repr 16) tulong) tulong)))
             (Sassign (compact_large_writer_tag descriptor)
               (Etempvar (clwd_t2 descriptor) tulong)))
           (Ssequence
             (Sassign (compact_large_writer_digit descriptor 0)
               (Ecast
                 (Ebinop Oand
                   (Etempvar (clwd_magnitude descriptor) tulong)
                   (Econst_long (Int64.repr 1073741823) tulong) tulong)
                 tuint))
             (Sassign (compact_large_writer_digit descriptor 1)
               (Ecast
                 (Ebinop Oshr
                   (Etempvar (clwd_magnitude descriptor) tulong)
                 (Econst_long (Int64.repr 30) tulong) tulong)
                 tuint)))) |}.

(** Canonical guard-reachable large provider.  Allocation remains an external
    runtime boundary; the value-producing writer is an internal Clight
    function whose memory effect is proved above. *)
Record compact_large_boxer_descriptor : Type := {
  clbd_long_struct : ident;
  clbd_allocator : ident;
  clbd_writer : ident;
  clbd_payload : ident;
  clbd_value : ident;
  clbd_t1 : ident;
}.

Definition compact_large_boxer_pointer_type
    (descriptor : compact_large_boxer_descriptor) : type :=
  tptr (Tstruct (clbd_long_struct descriptor) noattr).

Definition compact_large_boxer_function
    (descriptor : compact_large_boxer_descriptor) : function :=
  let pointer_type := compact_large_boxer_pointer_type descriptor in
  {| fn_return := pointer_type;
     fn_callconv := cc_default;
     fn_params := [(clbd_payload descriptor, tlong)];
     fn_vars := [];
     fn_temps :=
       [(clbd_value descriptor, pointer_type);
        (clbd_t1 descriptor, pointer_type)];
     fn_body :=
       Ssequence
         (Ssequence
           (Scall (Some (clbd_t1 descriptor))
             (Evar (clbd_allocator descriptor)
               (Tfunction [] pointer_type cc_default)) [])
           (Sset (clbd_value descriptor)
             (Etempvar (clbd_t1 descriptor) pointer_type)))
         (Ssequence
           (Sifthenelse
             (Ebinop Oeq (Etempvar (clbd_value descriptor) pointer_type)
               (Ecast (Econst_int (Int.repr 0) tint) pointer_type) tint)
             (Sreturn
               (Some (Ecast (Econst_int (Int.repr 0) tint) pointer_type)))
             Sskip)
           (Ssequence
             (Scall None
               (Evar (clbd_writer descriptor)
                 (Tfunction [pointer_type; tlong] tvoid cc_default))
               [Etempvar (clbd_value descriptor) pointer_type;
                Etempvar (clbd_payload descriptor) tlong])
             (Sreturn
               (Some (Etempvar (clbd_value descriptor) pointer_type))))) |}.

(** Canonical Clight image of release [_PyLong_CompactValue] after erasing
    assertions.  Unlike the output observer below, this function reads exactly
    one digit and is used only for inputs admitted by the compact guard. *)
Record compact_release_decoder_descriptor : Type := {
  crdd_object_struct : ident;
  crdd_value_struct : ident;
  crdd_operand : ident;
  crdd_sign : ident;
  crdd_tag_temp : ident;
  crdd_digit_temp : ident;
  crdd_long_value_field : ident;
  crdd_tag_field : ident;
  crdd_digit_field : ident;
}.

Definition compact_release_decoder_pointer_type
    (d : compact_release_decoder_descriptor) : type :=
  tptr (Tstruct (crdd_object_struct d) noattr).

Definition compact_release_decoder_object
    (d : compact_release_decoder_descriptor) : expr :=
  Ederef
    (Etempvar (crdd_operand d) (compact_release_decoder_pointer_type d))
    (Tstruct (crdd_object_struct d) noattr).

Definition compact_release_decoder_value
    (d : compact_release_decoder_descriptor) : expr :=
  Efield (compact_release_decoder_object d) (crdd_long_value_field d)
    (Tstruct (crdd_value_struct d) noattr).

Definition compact_release_decoder_tag
    (d : compact_release_decoder_descriptor) : expr :=
  Efield (compact_release_decoder_value d) (crdd_tag_field d) tulong.

Definition compact_release_decoder_digit_array
    (d : compact_release_decoder_descriptor) : expr :=
  Efield (compact_release_decoder_value d) (crdd_digit_field d)
    (tarray tuint 1).

Definition compact_release_decoder_digit
    (d : compact_release_decoder_descriptor) : expr :=
  Ederef
    (Ebinop Oadd (compact_release_decoder_digit_array d)
      (Econst_int (Int.repr 0) tint) (tptr tuint)) tuint.

Definition compact_release_decoder_function
    (d : compact_release_decoder_descriptor) : function :=
  {| fn_return := tlong;
     fn_callconv := cc_default;
     fn_params :=
       [(crdd_operand d, compact_release_decoder_pointer_type d)];
     fn_vars := [];
     fn_temps :=
       [(crdd_sign d, tlong);
        (crdd_tag_temp d, tulong);
        (crdd_digit_temp d, tuint)];
     fn_body :=
       Ssequence
         (Ssequence
           (Sset (crdd_tag_temp d) (compact_release_decoder_tag d))
           (Sset (crdd_sign d)
             (Ebinop Osub (Econst_int (Int.repr 1) tint)
               (Ebinop Oand (Etempvar (crdd_tag_temp d) tulong)
                 (Econst_long (Int64.repr 3) tulong) tulong) tulong)))
         (Ssequence
           (Sset (crdd_digit_temp d) (compact_release_decoder_digit d))
           (Sreturn
             (Some
               (Ebinop Omul (Etempvar (crdd_sign d) tlong)
                 (Ecast (Etempvar (crdd_digit_temp d) tuint) tlong)
                 tlong)))) |}.

(** Identifiers vary across independently generated Clight programs, but the
    normalized boxer control does not.  These descriptors and constructors
    make the complete fast and generic boxer ASTs reusable proof inputs rather
    than source-shape receipts or helper-name conventions. *)
Record compact_boxer_runtime_descriptor : Type := {
  cbrd_long_struct : ident;
  cbrd_is_small : ident;
  cbrd_is_medium : ident;
  cbrd_get_small : ident;
  cbrd_freelist_pop : ident;
  cbrd_object_malloc : ident;
  cbrd_object_init : ident;
  cbrd_write_medium : ident;
  cbrd_long_from_medium : ident;
  cbrd_long_from_large : ident;
  cbrd_no_memory : ident;
}.

Definition compact_long_pointer_type
    (runtime : compact_boxer_runtime_descriptor) : type :=
  tptr (Tstruct (cbrd_long_struct runtime) noattr).

Record compact_fast_boxer_locals : Type := {
  cfbl_payload : ident;
  cfbl_value : ident;
  cfbl_t1 : ident;
  cfbl_t2 : ident;
  cfbl_t3 : ident;
  cfbl_t4 : ident;
  cfbl_t5 : ident;
}.

Definition compact_fast_boxer_function
    (runtime : compact_boxer_runtime_descriptor)
    (locals : compact_fast_boxer_locals) : function :=
  let long_pointer := compact_long_pointer_type runtime in
  {| fn_return := tulong;
     fn_callconv := cc_default;
     fn_params := [(cfbl_payload locals, tlong)];
     fn_vars := [];
     fn_temps :=
       [(cfbl_value locals, long_pointer);
        (cfbl_t5 locals, long_pointer);
        (cfbl_t4 locals, long_pointer);
        (cfbl_t3 locals, tint);
        (cfbl_t2 locals, tint);
        (cfbl_t1 locals, long_pointer)];
     fn_body :=
       Ssequence
         (Ssequence
           (Scall (Some (cfbl_t2 locals))
             (Evar (cbrd_is_small runtime)
               (Tfunction [tlong] tint cc_default))
             [Etempvar (cfbl_payload locals) tlong])
           (Sifthenelse (Etempvar (cfbl_t2 locals) tint)
             (Ssequence
               (Scall (Some (cfbl_t1 locals))
                 (Evar (cbrd_get_small runtime)
                   (Tfunction [tlong] long_pointer cc_default))
                 [Etempvar (cfbl_payload locals) tlong])
               (Sreturn
                 (Some
                   (Ecast (Etempvar (cfbl_t1 locals) long_pointer)
                     tulong))))
             Sskip))
         (Ssequence
           (Ssequence
             (Scall (Some (cfbl_t3 locals))
               (Evar (cbrd_is_medium runtime)
                 (Tfunction [tlong] tint cc_default))
               [Etempvar (cfbl_payload locals) tlong])
             (Sifthenelse
               (Eunop Onotbool (Etempvar (cfbl_t3 locals) tint) tint)
               (Sreturn
                 (Some (Ecast (Econst_int (Int.repr 0) tint) tulong)))
               Sskip))
           (Ssequence
             (Ssequence
               (Scall (Some (cfbl_t4 locals))
                 (Evar (cbrd_freelist_pop runtime)
                   (Tfunction [] long_pointer cc_default)) [])
               (Sset (cfbl_value locals)
                 (Etempvar (cfbl_t4 locals) long_pointer)))
             (Ssequence
               (Sifthenelse
                 (Ebinop Oeq
                   (Etempvar (cfbl_value locals) long_pointer)
                   (Ecast (Econst_int (Int.repr 0) tint) long_pointer)
                   tint)
                 (Ssequence
                   (Ssequence
                     (Scall (Some (cfbl_t5 locals))
                       (Evar (cbrd_object_malloc runtime)
                         (Tfunction [tulong] long_pointer cc_default))
                       [Esizeof
                         (Tstruct (cbrd_long_struct runtime) noattr)
                         tulong])
                     (Sset (cfbl_value locals)
                       (Etempvar (cfbl_t5 locals) long_pointer)))
                   (Ssequence
                     (Sifthenelse
                       (Ebinop Oeq
                         (Etempvar (cfbl_value locals) long_pointer)
                         (Ecast (Econst_int (Int.repr 0) tint) long_pointer)
                         tint)
                       (Sreturn
                         (Some
                           (Ecast (Econst_int (Int.repr 0) tint) tulong)))
                       Sskip)
                     (Scall None
                       (Evar (cbrd_object_init runtime)
                         (Tfunction [long_pointer] tvoid cc_default))
                       [Etempvar (cfbl_value locals) long_pointer])))
                 Sskip)
               (Ssequence
                 (Scall None
                   (Evar (cbrd_write_medium runtime)
                     (Tfunction [long_pointer; tlong] tvoid cc_default))
                   [Etempvar (cfbl_value locals) long_pointer;
                    Etempvar (cfbl_payload locals) tlong])
                 (Sreturn
                   (Some
                     (Ecast (Etempvar (cfbl_value locals) long_pointer)
                       tulong))))))) |}.

Record compact_generic_medium_locals : Type := {
  cgml_payload : ident;
  cgml_value : ident;
  cgml_t1 : ident;
  cgml_t2 : ident;
}.

Definition compact_generic_medium_function
    (runtime : compact_boxer_runtime_descriptor)
    (locals : compact_generic_medium_locals) : function :=
  let long_pointer := compact_long_pointer_type runtime in
  {| fn_return := long_pointer;
     fn_callconv := cc_default;
     fn_params := [(cgml_payload locals, tlong)];
     fn_vars := [];
     fn_temps :=
       [(cgml_value locals, long_pointer);
        (cgml_t2 locals, long_pointer);
        (cgml_t1 locals, long_pointer)];
     fn_body :=
       Ssequence
         (Ssequence
           (Scall (Some (cgml_t1 locals))
             (Evar (cbrd_freelist_pop runtime)
               (Tfunction [] long_pointer cc_default)) [])
           (Sset (cgml_value locals)
             (Etempvar (cgml_t1 locals) long_pointer)))
         (Ssequence
           (Sifthenelse
             (Ebinop Oeq
               (Etempvar (cgml_value locals) long_pointer)
               (Ecast (Econst_int (Int.repr 0) tint) long_pointer) tint)
             (Ssequence
               (Ssequence
                 (Scall (Some (cgml_t2 locals))
                   (Evar (cbrd_object_malloc runtime)
                     (Tfunction [tulong] long_pointer cc_default))
                   [Esizeof
                     (Tstruct (cbrd_long_struct runtime) noattr) tulong])
                 (Sset (cgml_value locals)
                   (Etempvar (cgml_t2 locals) long_pointer)))
               (Ssequence
                 (Sifthenelse
                   (Ebinop Oeq
                     (Etempvar (cgml_value locals) long_pointer)
                     (Ecast (Econst_int (Int.repr 0) tint) long_pointer)
                     tint)
                   (Ssequence
                     (Scall None
                       (Evar (cbrd_no_memory runtime)
                         (Tfunction [] tvoid cc_default)) [])
                     (Sreturn
                       (Some
                         (Ecast (Econst_int (Int.repr 0) tint)
                           long_pointer))))
                   Sskip)
                 (Scall None
                   (Evar (cbrd_object_init runtime)
                     (Tfunction [long_pointer] tvoid cc_default))
                   [Etempvar (cgml_value locals) long_pointer])))
             Sskip)
           (Ssequence
             (Scall None
               (Evar (cbrd_write_medium runtime)
                 (Tfunction [long_pointer; tlong] tvoid cc_default))
               [Etempvar (cgml_value locals) long_pointer;
                Etempvar (cgml_payload locals) tlong])
             (Sreturn
               (Some (Etempvar (cgml_value locals) long_pointer))))) |}.

Record compact_generic_boxer_locals : Type := {
  cgbl_payload : ident;
  cgbl_t1 : ident;
  cgbl_t2 : ident;
  cgbl_t3 : ident;
  cgbl_t4 : ident;
  cgbl_t5 : ident;
}.

Definition compact_generic_boxer_function
    (runtime : compact_boxer_runtime_descriptor)
    (locals : compact_generic_boxer_locals) : function :=
  let long_pointer := compact_long_pointer_type runtime in
  {| fn_return := tulong;
     fn_callconv := cc_default;
     fn_params := [(cgbl_payload locals, tlong)];
     fn_vars := [];
     fn_temps :=
       [(cgbl_t5 locals, long_pointer);
        (cgbl_t4 locals, tint);
        (cgbl_t3 locals, long_pointer);
        (cgbl_t2 locals, tint);
        (cgbl_t1 locals, long_pointer)];
     fn_body :=
       Ssequence
         (Ssequence
           (Scall (Some (cgbl_t2 locals))
             (Evar (cbrd_is_small runtime)
               (Tfunction [tlong] tint cc_default))
             [Etempvar (cgbl_payload locals) tlong])
           (Sifthenelse (Etempvar (cgbl_t2 locals) tint)
             (Ssequence
               (Scall (Some (cgbl_t1 locals))
                 (Evar (cbrd_get_small runtime)
                   (Tfunction [tlong] long_pointer cc_default))
                 [Etempvar (cgbl_payload locals) tlong])
               (Sreturn
                 (Some
                   (Ecast (Etempvar (cgbl_t1 locals) long_pointer)
                     tulong))))
             Sskip))
         (Ssequence
           (Ssequence
             (Scall (Some (cgbl_t4 locals))
               (Evar (cbrd_is_medium runtime)
                 (Tfunction [tlong] tint cc_default))
               [Etempvar (cgbl_payload locals) tlong])
             (Sifthenelse (Etempvar (cgbl_t4 locals) tint)
               (Ssequence
                 (Scall (Some (cgbl_t3 locals))
                   (Evar (cbrd_long_from_medium runtime)
                     (Tfunction [tlong] long_pointer cc_default))
                   [Etempvar (cgbl_payload locals) tlong])
                 (Sreturn
                   (Some
                     (Ecast (Etempvar (cgbl_t3 locals) long_pointer)
                       tulong))))
               Sskip))
           (Ssequence
             (Scall (Some (cgbl_t5 locals))
               (Evar (cbrd_long_from_large runtime)
                 (Tfunction [tlong] long_pointer cc_default))
               [Etempvar (cgbl_payload locals) tlong])
             (Sreturn
               (Some
                 (Ecast (Etempvar (cgbl_t5 locals) long_pointer)
                   tulong))))) |}.

Lemma int64_signed_bounds :
  Int64.min_signed = -9223372036854775808 /\
  Int64.max_signed = 9223372036854775807.
Proof. vm_compute. auto. Qed.

Lemma compact_payload_fits_int64 :
  forall value,
    compact_payload value ->
    Int64.min_signed <= value <= Int64.max_signed.
Proof.
  intros value Hvalue.
  unfold compact_payload, compact_limit in Hvalue.
  destruct int64_signed_bounds as [Hmin Hmax].
  rewrite Hmin, Hmax.
  lia.
Qed.

Lemma compact_binary_result_fits_int64 :
  forall op left right,
    compact_payload left ->
    compact_payload right ->
    Int64.min_signed <= denote_compact_binary op left right <= Int64.max_signed.
Proof.
  intros op left right Hleft Hright.
  unfold compact_payload, compact_limit in Hleft, Hright.
  destruct int64_signed_bounds as [Hmin Hmax].
  rewrite Hmin, Hmax.
  destruct op; simpl; nia.
Qed.

(** A generic result reached from two guarded compact inputs needs at most two
    configured base-[2^30] digits.  This is why the common observer may stop
    after [ob_digit[1]] even though arbitrary Python integers are unbounded. *)
Definition compact_two_digit_payload (value : Z) : Prop :=
  -compact_two_digit_limit < value < compact_two_digit_limit.

Lemma compact_binary_result_fits_two_digits :
  forall op left right,
    compact_payload left ->
    compact_payload right ->
    compact_two_digit_payload (denote_compact_binary op left right).
Proof.
  intros op left right Hleft Hright.
  unfold compact_payload, compact_two_digit_payload,
    compact_two_digit_limit, compact_limit in *.
  destruct op; simpl; nia.
Qed.

Lemma compact_two_digit_payload_fits_int64 :
  forall value,
    compact_two_digit_payload value ->
    Int64.min_signed <= value <= Int64.max_signed.
Proof.
  intros value Hvalue.
  unfold compact_two_digit_payload, compact_two_digit_limit,
    compact_limit in Hvalue.
  destruct int64_signed_bounds as [Hmin Hmax].
  rewrite Hmin, Hmax. nia.
Qed.

Lemma compact_two_digit_magnitude_range :
  forall value,
    compact_two_digit_payload value ->
    0 <= Z.abs value < compact_two_digit_limit.
Proof.
  intros value Hvalue. split; [apply Z.abs_nonneg |].
  unfold compact_two_digit_payload in Hvalue.
  rewrite Z.abs_lt. exact Hvalue.
Qed.

(** The medium writer stores the tag immediately before the first 30-bit
    digit in the configured [_PyLongValue] layout.  A later observer load sees
    both values exactly; the second store cannot overlap the preceding
    eight-byte tag. *)
Lemma compact_medium_tag_digit_store_load_roundtrip :
  forall memory after_tag after_digit block tag_offset tag digit,
    Mem.store Mint64 memory block tag_offset (Values.Vlong tag) =
      Some after_tag ->
    Mem.store Mint32 after_tag block (tag_offset + 8)
      (Values.Vint digit) = Some after_digit ->
    Mem.load Mint64 after_digit block tag_offset =
      Some (Values.Vlong tag) /\
    Mem.load Mint32 after_digit block (tag_offset + 8) =
      Some (Values.Vint digit).
Proof.
  intros memory after_tag after_digit block tag_offset tag digit
    Hstore_tag Hstore_digit.
  split.
  - transitivity (Mem.load Mint64 after_tag block tag_offset).
    + apply (Mem.load_store_other Mint32 after_tag block
        (tag_offset + 8) (Values.Vint digit) after_digit Hstore_digit
        Mint64 block tag_offset).
      right. left. cbn. lia.
    + pose proof (Mem.load_store_same Mint64 memory block tag_offset
        (Values.Vlong tag) after_tag Hstore_tag) as Hload_tag.
      cbn in Hload_tag. exact Hload_tag.
  - pose proof (Mem.load_store_same Mint32 after_tag block
      (tag_offset + 8) (Values.Vint digit) after_digit Hstore_digit)
      as Hload_digit.
    cbn in Hload_digit. exact Hload_digit.
Qed.

(** Mathematical image of the two stores in [_CRIS_write_medium] and of the
    one-digit branch of [_CRIS_observe_stwodigits].  These definitions are a
    common CPython representation boundary, not a denotation assigned to an
    arithmetic helper. *)
Definition compact_medium_encoded_sign (value : Z) : Z :=
  if Z.ltb value 0 then -1 else 1.

Definition compact_medium_encoded_tag (value : Z) : Z :=
  Z.lor (1 - compact_medium_encoded_sign value) 8.

Definition compact_medium_encoded_digit (value : Z) : Z :=
  Z.abs value.

Definition compact_decode_one_digit (tag digit : Z) : Z :=
  (1 - Z.land tag 3) * digit.

Lemma compact_medium_encoded_digit_range :
  forall value,
    compact_payload value ->
    0 <= compact_medium_encoded_digit value < compact_limit.
Proof.
  intros value Hcompact.
  unfold compact_payload, compact_medium_encoded_digit in *.
  rewrite Z.abs_lt. split.
  - apply Z.abs_nonneg.
  - exact Hcompact.
Qed.

Lemma compact_medium_encoded_digit_fits_uint32 :
  forall value,
    compact_payload value ->
    Int.unsigned (Int.repr (compact_medium_encoded_digit value)) =
      compact_medium_encoded_digit value.
Proof.
  intros value Hcompact.
  apply Int.unsigned_repr.
  pose proof (compact_medium_encoded_digit_range value Hcompact) as Hrange.
  unfold compact_limit in Hrange.
  split; [lia |].
  change (compact_medium_encoded_digit value <= 4294967295).
  lia.
Qed.

(** The exact tag/digit pair written by the normalized C writer is decoded
    back to the original mathematical payload on precisely the medium domain
    selected by CPython's classifier. *)
Lemma compact_medium_encoding_roundtrip :
  forall value,
    compact_payload value ->
    compact_decode_one_digit
      (compact_medium_encoded_tag value)
      (compact_medium_encoded_digit value) = value.
Proof.
  intros value Hcompact.
  unfold compact_medium_encoded_tag, compact_medium_encoded_sign,
    compact_medium_encoded_digit, compact_decode_one_digit.
  destruct (Z_lt_ge_dec value 0) as [Hnegative | Hnonnegative].
  - assert (Htest : Z.ltb value 0 = true).
    { apply Z.ltb_lt. exact Hnegative. }
    rewrite Htest, Z.abs_neq by lia.
    change ((1 - Z.land (Z.lor 2 8) 3) * - value = value).
    replace (Z.land (Z.lor 2 8) 3) with 2 by reflexivity.
    lia.
  - assert (Htest : Z.ltb value 0 = false).
    { apply Z.ltb_ge. lia. }
    rewrite Htest, Z.abs_eq by lia.
    change ((1 - Z.land (Z.lor 0 8) 3) * value = value).
    replace (Z.land (Z.lor 0 8) 3) with 0 by reflexivity.
    lia.
Qed.

Theorem compcert_int64_denotes_compact_binary :
  forall op left right,
    compact_payload left ->
    compact_payload right ->
    Int64.signed
      (eval_compcert_int64 op (Int64.repr left) (Int64.repr right)) =
    denote_compact_binary op left right.
Proof.
  intros op left right Hleft Hright.
  pose proof (compact_payload_fits_int64 left Hleft) as Hleft64.
  pose proof (compact_payload_fits_int64 right Hright) as Hright64.
  pose proof
    (compact_binary_result_fits_int64 op left right Hleft Hright)
    as Hresult64.
  destruct op; simpl in *.
  - rewrite Int64.add_signed.
    rewrite (Int64.signed_repr left Hleft64).
    rewrite (Int64.signed_repr right Hright64).
    apply Int64.signed_repr. exact Hresult64.
  - rewrite Int64.sub_signed.
    rewrite (Int64.signed_repr left Hleft64).
    rewrite (Int64.signed_repr right Hright64).
    apply Int64.signed_repr. exact Hresult64.
  - rewrite Int64.mul_signed.
    rewrite (Int64.signed_repr left Hleft64).
    rewrite (Int64.signed_repr right Hright64).
    apply Int64.signed_repr. exact Hresult64.
Qed.

Lemma compcert_sem_binary_operation_long :
  forall ge m op left right,
    sem_binary_operation ge (clight_binary_operator op)
      (Values.Vlong left) tlong (Values.Vlong right) tlong m =
    Some (Values.Vlong (eval_compcert_int64 op left right)).
Proof. intros ge m [] left right; reflexivity. Qed.

Record compact_binary_descriptor : Type := {
  cbd_operation : compact_binary_operation;
  cbd_struct : ident;
  cbd_left : ident;
  cbd_right : ident;
  cbd_value : ident;
  cbd_decoded_left : ident;
  cbd_decoded_right : ident;
  cbd_boxed : ident;
  cbd_decoder : ident;
  cbd_boxer : ident;
}.

(** The output observer lives in its own generated Clight program.  Keeping
    its call descriptor separate prevents the helper's release input decoder
    from being reused accidentally for possibly two-digit results. *)
Record compact_observer_call_descriptor : Type := {
  cocd_struct : ident;
  cocd_callee : ident;
}.

Definition compact_observer_pointer_type
    (d : compact_observer_call_descriptor) : type :=
  tptr (Tstruct (cocd_struct d) noattr).

Definition compact_observer_call
    (d : compact_observer_call_descriptor)
    (result operand : ident) : statement :=
  Scall (Some result)
    (Evar (cocd_callee d)
      (Tfunction [compact_observer_pointer_type d] tlong cc_default))
    [Etempvar operand (compact_observer_pointer_type d)].

Definition compact_pointer_type (d : compact_binary_descriptor) : type :=
  tptr (Tstruct (cbd_struct d) noattr).

Definition compact_decoder_type (d : compact_binary_descriptor) : type :=
  Tfunction [compact_pointer_type d] tlong cc_default.

Definition compact_boxer_type : type :=
  Tfunction [tlong] tulong cc_default.

Definition compact_decode_call
    (d : compact_binary_descriptor) (result operand : ident) : statement :=
  Scall (Some result)
    (Evar (cbd_decoder d) (compact_decoder_type d))
    [Etempvar operand (compact_pointer_type d)].

Definition compact_box_call (d : compact_binary_descriptor) : statement :=
  Scall (Some (cbd_boxed d))
    (Evar (cbd_boxer d) compact_boxer_type)
    [Etempvar (cbd_value d) tlong].

Definition compact_binary_body (d : compact_binary_descriptor) : statement :=
  Ssequence
    (Ssequence
      (Ssequence
        (compact_decode_call d (cbd_decoded_left d) (cbd_left d))
        (compact_decode_call d (cbd_decoded_right d) (cbd_right d)))
      (Sset (cbd_value d)
        (Ebinop (clight_binary_operator (cbd_operation d))
          (Etempvar (cbd_decoded_left d) tlong)
          (Etempvar (cbd_decoded_right d) tlong)
          tlong)))
    (Ssequence
      (compact_box_call d)
      (Sreturn (Some (Etempvar (cbd_boxed d) tulong)))).

Definition compact_binary_function (d : compact_binary_descriptor)
    : function :=
  {| fn_return := tulong;
     fn_callconv := cc_default;
     fn_params :=
       [(cbd_left d, compact_pointer_type d);
        (cbd_right d, compact_pointer_type d)];
     fn_vars := [];
     fn_temps :=
       [(cbd_value d, tlong);
        (cbd_boxed d, tulong);
        (cbd_decoded_right d, tlong);
        (cbd_decoded_left d, tlong)];
     fn_body := compact_binary_body d |}.

(** CPython's compact subtraction branch passes the arithmetic expression
    directly to [_PyLong_FromSTwoDigits].  [clightgen -normalize] introduces
    temporaries for the two decoder calls, but deliberately does not invent a
    local for the pure binary expression.  Model that exact source shape
    separately instead of trusting the Python extractor to rewrite it. *)
Definition compact_direct_box_call
    (d : compact_binary_descriptor) : statement :=
  Scall (Some (cbd_boxed d))
    (Evar (cbd_boxer d) compact_boxer_type)
    [Ebinop (clight_binary_operator (cbd_operation d))
      (Etempvar (cbd_decoded_left d) tlong)
      (Etempvar (cbd_decoded_right d) tlong)
      tlong].

Definition compact_binary_direct_body
    (d : compact_binary_descriptor) : statement :=
  Ssequence
    (Ssequence
      (Ssequence
        (compact_decode_call d (cbd_decoded_left d) (cbd_left d))
        (compact_decode_call d (cbd_decoded_right d) (cbd_right d)))
      (compact_direct_box_call d))
    (Sreturn (Some (Etempvar (cbd_boxed d) tulong))).

Definition compact_binary_direct_function
    (d : compact_binary_descriptor) : function :=
  {| fn_return := tulong;
     fn_callconv := cc_default;
     fn_params :=
       [(cbd_left d, compact_pointer_type d);
        (cbd_right d, compact_pointer_type d)];
     fn_vars := [];
     fn_temps :=
       [(cbd_boxed d, tulong);
        (cbd_decoded_right d, tlong);
        (cbd_decoded_left d, tlong)];
     fn_body := compact_binary_direct_body d |}.

(** Canonical Clight shape of the guard-scoped signed-[stwodigits] observer.
    It agrees with CPython's compact decoder on guarded inputs and also reads a
    possible second 30-bit digit, which is required for generic results of two
    compact operands.  The descriptor contains only clightgen-renamed
    identifiers; the observer arithmetic and memory reads are fixed here. *)
Record compact_decoder_descriptor : Type := {
  cdd_object_struct : ident;
  cdd_value_struct : ident;
  cdd_operand : ident;
  cdd_tag : ident;
  cdd_sign : ident;
  cdd_magnitude : ident;
  cdd_digit0_temp : ident;
  cdd_digit1_temp : ident;
  cdd_long_value_field : ident;
  cdd_tag_field : ident;
  cdd_digit_field : ident;
}.

Definition compact_decoder_pointer_type
    (d : compact_decoder_descriptor) : type :=
  tptr (Tstruct (cdd_object_struct d) noattr).

Definition compact_decoder_object (d : compact_decoder_descriptor) : expr :=
  Ederef
    (Etempvar (cdd_operand d) (compact_decoder_pointer_type d))
    (Tstruct (cdd_object_struct d) noattr).

Definition compact_decoder_value (d : compact_decoder_descriptor) : expr :=
  Efield (compact_decoder_object d) (cdd_long_value_field d)
    (Tstruct (cdd_value_struct d) noattr).

Definition compact_decoder_tag_expression
    (d : compact_decoder_descriptor) : expr :=
  Efield (compact_decoder_value d) (cdd_tag_field d) tulong.

Definition compact_decoder_digit_array
    (d : compact_decoder_descriptor) : expr :=
  Efield (compact_decoder_value d) (cdd_digit_field d) (tarray tuint 1).

Definition compact_decoder_digit_expression
    (d : compact_decoder_descriptor) (index : Z) : expr :=
  Ederef
    (Ebinop Oadd (compact_decoder_digit_array d)
      (Econst_int (Int.repr index) tint) (tptr tuint)) tuint.

Definition compact_decoder_sign_expression
    (d : compact_decoder_descriptor) : expr :=
  Ebinop Osub (Econst_int (Int.repr 1) tint)
    (Ebinop Oand (Etempvar (cdd_tag d) tulong)
      (Econst_long (Int64.repr 3) tulong) tulong) tulong.

Definition compact_decoder_has_second_digit
    (d : compact_decoder_descriptor) : expr :=
  Ebinop Ogt
    (Ebinop Oshr (Etempvar (cdd_tag d) tulong)
      (Econst_int (Int.repr 3) tint) tulong)
    (Econst_int (Int.repr 1) tint) tint.

Definition compact_decoder_second_digit_term
    (d : compact_decoder_descriptor) : expr :=
  Ebinop Oshl
    (Ecast (Etempvar (cdd_digit1_temp d) tuint) tulong)
    (Econst_long (Int64.repr 30) tulong) tulong.

Definition compact_decoder_result_expression
    (d : compact_decoder_descriptor) : expr :=
  Ebinop Omul (Etempvar (cdd_sign d) tlong)
    (Ecast (Etempvar (cdd_magnitude d) tulong) tlong) tlong.

Definition compact_decoder_body (d : compact_decoder_descriptor) : statement :=
  Ssequence
    (Sset (cdd_tag d) (compact_decoder_tag_expression d))
    (Ssequence
      (Sset (cdd_sign d) (compact_decoder_sign_expression d))
      (Ssequence
        (Ssequence
          (Sset (cdd_digit0_temp d)
            (compact_decoder_digit_expression d 0))
          (Sset (cdd_magnitude d)
            (Ecast (Etempvar (cdd_digit0_temp d) tuint) tulong)))
        (Ssequence
          (Sifthenelse (compact_decoder_has_second_digit d)
            (Ssequence
              (Sset (cdd_digit1_temp d)
                (compact_decoder_digit_expression d 1))
              (Sset (cdd_magnitude d)
                (Ebinop Oadd
                  (Etempvar (cdd_magnitude d) tulong)
                  (compact_decoder_second_digit_term d) tulong)))
            Sskip)
          (Sreturn (Some (compact_decoder_result_expression d)))))).

Definition compact_decoder_function (d : compact_decoder_descriptor) : function :=
  {| fn_return := tlong;
     fn_callconv := cc_default;
     fn_params := [(cdd_operand d, compact_decoder_pointer_type d)];
     fn_vars := [];
     fn_temps :=
       [(cdd_tag d, tulong);
        (cdd_sign d, tlong);
        (cdd_magnitude d, tulong);
        (cdd_digit0_temp d, tuint);
        (cdd_digit1_temp d, tuint)];
     fn_body := compact_decoder_body d |}.

Definition statement_preserves_memory (statement : Clight.statement) : Prop :=
  forall function_entry ge e le m trace le' m' outcome,
    ClightBigstep.exec_stmt function_entry ge e le m statement
      trace le' m' outcome ->
    m' = m.

Lemma statement_skip_preserves_memory :
  statement_preserves_memory Sskip.
Proof.
  intros function_entry ge e le m trace le' m' outcome Hexec.
  inversion Hexec. reflexivity.
Qed.

Lemma statement_set_preserves_memory :
  forall identifier expression,
    statement_preserves_memory (Sset identifier expression).
Proof.
  intros identifier expression function_entry ge e le m trace le' m'
    outcome Hexec.
  inversion Hexec. reflexivity.
Qed.

Lemma statement_return_preserves_memory :
  forall expression,
    statement_preserves_memory (Sreturn expression).
Proof.
  intros expression function_entry ge e le m trace le' m' outcome Hexec.
  inversion Hexec; reflexivity.
Qed.

Lemma statement_sequence_preserves_memory :
  forall first second,
    statement_preserves_memory first ->
    statement_preserves_memory second ->
    statement_preserves_memory (Ssequence first second).
Proof.
  intros first second Hfirst Hsecond function_entry ge e le m trace le' m'
    outcome Hexec.
  inversion Hexec; subst.
  - transitivity m1.
    + eapply Hsecond; eauto.
    + eapply Hfirst; eauto.
  - eapply Hfirst; eauto.
Qed.

Lemma statement_if_preserves_memory :
  forall condition if_true if_false,
    statement_preserves_memory if_true ->
    statement_preserves_memory if_false ->
    statement_preserves_memory
      (Sifthenelse condition if_true if_false).
Proof.
  intros condition if_true if_false Htrue Hfalse function_entry ge e le m
    trace le' m' outcome Hexec.
  inversion Hexec; subst.
  destruct b; [eapply Htrue | eapply Hfalse]; eauto.
Qed.

(** This theorem is purely about CompCert execution: all observer operations
    are reads, temporary assignments, branches, and a return.  It does not
    assume or assign a Python-level meaning to the loaded tag or digits. *)
Theorem compact_decoder_body_preserves_memory :
  forall function_entry ge descriptor e le m trace le' m' outcome,
    ClightBigstep.exec_stmt function_entry ge e le m
      (compact_decoder_body descriptor) trace le' m' outcome ->
    m' = m.
Proof.
  intros function_entry ge descriptor e le m trace le' m' outcome Hexec.
  assert (Hpreserve :
    statement_preserves_memory (compact_decoder_body descriptor)).
  {
    unfold compact_decoder_body.
    repeat first
      [ apply statement_sequence_preserves_memory
      | apply statement_if_preserves_memory
      | apply statement_set_preserves_memory
      | apply statement_skip_preserves_memory
      | apply statement_return_preserves_memory ].
  }
  exact (Hpreserve function_entry ge e le m trace le' m' outcome Hexec).
Qed.

(** This is the observation vocabulary to which both the fast helper and the
    guard-directed generic path will be lowered.  Pointer identity, allocator
    bookkeeping, caches, and reference counts are absent unless a later
    observation profile explicitly exposes them. *)
Inductive compact_binary_observation : Type :=
| CBOValue (payload : Z)
| CBOFallback.

Definition compact_binary_contract
    (op : compact_binary_operation)
    (left right : Z)
  (observation : compact_binary_observation) : Prop :=
  observation = CBOValue (denote_compact_binary op left right) \/
  observation = CBOFallback.

Definition observations_agree
    (left right : compact_binary_observation) : Prop := left = right.

Definition compact_binary_dispatch_observation
    (fast generic : compact_binary_observation)
    : compact_binary_observation :=
  match fast with
  | CBOValue payload => CBOValue payload
  | CBOFallback => generic
  end.

Theorem compact_binary_fallback_dispatch_agreement :
  forall operation left right fast,
    compact_binary_contract operation left right fast ->
    compact_binary_dispatch_observation fast
      (CBOValue (denote_compact_binary operation left right)) =
    CBOValue (denote_compact_binary operation left right).
Proof.
  intros operation left right fast Hcontract.
  destruct Hcontract as [Hvalue | Hfallback]; subst; reflexivity.
Qed.

(** The generic execution reached after a failed fast allocation need not
    literally start in the initial CompCert memory.  The observable coupling
    has two clauses: fast success implies direct-generic success; fast fallback
    leaves a state from which generic has the same visible result/error as a
    direct generic execution from the initial state. *)
Definition compact_binary_runtime_coupling
    (fast generic_after_fallback generic_from_initial
      : compact_binary_observation) : Prop :=
  match fast with
  | CBOValue _ => generic_from_initial <> CBOFallback
  | CBOFallback => generic_after_fallback = generic_from_initial
  end.

(** The open runtime premise is semantically necessary when allocation
    failure is observable.  A transient allocator may fail the fast attempt,
    succeed when generic is retried after deoptimization, yet fail for the
    direct generic run selected from the same initial Python state.  Each run
    separately satisfies its value-or-fallback contract, but dispatch is not
    observationally equal.  CPython permits a mutable object-allocation
    callback, so the source-evidence layer records this theorem instead of
    silently assuming failure stability. *)
Theorem compact_transient_allocation_failure_counterexample :
  forall operation left right,
    compact_binary_contract operation left right CBOFallback /\
    compact_binary_contract operation left right
      (CBOValue (denote_compact_binary operation left right)) /\
    compact_binary_contract operation left right CBOFallback /\
    ~ compact_binary_runtime_coupling CBOFallback
        (CBOValue (denote_compact_binary operation left right))
        CBOFallback /\
    compact_binary_dispatch_observation CBOFallback
        (CBOValue (denote_compact_binary operation left right)) <>
      CBOFallback.
Proof.
  intros operation left right. repeat split.
  - right. reflexivity.
  - left. reflexivity.
  - right. reflexivity.
  - cbn. discriminate.
  - cbn. discriminate.
Qed.

Theorem compact_binary_runtime_coupled_dispatch_agreement :
  forall fast_operation generic_operation left right fast
    generic_after_fallback generic_from_initial,
    compact_binary_contract fast_operation left right fast ->
    compact_binary_contract generic_operation left right
      generic_from_initial ->
    denote_compact_binary fast_operation left right =
      denote_compact_binary generic_operation left right ->
    compact_binary_runtime_coupling fast generic_after_fallback
      generic_from_initial ->
    compact_binary_dispatch_observation fast generic_after_fallback =
      generic_from_initial.
Proof.
  intros fast_operation generic_operation left right fast
    generic_after_fallback generic_from_initial
    Hfast Hgeneric Hoperations Hruntime_coupling.
  destruct Hfast as [Hfast_value | Hfast_fallback].
  - destruct Hgeneric as [Hgeneric_value | Hgeneric_fallback].
    + subst fast. subst generic_from_initial.
      rewrite Hoperations. reflexivity.
    + exfalso.
      rewrite Hfast_value in Hruntime_coupling. cbn in Hruntime_coupling.
      apply Hruntime_coupling.
      exact Hgeneric_fallback.
  - rewrite Hfast_fallback in Hruntime_coupling. cbn in Hruntime_coupling.
      subst fast. exact Hruntime_coupling.
Qed.

(** A vertical Clight certificate supplies contracts for all three concrete
    executions.  The after-fallback contract is logically implied by the
    runtime coupling and the direct contract, but retaining it as an explicit
    argument makes the concrete fallback execution a kernel-visible dependency
    of the composed specialization theorem. *)
Theorem compact_binary_three_run_dispatch_agreement :
  forall fast_operation generic_operation left right fast
    generic_after_fallback generic_from_initial,
    compact_binary_contract fast_operation left right fast ->
    compact_binary_contract generic_operation left right
      generic_after_fallback ->
    compact_binary_contract generic_operation left right
      generic_from_initial ->
    denote_compact_binary fast_operation left right =
      denote_compact_binary generic_operation left right ->
    compact_binary_runtime_coupling fast generic_after_fallback
      generic_from_initial ->
    compact_binary_dispatch_observation fast generic_after_fallback =
      generic_from_initial.
Proof.
  intros fast_operation generic_operation left right fast
    generic_after_fallback generic_from_initial Hfast Hafter Hdirect
    Hoperations Hcoupling.
  eapply compact_binary_runtime_coupled_dispatch_agreement; eauto.
Qed.

(** Resource allocation is an external effect in the CompCert model.  The
    resource-abstracted observation profile therefore compares a concrete
    specialized execution with the set of value-or-resource-error outcomes
    admitted by the guard-selected generic C path, rather than requiring two
    independently quantified allocator executions to make the same choice.

    This lemma is the important distinction: it needs the C-derived contracts
    for the fast action and the generic execution actually reached after a
    fast miss, but it needs no three-run allocator-coupling assumption.  A
    strict profile that observes allocator callback state still needs
    [compact_binary_runtime_coupling] (and the counterexample above shows why). *)
Theorem compact_binary_resource_abstracted_dispatch_contract :
  forall fast_operation generic_operation left right fast
    generic_after_fallback,
    compact_binary_contract fast_operation left right fast ->
    compact_binary_contract generic_operation left right
      generic_after_fallback ->
    denote_compact_binary fast_operation left right =
      denote_compact_binary generic_operation left right ->
    compact_binary_contract generic_operation left right
      (compact_binary_dispatch_observation fast generic_after_fallback).
Proof.
  intros fast_operation generic_operation left right fast
    generic_after_fallback Hfast Hgeneric Hoperations.
  destruct Hfast as [Hfast_value | Hfast_fallback].
  - subst fast. cbn. left. now rewrite Hoperations.
  - subst fast. cbn. exact Hgeneric.
Qed.

Theorem same_visible_observation_agrees :
  forall observation,
    observations_agree observation observation.
Proof. reflexivity. Qed.

Section ClightObservationBridge.
  Variable function_entry :
    genv -> function -> list Values.val -> Memory.Mem.mem ->
    env -> temp_env -> Memory.Mem.mem -> Prop.
  Variable ge : genv.

  Lemma sem_cast_tulong_to_tulong_identity :
    forall value m result,
      Cop.sem_cast value tulong tulong m = Some result ->
      result = value.
  Proof.
    intros value m result Hcast.
    destruct value; cbn in Hcast; try discriminate;
      inversion Hcast; reflexivity.
  Qed.

  Lemma outcome_result_tulong_identity :
    forall value m result,
      ClightBigstep.outcome_result_value
        (ClightBigstep.Out_return (Some (value, tulong)))
        tulong result m ->
      result = value.
  Proof.
    intros value m result Houtcome.
    cbn in Houtcome. destruct Houtcome as [_ Hcast].
    eapply sem_cast_tulong_to_tulong_identity; exact Hcast.
  Qed.

  Definition statement_always_normal (statement : statement) : Prop :=
    forall e le m trace le' m' outcome,
      ClightBigstep.exec_stmt function_entry ge
        e le m statement trace le' m' outcome ->
      outcome = ClightBigstep.Out_normal.

  Lemma compact_decode_call_always_normal :
    forall descriptor result operand,
      statement_always_normal
        (compact_decode_call descriptor result operand).
  Proof.
    intros descriptor result operand e le m trace le' m' outcome Hexec.
    inversion Hexec. reflexivity.
  Qed.

  Lemma compact_box_call_always_normal :
    forall descriptor,
      statement_always_normal (compact_box_call descriptor).
  Proof.
    intros descriptor e le m trace le' m' outcome Hexec.
    inversion Hexec. reflexivity.
  Qed.

  Lemma compact_set_always_normal :
    forall descriptor,
      statement_always_normal
        (Sset (cbd_value descriptor)
          (Ebinop (clight_binary_operator (cbd_operation descriptor))
            (Etempvar (cbd_decoded_left descriptor) tlong)
            (Etempvar (cbd_decoded_right descriptor) tlong)
            tlong)).
  Proof.
    intros descriptor e le m trace le' m' outcome Hexec.
    inversion Hexec. reflexivity.
  Qed.

  Lemma statement_sequence_always_normal :
    forall first second,
      statement_always_normal first ->
      statement_always_normal second ->
      statement_always_normal (Ssequence first second).
  Proof.
    intros first second Hfirst Hsecond e le m trace le' m' outcome Hexec.
    inversion Hexec; subst.
    - eapply Hsecond; eauto.
    - exfalso.
      match goal with
      | Hnon : ?outcome0 <> ClightBigstep.Out_normal |- _ =>
          match goal with
          | Hfirst_exec : ClightBigstep.exec_stmt
              _ _ _ _ _ first _ _ _ ?outcome1 |- _ =>
              unify outcome0 outcome1;
              apply Hnon; eapply Hfirst; exact Hfirst_exec
          end
      end.
  Qed.

  Lemma exec_sequence_with_normal_prefix :
    forall first second e le m trace le' m' outcome,
      statement_always_normal first ->
      ClightBigstep.exec_stmt function_entry ge
        e le m (Ssequence first second) trace le' m' outcome ->
      exists first_trace first_le first_m second_trace,
        ClightBigstep.exec_stmt function_entry ge
          e le m first first_trace first_le first_m
          ClightBigstep.Out_normal /\
        ClightBigstep.exec_stmt function_entry ge
          e first_le first_m second second_trace le' m' outcome.
  Proof.
    intros first second e le m trace le' m' outcome Hnormal Hexec.
    inversion Hexec; subst.
    - repeat eexists; eauto.
    - exfalso.
      match goal with
      | Hnon : ?outcome0 <> ClightBigstep.Out_normal |- _ =>
          match goal with
          | Hfirst_exec : ClightBigstep.exec_stmt
              _ _ _ _ _ first _ _ _ ?outcome1 |- _ =>
              unify outcome0 outcome1;
              apply Hnon; eapply Hnormal; exact Hfirst_exec
          end
      end.
  Qed.

  Lemma eval_lvalue_tempvar_absurd :
    forall e le m identifier ty block offset bitfield,
      ~ Clight.eval_lvalue ge e le m
          (Etempvar identifier ty) block offset bitfield.
  Proof. intros e le m identifier ty block offset bitfield Heval; inv Heval. Qed.

  Lemma eval_lvalue_binop_absurd :
    forall e le m op left right ty block offset bitfield,
      ~ Clight.eval_lvalue ge e le m
          (Ebinop op left right ty) block offset bitfield.
  Proof. intros e le m op left right ty block offset bitfield Heval; inv Heval. Qed.

  Lemma eval_tempvar_inv :
    forall e le m identifier ty value,
      Clight.eval_expr ge e le m (Etempvar identifier ty) value ->
      Maps.PTree.get identifier le = Some value.
  Proof.
    intros e le m identifier ty value Heval.
    inversion Heval; subst; try congruence.
    exfalso. eapply eval_lvalue_tempvar_absurd; eauto.
  Qed.

  Lemma eval_classifier_temp_branch :
    forall e le m identifier predicate value branch,
      Maps.PTree.get identifier le =
        Some (Values.Val.of_bool predicate) ->
      Clight.eval_expr ge e le m (Etempvar identifier tint) value ->
      Cop.bool_val value tint m = Some branch ->
      branch = predicate.
  Proof.
    intros e le m identifier predicate value branch
      Hlookup Heval Hbool.
    pose proof (eval_tempvar_inv e le m identifier tint value Heval)
      as Hvalue.
    assert (value = Values.Val.of_bool predicate) by congruence.
    subst value. unfold Values.Val.of_bool in *.
    destruct predicate; cbn in Hbool; inversion Hbool; reflexivity.
  Qed.

  Lemma eval_classifier_notbool_branch :
    forall e le m identifier predicate value branch,
      Maps.PTree.get identifier le =
        Some (Values.Val.of_bool predicate) ->
      Clight.eval_expr ge e le m
        (Eunop Onotbool (Etempvar identifier tint) tint) value ->
      Cop.bool_val value tint m = Some branch ->
      branch = negb predicate.
  Proof.
    intros e le m identifier predicate value branch
      Hlookup Heval Hbool.
    inversion Heval; subst.
    - match goal with
      | Hinner : Clight.eval_expr _ _ _ _
          (Etempvar identifier tint) ?source,
        Hop : Cop.sem_unary_operation Onotbool ?source _ _ =
          Some value |- _ =>
          pose proof (eval_tempvar_inv e le m identifier tint source Hinner)
            as Hsource;
          assert (source = Values.Val.of_bool predicate) by congruence;
          subst source;
          unfold Values.Val.of_bool in *;
          destruct predicate; cbn in Hop; inversion Hop; subst;
            cbn in Hbool; inversion Hbool; reflexivity
      end.
    - match goal with
      | Hbad : Clight.eval_lvalue _ _ _ _ (Eunop _ _ _) _ _ _ |- _ =>
          inversion Hbad
      end.
  Qed.

  Lemma eval_binop_inv :
    forall e le m op left right ty value,
      Clight.eval_expr ge e le m (Ebinop op left right ty) value ->
      exists left_value right_value,
        Clight.eval_expr ge e le m left left_value /\
        Clight.eval_expr ge e le m right right_value /\
        sem_binary_operation ge op
          left_value (typeof left) right_value (typeof right) m = Some value.
  Proof.
    intros e le m op left right ty value Heval.
    inversion Heval; subst.
    - repeat eexists; eauto.
    - exfalso. eapply eval_lvalue_binop_absurd; eauto.
  Qed.

  Lemma eval_compact_binary_expression :
    forall descriptor e le m left right value,
      Maps.PTree.get (cbd_decoded_left descriptor) le =
        Some (Values.Vlong left) ->
      Maps.PTree.get (cbd_decoded_right descriptor) le =
        Some (Values.Vlong right) ->
      Clight.eval_expr ge e le m
        (Ebinop (clight_binary_operator (cbd_operation descriptor))
          (Etempvar (cbd_decoded_left descriptor) tlong)
          (Etempvar (cbd_decoded_right descriptor) tlong)
          tlong)
        value ->
      value = Values.Vlong
        (eval_compcert_int64 (cbd_operation descriptor) left right).
  Proof.
    intros descriptor e le m left right value Hleft Hright Heval.
    destruct (eval_binop_inv _ _ _ _ _ _ _ _ Heval)
      as (left_value & right_value & Hleft_eval & Hright_eval & Hoperation).
    pose proof (eval_tempvar_inv _ _ _ _ _ _ Hleft_eval) as Hleft_value.
    pose proof (eval_tempvar_inv _ _ _ _ _ _ Hright_eval) as Hright_value.
    assert (left_value = Values.Vlong left) by congruence.
    assert (right_value = Values.Vlong right) by congruence.
    subst left_value. subst right_value.
    rewrite compcert_sem_binary_operation_long in Hoperation.
    inv Hoperation. reflexivity.
  Qed.

  (** A relation of this type is the only abstraction boundary between a
      concrete CompCert memory/value pair and the payload visible to the
      specialization proof.  It is shared by every helper; it is not a
      helper-specific mathematical implementation. *)
  Definition compact_c_value_relation : Type :=
    Memory.Mem.mem -> Values.val -> Z -> Prop.

  Definition compact_c_value_relation_nonnull
      (represents : compact_c_value_relation) : Prop :=
    forall memory pointer mathematical,
      represents memory pointer mathematical ->
      pointer <> Values.Vnullptr.

  (** [_PyStackRef] is a tagged machine-word carrier in the configured
      CPython builds, but the tag itself is not observable by Python code.
      Stock CompCert intentionally keeps C pointers abstract, so it cannot
      evaluate the source expression [(uintptr_t)obj | 1] as integer
      arithmetic.  We therefore cross that one ABI boundary with a typed
      quotient: retain the concrete CompCert object pointer and the ownership
      tag separately, then erase only the tag at observation time.

      The source-evidence layer accepts this quotient only after checking the
      complete configured definitions of [FromPyObjectBorrow],
      [FromPyObjectStealMortal], [FromPyObjectSteal], [IsNull], and
      [AsPyObjectBorrow].  These definitions are shared runtime semantics,
      never a helper-specific result contract. *)
  Inductive compact_stackref_value : Type :=
  | CompactStackRefNull
  | CompactStackRefObject
      (object_pointer : Values.val) (embedded_refcount_tag : bool).

  Definition compact_stackref_observe
      (stackref : compact_stackref_value) : Values.val :=
    match stackref with
    | CompactStackRefNull => Values.Vnullptr
    | CompactStackRefObject pointer _ => pointer
    end.

  Definition compact_stackref_from_object_borrow
      (pointer : Values.val) : compact_stackref_value :=
    CompactStackRefObject pointer true.

  Definition compact_stackref_from_object_steal_mortal
      (pointer : Values.val) : compact_stackref_value :=
    CompactStackRefObject pointer false.

  Definition compact_stackref_from_object_steal
      (pointer : Values.val) (object_has_immortal_tag : bool)
      : compact_stackref_value :=
    CompactStackRefObject pointer object_has_immortal_tag.

  Definition compact_stackref_observation_normalization_contract : Prop :=
    compact_stackref_observe CompactStackRefNull = Values.Vnullptr /\
    (forall pointer,
      compact_stackref_observe
        (compact_stackref_from_object_borrow pointer) = pointer) /\
    (forall pointer,
      compact_stackref_observe
        (compact_stackref_from_object_steal_mortal pointer) = pointer) /\
    (forall pointer object_has_immortal_tag,
      compact_stackref_observe
        (compact_stackref_from_object_steal
          pointer object_has_immortal_tag) = pointer).

  Theorem compact_stackref_observation_normalization :
    compact_stackref_observation_normalization_contract.
  Proof.
    repeat split; reflexivity.
  Qed.

  Theorem compact_stackref_observation_erases_only_ownership_tag :
    forall pointer first_tag second_tag,
      compact_stackref_observe
        (CompactStackRefObject pointer first_tag) =
      compact_stackref_observe
        (CompactStackRefObject pointer second_tag).
  Proof.
    reflexivity.
  Qed.

  Theorem compact_stackref_observation_preserves_nonnull_object :
    forall pointer tag,
      pointer <> Values.Vnullptr ->
      compact_stackref_observe (CompactStackRefObject pointer tag) <>
        Values.Vnullptr.
  Proof.
    intros pointer tag Hnonnull. exact Hnonnull.
  Qed.

  (** A small integer is observed by the concrete address computation in
      CPython's source-bound small-int provider.  This relation deliberately
      reuses Clight expression evaluation instead of assigning a mathematical
      denotation to [get_small_int].  The one common representation boundary
      says that table index [-5 + (5 + value)] is the integer [value]. *)
  Definition compact_small_provider_relation
      (descriptor : compact_small_provider_descriptor)
      : compact_c_value_relation :=
    fun memory pointer mathematical =>
      pointer <> Values.Vnullptr /\
      exists machine,
          Int64.signed machine = mathematical /\
          Clight.eval_expr ge Clight.empty_env
            (Maps.PTree.set (cspd_value descriptor) (Values.Vlong machine)
              (Maps.PTree.empty Values.val))
            memory (compact_small_provider_expression descriptor) pointer.

  Theorem compact_small_provider_relation_nonnull :
    forall descriptor,
      compact_c_value_relation_nonnull
        (compact_small_provider_relation descriptor).
  Proof.
    intros descriptor memory pointer mathematical Hrepresents.
    exact (proj1 Hrepresents).
  Qed.

  Inductive compact_binary_return_observes
      (represents : compact_c_value_relation)
      (memory : Memory.Mem.mem)
      (result : Values.val)
      (payload : Z) : compact_binary_observation -> Prop :=
  | compact_binary_return_observes_value :
      result <> Values.Vnullptr ->
      represents memory result payload ->
      compact_binary_return_observes represents memory result payload
        (CBOValue payload)
  | compact_binary_return_observes_fallback :
      result = Values.Vnullptr ->
      compact_binary_return_observes represents memory result payload
        CBOFallback.

  (** The visible result is selected from the concrete C return value, not
      supplied by a helper contract or by a caller-provided functional model.
      A non-NULL return is observed through CPython's compiled decoder. *)
  Definition compact_result_observation
      (result : Values.val) (payload : Z) : compact_binary_observation :=
    if Values.Val.eq result Values.Vnullptr
    then CBOFallback
    else CBOValue payload.

  Lemma compact_binary_result_observes_concrete_projection :
    forall represents memory result payload,
      result = Values.Vnullptr \/
      (result <> Values.Vnullptr /\ represents memory result payload) ->
      compact_binary_return_observes represents memory result payload
        (compact_result_observation result payload).
  Proof.
    intros represents memory result payload Hresult.
    unfold compact_result_observation.
    destruct (Values.Val.eq result Values.Vnullptr) as [Hnull | Hnonnull].
    - apply compact_binary_return_observes_fallback. exact Hnull.
    - apply compact_binary_return_observes_value.
      + exact Hnonnull.
      + destruct Hresult as [Hnull | [_ Hrepresents]].
        * contradiction.
        * exact Hrepresents.
  Qed.

  Lemma compact_result_observation_builds_contract :
    forall operation left right
      (represents : compact_c_value_relation)
      (memory : Memory.Mem.mem) (result : Values.val),
      result = Values.Vnullptr \/
      (result <> Values.Vnullptr /\
       represents memory result
         (denote_compact_binary operation left right)) ->
      compact_binary_contract operation left right
        (compact_result_observation result
          (denote_compact_binary operation left right)).
  Proof.
    intros operation left right represents memory result Hresult.
    unfold compact_result_observation.
    destruct (Values.Val.eq result Values.Vnullptr) as [Hnull | Hnonnull].
    - right. reflexivity.
    - left. reflexivity.
  Qed.

  Lemma compact_binary_return_builds_contract :
    forall operation left right represents memory result,
      result = Values.Vnullptr \/
      (result <> Values.Vnullptr /\
       represents memory result
         (denote_compact_binary operation left right)) ->
      exists observation,
        compact_binary_return_observes represents memory result
          (denote_compact_binary operation left right) observation /\
        compact_binary_contract operation left right observation.
  Proof.
    intros operation left right represents memory result Hresult.
    destruct Hresult as [Hnull | Hvalue].
    - exists CBOFallback. split.
      + apply compact_binary_return_observes_fallback. exact Hnull.
      + right. reflexivity.
    - destruct Hvalue as [Hnonnull Hrepresents].
      exists (CBOValue (denote_compact_binary operation left right)).
      split.
      + apply compact_binary_return_observes_value; assumption.
      + left. reflexivity.
  Qed.

  (** Reusable decoder-call interface.  Current generated programs resolve the
      decoder to an internal Clight function; this relation packages its
      read-only result for the enclosing helper proof. *)
  Definition compact_decoder_atom_spec
      (descriptor : compact_binary_descriptor)
      (represents : compact_c_value_relation) : Prop :=
    forall e le m operand result pointer payload trace le' m' outcome,
      Maps.PTree.get operand le = Some pointer ->
      represents m pointer payload ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (compact_decode_call descriptor result operand)
        trace le' m' outcome ->
      le' = Maps.PTree.set result
        (Values.Vlong (Int64.repr payload)) le /\
      m' = m.

  (** Define the observed payload of a C pointer by the actual decoder call,
      rather than by a handwritten Python-level interpretation of PyLong
      fields.  This is the observation boundary requested by the upper proof:
      pointer identity and object layout remain hidden, while the value read by
      CPython's own decoder is observable. *)
  Definition compact_decoder_observation_relation
      (descriptor : compact_binary_descriptor) : compact_c_value_relation :=
    fun memory pointer payload =>
      pointer <> Values.Vnullptr /\
      forall e le operand result trace le' memory' outcome,
          Maps.PTree.get operand le = Some pointer ->
          ClightBigstep.exec_stmt function_entry ge e le memory
            (compact_decode_call descriptor result operand)
            trace le' memory' outcome ->
          le' = Maps.PTree.set result
            (Values.Vlong (Int64.repr payload)) le /\
          memory' = memory.

  Theorem compact_decoder_observation_relation_nonnull :
    forall descriptor,
      compact_c_value_relation_nonnull
        (compact_decoder_observation_relation descriptor).
  Proof.
    intros descriptor memory pointer mathematical Hrepresents.
    exact (proj1 Hrepresents).
  Qed.

  Theorem compact_decoder_observation_relation_establishes_atom_spec :
    forall descriptor,
      compact_decoder_atom_spec descriptor
        (compact_decoder_observation_relation descriptor).
  Proof.
    intros descriptor e le m operand result pointer payload trace le' m'
      outcome Hlookup Hrepresents Hexec.
    eapply (proj2 Hrepresents); eauto.
  Qed.

  (** Output representation is intentionally induced by the standalone
      two-digit observer, not by the helper's one-digit release decoder. *)
  Definition compact_output_observation_relation
      (descriptor : compact_observer_call_descriptor)
      : compact_c_value_relation :=
    fun memory pointer payload =>
      pointer <> Values.Vnullptr /\
      forall e le operand result trace le' memory' outcome,
          Maps.PTree.get operand le = Some pointer ->
          ClightBigstep.exec_stmt function_entry ge e le memory
            (compact_observer_call descriptor result operand)
            trace le' memory' outcome ->
          le' = Maps.PTree.set result
            (Values.Vlong (Int64.repr payload)) le /\
          memory' = memory.

  Theorem compact_output_observation_relation_nonnull :
    forall descriptor,
      compact_c_value_relation_nonnull
        (compact_output_observation_relation descriptor).
  Proof.
    intros descriptor memory pointer mathematical Hrepresents.
    exact (proj1 Hrepresents).
  Qed.

  (** Reusable boxer-call interface.  Current generated programs resolve the
      complete fast and generic boxer controls to internal Clight functions.
      This interface is retained while their remaining stateful runtime
      primitives are related to the observation model. Successful boxing may allocate;
      a fast null remains a non-raising specialization fallback. *)
  Definition compact_boxer_atom_spec
      (descriptor : compact_binary_descriptor)
      (represents : compact_c_value_relation) : Prop :=
    forall e le m machine_payload mathematical_payload trace le' m' outcome,
      Maps.PTree.get (cbd_boxer descriptor) e = None ->
      Maps.PTree.get (cbd_value descriptor) le =
        Some (Values.Vlong machine_payload) ->
      Int64.signed machine_payload = mathematical_payload ->
      compact_two_digit_payload mathematical_payload ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (compact_box_call descriptor) trace le' m' outcome ->
      le' = Maps.PTree.set (cbd_boxed descriptor)
        Values.Vnullptr le \/
      exists pointer,
        pointer <> Values.Vnullptr /\
        le' = Maps.PTree.set (cbd_boxed descriptor) pointer le /\
        represents m' pointer mathematical_payload.

  Definition compact_direct_boxer_atom_spec
      (descriptor : compact_binary_descriptor)
      (represents : compact_c_value_relation) : Prop :=
    forall e le m left right trace le' m' outcome,
      Maps.PTree.get (cbd_boxer descriptor) e = None ->
      Maps.PTree.get (cbd_decoded_left descriptor) le =
        Some (Values.Vlong left) ->
      Maps.PTree.get (cbd_decoded_right descriptor) le =
        Some (Values.Vlong right) ->
      compact_two_digit_payload
        (Int64.signed
          (eval_compcert_int64 (cbd_operation descriptor) left right)) ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (compact_direct_box_call descriptor) trace le' m' outcome ->
      le' = Maps.PTree.set (cbd_boxed descriptor)
        Values.Vnullptr le \/
      exists pointer,
        pointer <> Values.Vnullptr /\
        le' = Maps.PTree.set (cbd_boxed descriptor) pointer le /\
        represents m' pointer
          (Int64.signed
            (eval_compcert_int64 (cbd_operation descriptor) left right)).

  (** A lower contract for the actual internal boxer function.  Unlike
      [compact_boxer_atom_spec], it speaks directly about CompCert
      [eval_funcall].  The lifting theorem below discharges symbol lookup,
      argument evaluation, and destination-temp update from the real Clight
      call site. *)
  Definition compact_internal_boxer_result_spec
      (boxer : function) (represents : compact_c_value_relation) : Prop :=
    forall m machine_payload mathematical_payload trace m' result,
      Int64.signed machine_payload = mathematical_payload ->
      compact_two_digit_payload mathematical_payload ->
      ClightBigstep.eval_funcall function_entry ge m
        (Internal boxer) [Values.Vlong machine_payload]
        trace m' result ->
      result = Values.Vnullptr \/
      (result <> Values.Vnullptr /\
       represents m' result mathematical_payload).

  Definition compact_internal_unary_provider_result_spec
      (provider : function) (represents : compact_c_value_relation) : Prop :=
    forall m machine_payload mathematical_payload trace m' result,
      Int64.signed machine_payload = mathematical_payload ->
      ClightBigstep.eval_funcall function_entry ge m
        (Internal provider) [Values.Vlong machine_payload]
        trace m' result ->
      result = Values.Vnullptr \/
      (result <> Values.Vnullptr /\
       represents m' result mathematical_payload).

  Definition compact_internal_guarded_boxer_result_spec
      (boxer : function) (represents : compact_c_value_relation) : Prop :=
    forall m machine_payload mathematical_payload trace m' result,
      Int64.signed machine_payload = mathematical_payload ->
      compact_payload mathematical_payload ->
      ClightBigstep.eval_funcall function_entry ge m
        (Internal boxer) [Values.Vlong machine_payload]
        trace m' result ->
      result = Values.Vnullptr \/
      (result <> Values.Vnullptr /\
       represents m' result mathematical_payload).

  Definition compact_unary_box_statement
      (runtime : compact_boxer_runtime_descriptor)
      (callee payload_temp result_temp : ident) : statement :=
    Scall (Some result_temp)
      (Evar callee
        (Tfunction [tlong] (compact_long_pointer_type runtime) cc_default))
      [Etempvar payload_temp tlong].

  Definition compact_medium_classifier_statement
      (runtime : compact_boxer_runtime_descriptor)
      (payload_temp result_temp : ident) : statement :=
    Scall (Some result_temp)
      (Evar (cbrd_is_medium runtime)
        (Tfunction [tlong] tint cc_default))
      [Etempvar payload_temp tlong].

  Definition compact_medium_classifier_atom_spec
      (runtime : compact_boxer_runtime_descriptor)
      (payload_temp result_temp : ident) : Prop :=
    forall e le m machine trace le' m' outcome,
      Maps.PTree.get (cbrd_is_medium runtime) e = None ->
      Maps.PTree.get payload_temp le = Some (Values.Vlong machine) ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (compact_medium_classifier_statement runtime payload_temp result_temp)
        trace le' m' outcome ->
      le' = Maps.PTree.set result_temp
        (Values.Val.of_bool (compact_medium_classifier_machine_test machine))
        le /\
      m' = m.

  (** Common observation interface for the small- and large-integer runtime
      providers.  It is stated over the real Clight call statement, so symbol
      lookup, ABI casts, the external/internal call, memory transition, and
      destination-temp update stay inside CompCert semantics. *)
  Definition compact_unary_box_atom_spec
      (runtime : compact_boxer_runtime_descriptor)
      (callee payload_temp result_temp : ident)
      (represents : compact_c_value_relation) : Prop :=
    forall e le m machine_payload mathematical_payload trace le' m' outcome,
      Maps.PTree.get callee e = None ->
      Maps.PTree.get payload_temp le =
        Some (Values.Vlong machine_payload) ->
      Int64.signed machine_payload = mathematical_payload ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (compact_unary_box_statement runtime callee payload_temp result_temp)
        trace le' m' outcome ->
      exists result,
        le' = Maps.PTree.set result_temp result le /\
        (result = Values.Vnullptr \/
         (result <> Values.Vnullptr /\
          represents m' result mathematical_payload)).

  Definition compact_two_digit_unary_box_atom_spec
      (runtime : compact_boxer_runtime_descriptor)
      (callee payload_temp result_temp : ident)
      (represents : compact_c_value_relation) : Prop :=
    forall e le m machine_payload mathematical_payload trace le' m' outcome,
      Maps.PTree.get callee e = None ->
      Maps.PTree.get payload_temp le =
        Some (Values.Vlong machine_payload) ->
      Int64.signed machine_payload = mathematical_payload ->
      compact_two_digit_payload mathematical_payload ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (compact_unary_box_statement runtime callee payload_temp result_temp)
        trace le' m' outcome ->
      exists result,
        le' = Maps.PTree.set result_temp result le /\
        (result = Values.Vnullptr \/
         (result <> Values.Vnullptr /\
          represents m' result mathematical_payload)).

  Definition compact_large_unary_box_atom_spec
      (runtime : compact_boxer_runtime_descriptor)
      (callee payload_temp result_temp : ident)
      (represents : compact_c_value_relation) : Prop :=
    forall e le m machine_payload mathematical_payload trace le' m' outcome,
      Maps.PTree.get callee e = None ->
      Maps.PTree.get payload_temp le =
        Some (Values.Vlong machine_payload) ->
      Int64.signed machine_payload = mathematical_payload ->
      compact_two_digit_payload mathematical_payload ->
      ~ compact_payload mathematical_payload ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (compact_unary_box_statement runtime callee payload_temp result_temp)
        trace le' m' outcome ->
      exists result,
        le' = Maps.PTree.set result_temp result le /\
        (result = Values.Vnullptr \/
         (result <> Values.Vnullptr /\
          represents m' result mathematical_payload)).

  Definition compact_guarded_unary_box_atom_spec
      (runtime : compact_boxer_runtime_descriptor)
      (callee payload_temp result_temp : ident)
      (represents : compact_c_value_relation) : Prop :=
    forall e le m machine_payload mathematical_payload trace le' m' outcome,
      Maps.PTree.get callee e = None ->
      Maps.PTree.get payload_temp le =
        Some (Values.Vlong machine_payload) ->
      Int64.signed machine_payload = mathematical_payload ->
      compact_payload mathematical_payload ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (compact_unary_box_statement runtime callee payload_temp result_temp)
        trace le' m' outcome ->
      exists result,
        le' = Maps.PTree.set result_temp result le /\
        (result = Values.Vnullptr \/
         (result <> Values.Vnullptr /\
          represents m' result mathematical_payload)).

  Definition compact_write_medium_statement
      (runtime : compact_boxer_runtime_descriptor)
      (value_temp payload_temp : ident) : statement :=
    Scall None
      (Evar (cbrd_write_medium runtime)
        (Tfunction
          [compact_long_pointer_type runtime; tlong] tvoid cc_default))
      [Etempvar value_temp (compact_long_pointer_type runtime);
       Etempvar payload_temp tlong].

  Definition compact_write_large_statement
      (descriptor : compact_large_boxer_descriptor) : statement :=
    Scall None
      (Evar (clbd_writer descriptor)
        (Tfunction
          [compact_large_boxer_pointer_type descriptor; tlong]
          tvoid cc_default))
      [Etempvar (clbd_value descriptor)
        (compact_large_boxer_pointer_type descriptor);
       Etempvar (clbd_payload descriptor) tlong].

  Definition compact_guarded_write_large_atom_spec
      (descriptor : compact_large_boxer_descriptor)
      (represents : compact_c_value_relation) : Prop :=
    forall e le m pointer machine_payload mathematical_payload
      trace le' m' outcome,
      Maps.PTree.get (clbd_writer descriptor) e = None ->
      Maps.PTree.get (clbd_value descriptor) le = Some pointer ->
      Maps.PTree.get (clbd_payload descriptor) le =
        Some (Values.Vlong machine_payload) ->
      Int64.signed machine_payload = mathematical_payload ->
      compact_two_digit_payload mathematical_payload ->
      ~ compact_payload mathematical_payload ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (compact_write_large_statement descriptor)
        trace le' m' outcome ->
      le' = le /\ represents m' pointer mathematical_payload.

  (** The payload writer is the only memory-mutating observation atom needed
      to establish the unary result property of the medium boxer.  Allocation
      and freelist choices affect which pointer is used, but not the value
      observed after this compiled writer returns. *)
  Definition compact_write_medium_atom_spec
      (runtime : compact_boxer_runtime_descriptor)
      (value_temp payload_temp : ident)
      (represents : compact_c_value_relation) : Prop :=
    forall e le m pointer machine_payload mathematical_payload
      trace le' m' outcome,
      Maps.PTree.get (cbrd_write_medium runtime) e = None ->
      Maps.PTree.get value_temp le = Some pointer ->
      Maps.PTree.get payload_temp le =
        Some (Values.Vlong machine_payload) ->
      Int64.signed machine_payload = mathematical_payload ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (compact_write_medium_statement runtime value_temp payload_temp)
        trace le' m' outcome ->
      le' = le /\ represents m' pointer mathematical_payload.

  (** Domain-accurate form of the writer contract.  The C writer is reached
      only after [_CRIS_is_medium_int] succeeds; requiring correctness for an
      arbitrary [int64_t] would be stronger than the source program and is in
      fact false because the object contains only one 30-bit digit. *)
  Definition compact_guarded_write_medium_atom_spec
      (runtime : compact_boxer_runtime_descriptor)
      (value_temp payload_temp : ident)
      (represents : compact_c_value_relation) : Prop :=
    forall e le m pointer machine_payload mathematical_payload
      trace le' m' outcome,
      Maps.PTree.get (cbrd_write_medium runtime) e = None ->
      Maps.PTree.get value_temp le = Some pointer ->
      Maps.PTree.get payload_temp le =
        Some (Values.Vlong machine_payload) ->
      Int64.signed machine_payload = mathematical_payload ->
      compact_payload mathematical_payload ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (compact_write_medium_statement runtime value_temp payload_temp)
        trace le' m' outcome ->
      le' = le /\ represents m' pointer mathematical_payload.

  (** Lower contract for the internal Clight writer.  A generated certificate
      will bind the call symbol to the extracted function and prove this
      contract from its body, the object-layout receipt, and the common output
      observer. *)
  Definition compact_internal_medium_writer_result_spec
      (writer : function) (represents : compact_c_value_relation) : Prop :=
    forall m pointer machine_payload mathematical_payload trace m' result,
      Int64.signed machine_payload = mathematical_payload ->
      compact_payload mathematical_payload ->
      ClightBigstep.eval_funcall function_entry ge m
        (Internal writer) [pointer; Values.Vlong machine_payload]
        trace m' result ->
      represents m' pointer mathematical_payload.

  Definition compact_internal_large_writer_result_spec
      (writer : function) (represents : compact_c_value_relation) : Prop :=
    forall m pointer machine_payload mathematical_payload trace m' result,
      Int64.signed machine_payload = mathematical_payload ->
      compact_two_digit_payload mathematical_payload ->
      ~ compact_payload mathematical_payload ->
      ClightBigstep.eval_funcall function_entry ge m
        (Internal writer) [pointer; Values.Vlong machine_payload]
        trace m' result ->
      represents m' pointer mathematical_payload.

  Definition compact_internal_large_boxer_result_spec
      (boxer : function) (represents : compact_c_value_relation) : Prop :=
    forall m machine_payload mathematical_payload trace m' result,
      Int64.signed machine_payload = mathematical_payload ->
      compact_two_digit_payload mathematical_payload ->
      ~ compact_payload mathematical_payload ->
      ClightBigstep.eval_funcall function_entry ge m
        (Internal boxer) [Values.Vlong machine_payload]
        trace m' result ->
      result = Values.Vnullptr \/
      (result <> Values.Vnullptr /\
       represents m' result mathematical_payload).

  Definition compact_internal_medium_classifier_result_spec
      (classifier : function) : Prop :=
    forall m machine_payload trace m' result,
      ClightBigstep.eval_funcall function_entry ge m
        (Internal classifier) [Values.Vlong machine_payload]
        trace m' result ->
      m' = m /\
      result = Values.Val.of_bool
        (compact_medium_classifier_machine_test machine_payload).

  (** CPython's configured stack-reference/uintptr representation boundary.
      CompCert evaluates the cast itself; this common atom states only that
      the resulting C value preserves NULL-vs-represented-payload observation.
      It is shared by all boxers and is not a helper denotation. *)
  Definition compact_pointer_projection_atom_spec
      (runtime : compact_boxer_runtime_descriptor)
      (represents : compact_c_value_relation) : Prop :=
    forall e le m pointer_temp pointer projected mathematical_payload,
      Maps.PTree.get pointer_temp le = Some pointer ->
      Clight.eval_expr ge e le m
        (Ecast
          (Etempvar pointer_temp (compact_long_pointer_type runtime))
          tulong) projected ->
      (pointer = Values.Vnullptr \/
       (pointer <> Values.Vnullptr /\
        represents m pointer mathematical_payload)) ->
      projected = Values.Vnullptr \/
      (projected <> Values.Vnullptr /\
       represents m projected mathematical_payload).

  (** On CompCert's 64-bit target, a C pointer-to-[uintptr_t] cast preserves
      the symbolic [Values.val].  Consequently NULL-vs-object projection is a
      theorem of Clight expression evaluation, not a runtime contract that a
      generated specialization instance must supply. *)
  Lemma sem_cast_long_pointer_to_tulong_identity :
    forall runtime value m result,
      Cop.sem_cast value (compact_long_pointer_type runtime) tulong m =
        Some result ->
      result = value.
  Proof.
    intros runtime value m result Hcast.
    destruct value; cbn in Hcast; try discriminate;
      inversion Hcast; reflexivity.
  Qed.

  Theorem compact_pointer_projection_atom_spec_from_clight :
    forall runtime represents,
      compact_pointer_projection_atom_spec runtime represents.
  Proof.
    intros runtime represents e le m pointer_temp pointer projected
      mathematical_payload Hlookup Heval Hrepresented.
    inversion Heval; subst.
    - match goal with
      | Hinner : Clight.eval_expr _ _ _ _
          (Etempvar pointer_temp _) ?source,
        Hcast : Cop.sem_cast ?source _ _ _ = Some projected |- _ =>
          pose proof (eval_tempvar_inv _ _ _ _ _ _ Hinner) as Hsource;
          assert (source = pointer) by congruence;
          subst source;
          pose proof
            (sem_cast_long_pointer_to_tulong_identity
              runtime pointer m projected Hcast) as Hprojected;
          subst projected;
          exact Hrepresented
      end.
    - match goal with
      | Hbad : Clight.eval_lvalue _ _ _ _ (Ecast _ _) _ _ _ |- _ =>
          inversion Hbad
      end.
  Qed.

  Definition compact_fast_boxer_locals_well_formed
      (locals : compact_fast_boxer_locals) : Prop :=
    cfbl_payload locals <> cfbl_value locals /\
    cfbl_payload locals <> cfbl_t1 locals /\
    cfbl_payload locals <> cfbl_t2 locals /\
    cfbl_payload locals <> cfbl_t3 locals /\
    cfbl_payload locals <> cfbl_t4 locals /\
    cfbl_payload locals <> cfbl_t5 locals.

  Definition compact_generic_medium_locals_well_formed
      (locals : compact_generic_medium_locals) : Prop :=
    cgml_payload locals <> cgml_value locals /\
    cgml_payload locals <> cgml_t1 locals /\
    cgml_payload locals <> cgml_t2 locals.

  Definition compact_large_boxer_identifiers_well_formed
      (descriptor : compact_large_boxer_descriptor) : Prop :=
    clbd_payload descriptor <> clbd_value descriptor /\
    clbd_payload descriptor <> clbd_t1 descriptor /\
    clbd_value descriptor <> clbd_t1 descriptor.

  Definition compact_generic_boxer_locals_well_formed
      (locals : compact_generic_boxer_locals) : Prop :=
    cgbl_payload locals <> cgbl_t1 locals /\
    cgbl_payload locals <> cgbl_t2 locals /\
    cgbl_payload locals <> cgbl_t3 locals /\
    cgbl_payload locals <> cgbl_t4 locals /\
    cgbl_payload locals <> cgbl_t5 locals.

  Lemma compact_fast_boxer_entry_payload :
    forall runtime locals m e le m' machine_payload,
      compact_fast_boxer_locals_well_formed locals ->
      Clight.function_entry2 ge
        (compact_fast_boxer_function runtime locals)
        [Values.Vlong machine_payload] m e le m' ->
      e = Clight.empty_env /\
      m' = m /\
      Maps.PTree.get (cfbl_payload locals) le =
        Some (Values.Vlong machine_payload).
  Proof.
    intros runtime locals m e le m' machine_payload Hwell Hentry.
    cbn in Hentry.
    inversion Hentry as [Hvars Hparams Hdisjoint Halloc Hbind]; subst.
    inversion Halloc; subst.
    cbn in Hbind. inversion Hbind; subst.
    repeat split; try reflexivity.
    apply Maps.PTree.gss.
  Qed.

  Lemma compact_generic_medium_entry_payload :
    forall runtime locals m e le m' machine_payload,
      compact_generic_medium_locals_well_formed locals ->
      Clight.function_entry2 ge
        (compact_generic_medium_function runtime locals)
        [Values.Vlong machine_payload] m e le m' ->
      e = Clight.empty_env /\
      m' = m /\
      Maps.PTree.get (cgml_payload locals) le =
        Some (Values.Vlong machine_payload).
  Proof.
    intros runtime locals m e le m' machine_payload Hwell Hentry.
    cbn in Hentry.
    inversion Hentry as [Hvars Hparams Hdisjoint Halloc Hbind]; subst.
    inversion Halloc; subst.
    cbn in Hbind. inversion Hbind; subst.
    repeat split; try reflexivity.
    apply Maps.PTree.gss.
  Qed.

  Lemma compact_generic_boxer_entry_payload :
    forall runtime locals m e le m' machine_payload,
      compact_generic_boxer_locals_well_formed locals ->
      Clight.function_entry2 ge
        (compact_generic_boxer_function runtime locals)
        [Values.Vlong machine_payload] m e le m' ->
      e = Clight.empty_env /\
      m' = m /\
      Maps.PTree.get (cgbl_payload locals) le =
        Some (Values.Vlong machine_payload).
  Proof.
    intros runtime locals m e le m' machine_payload Hwell Hentry.
    cbn in Hentry.
    inversion Hentry as [Hvars Hparams Hdisjoint Halloc Hbind]; subst.
    inversion Halloc; subst.
    cbn in Hbind. inversion Hbind; subst.
    repeat split; try reflexivity.
    apply Maps.PTree.gss.
  Qed.

  Definition statement_preserves_temp
      (identifier : ident) (statement : statement) : Prop :=
    forall e le m trace le' m' outcome,
      ClightBigstep.exec_stmt function_entry ge e le m statement
        trace le' m' outcome ->
      Maps.PTree.get identifier le' = Maps.PTree.get identifier le.

  Lemma statement_skip_preserves_temp :
    forall identifier,
      statement_preserves_temp identifier Sskip.
  Proof.
    intros identifier e le m trace le' m' outcome Hexec.
    inversion Hexec. reflexivity.
  Qed.

  Lemma statement_return_preserves_temp :
    forall identifier expression,
      statement_preserves_temp identifier (Sreturn expression).
  Proof.
    intros identifier expression e le m trace le' m' outcome Hexec.
    inversion Hexec; reflexivity.
  Qed.

  Lemma statement_set_preserves_temp :
    forall identifier target expression,
      identifier <> target ->
      statement_preserves_temp identifier (Sset target expression).
  Proof.
    intros identifier target expression Hdistinct
      e le m trace le' m' outcome Hexec.
    inversion Hexec; subst. apply Maps.PTree.gso. exact Hdistinct.
  Qed.

  Lemma statement_call_preserves_temp :
    forall identifier result function_expression arguments,
      (match result with
       | None => True
       | Some target => identifier <> target
       end) ->
      statement_preserves_temp identifier
        (Scall result function_expression arguments).
  Proof.
    intros identifier result function_expression arguments Hdistinct
      e le m trace le' m' outcome Hexec.
    inversion Hexec; subst. unfold Clight.set_opttemp.
    destruct result as [target |].
    - apply Maps.PTree.gso. exact Hdistinct.
    - reflexivity.
  Qed.

  Lemma statement_call_preserves_lookup :
    forall identifier result function_expression arguments
      e le m trace le' m' outcome value,
      (match result with
       | None => True
       | Some target => identifier <> target
       end) ->
      Maps.PTree.get identifier le = Some value ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (Scall result function_expression arguments)
        trace le' m' outcome ->
      Maps.PTree.get identifier le' = Some value.
  Proof.
    intros identifier result function_expression arguments
      e le m trace le' m' outcome value Hdistinct Hlookup Hexec.
    rewrite (statement_call_preserves_temp identifier result
      function_expression arguments Hdistinct
      e le m trace le' m' outcome Hexec).
    exact Hlookup.
  Qed.

  Lemma statement_set_preserves_lookup :
    forall identifier target expression e le m trace le' m' outcome value,
      identifier <> target ->
      Maps.PTree.get identifier le = Some value ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (Sset target expression) trace le' m' outcome ->
      Maps.PTree.get identifier le' = Some value.
  Proof.
    intros identifier target expression e le m trace le' m' outcome value
      Hdistinct Hlookup Hexec.
    rewrite (statement_set_preserves_temp identifier target expression
      Hdistinct e le m trace le' m' outcome Hexec).
    exact Hlookup.
  Qed.

  Lemma ptree_lookup_after_other_set :
    forall identifier target (assigned value : Values.val)
      (le : temp_env),
      identifier <> target ->
      Maps.PTree.get identifier le = Some value ->
      Maps.PTree.get identifier (Maps.PTree.set target assigned le) =
        Some value.
  Proof.
    intros identifier target assigned le value Hdistinct Hlookup.
    rewrite Maps.PTree.gso; assumption.
  Qed.

  Lemma statement_sequence_preserves_temp :
    forall identifier first second,
      statement_preserves_temp identifier first ->
      statement_preserves_temp identifier second ->
      statement_preserves_temp identifier (Ssequence first second).
  Proof.
    intros identifier first second Hfirst Hsecond
      e le m trace le' m' outcome Hexec.
    inversion Hexec; subst.
    - transitivity (Maps.PTree.get identifier le1).
      + eapply Hsecond; eauto.
      + eapply Hfirst; eauto.
    - eapply Hfirst; eauto.
  Qed.

  Lemma statement_if_preserves_temp :
    forall identifier condition if_true if_false,
      statement_preserves_temp identifier if_true ->
      statement_preserves_temp identifier if_false ->
      statement_preserves_temp identifier
        (Sifthenelse condition if_true if_false).
  Proof.
    intros identifier condition if_true if_false Htrue Hfalse
      e le m trace le' m' outcome Hexec.
    inversion Hexec; subst.
    destruct b; [eapply Htrue | eapply Hfalse]; eauto.
  Qed.

  Lemma compact_fast_boxer_body_preserves_payload :
    forall runtime locals,
      compact_fast_boxer_locals_well_formed locals ->
      statement_preserves_temp (cfbl_payload locals)
        (fn_body (compact_fast_boxer_function runtime locals)).
  Proof.
    intros runtime locals Hwell.
    unfold compact_fast_boxer_locals_well_formed in Hwell.
    unfold compact_fast_boxer_function. cbn.
    repeat first
      [ apply statement_sequence_preserves_temp
      | apply statement_if_preserves_temp
      | apply statement_skip_preserves_temp
      | apply statement_return_preserves_temp
      | apply statement_call_preserves_temp
      | apply statement_set_preserves_temp ];
      cbn in *; tauto.
  Qed.

  Lemma compact_generic_medium_body_preserves_payload :
    forall runtime locals,
      compact_generic_medium_locals_well_formed locals ->
      statement_preserves_temp (cgml_payload locals)
        (fn_body (compact_generic_medium_function runtime locals)).
  Proof.
    intros runtime locals Hwell.
    unfold compact_generic_medium_locals_well_formed in Hwell.
    unfold compact_generic_medium_function. cbn.
    repeat first
      [ apply statement_sequence_preserves_temp
      | apply statement_if_preserves_temp
      | apply statement_skip_preserves_temp
      | apply statement_return_preserves_temp
      | apply statement_call_preserves_temp
      | apply statement_set_preserves_temp ];
      cbn in *; tauto.
  Qed.

  Lemma compact_generic_boxer_body_preserves_payload :
    forall runtime locals,
      compact_generic_boxer_locals_well_formed locals ->
      statement_preserves_temp (cgbl_payload locals)
        (fn_body (compact_generic_boxer_function runtime locals)).
  Proof.
    intros runtime locals Hwell.
    unfold compact_generic_boxer_locals_well_formed in Hwell.
    unfold compact_generic_boxer_function. cbn.
    repeat first
      [ apply statement_sequence_preserves_temp
      | apply statement_if_preserves_temp
      | apply statement_skip_preserves_temp
      | apply statement_return_preserves_temp
      | apply statement_call_preserves_temp ];
      cbn in *; tauto.
  Qed.

End ClightObservationBridge.

Theorem compact_small_provider_internal_result_from_clight :
  forall ge descriptor,
    @compact_internal_unary_provider_result_spec Clight.function_entry2 ge
      (compact_small_provider_function descriptor)
      (@compact_small_provider_relation ge descriptor).
Proof.
  intros ge descriptor m machine mathematical trace m' result
    Hsigned Hcall.
  inversion Hcall; subst.
  cbn in H0.
  inversion H0 as [Hvars Hparams Hdisjoint Halloc Hbind]; subst.
  inversion Halloc; subst.
  cbn in Hbind. inversion Hbind; subst.
  cbn in H1.
  inversion H1; subst.
  cbn in H4. inversion H4; subst.
  cbn in H2.
  unfold compact_small_provider_expression in H7.
  cbn in H7.
  inversion H7; subst.
  - inversion H9; subst.
    cbn in H3. inversion H3; subst; try discriminate.
    inversion H10; subst.
    + inversion H15; subst.
      * inversion H16; subst.
        -- rewrite Maps.PTree.gss in H13. inversion H13; subst.
           change (Some (Values.Vlong
             (Int64.add (Int64.repr 5) machine)) = Some v2) in H17.
           inversion H17; subst.
           cbn in H11.
           inversion H11; subst.
           cbn in H2. destruct H2 as [_ Hresult].
           inversion Hresult; subst.
           right. split.
           ++ discriminate.
           ++ unfold compact_small_provider_relation.
              split; [discriminate |].
              exists machine. split; [reflexivity | exact H7].
        -- match goal with
           | Hbad : Clight.eval_lvalue _ _ _ _
               (Etempvar _ _) _ _ _ |- _ => inversion Hbad
           end.
      * match goal with
        | Hbad : Clight.eval_lvalue _ _ _ _
            (Econst_int _ _) _ _ _ |- _ => inversion Hbad
        end.
    + match goal with
      | Hbad : Clight.eval_lvalue _ _ _ _
          (Ebinop _ _ _ _) _ _ _ |- _ => inversion Hbad
      end.
    + inversion H.
  - match goal with
    | Hbad : Clight.eval_lvalue _ _ _ _
        (Ebinop _ _ _ _) _ _ _ |- _ => inversion Hbad
    end.
Qed.

(** The canonical medium classifier is executable evidence for its domain:
    its returned C [int] is exactly the machine predicate proved equivalent to
    [compact_payload] above.  No helper name or Python operation appears. *)
Theorem compact_medium_classifier_body_result :
  forall ge descriptor le m machine trace le' m' outcome,
    Maps.PTree.get (cmcd_value descriptor) le =
      Some (Values.Vlong machine) ->
    ClightBigstep.exec_stmt Clight.function_entry2 ge Clight.empty_env le m
      (fn_body (compact_medium_classifier_function descriptor))
      trace le' m' outcome ->
    outcome = ClightBigstep.Out_return
      (Some
        (Values.Val.of_bool (compact_medium_classifier_machine_test machine),
         tint)) /\
    le' = Maps.PTree.set (cmcd_value_plus_mask descriptor)
      (Values.Vlong (Int64.add machine (Int64.repr 1073741823))) le /\
    m' = m.
Proof.
  intros ge descriptor le m machine trace le' m' outcome Hpayload Hexec.
  cbn in Hexec.
  inversion Hexec; subst.
  - inversion H4; subst.
    inversion H9; subst.
    inversion H8; subst.
    + inversion H7; subst.
      inversion H6; subst.
      * pose proof (eval_tempvar_inv ge Clight.empty_env le m'
          (cmcd_value descriptor) tlong v2 H1) as Hsource.
        assert (v2 = Values.Vlong machine) by congruence.
        subst v2.
        change (Some (Values.Vlong machine) = Some v1) in H5.
        injection H5 as <-.
        change (Some (Values.Vlong
          (Int64.add machine (Int64.repr 1073741823))) = Some v) in H10.
        injection H10 as <-.
        inversion H3; subst.
        -- inversion H12; subst.
           --- pose proof (eval_tempvar_inv ge Clight.empty_env
                 (Maps.PTree.set (cmcd_value_plus_mask descriptor)
                   (Values.Vlong
                     (Int64.add machine (Int64.repr 1073741823))) le)
                 m' (cmcd_value_plus_mask descriptor) tulong
                 v1 H11) as Hresult_lookup.
               assert (v1 = Values.Vlong
                 (Int64.add machine (Int64.repr 1073741823))).
               { rewrite Maps.PTree.gss in Hresult_lookup. congruence. }
               subst v1.
               change (Some (Values.Val.of_bool
                 (compact_medium_classifier_machine_test machine)) =
                 Some v0) in H13.
               injection H13 as <-. repeat split; reflexivity.
           --- match goal with
               | Hbad : Clight.eval_lvalue _ _ _ _
                   (Econst_long _ _) _ _ _ |- _ => inversion Hbad
               end.
        -- match goal with
           | Hbad : Clight.eval_lvalue _ _ _ _
               (Ebinop _ _ _ _) _ _ _ |- _ => inversion Hbad
           end.
      * match goal with
        | Hbad : Clight.eval_lvalue _ _ _ _
            (Ecast _ _) _ _ _ |- _ => inversion Hbad
        end.
      * match goal with
        | Hbad : Clight.eval_lvalue _ _ _ _
            (Econst_long _ _) _ _ _ |- _ => inversion Hbad
        end.
    + match goal with
      | Hbad : Clight.eval_lvalue _ _ _ _
          (Ebinop _ _ _ _) _ _ _ |- _ => inversion Hbad
      end.
  - exfalso.
    match goal with
    | Hnon : ?early <> ClightBigstep.Out_normal,
      Hfirst : ClightBigstep.exec_stmt _ _ _ _ _
        (Sset _ _) _ _ _ ?early |- _ =>
        apply Hnon; inversion Hfirst; reflexivity
    end.
Qed.

Theorem compact_medium_classifier_internal_result_from_clight :
  forall ge descriptor,
    @compact_internal_medium_classifier_result_spec
      Clight.function_entry2 ge
      (compact_medium_classifier_function descriptor).
Proof.
  intros ge descriptor m machine trace m' result Hcall.
  inversion Hcall; subst.
  cbn in H0.
  inversion H0 as [Hvars Hparams Hdisjoint Halloc Hbind]; subst.
  inversion Halloc; subst.
  cbn in Hbind. inversion Hbind; subst.
  assert (Hpayload :
    Maps.PTree.get (cmcd_value descriptor)
      (Maps.PTree.set (cmcd_value descriptor) (Values.Vlong machine)
        (Maps.PTree.set (cmcd_value_plus_mask descriptor) Values.Vundef
          (Maps.PTree.empty Values.val))) =
    Some (Values.Vlong machine)).
  { apply Maps.PTree.gss. }
  pose proof (compact_medium_classifier_body_result ge descriptor
    (Maps.PTree.set (cmcd_value descriptor) (Values.Vlong machine)
      (Maps.PTree.set (cmcd_value_plus_mask descriptor) Values.Vundef
        (Maps.PTree.empty Values.val)))
    _ machine _ le2 m2 out Hpayload H1)
    as [Houtcome [Htemps Hmemory]].
  subst out. subst m2.
  cbn in H4. inversion H4; subst.
  split; [reflexivity |].
  cbn in H2. destruct H2 as [_ Hcast].
  unfold Values.Val.of_bool in *.
  destruct (compact_medium_classifier_machine_test machine);
    cbn in Hcast; inversion Hcast; reflexivity.
Qed.

(** Direct memory image established by the normalized medium writer.  This is
    one shared CPython representation boundary, not a denotation attached to
    an arithmetic helper. *)
Definition compact_medium_memory_relation : compact_c_value_relation :=
  fun memory pointer mathematical =>
    exists block base,
      pointer = Values.Vptr block base /\
      Mem.load Mint64 memory block
        (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 16))) =
        Some (Values.Vlong
          (Int64.repr (compact_medium_encoded_tag mathematical))) /\
      Mem.load Mint32 memory block
        (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 24))) =
        Some (Values.Vint
          (Int.repr (compact_medium_encoded_digit mathematical))).

Definition compact_large_encoded_tag (mathematical : Z) : Z :=
  if Z.ltb mathematical 0 then 18 else 16.

Definition compact_large_encoded_digit0 (mathematical : Z) : Z :=
  Z.abs mathematical mod compact_limit.

Definition compact_large_encoded_digit1 (mathematical : Z) : Z :=
  Z.abs mathematical / compact_limit.

(** Direct memory image of the guard-reachable two-digit large writer. *)
Definition compact_large_memory_relation : compact_c_value_relation :=
  fun memory pointer mathematical =>
    exists block base,
      pointer = Values.Vptr block base /\
      Mem.load Mint64 memory block
        (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 16))) =
        Some (Values.Vlong
          (Int64.repr (compact_large_encoded_tag mathematical))) /\
      Mem.load Mint32 memory block
        (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 24))) =
        Some (Values.Vint
          (Int.repr (compact_large_encoded_digit0 mathematical))) /\
      Mem.load Mint32 memory block
        (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 28))) =
        Some (Values.Vint
          (Int.repr (compact_large_encoded_digit1 mathematical))).

Definition compact_c_value_relation_union
    (first second : compact_c_value_relation) : compact_c_value_relation :=
  fun memory pointer mathematical =>
    first memory pointer mathematical \/ second memory pointer mathematical.

Theorem compact_medium_memory_relation_nonnull :
  compact_c_value_relation_nonnull compact_medium_memory_relation.
Proof.
  intros memory pointer mathematical Hrepresents.
  unfold compact_medium_memory_relation in Hrepresents.
  destruct Hrepresents as (block & base & Hpointer & _).
  subst pointer. discriminate.
Qed.

Theorem compact_large_memory_relation_nonnull :
  compact_c_value_relation_nonnull compact_large_memory_relation.
Proof.
  intros memory pointer mathematical Hrepresents.
  unfold compact_large_memory_relation in Hrepresents.
  destruct Hrepresents as (block & base & Hpointer & _).
  subst pointer. discriminate.
Qed.

Theorem compact_c_value_relation_union_nonnull :
  forall first second,
    compact_c_value_relation_nonnull first ->
    compact_c_value_relation_nonnull second ->
    compact_c_value_relation_nonnull
      (compact_c_value_relation_union first second).
Proof.
  intros first second Hfirst Hsecond memory pointer mathematical Hrelation.
  unfold compact_c_value_relation_union in Hrelation.
  destruct Hrelation as [Hrelation | Hrelation].
  - eapply Hfirst; exact Hrelation.
  - eapply Hsecond; exact Hrelation.
Qed.

(** Generated Clight certificates discharge this proposition by reduction.
    It records only the concrete ABI offsets used by the canonical writer. *)
Definition compact_medium_layout_receipt
    (ge : genv) (descriptor : compact_medium_writer_descriptor) : Prop :=
  exists object_composite value_composite,
    Maps.PTree.get (cmwd_object_struct descriptor) (genv_cenv ge) =
      Some object_composite /\
    Ctypes.field_offset (genv_cenv ge)
      (cmwd_long_value_field descriptor)
      (Ctypes.co_members object_composite) = Errors.OK (16, Ctypes.Full) /\
    Maps.PTree.get (cmwd_value_struct descriptor) (genv_cenv ge) =
      Some value_composite /\
    Ctypes.field_offset (genv_cenv ge) (cmwd_tag_field descriptor)
      (Ctypes.co_members value_composite) = Errors.OK (0, Ctypes.Full) /\
    Ctypes.field_offset (genv_cenv ge) (cmwd_digit_field descriptor)
      (Ctypes.co_members value_composite) = Errors.OK (8, Ctypes.Full).

Definition compact_medium_writer_identifiers_well_formed
    (descriptor : compact_medium_writer_descriptor) : Prop :=
  cmwd_value descriptor <> cmwd_payload descriptor /\
  cmwd_value descriptor <> cmwd_sign descriptor /\
  cmwd_value descriptor <> cmwd_t1 descriptor /\
  cmwd_value descriptor <> cmwd_t2 descriptor /\
  cmwd_payload descriptor <> cmwd_sign descriptor /\
  cmwd_payload descriptor <> cmwd_t1 descriptor /\
  cmwd_payload descriptor <> cmwd_t2 descriptor /\
  cmwd_sign descriptor <> cmwd_t1 descriptor /\
  cmwd_sign descriptor <> cmwd_t2 descriptor /\
  cmwd_t1 descriptor <> cmwd_t2 descriptor.

Definition compact_large_layout_receipt
    (ge : genv) (descriptor : compact_large_writer_descriptor) : Prop :=
  compact_medium_layout_receipt ge
    (compact_large_writer_medium_view descriptor).

Definition compact_large_writer_identifiers_well_formed
    (descriptor : compact_large_writer_descriptor) : Prop :=
  compact_medium_writer_identifiers_well_formed
    (compact_large_writer_medium_view descriptor).

Lemma eval_const_int_inv :
  forall ge e le m literal ty value,
    Clight.eval_expr ge e le m (Econst_int literal ty) value ->
    value = Values.Vint literal.
Proof.
  intros ge e le m literal ty value Heval.
  inversion Heval; subst; try reflexivity.
  match goal with
  | Hbad : Clight.eval_lvalue _ _ _ _ (Econst_int _ _) _ _ _ |- _ =>
      inversion Hbad
  end.
Qed.

Lemma eval_const_long_inv :
  forall ge e le m literal ty value,
    Clight.eval_expr ge e le m (Econst_long literal ty) value ->
    value = Values.Vlong literal.
Proof.
  intros ge e le m literal ty value Heval.
  inversion Heval; subst; try reflexivity.
  match goal with
  | Hbad : Clight.eval_lvalue _ _ _ _ (Econst_long _ _) _ _ _ |- _ =>
      inversion Hbad
  end.
Qed.

Lemma eval_unop_inv :
  forall ge e le m operator source ty value,
    Clight.eval_expr ge e le m (Eunop operator source ty) value ->
    exists source_value,
      Clight.eval_expr ge e le m source source_value /\
      Cop.sem_unary_operation operator source_value (typeof source) m =
        Some value.
Proof.
  intros ge e le m operator source ty value Heval.
  inversion Heval; subst.
  - eauto.
  - match goal with
    | Hbad : Clight.eval_lvalue _ _ _ _ (Eunop _ _ _) _ _ _ |- _ =>
        inversion Hbad
    end.
Qed.

Lemma eval_cast_inv :
  forall ge e le m source ty value,
    Clight.eval_expr ge e le m (Ecast source ty) value ->
    exists source_value,
      Clight.eval_expr ge e le m source source_value /\
      Cop.sem_cast source_value (typeof source) ty m = Some value.
Proof.
  intros ge e le m source ty value Heval.
  inversion Heval; subst.
  - eauto.
  - match goal with
    | Hbad : Clight.eval_lvalue _ _ _ _ (Ecast _ _) _ _ _ |- _ =>
        inversion Hbad
    end.
Qed.

Lemma eval_long_lt_zero_branch :
  forall ge e le m payload machine value branch,
    Maps.PTree.get payload le = Some (Values.Vlong machine) ->
    Clight.eval_expr ge e le m
      (Ebinop Cop.Olt (Etempvar payload tlong)
        (Econst_int (Int.repr 0) tint) tint) value ->
    Cop.bool_val value tint m = Some branch ->
    branch = Int64.lt machine Int64.zero.
Proof.
  intros ge e le m payload machine value branch Hpayload Heval Hbool.
  destruct (eval_binop_inv ge e le m Cop.Olt
    (Etempvar payload tlong) (Econst_int (Int.repr 0) tint) tint value Heval)
    as (left & right & Hleft & Hright & Hop).
  pose proof (eval_tempvar_inv ge e le m payload tlong left Hleft)
    as Hleft_lookup.
  assert (left = Values.Vlong machine) by congruence; subst left.
  inversion Hright; subst; cbn in Hop; try discriminate.
  change (Some (Values.Val.of_bool (Int64.lt machine Int64.zero)) =
    Some value) in Hop.
  inversion Hop; subst.
  unfold Values.Val.of_bool in Hbool.
  destruct (Int64.lt machine Int64.zero); cbn in Hbool;
    inversion Hbool; reflexivity.
  match goal with
  | Hbad : Clight.eval_lvalue _ _ _ _ (Econst_int _ _) _ _ _ |- _ =>
      inversion Hbad
  end.
Qed.

Lemma eval_medium_negative_one :
  forall ge e le m value,
    Clight.eval_expr ge e le m
      (Ecast (Eunop Oneg (Econst_int (Int.repr 1) tint) tint) tint)
      value ->
    value = Values.Vint (Int.repr (-1)).
Proof.
  intros ge e le m value Heval.
  destruct (eval_cast_inv _ _ _ _ _ _ _ Heval)
    as (negated & Hnegated & Hcast).
  destruct (eval_unop_inv _ _ _ _ _ _ _ _ Hnegated)
    as (one & Hone & Hnegation).
  pose proof (eval_const_int_inv _ _ _ _ _ _ _ Hone) as ->.
  cbn in Hnegation. inversion Hnegation; subst.
  change (Some (Values.Vint (Int.neg (Int.repr 1))) = Some value) in Hcast.
  injection Hcast as <-.
  now rewrite Int.neg_repr.
Qed.

Lemma eval_medium_positive_one :
  forall ge e le m value,
    Clight.eval_expr ge e le m
      (Ecast (Econst_int (Int.repr 1) tint) tint) value ->
    value = Values.Vint (Int.repr 1).
Proof.
  intros ge e le m value Heval.
  destruct (eval_cast_inv _ _ _ _ _ _ _ Heval)
    as (one & Hone & Hcast).
  pose proof (eval_const_int_inv _ _ _ _ _ _ _ Hone) as ->.
  change (Some (Values.Vint (Int.repr 1)) = Some value) in Hcast.
  now injection Hcast as <-.
Qed.

Lemma eval_medium_negative_payload_digit :
  forall ge e le m payload mathematical value,
    Maps.PTree.get payload le =
      Some (Values.Vlong (Int64.repr mathematical)) ->
    compact_payload mathematical ->
    mathematical < 0 ->
    Clight.eval_expr ge e le m
      (Ecast
        (Ecast
          (Eunop Oneg (Etempvar payload tlong) tlong)
          tuint)
        tuint) value ->
    value = Values.Vint (Int.repr (-mathematical)).
Proof.
  intros ge e le m payload mathematical value Hpayload Hcompact Hnegative
    Heval.
  destruct (eval_cast_inv _ _ _ _ _ _ _ Heval)
    as (inner & Hinner & Houter_cast).
  destruct (eval_cast_inv _ _ _ _ _ _ _ Hinner)
    as (negated & Hnegated & Hinner_cast).
  destruct (eval_unop_inv _ _ _ _ _ _ _ _ Hnegated)
    as (source & Hsource & Hnegation).
  pose proof (eval_tempvar_inv ge e le m payload tlong source Hsource)
    as Hsource_lookup.
  assert (source = Values.Vlong (Int64.repr mathematical)) by congruence.
  subst source.
  change (Some (Values.Vlong (Int64.neg (Int64.repr mathematical))) =
    Some negated) in Hnegation.
  injection Hnegation as <-.
  rewrite Int64.neg_repr in Hinner_cast.
  assert (Hunsigned :
    Int64.unsigned (Int64.repr (-mathematical)) = -mathematical).
  { apply Int64.unsigned_repr.
    unfold compact_payload, compact_limit in Hcompact.
    change (0 <= - mathematical <= 18446744073709551615).
    split; lia. }
  change (Some (Values.Vint
    (Int.repr (Int64.unsigned (Int64.repr (-mathematical))))) = Some inner)
    in Hinner_cast.
  rewrite Hunsigned in Hinner_cast.
  injection Hinner_cast as <-.
  change (Some (Values.Vint (Int.repr (-mathematical))) = Some value)
    in Houter_cast.
  now injection Houter_cast as <-.
Qed.

Lemma eval_medium_nonnegative_payload_digit :
  forall ge e le m payload mathematical value,
    Maps.PTree.get payload le =
      Some (Values.Vlong (Int64.repr mathematical)) ->
    compact_payload mathematical ->
    0 <= mathematical ->
    Clight.eval_expr ge e le m
      (Ecast (Ecast (Etempvar payload tlong) tuint) tuint) value ->
    value = Values.Vint (Int.repr mathematical).
Proof.
  intros ge e le m payload mathematical value Hpayload Hcompact
    Hnonnegative Heval.
  destruct (eval_cast_inv _ _ _ _ _ _ _ Heval)
    as (inner & Hinner & Houter_cast).
  destruct (eval_cast_inv _ _ _ _ _ _ _ Hinner)
    as (source & Hsource & Hinner_cast).
  pose proof (eval_tempvar_inv ge e le m payload tlong source Hsource)
    as Hsource_lookup.
  assert (source = Values.Vlong (Int64.repr mathematical)) by congruence.
  subst source.
  assert (Hunsigned :
    Int64.unsigned (Int64.repr mathematical) = mathematical).
  { apply Int64.unsigned_repr.
    unfold compact_payload, compact_limit in Hcompact.
    change (0 <= mathematical <= 18446744073709551615).
    split; lia. }
  change (Some (Values.Vint
    (Int.repr (Int64.unsigned (Int64.repr mathematical)))) = Some inner)
    in Hinner_cast.
  rewrite Hunsigned in Hinner_cast.
  injection Hinner_cast as <-.
  change (Some (Values.Vint (Int.repr mathematical)) = Some value)
    in Houter_cast.
  now injection Houter_cast as <-.
Qed.

Lemma eval_medium_tag :
  forall ge e le m sign_temp sign value,
    Maps.PTree.get sign_temp le = Some (Values.Vint (Int.repr sign)) ->
    (sign = -1 \/ sign = 1) ->
    Clight.eval_expr ge e le m
      (Ebinop Oor
        (Ecast
          (Ebinop Osub (Econst_int (Int.repr 1) tint)
            (Etempvar sign_temp tint) tint)
          tulong)
        (Ebinop Oshl (Econst_long (Int64.repr 1) tulong)
          (Econst_int (Int.repr 3) tint) tulong)
        tulong) value ->
    value = Values.Vlong
      (Int64.repr (if Z.ltb sign 0 then 10 else 8)).
Proof.
  intros ge e le m sign_temp sign value Hsign Hsign_cases Heval.
  destruct (eval_binop_inv ge e le m Oor _ _ _ _ Heval)
    as (left & right & Hleft & Hright & Hor).
  destruct (eval_cast_inv _ _ _ _ _ _ _ Hleft)
    as (difference & Hdifference & Hcast).
  destruct (eval_binop_inv ge e le m Osub _ _ _ _ Hdifference)
    as (one & sign_value & Hone & Hsign_eval & Hsubtract).
  pose proof (eval_const_int_inv _ _ _ _ _ _ _ Hone) as ->.
  pose proof (eval_tempvar_inv ge e le m sign_temp tint
    sign_value Hsign_eval) as Hsign_lookup.
  assert (sign_value = Values.Vint (Int.repr sign)) by congruence.
  subst sign_value.
  destruct (eval_binop_inv ge e le m Oshl _ _ _ _ Hright)
    as (one_long & three & Hone_long & Hthree & Hshift).
  pose proof (eval_const_long_inv _ _ _ _ _ _ _ Hone_long) as ->.
  pose proof (eval_const_int_inv _ _ _ _ _ _ _ Hthree) as ->.
  destruct Hsign_cases as [-> | ->].
  - change (Some (Values.Vint
      (Int.sub (Int.repr 1) (Int.repr (-1)))) = Some difference)
      in Hsubtract.
    replace (Int.sub (Int.repr 1) (Int.repr (-1))) with (Int.repr 2)
      in Hsubtract by
        (rewrite Int.sub_signed;
         rewrite (Int.signed_repr 1) by
           (change (-2147483648 <= 1 <= 2147483647); lia);
         rewrite (Int.signed_repr (-1)) by
           (change (-2147483648 <= -1 <= 2147483647); lia);
         reflexivity).
    injection Hsubtract as <-.
    change (Some (Values.Vlong (Int64.repr 2)) = Some left) in Hcast.
    injection Hcast as <-.
    change (Some (Values.Vlong (Int64.repr 8)) = Some right) in Hshift.
    injection Hshift as <-.
    change (Some (Values.Vlong (Int64.repr 10)) = Some value) in Hor.
    now injection Hor as <-.
  - change (Some (Values.Vint
      (Int.sub (Int.repr 1) (Int.repr 1))) = Some difference)
      in Hsubtract.
    replace (Int.sub (Int.repr 1) (Int.repr 1)) with (Int.repr 0)
      in Hsubtract by
        (rewrite Int.sub_signed;
         rewrite (Int.signed_repr 1) by
           (change (-2147483648 <= 1 <= 2147483647); lia);
         reflexivity).
    injection Hsubtract as <-.
    change (Some (Values.Vlong (Int64.repr 0)) = Some left) in Hcast.
    injection Hcast as <-.
    change (Some (Values.Vlong (Int64.repr 8)) = Some right) in Hshift.
    injection Hshift as <-.
    change (Some (Values.Vlong (Int64.repr 8)) = Some value) in Hor.
    now injection Hor as <-.
Qed.

Lemma eval_large_negative_magnitude :
  forall ge e le m payload mathematical value,
    Maps.PTree.get payload le =
      Some (Values.Vlong (Int64.repr mathematical)) ->
    compact_two_digit_payload mathematical ->
    mathematical < 0 ->
    Clight.eval_expr ge e le m
      (Ecast
        (Ecast
          (Eunop Oneg (Etempvar payload tlong) tlong)
          tulong)
        tulong) value ->
    value = Values.Vlong (Int64.repr (Z.abs mathematical)).
Proof.
  intros ge e le m payload mathematical value Hpayload Htwo Hnegative Heval.
  destruct (eval_cast_inv _ _ _ _ _ _ _ Heval)
    as (inner & Hinner & Houter_cast).
  destruct (eval_cast_inv _ _ _ _ _ _ _ Hinner)
    as (negated & Hnegated & Hinner_cast).
  destruct (eval_unop_inv _ _ _ _ _ _ _ _ Hnegated)
    as (source & Hsource & Hnegation).
  pose proof (eval_tempvar_inv ge e le m payload tlong source Hsource)
    as Hsource_lookup.
  assert (source = Values.Vlong (Int64.repr mathematical)) by congruence.
  subst source.
  change (Some (Values.Vlong (Int64.neg (Int64.repr mathematical))) =
    Some negated) in Hnegation.
  injection Hnegation as <-.
  rewrite Int64.neg_repr in Hinner_cast.
  change (Some (Values.Vlong (Int64.repr (-mathematical))) = Some inner)
    in Hinner_cast.
  injection Hinner_cast as <-.
  change (Some (Values.Vlong (Int64.repr (-mathematical))) = Some value)
    in Houter_cast.
  injection Houter_cast as <-.
  replace (Z.abs mathematical) with (-mathematical).
  - reflexivity.
  - symmetry. apply Z.abs_neq; lia.
Qed.

Lemma eval_large_nonnegative_magnitude :
  forall ge e le m payload mathematical value,
    Maps.PTree.get payload le =
      Some (Values.Vlong (Int64.repr mathematical)) ->
    compact_two_digit_payload mathematical ->
    0 <= mathematical ->
    Clight.eval_expr ge e le m
      (Ecast (Ecast (Etempvar payload tlong) tulong) tulong) value ->
    value = Values.Vlong (Int64.repr (Z.abs mathematical)).
Proof.
  intros ge e le m payload mathematical value Hpayload Htwo Hnonnegative Heval.
  destruct (eval_cast_inv _ _ _ _ _ _ _ Heval)
    as (inner & Hinner & Houter_cast).
  destruct (eval_cast_inv _ _ _ _ _ _ _ Hinner)
    as (source & Hsource & Hinner_cast).
  pose proof (eval_tempvar_inv ge e le m payload tlong source Hsource)
    as Hsource_lookup.
  assert (source = Values.Vlong (Int64.repr mathematical)) by congruence.
  subst source.
  change (Some (Values.Vlong (Int64.repr mathematical)) = Some inner)
    in Hinner_cast.
  injection Hinner_cast as <-.
  change (Some (Values.Vlong (Int64.repr mathematical)) = Some value)
    in Houter_cast.
  injection Houter_cast as <-.
  replace (Z.abs mathematical) with mathematical.
  - reflexivity.
  - symmetry. apply Z.abs_eq; lia.
Qed.

Lemma eval_large_tag_constant :
  forall ge e le m tag value,
    (tag = 18 \/ tag = 16) ->
    Clight.eval_expr ge e le m
      (Ecast (Econst_long (Int64.repr tag) tulong) tulong) value ->
    value = Values.Vlong (Int64.repr tag).
Proof.
  intros ge e le m tag value Htag Heval.
  destruct (eval_cast_inv _ _ _ _ _ _ _ Heval)
    as (source & Hsource & Hcast).
  pose proof (eval_const_long_inv _ _ _ _ _ _ _ Hsource) as ->.
  change (Some (Values.Vlong (Int64.repr tag)) = Some value) in Hcast.
  now injection Hcast as <-.
Qed.

Lemma compact_large_magnitude_unsigned :
  forall mathematical,
    compact_two_digit_payload mathematical ->
    Int64.unsigned (Int64.repr (Z.abs mathematical)) = Z.abs mathematical.
Proof.
  intros mathematical Htwo.
  pose proof (compact_two_digit_magnitude_range mathematical Htwo) as Hrange.
  apply Int64.unsigned_repr.
  unfold compact_two_digit_limit, compact_limit in Hrange.
  change (0 <= Z.abs mathematical <= 18446744073709551615).
  nia.
Qed.

Lemma compact_large_mask_unsigned :
  forall mathematical,
    compact_two_digit_payload mathematical ->
    Int64.unsigned
      (Int64.and (Int64.repr (Z.abs mathematical))
        (Int64.repr 1073741823)) =
    compact_large_encoded_digit0 mathematical.
Proof.
  intros mathematical Htwo.
  change (Int64.repr 1073741823) with
    (Int64.repr (two_p 30 - 1)).
  rewrite <- (Int64.zero_ext_and 30
    (Int64.repr (Z.abs mathematical))) by lia.
  rewrite Int64.zero_ext_mod.
  2: { change (0 <= 30 < 64). lia. }
  rewrite compact_large_magnitude_unsigned by exact Htwo.
  change (two_p 30) with compact_limit.
  reflexivity.
Qed.

Lemma compact_large_shift_unsigned :
  forall mathematical,
    compact_two_digit_payload mathematical ->
    Int64.unsigned
      (Int64.shru (Int64.repr (Z.abs mathematical)) (Int64.repr 30)) =
    compact_large_encoded_digit1 mathematical.
Proof.
  intros mathematical Htwo.
  rewrite Int64.shru_div_two_p.
  rewrite (Int64.unsigned_repr 30) by
    (change (0 <= 30 <= 18446744073709551615); lia).
  change (two_p 30) with compact_limit.
  rewrite compact_large_magnitude_unsigned by exact Htwo.
  rewrite Int64.unsigned_repr.
  - reflexivity.
  - pose proof (compact_two_digit_magnitude_range mathematical Htwo) as Hrange.
    unfold compact_large_encoded_digit1.
    assert (Hpositive : 0 < compact_limit) by
      (unfold compact_limit; lia).
    split.
    + apply Z.div_pos; lia.
    + pose proof (Z.div_lt_upper_bound (Z.abs mathematical)
      compact_limit compact_limit Hpositive) as Hupper.
      unfold compact_two_digit_limit in Hrange.
      specialize (Hupper (proj2 Hrange)).
      unfold compact_limit in Hupper.
      change (Z.abs mathematical / 1073741824 <= 18446744073709551615).
      lia.
Qed.

Lemma eval_large_digit0 :
  forall ge e le m magnitude mathematical value,
    Maps.PTree.get magnitude le =
      Some (Values.Vlong (Int64.repr (Z.abs mathematical))) ->
    compact_two_digit_payload mathematical ->
    Clight.eval_expr ge e le m
      (Ecast
        (Ebinop Oand (Etempvar magnitude tulong)
          (Econst_long (Int64.repr 1073741823) tulong) tulong)
        tuint) value ->
    value = Values.Vint
      (Int.repr (compact_large_encoded_digit0 mathematical)).
Proof.
  intros ge e le m magnitude mathematical value Hmagnitude Htwo Heval.
  destruct (eval_cast_inv _ _ _ _ _ _ _ Heval)
    as (combined & Hcombined & Hcast).
  destruct (eval_binop_inv ge e le m Oand _ _ _ _ Hcombined)
    as (left & right & Hleft & Hright & Hand).
  pose proof (eval_tempvar_inv ge e le m magnitude tulong left Hleft)
    as Hleft_lookup.
  assert (left = Values.Vlong (Int64.repr (Z.abs mathematical)))
    by congruence; subst left.
  pose proof (eval_const_long_inv _ _ _ _ _ _ _ Hright) as ->.
  change (Some (Values.Vlong
    (Int64.and (Int64.repr (Z.abs mathematical))
      (Int64.repr 1073741823))) = Some combined) in Hand.
  injection Hand as <-.
  change (Some (Values.Vint (Int.repr
    (Int64.unsigned
      (Int64.and (Int64.repr (Z.abs mathematical))
        (Int64.repr 1073741823))))) = Some value) in Hcast.
  rewrite compact_large_mask_unsigned in Hcast by exact Htwo.
  now injection Hcast as <-.
Qed.

Lemma eval_large_digit1 :
  forall ge e le m magnitude mathematical value,
    Maps.PTree.get magnitude le =
      Some (Values.Vlong (Int64.repr (Z.abs mathematical))) ->
    compact_two_digit_payload mathematical ->
    Clight.eval_expr ge e le m
      (Ecast
        (Ebinop Oshr (Etempvar magnitude tulong)
          (Econst_long (Int64.repr 30) tulong) tulong)
        tuint) value ->
    value = Values.Vint
      (Int.repr (compact_large_encoded_digit1 mathematical)).
Proof.
  intros ge e le m magnitude mathematical value Hmagnitude Htwo Heval.
  destruct (eval_cast_inv _ _ _ _ _ _ _ Heval)
    as (shifted & Hshifted & Hcast).
  destruct (eval_binop_inv ge e le m Oshr _ _ _ _ Hshifted)
    as (left & right & Hleft & Hright & Hshift).
  pose proof (eval_tempvar_inv ge e le m magnitude tulong left Hleft)
    as Hleft_lookup.
  assert (left = Values.Vlong (Int64.repr (Z.abs mathematical)))
    by congruence; subst left.
  pose proof (eval_const_long_inv _ _ _ _ _ _ _ Hright) as ->.
  change (Some (Values.Vlong
    (Int64.shru (Int64.repr (Z.abs mathematical)) (Int64.repr 30))) =
    Some shifted) in Hshift.
  injection Hshift as <-.
  change (Some (Values.Vint (Int.repr
    (Int64.unsigned
      (Int64.shru (Int64.repr (Z.abs mathematical)) (Int64.repr 30))))) =
    Some value) in Hcast.
  rewrite compact_large_shift_unsigned in Hcast by exact Htwo.
  now injection Hcast as <-.
Qed.

Lemma compact_medium_writer_value_expression_from_layout :
  forall ge descriptor le m pointer block offset,
    compact_medium_layout_receipt ge descriptor ->
    Maps.PTree.get (cmwd_value descriptor) le = Some pointer ->
    Clight.eval_expr ge Clight.empty_env le m
      (compact_medium_writer_value descriptor) (Values.Vptr block offset) ->
    exists base,
      pointer = Values.Vptr block base /\
      offset = Ptrofs.add base (Ptrofs.repr 16).
Proof.
  intros ge descriptor le m pointer block offset Hlayout Hpointer Hexpr.
  inversion Hexpr; subst; cbn in *; try discriminate.
  inversion H0; subst; cbn in *; try discriminate.
  all: inversion H; subst; cbn in *; try discriminate.
  all: inversion H5; subst; cbn in *; try discriminate.
  all: inversion H2; subst; cbn in *; try discriminate.
  all: inversion H1; subst; cbn in *; try discriminate.
  all: pose proof (eval_tempvar_inv ge Clight.empty_env le m _ _ _ H13)
    as Hvalue_lookup.
  all: assert (Hpointer_value : pointer = Values.Vptr block ofs)
    by congruence; subst pointer.
  all: inversion H6; subst.
  all: destruct Hlayout as
    (object_composite & value_composite & Hobject & Hlong_offset &
      Hvalue & Htag_offset & Hdigit_offset).
  all: assert (co = object_composite) by congruence; subst co.
  all: rewrite Hlong_offset in H11; inversion H11; subst.
  all: exists ofs; split; reflexivity.
Qed.

Lemma compact_medium_writer_tag_lvalue_from_layout :
  forall ge descriptor le m pointer block offset bitfield,
    compact_medium_layout_receipt ge descriptor ->
    Maps.PTree.get (cmwd_value descriptor) le = Some pointer ->
    Clight.eval_lvalue ge Clight.empty_env le m
      (compact_medium_writer_tag descriptor) block offset bitfield ->
    exists base,
      pointer = Values.Vptr block base /\
      offset = Ptrofs.add base (Ptrofs.repr 16) /\
      bitfield = Ctypes.Full.
Proof.
  intros ge descriptor le m pointer block offset bitfield
    Hlayout Hpointer Hlvalue.
  cbn in Hlvalue.
  inversion Hlvalue; subst; cbn in *; try discriminate.
  inversion H2; subst; cbn in *; try discriminate.
  inversion H0; subst; cbn in *; try discriminate.
  all: inversion H; subst; cbn in *; try discriminate.
  all: inversion H9; subst; cbn in *; try discriminate.
  all: inversion H4; subst; cbn in *; try discriminate.
  all: inversion H1; subst; cbn in *; try discriminate.
  all: pose proof (eval_tempvar_inv ge Clight.empty_env le m _ _ _ H17)
    as Hvalue_lookup.
  all: assert (Hpointer_value : pointer = Values.Vptr block ofs0)
    by congruence; subst pointer.
  all: inversion H3; subst; inversion H10; subst.
  all: destruct Hlayout as
    (object_composite & value_composite & Hobject & Hlong_offset &
      Hvalue & Htag_offset & Hdigit_offset).
  all: assert (co = value_composite) by congruence; subst co.
  all: assert (co0 = object_composite) by congruence; subst co0.
  all: rewrite Htag_offset in H8; inversion H8; subst.
  all: rewrite Hlong_offset in H15; inversion H15; subst.
  all: exists ofs0; split; [reflexivity | split; [| reflexivity]].
  all: rewrite Ptrofs.add_zero; reflexivity.
Qed.

Lemma compact_medium_writer_digit_lvalue_from_layout :
  forall ge descriptor le m pointer block offset bitfield,
    compact_medium_layout_receipt ge descriptor ->
    Maps.PTree.get (cmwd_value descriptor) le = Some pointer ->
    Clight.eval_lvalue ge Clight.empty_env le m
      (compact_medium_writer_digit descriptor) block offset bitfield ->
    exists base,
      pointer = Values.Vptr block base /\
      offset = Ptrofs.add base (Ptrofs.repr 24) /\
      bitfield = Ctypes.Full.
Proof.
  intros ge descriptor le m pointer block offset bitfield
    Hlayout Hpointer Hlvalue.
  cbn in Hlvalue.
  inversion Hlvalue; subst; cbn in *; try discriminate.
  inversion H4; subst; cbn in *; try discriminate.
  inversion H6; subst; cbn in *; try discriminate.
  cbn in H7.
  destruct v1; cbn in H7; try discriminate.
  inversion H7; subst.
  inversion H5; subst; cbn in *; try discriminate.
  inversion H0; subst; cbn in *; try discriminate.
  all: inversion H; subst; cbn in *; try discriminate.
  destruct (compact_medium_writer_value_expression_from_layout
    ge descriptor le m pointer block ofs Hlayout Hpointer H9)
    as (base & Hpointer_base & Hvalue_offset).
  inversion H10; subst.
  destruct Hlayout as
    (object_composite & value_composite & Hobject & Hlong_offset &
      Hvalue & Htag_offset & Hdigit_offset).
  assert (co = value_composite) by congruence; subst co.
  rewrite Hdigit_offset in H15; inversion H15; subst.
  exists base. split; [reflexivity |]. split; [| reflexivity].
  change (Ptrofs.of_ints (Int.repr 0)) with Ptrofs.zero.
  rewrite Ptrofs.mul_zero, Ptrofs.add_zero, Ptrofs.add_assoc.
  reflexivity.
  inversion H10; subst.
  destruct Hlayout as
    (object_composite & value_composite & Hobject & Hlong_offset &
      Hvalue & Htag_offset & Hdigit_offset).
  assert (co = value_composite) by congruence; subst co.
  rewrite Hdigit_offset in H15; discriminate.
Qed.

Lemma compact_large_writer_tag_lvalue_from_layout :
  forall ge descriptor le m pointer block offset bitfield,
    compact_large_layout_receipt ge descriptor ->
    Maps.PTree.get (clwd_value descriptor) le = Some pointer ->
    Clight.eval_lvalue ge Clight.empty_env le m
      (compact_large_writer_tag descriptor) block offset bitfield ->
    exists base,
      pointer = Values.Vptr block base /\
      offset = Ptrofs.add base (Ptrofs.repr 16) /\
      bitfield = Ctypes.Full.
Proof.
  intros ge descriptor le m pointer block offset bitfield
    Hlayout Hpointer Hlvalue.
  exact (compact_medium_writer_tag_lvalue_from_layout ge
    (compact_large_writer_medium_view descriptor) le m pointer block
    offset bitfield Hlayout Hpointer Hlvalue).
Qed.

Lemma compact_large_writer_digit0_lvalue_from_layout :
  forall ge descriptor le m pointer block offset bitfield,
    compact_large_layout_receipt ge descriptor ->
    Maps.PTree.get (clwd_value descriptor) le = Some pointer ->
    Clight.eval_lvalue ge Clight.empty_env le m
      (compact_large_writer_digit descriptor 0) block offset bitfield ->
    exists base,
      pointer = Values.Vptr block base /\
      offset = Ptrofs.add base (Ptrofs.repr 24) /\
      bitfield = Ctypes.Full.
Proof.
  intros ge descriptor le m pointer block offset bitfield
    Hlayout Hpointer Hlvalue.
  exact (compact_medium_writer_digit_lvalue_from_layout ge
    (compact_large_writer_medium_view descriptor) le m pointer block
    offset bitfield Hlayout Hpointer Hlvalue).
Qed.

Lemma compact_large_writer_digit1_lvalue_from_layout :
  forall ge descriptor le m pointer block offset bitfield,
    compact_large_layout_receipt ge descriptor ->
    Maps.PTree.get (clwd_value descriptor) le = Some pointer ->
    Clight.eval_lvalue ge Clight.empty_env le m
      (compact_large_writer_digit descriptor 1) block offset bitfield ->
    exists base,
      pointer = Values.Vptr block base /\
      offset = Ptrofs.add base (Ptrofs.repr 28) /\
      bitfield = Ctypes.Full.
Proof.
  intros ge descriptor le m pointer block offset bitfield
    Hlayout Hpointer Hlvalue.
  unfold compact_large_writer_digit in Hlvalue.
  cbn in Hlvalue.
  inversion Hlvalue; subst; cbn in *; try discriminate.
  inversion H4; subst; cbn in *; try discriminate.
  inversion H6; subst; cbn in *; try discriminate.
  cbn in H7.
  destruct v1; cbn in H7; try discriminate.
  inversion H7; subst.
  inversion H5; subst; cbn in *; try discriminate.
  inversion H0; subst; cbn in *; try discriminate.
  all: inversion H; subst; cbn in *; try discriminate.
  destruct (compact_medium_writer_value_expression_from_layout
    ge (compact_large_writer_medium_view descriptor) le m pointer block
    ofs Hlayout Hpointer H9)
    as (base & Hpointer_base & Hvalue_offset).
  inversion H10; subst.
  destruct Hlayout as
    (object_composite & value_composite & Hobject & Hlong_offset &
      Hvalue & Htag_offset & Hdigit_offset).
  change (Maps.PTree.get (clwd_value_struct descriptor) (genv_cenv ge) =
    Some value_composite) in Hvalue.
  change (Ctypes.field_offset (genv_cenv ge)
    (clwd_digit_field descriptor) (Ctypes.co_members value_composite) =
    Errors.OK (8, Ctypes.Full)) in Hdigit_offset.
  assert (co = value_composite) by congruence; subst co.
  rewrite Hdigit_offset in H15; inversion H15; subst.
  exists base. split; [reflexivity |]. split; [| reflexivity].
  change (Ptrofs.of_ints (Int.repr 1)) with (Ptrofs.repr 1).
  change (Ptrofs.mul (Ptrofs.repr 4) (Ptrofs.repr 1)) with
    (Ptrofs.repr 4).
  rewrite Ptrofs.add_assoc.
  change (Ptrofs.add (Ptrofs.repr 8) (Ptrofs.repr 4)) with
    (Ptrofs.repr 12).
  rewrite Ptrofs.add_assoc.
  change (Ptrofs.add (Ptrofs.repr 16) (Ptrofs.repr 12)) with
    (Ptrofs.repr 28).
  reflexivity.
  inversion H10; subst.
  destruct Hlayout as
    (object_composite & value_composite & Hobject & Hlong_offset &
      Hvalue & Htag_offset & Hdigit_offset).
  change (Maps.PTree.get (clwd_value_struct descriptor) (genv_cenv ge) =
    Some value_composite) in Hvalue.
  change (Ctypes.field_offset (genv_cenv ge)
    (clwd_digit_field descriptor) (Ctypes.co_members value_composite) =
    Errors.OK (8, Ctypes.Full)) in Hdigit_offset.
  assert (co = value_composite) by congruence; subst co.
  rewrite Hdigit_offset in H15; discriminate.
Qed.

Lemma compact_assign_ulong_inv :
  forall composite_environment memory block offset value after,
    Clight.assign_loc composite_environment tulong memory
      block offset Ctypes.Full (Values.Vlong value) after ->
    Mem.store Mint64 memory block (Ptrofs.unsigned offset)
      (Values.Vlong value) = Some after.
Proof.
  intros composite_environment memory block offset value after Hassign.
  inversion Hassign; subst; cbn in *; try discriminate.
  match goal with
  | Hmode : Ctypes.By_value Mint64 = Ctypes.By_value ?chunk |- _ =>
      inversion Hmode; subst chunk
  end.
  assumption.
Qed.

Lemma compact_assign_uint_inv :
  forall composite_environment memory block offset value after,
    Clight.assign_loc composite_environment tuint memory
      block offset Ctypes.Full (Values.Vint value) after ->
    Mem.store Mint32 memory block (Ptrofs.unsigned offset)
      (Values.Vint value) = Some after.
Proof.
  intros composite_environment memory block offset value after Hassign.
  inversion Hassign; subst; cbn in *; try discriminate.
  match goal with
  | Hmode : Ctypes.By_value Mint32 = Ctypes.By_value ?chunk |- _ =>
      inversion Hmode; subst chunk
  end.
  assumption.
Qed.

Lemma compact_medium_actual_store_load_roundtrip :
  forall memory after_tag after_digit block base tag digit,
    Mem.store Mint64 memory block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 16)))
      (Values.Vlong tag) = Some after_tag ->
    Mem.store Mint32 after_tag block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 24)))
      (Values.Vint digit) = Some after_digit ->
    Mem.load Mint64 after_digit block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 16))) =
      Some (Values.Vlong tag) /\
    Mem.load Mint32 after_digit block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 24))) =
      Some (Values.Vint digit).
Proof.
  intros memory after_tag after_digit block base tag digit
    Hstore_tag Hstore_digit.
  pose proof (Ptrofs.no_overlap_sound
    (Ptrofs.repr 16) 8 (Ptrofs.repr 24) 4 base) as Hseparation.
  assert (Hpositive_eight : 8 > 0) by lia.
  assert (Hpositive_four : 4 > 0) by lia.
  assert (Hno_overlap :
    Ptrofs.no_overlap (Ptrofs.repr 16) 8 (Ptrofs.repr 24) 4 = true)
    by reflexivity.
  specialize (Hseparation Hpositive_eight Hpositive_four Hno_overlap).
  split.
  - transitivity (Mem.load Mint64 after_tag block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 16)))).
    + apply (Mem.load_store_other Mint32 after_tag block
        (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 24)))
        (Values.Vint digit) after_digit Hstore_digit Mint64 block
        (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 16)))).
      destruct Hseparation as [Hbefore | Hafter].
      * right; left; exact Hbefore.
      * right; right; exact Hafter.
    + pose proof (Mem.load_store_same Mint64 memory block
        (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 16)))
        (Values.Vlong tag) after_tag Hstore_tag) as Hload_tag.
      cbn in Hload_tag. exact Hload_tag.
  - pose proof (Mem.load_store_same Mint32 after_tag block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 24)))
      (Values.Vint digit) after_digit Hstore_digit) as Hload_digit.
    cbn in Hload_digit. exact Hload_digit.
Qed.

(** The guard-reachable large writer performs three non-overlapping stores:
    the two-digit tag followed by the low and high base-[2^30] digits. *)
Lemma compact_large_actual_store_load_roundtrip :
  forall memory after_tag after_digit0 after_digit1 block base tag digit0 digit1,
    Mem.store Mint64 memory block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 16)))
      (Values.Vlong tag) = Some after_tag ->
    Mem.store Mint32 after_tag block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 24)))
      (Values.Vint digit0) = Some after_digit0 ->
    Mem.store Mint32 after_digit0 block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 28)))
      (Values.Vint digit1) = Some after_digit1 ->
    Mem.load Mint64 after_digit1 block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 16))) =
      Some (Values.Vlong tag) /\
    Mem.load Mint32 after_digit1 block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 24))) =
      Some (Values.Vint digit0) /\
    Mem.load Mint32 after_digit1 block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 28))) =
      Some (Values.Vint digit1).
Proof.
  intros memory after_tag after_digit0 after_digit1 block base tag digit0
    digit1 Hstore_tag Hstore_digit0 Hstore_digit1.
  pose proof (compact_medium_actual_store_load_roundtrip memory after_tag
    after_digit0 block base tag digit0 Hstore_tag Hstore_digit0)
    as [Hload_tag_before Hload_digit0_before].
  pose proof (Ptrofs.no_overlap_sound
    (Ptrofs.repr 16) 8 (Ptrofs.repr 28) 4 base) as Htag_separation.
  pose proof (Ptrofs.no_overlap_sound
    (Ptrofs.repr 24) 4 (Ptrofs.repr 28) 4 base) as Hdigit_separation.
  assert (Hpositive_eight : 8 > 0) by lia.
  assert (Hpositive_four : 4 > 0) by lia.
  assert (Htag_no_overlap :
    Ptrofs.no_overlap (Ptrofs.repr 16) 8 (Ptrofs.repr 28) 4 = true)
    by reflexivity.
  assert (Hdigit_no_overlap :
    Ptrofs.no_overlap (Ptrofs.repr 24) 4 (Ptrofs.repr 28) 4 = true)
    by reflexivity.
  specialize (Htag_separation Hpositive_eight Hpositive_four Htag_no_overlap).
  specialize (Hdigit_separation Hpositive_four Hpositive_four
    Hdigit_no_overlap).
  repeat split.
  - transitivity (Mem.load Mint64 after_digit0 block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 16)))); [|assumption].
    apply (Mem.load_store_other Mint32 after_digit0 block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 28)))
      (Values.Vint digit1) after_digit1 Hstore_digit1 Mint64 block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 16)))).
    destruct Htag_separation as [Hbefore | Hafter].
    + right; left; exact Hbefore.
    + right; right; exact Hafter.
  - transitivity (Mem.load Mint32 after_digit0 block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 24)))); [|assumption].
    apply (Mem.load_store_other Mint32 after_digit0 block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 28)))
      (Values.Vint digit1) after_digit1 Hstore_digit1 Mint32 block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 24)))).
    destruct Hdigit_separation as [Hbefore | Hafter].
    + right; left; exact Hbefore.
    + right; right; exact Hafter.
  - pose proof (Mem.load_store_same Mint32 after_digit0 block
      (Ptrofs.unsigned (Ptrofs.add base (Ptrofs.repr 28)))
      (Values.Vint digit1) after_digit1 Hstore_digit1) as Hload_digit1.
    cbn in Hload_digit1. exact Hload_digit1.
Qed.

(** Symbolic execution of the complete canonical writer body.  The only
    generated premises are identifier freshness and ABI field offsets; the C
    branch, casts, tag arithmetic, and stores are proved here once. *)
Lemma compact_medium_writer_body_result_from_clight :
  forall ge descriptor,
    compact_medium_layout_receipt ge descriptor ->
    compact_medium_writer_identifiers_well_formed descriptor ->
    forall le m pointer machine mathematical trace le' m' outcome,
      Maps.PTree.get (cmwd_value descriptor) le = Some pointer ->
      Maps.PTree.get (cmwd_payload descriptor) le =
        Some (Values.Vlong machine) ->
      Int64.signed machine = mathematical ->
      compact_payload mathematical ->
      ClightBigstep.exec_stmt Clight.function_entry2 ge Clight.empty_env
        le m (fn_body (compact_medium_writer_function descriptor))
        trace le' m' outcome ->
      compact_medium_memory_relation m' pointer mathematical.
Proof.
  intros ge descriptor Hlayout Hwell le m pointer machine mathematical
    trace le' m' outcome Hpointer Hpayload Hsigned Hcompact Hexec.
  pose proof (compact_payload_fits_int64 mathematical Hcompact) as Hfits.
  assert (Hmachine : machine = Int64.repr mathematical).
  { rewrite <- Hsigned. symmetry. apply Int64.repr_signed. }
  subst machine.
  cbn in Hexec.
  repeat match goal with
  | H : ClightBigstep.exec_stmt _ _ _ _ _ (Ssequence _ _) _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : ClightBigstep.exec_stmt _ _ _ _ _ (Sifthenelse _ _ _) _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : ClightBigstep.exec_stmt _ _ _ _ _
      (if ?branch then _ else _) _ _ _ _ |- _ =>
      destruct branch; cbn in H; inversion H; subst; clear H
  | H : ClightBigstep.exec_stmt _ _ _ _ _ (Sset _ _) _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : ClightBigstep.exec_stmt _ _ _ _ _ (Sassign _ _) _ _ _ _ |- _ =>
      inversion H; subst; clear H
  end; try contradiction.
  all: assert (Hpayload_after_sign :
    Maps.PTree.get (cmwd_payload descriptor)
      (Maps.PTree.set (cmwd_sign descriptor) v3
        (Maps.PTree.set (cmwd_t1 descriptor) v2 le)) =
      Some (Values.Vlong (Int64.repr mathematical))).
  all: try (rewrite Maps.PTree.gso by (unfold
    compact_medium_writer_identifiers_well_formed in Hwell; tauto);
    rewrite Maps.PTree.gso by (unfold
      compact_medium_writer_identifiers_well_formed in Hwell; tauto);
    exact Hpayload).
  all: pose proof (eval_long_lt_zero_branch ge Clight.empty_env le m1
    (cmwd_payload descriptor) (Int64.repr mathematical) v1 _
    Hpayload H8 H15) as Hfirst_branch.
  all: pose proof (eval_long_lt_zero_branch ge Clight.empty_env _ m3
    (cmwd_payload descriptor) (Int64.repr mathematical) v0 _
    Hpayload_after_sign H7 H17) as Hsecond_branch.
  all: try congruence.
  - unfold Int64.lt in Hfirst_branch.
    rewrite Hsigned, Int64.signed_zero in Hfirst_branch.
    destruct (Coqlib.zlt mathematical 0) as [Hnegative | Hnonnegative];
      try discriminate.
    assert (Hv2 : v2 = Values.Vint (Int.repr (-1))) by
      (eapply eval_medium_negative_one; exact H11).
    subst v2.
    pose proof (eval_tempvar_inv ge Clight.empty_env _ m1
      (cmwd_t1 descriptor) tint v3 H14) as Hsign_lookup.
    rewrite Maps.PTree.gss in Hsign_lookup.
    inversion Hsign_lookup; subst v3.
    assert (Hv : v = Values.Vint (Int.repr (-mathematical))) by
      (eapply eval_medium_negative_payload_digit;
       [exact Hpayload_after_sign | exact Hcompact | exact Hnegative |
        exact H10]).
    subst v.
    pose proof (eval_tempvar_inv ge Clight.empty_env _ m3
      (cmwd_t2 descriptor) tuint v4 H2) as Hdigit_lookup.
    rewrite Maps.PTree.gss in Hdigit_lookup.
    inversion Hdigit_lookup; subst v4.
    change (Some (Values.Vint (Int.repr (-mathematical))) = Some v5) in H9.
    injection H9 as <-.
    assert (Htag_sign :
      Maps.PTree.get (cmwd_sign descriptor)
        (Maps.PTree.set (cmwd_sign descriptor) (Values.Vint (Int.repr (-1)))
          (Maps.PTree.set (cmwd_t1 descriptor) (Values.Vint (Int.repr (-1)))
            le)) = Some (Values.Vint (Int.repr (-1)))) by
      (rewrite Maps.PTree.gss; reflexivity).
    assert (Hv6 : v6 = Values.Vlong (Int64.repr 10)).
    { pose proof (eval_medium_tag ge Clight.empty_env _ m1
        (cmwd_sign descriptor) (-1) v6 Htag_sign
        (or_introl eq_refl) H4) as Htag.
      cbn in Htag. exact Htag. }
    subst v6.
    change (Some (Values.Vlong (Int64.repr 10)) = Some v7) in H16.
    injection H16 as <-.
    assert (Hpointer_tag :
      Maps.PTree.get (cmwd_value descriptor)
        (Maps.PTree.set (cmwd_sign descriptor) (Values.Vint (Int.repr (-1)))
          (Maps.PTree.set (cmwd_t1 descriptor) (Values.Vint (Int.repr (-1)))
            le)) = Some pointer).
    { rewrite Maps.PTree.gso by
        (unfold compact_medium_writer_identifiers_well_formed in Hwell; tauto).
      rewrite Maps.PTree.gso by
        (unfold compact_medium_writer_identifiers_well_formed in Hwell; tauto).
      exact Hpointer. }
    assert (Hpointer_digit :
      Maps.PTree.get (cmwd_value descriptor)
        (Maps.PTree.set (cmwd_t2 descriptor)
          (Values.Vint (Int.repr (-mathematical)))
          (Maps.PTree.set (cmwd_sign descriptor)
            (Values.Vint (Int.repr (-1)))
            (Maps.PTree.set (cmwd_t1 descriptor)
              (Values.Vint (Int.repr (-1))) le))) = Some pointer).
    { rewrite Maps.PTree.gso by
        (unfold compact_medium_writer_identifiers_well_formed in Hwell; tauto).
      exact Hpointer_tag. }
    destruct (compact_medium_writer_tag_lvalue_from_layout
      ge descriptor _ _ _ _ _ _ Hlayout Hpointer_tag H3) as
      (base & Hpointer_base & Htag_offset & Htag_full).
    subst pointer. subst ofs0. subst bf0.
    destruct (compact_medium_writer_digit_lvalue_from_layout
      ge descriptor _ _ _ _ _ _ Hlayout Hpointer_digit H1) as
      (digit_base & Hsame_pointer & Hdigit_offset & Hdigit_full).
    inversion Hsame_pointer; subst loc digit_base.
    subst ofs. subst bf.
    change (Clight.assign_loc ge tulong m1 loc0
      (Ptrofs.add base (Ptrofs.repr 16)) Ctypes.Full
      (Values.Vlong (Int64.repr 10)) m3) in H22.
    pose proof (compact_assign_ulong_inv _ _ _ _ _ _ H22) as Hstore_tag.
    change (Clight.assign_loc ge tuint m3 loc0
      (Ptrofs.add base (Ptrofs.repr 24)) Ctypes.Full
      (Values.Vint (Int.repr (-mathematical))) m') in H20.
    pose proof (compact_assign_uint_inv _ _ _ _ _ _ H20) as Hstore_digit.
    destruct (compact_medium_actual_store_load_roundtrip
      m1 m3 m' loc0 base (Int64.repr 10) (Int.repr (-mathematical))
      Hstore_tag Hstore_digit) as [Hload_tag Hload_digit].
    assert (Hencoded_tag : compact_medium_encoded_tag mathematical = 10).
    { unfold compact_medium_encoded_tag, compact_medium_encoded_sign.
      assert (Htest : Z.ltb mathematical 0 = true) by
        (apply Z.ltb_lt; exact Hnegative).
      rewrite Htest. reflexivity. }
    assert (Hencoded_digit :
      compact_medium_encoded_digit mathematical = -mathematical).
    { unfold compact_medium_encoded_digit. rewrite Z.abs_neq; lia. }
    unfold compact_medium_memory_relation.
    exists loc0, base. repeat split; try reflexivity.
    + rewrite Hencoded_tag. exact Hload_tag.
    + rewrite Hencoded_digit. exact Hload_digit.
  - unfold Int64.lt in Hfirst_branch.
    rewrite Hsigned, Int64.signed_zero in Hfirst_branch.
    destruct (Coqlib.zlt mathematical 0) as [Hnegative | Hnonnegative];
      try discriminate.
    assert (Hzero_le : 0 <= mathematical) by lia.
    assert (Hv2 : v2 = Values.Vint (Int.repr 1)) by
      (eapply eval_medium_positive_one; exact H11).
    subst v2.
    pose proof (eval_tempvar_inv ge Clight.empty_env _ m1
      (cmwd_t1 descriptor) tint v3 H14) as Hsign_lookup.
    rewrite Maps.PTree.gss in Hsign_lookup.
    inversion Hsign_lookup; subst v3.
    assert (Hv : v = Values.Vint (Int.repr mathematical)) by
      (eapply eval_medium_nonnegative_payload_digit;
       [exact Hpayload_after_sign | exact Hcompact | exact Hzero_le |
        exact H10]).
    subst v.
    pose proof (eval_tempvar_inv ge Clight.empty_env _ m3
      (cmwd_t2 descriptor) tuint v4 H2) as Hdigit_lookup.
    rewrite Maps.PTree.gss in Hdigit_lookup.
    inversion Hdigit_lookup; subst v4.
    change (Some (Values.Vint (Int.repr mathematical)) = Some v5) in H9.
    injection H9 as <-.
    assert (Htag_sign :
      Maps.PTree.get (cmwd_sign descriptor)
        (Maps.PTree.set (cmwd_sign descriptor) (Values.Vint (Int.repr 1))
          (Maps.PTree.set (cmwd_t1 descriptor) (Values.Vint (Int.repr 1)) le)) =
      Some (Values.Vint (Int.repr 1))) by
      (rewrite Maps.PTree.gss; reflexivity).
    assert (Hv6 : v6 = Values.Vlong (Int64.repr 8)).
    { pose proof (eval_medium_tag ge Clight.empty_env _ m1
        (cmwd_sign descriptor) 1 v6 Htag_sign
        (or_intror eq_refl) H4) as Htag.
      cbn in Htag. exact Htag. }
    subst v6.
    change (Some (Values.Vlong (Int64.repr 8)) = Some v7) in H16.
    injection H16 as <-.
    assert (Hpointer_tag :
      Maps.PTree.get (cmwd_value descriptor)
        (Maps.PTree.set (cmwd_sign descriptor) (Values.Vint (Int.repr 1))
          (Maps.PTree.set (cmwd_t1 descriptor) (Values.Vint (Int.repr 1)) le)) =
      Some pointer).
    { rewrite Maps.PTree.gso by
        (unfold compact_medium_writer_identifiers_well_formed in Hwell; tauto).
      rewrite Maps.PTree.gso by
        (unfold compact_medium_writer_identifiers_well_formed in Hwell; tauto).
      exact Hpointer. }
    assert (Hpointer_digit :
      Maps.PTree.get (cmwd_value descriptor)
        (Maps.PTree.set (cmwd_t2 descriptor) (Values.Vint (Int.repr mathematical))
          (Maps.PTree.set (cmwd_sign descriptor) (Values.Vint (Int.repr 1))
            (Maps.PTree.set (cmwd_t1 descriptor) (Values.Vint (Int.repr 1))
              le))) = Some pointer).
    { rewrite Maps.PTree.gso by
        (unfold compact_medium_writer_identifiers_well_formed in Hwell; tauto).
      exact Hpointer_tag. }
    destruct (compact_medium_writer_tag_lvalue_from_layout
      ge descriptor _ _ _ _ _ _ Hlayout Hpointer_tag H3) as
      (base & Hpointer_base & Htag_offset & Htag_full).
    subst pointer. subst ofs0. subst bf0.
    destruct (compact_medium_writer_digit_lvalue_from_layout
      ge descriptor _ _ _ _ _ _ Hlayout Hpointer_digit H1) as
      (digit_base & Hsame_pointer & Hdigit_offset & Hdigit_full).
    inversion Hsame_pointer; subst loc digit_base.
    subst ofs. subst bf.
    change (Clight.assign_loc ge tulong m1 loc0
      (Ptrofs.add base (Ptrofs.repr 16)) Ctypes.Full
      (Values.Vlong (Int64.repr 8)) m3) in H22.
    pose proof (compact_assign_ulong_inv _ _ _ _ _ _ H22) as Hstore_tag.
    change (Clight.assign_loc ge tuint m3 loc0
      (Ptrofs.add base (Ptrofs.repr 24)) Ctypes.Full
      (Values.Vint (Int.repr mathematical)) m') in H20.
    pose proof (compact_assign_uint_inv _ _ _ _ _ _ H20) as Hstore_digit.
    destruct (compact_medium_actual_store_load_roundtrip
      m1 m3 m' loc0 base (Int64.repr 8) (Int.repr mathematical)
      Hstore_tag Hstore_digit) as [Hload_tag Hload_digit].
    assert (Hencoded_tag : compact_medium_encoded_tag mathematical = 8).
    { unfold compact_medium_encoded_tag, compact_medium_encoded_sign.
      assert (Htest : Z.ltb mathematical 0 = false) by
        (apply Z.ltb_ge; exact Hzero_le).
      rewrite Htest. reflexivity. }
    assert (Hencoded_digit :
      compact_medium_encoded_digit mathematical = mathematical).
    { unfold compact_medium_encoded_digit. rewrite Z.abs_eq; lia. }
    unfold compact_medium_memory_relation.
    exists loc0, base. repeat split; try reflexivity.
    + rewrite Hencoded_tag. exact Hload_tag.
    + rewrite Hencoded_digit. exact Hload_digit.
Qed.

Theorem compact_medium_writer_internal_result_from_clight :
  forall ge descriptor,
    compact_medium_layout_receipt ge descriptor ->
    compact_medium_writer_identifiers_well_formed descriptor ->
    @compact_internal_medium_writer_result_spec Clight.function_entry2 ge
      (compact_medium_writer_function descriptor)
      compact_medium_memory_relation.
Proof.
  intros ge descriptor Hlayout Hwell m pointer machine mathematical trace
    m' result Hsigned Hcompact Hcall.
  inversion Hcall; subst.
  cbn in H0.
  inversion H0 as [Hvars Hparams Hdisjoint Halloc Hbind]; subst.
  inversion Halloc; subst.
  cbn in Hbind. inversion Hbind; subst.
  assert (Hvalue :
    Maps.PTree.get (cmwd_value descriptor)
      (Maps.PTree.set (cmwd_payload descriptor) (Values.Vlong machine)
        (Maps.PTree.set (cmwd_value descriptor) pointer
          (Maps.PTree.set (cmwd_sign descriptor) Values.Vundef
            (Maps.PTree.set (cmwd_t2 descriptor) Values.Vundef
              (Maps.PTree.set (cmwd_t1 descriptor) Values.Vundef
                (Maps.PTree.empty Values.val)))))) = Some pointer).
  { rewrite Maps.PTree.gso by
      (unfold compact_medium_writer_identifiers_well_formed in Hwell; tauto).
    rewrite Maps.PTree.gss. reflexivity. }
  assert (Hpayload :
    Maps.PTree.get (cmwd_payload descriptor)
      (Maps.PTree.set (cmwd_payload descriptor) (Values.Vlong machine)
        (Maps.PTree.set (cmwd_value descriptor) pointer
          (Maps.PTree.set (cmwd_sign descriptor) Values.Vundef
            (Maps.PTree.set (cmwd_t2 descriptor) Values.Vundef
              (Maps.PTree.set (cmwd_t1 descriptor) Values.Vundef
                (Maps.PTree.empty Values.val)))))) =
      Some (Values.Vlong machine)).
  { apply Maps.PTree.gss. }
  cbn in H4. inversion H4; subst.
  eapply compact_medium_writer_body_result_from_clight; eauto.
Qed.

(** Complete symbolic execution of the guard-reachable two-digit writer.  The
    proof uses only Clight expression/statement semantics, the generated layout
    receipt, and the shared [PyLong] memory observation relation. *)
Lemma compact_large_writer_body_result_from_clight :
  forall ge descriptor,
    compact_large_layout_receipt ge descriptor ->
    compact_large_writer_identifiers_well_formed descriptor ->
    forall le m pointer machine mathematical trace le' m' outcome,
      Maps.PTree.get (clwd_value descriptor) le = Some pointer ->
      Maps.PTree.get (clwd_payload descriptor) le =
        Some (Values.Vlong machine) ->
      Int64.signed machine = mathematical ->
      compact_two_digit_payload mathematical ->
      ~ compact_payload mathematical ->
      ClightBigstep.exec_stmt Clight.function_entry2 ge Clight.empty_env
        le m (fn_body (compact_large_writer_function descriptor))
        trace le' m' outcome ->
      compact_large_memory_relation m' pointer mathematical.
Proof.
  intros ge descriptor Hlayout Hwell le m pointer machine mathematical
    trace le' m' outcome Hpointer Hpayload Hsigned Htwo Hlarge Hexec.
  pose proof (compact_two_digit_payload_fits_int64 mathematical Htwo) as Hfits.
  assert (Hmachine : machine = Int64.repr mathematical).
  { rewrite <- Hsigned. symmetry. apply Int64.repr_signed. }
  subst machine.
  cbn in Hexec.
  repeat match goal with
  | H : ClightBigstep.exec_stmt _ _ _ _ _ (Ssequence _ _) _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : ClightBigstep.exec_stmt _ _ _ _ _ (Sifthenelse _ _ _) _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : ClightBigstep.exec_stmt _ _ _ _ _
      (if ?branch then _ else _) _ _ _ _ |- _ =>
      destruct branch; cbn in H; inversion H; subst; clear H
  | H : ClightBigstep.exec_stmt _ _ _ _ _ (Sset _ _) _ _ _ _ |- _ =>
      inversion H; subst; clear H
  | H : ClightBigstep.exec_stmt _ _ _ _ _ (Sassign _ _) _ _ _ _ |- _ =>
      inversion H; subst; clear H
  end; try contradiction.
  all: assert (Hpayload_after_magnitude :
    Maps.PTree.get (clwd_payload descriptor)
      (Maps.PTree.set (clwd_magnitude descriptor) v3
        (Maps.PTree.set (clwd_t1 descriptor) v2 le)) =
      Some (Values.Vlong (Int64.repr mathematical))) by
    (rewrite Maps.PTree.gso by (unfold
      compact_large_writer_identifiers_well_formed,
      compact_medium_writer_identifiers_well_formed,
      compact_large_writer_medium_view in Hwell; cbn in Hwell; tauto);
     rewrite Maps.PTree.gso by (unfold
       compact_large_writer_identifiers_well_formed,
       compact_medium_writer_identifiers_well_formed,
       compact_large_writer_medium_view in Hwell; cbn in Hwell; tauto);
     exact Hpayload).
  all: pose proof (eval_long_lt_zero_branch ge Clight.empty_env le m4
    (clwd_payload descriptor) (Int64.repr mathematical) v1 _
    Hpayload H8 H16) as Hfirst_branch.
  all: pose proof (eval_long_lt_zero_branch ge Clight.empty_env _ m4
    (clwd_payload descriptor) (Int64.repr mathematical) v0 _
    Hpayload_after_magnitude H5 H18) as Hsecond_branch.
  all: try congruence.
  - unfold Int64.lt in Hfirst_branch.
    rewrite Hsigned, Int64.signed_zero in Hfirst_branch.
    destruct (Coqlib.zlt mathematical 0) as [Hnegative | Hnonnegative];
      try discriminate.
    assert (Hv2 : v2 = Values.Vlong (Int64.repr (Z.abs mathematical))) by
      (eapply eval_large_negative_magnitude;
       [exact Hpayload | exact Htwo | exact Hnegative | exact H11]).
    subst v2.
    pose proof (eval_tempvar_inv ge Clight.empty_env _ m4
      (clwd_t1 descriptor) tulong v3 H15) as Hmagnitude_lookup.
    rewrite Maps.PTree.gss in Hmagnitude_lookup.
    inversion Hmagnitude_lookup; subst v3.
    assert (Hv : v = Values.Vlong (Int64.repr 18)) by
      (eapply eval_large_tag_constant; [left; reflexivity | exact H10]).
    subst v.
    pose proof (eval_tempvar_inv ge Clight.empty_env _ m4
      (clwd_t2 descriptor) tulong v4 H2) as Htag_lookup.
    rewrite Maps.PTree.gss in Htag_lookup.
    inversion Htag_lookup; subst v4.
    change (Some (Values.Vlong (Int64.repr 18)) = Some v5) in H9.
    injection H9 as <-.
    assert (Hmagnitude :
      Maps.PTree.get (clwd_magnitude descriptor)
        (Maps.PTree.set (clwd_t2 descriptor) (Values.Vlong (Int64.repr 18))
          (Maps.PTree.set (clwd_magnitude descriptor)
            (Values.Vlong (Int64.repr (Z.abs mathematical)))
            (Maps.PTree.set (clwd_t1 descriptor)
              (Values.Vlong (Int64.repr (Z.abs mathematical))) le))) =
      Some (Values.Vlong (Int64.repr (Z.abs mathematical)))).
    { rewrite Maps.PTree.gso by (unfold
        compact_large_writer_identifiers_well_formed,
        compact_medium_writer_identifiers_well_formed,
        compact_large_writer_medium_view in Hwell; cbn in Hwell; tauto).
      rewrite Maps.PTree.gss. reflexivity. }
    assert (Hv8 : v8 = Values.Vint
      (Int.repr (compact_large_encoded_digit0 mathematical))) by
      (eapply eval_large_digit0; eauto).
    subst v8.
    change (Some (Values.Vint
      (Int.repr (compact_large_encoded_digit0 mathematical))) = Some v9)
      in H21.
    injection H21 as <-.
    assert (Hv6 : v6 = Values.Vint
      (Int.repr (compact_large_encoded_digit1 mathematical))) by
      (eapply eval_large_digit1; eauto).
    subst v6.
    change (Some (Values.Vint
      (Int.repr (compact_large_encoded_digit1 mathematical))) = Some v7)
      in H17.
    injection H17 as <-.
    assert (Hpointer_all :
      Maps.PTree.get (clwd_value descriptor)
        (Maps.PTree.set (clwd_t2 descriptor) (Values.Vlong (Int64.repr 18))
          (Maps.PTree.set (clwd_magnitude descriptor)
            (Values.Vlong (Int64.repr (Z.abs mathematical)))
            (Maps.PTree.set (clwd_t1 descriptor)
              (Values.Vlong (Int64.repr (Z.abs mathematical))) le))) =
      Some pointer).
    { repeat rewrite Maps.PTree.gso by (unfold
        compact_large_writer_identifiers_well_formed,
        compact_medium_writer_identifiers_well_formed,
        compact_large_writer_medium_view in Hwell; cbn in Hwell; tauto).
      exact Hpointer. }
    destruct (compact_large_writer_tag_lvalue_from_layout ge descriptor
      _ _ _ _ _ _ Hlayout Hpointer_all H1) as
      (base & Hpointer_base & Htag_offset & Htag_full).
    subst pointer. subst ofs. subst bf.
    destruct (compact_large_writer_digit0_lvalue_from_layout ge descriptor
      _ _ _ _ _ _ Hlayout Hpointer_all H7) as
      (digit0_base & Hsame_pointer0 & Hdigit0_offset & Hdigit0_full).
    inversion Hsame_pointer0; subst loc1 digit0_base.
    subst ofs1. subst bf1.
    destruct (compact_large_writer_digit1_lvalue_from_layout ge descriptor
      _ _ _ _ _ _ Hlayout Hpointer_all H3) as
      (digit1_base & Hsame_pointer1 & Hdigit1_offset & Hdigit1_full).
    inversion Hsame_pointer1; subst loc0 digit1_base.
    subst ofs0. subst bf0.
    change (Clight.assign_loc ge tulong m4 loc
      (Ptrofs.add base (Ptrofs.repr 16)) Ctypes.Full
      (Values.Vlong (Int64.repr 18)) m2) in H20.
    pose proof (compact_assign_ulong_inv _ _ _ _ _ _ H20) as Hstore_tag.
    change (Clight.assign_loc ge tuint m2 loc
      (Ptrofs.add base (Ptrofs.repr 24)) Ctypes.Full
      (Values.Vint (Int.repr (compact_large_encoded_digit0 mathematical))) m3)
      in H26.
    pose proof (compact_assign_uint_inv _ _ _ _ _ _ H26) as Hstore_digit0.
    change (Clight.assign_loc ge tuint m3 loc
      (Ptrofs.add base (Ptrofs.repr 28)) Ctypes.Full
      (Values.Vint (Int.repr (compact_large_encoded_digit1 mathematical))) m')
      in H24.
    pose proof (compact_assign_uint_inv _ _ _ _ _ _ H24) as Hstore_digit1.
    destruct (compact_large_actual_store_load_roundtrip m4 m2 m3 m' loc base
      (Int64.repr 18)
      (Int.repr (compact_large_encoded_digit0 mathematical))
      (Int.repr (compact_large_encoded_digit1 mathematical))
      Hstore_tag Hstore_digit0 Hstore_digit1) as
      (Hload_tag & Hload_digit0 & Hload_digit1).
    assert (Hencoded_tag : compact_large_encoded_tag mathematical = 18).
    { unfold compact_large_encoded_tag.
      assert (Htest : Z.ltb mathematical 0 = true) by
        (apply Z.ltb_lt; exact Hnegative).
      rewrite Htest. reflexivity. }
    unfold compact_large_memory_relation.
    exists loc, base. repeat split; try reflexivity.
    + rewrite Hencoded_tag. exact Hload_tag.
    + exact Hload_digit0.
    + exact Hload_digit1.
  - unfold Int64.lt in Hfirst_branch.
    rewrite Hsigned, Int64.signed_zero in Hfirst_branch.
    destruct (Coqlib.zlt mathematical 0) as [Hnegative | Hnonnegative];
      try discriminate.
    assert (Hzero_le : 0 <= mathematical) by lia.
    assert (Hv2 : v2 = Values.Vlong (Int64.repr (Z.abs mathematical))) by
      (eapply eval_large_nonnegative_magnitude;
       [exact Hpayload | exact Htwo | exact Hzero_le | exact H11]).
    subst v2.
    pose proof (eval_tempvar_inv ge Clight.empty_env _ m4
      (clwd_t1 descriptor) tulong v3 H15) as Hmagnitude_lookup.
    rewrite Maps.PTree.gss in Hmagnitude_lookup.
    inversion Hmagnitude_lookup; subst v3.
    assert (Hv : v = Values.Vlong (Int64.repr 16)) by
      (eapply eval_large_tag_constant; [right; reflexivity | exact H10]).
    subst v.
    pose proof (eval_tempvar_inv ge Clight.empty_env _ m4
      (clwd_t2 descriptor) tulong v4 H2) as Htag_lookup.
    rewrite Maps.PTree.gss in Htag_lookup.
    inversion Htag_lookup; subst v4.
    change (Some (Values.Vlong (Int64.repr 16)) = Some v5) in H9.
    injection H9 as <-.
    assert (Hmagnitude :
      Maps.PTree.get (clwd_magnitude descriptor)
        (Maps.PTree.set (clwd_t2 descriptor) (Values.Vlong (Int64.repr 16))
          (Maps.PTree.set (clwd_magnitude descriptor)
            (Values.Vlong (Int64.repr (Z.abs mathematical)))
            (Maps.PTree.set (clwd_t1 descriptor)
              (Values.Vlong (Int64.repr (Z.abs mathematical))) le))) =
      Some (Values.Vlong (Int64.repr (Z.abs mathematical)))).
    { rewrite Maps.PTree.gso by (unfold
        compact_large_writer_identifiers_well_formed,
        compact_medium_writer_identifiers_well_formed,
        compact_large_writer_medium_view in Hwell; cbn in Hwell; tauto).
      rewrite Maps.PTree.gss. reflexivity. }
    assert (Hv8 : v8 = Values.Vint
      (Int.repr (compact_large_encoded_digit0 mathematical))) by
      (eapply eval_large_digit0; eauto).
    subst v8.
    change (Some (Values.Vint
      (Int.repr (compact_large_encoded_digit0 mathematical))) = Some v9)
      in H21.
    injection H21 as <-.
    assert (Hv6 : v6 = Values.Vint
      (Int.repr (compact_large_encoded_digit1 mathematical))) by
      (eapply eval_large_digit1; eauto).
    subst v6.
    change (Some (Values.Vint
      (Int.repr (compact_large_encoded_digit1 mathematical))) = Some v7)
      in H17.
    injection H17 as <-.
    assert (Hpointer_all :
      Maps.PTree.get (clwd_value descriptor)
        (Maps.PTree.set (clwd_t2 descriptor) (Values.Vlong (Int64.repr 16))
          (Maps.PTree.set (clwd_magnitude descriptor)
            (Values.Vlong (Int64.repr (Z.abs mathematical)))
            (Maps.PTree.set (clwd_t1 descriptor)
              (Values.Vlong (Int64.repr (Z.abs mathematical))) le))) =
      Some pointer).
    { repeat rewrite Maps.PTree.gso by (unfold
        compact_large_writer_identifiers_well_formed,
        compact_medium_writer_identifiers_well_formed,
        compact_large_writer_medium_view in Hwell; cbn in Hwell; tauto).
      exact Hpointer. }
    destruct (compact_large_writer_tag_lvalue_from_layout ge descriptor
      _ _ _ _ _ _ Hlayout Hpointer_all H1) as
      (base & Hpointer_base & Htag_offset & Htag_full).
    subst pointer. subst ofs. subst bf.
    destruct (compact_large_writer_digit0_lvalue_from_layout ge descriptor
      _ _ _ _ _ _ Hlayout Hpointer_all H7) as
      (digit0_base & Hsame_pointer0 & Hdigit0_offset & Hdigit0_full).
    inversion Hsame_pointer0; subst loc1 digit0_base.
    subst ofs1. subst bf1.
    destruct (compact_large_writer_digit1_lvalue_from_layout ge descriptor
      _ _ _ _ _ _ Hlayout Hpointer_all H3) as
      (digit1_base & Hsame_pointer1 & Hdigit1_offset & Hdigit1_full).
    inversion Hsame_pointer1; subst loc0 digit1_base.
    subst ofs0. subst bf0.
    change (Clight.assign_loc ge tulong m4 loc
      (Ptrofs.add base (Ptrofs.repr 16)) Ctypes.Full
      (Values.Vlong (Int64.repr 16)) m2) in H20.
    pose proof (compact_assign_ulong_inv _ _ _ _ _ _ H20) as Hstore_tag.
    change (Clight.assign_loc ge tuint m2 loc
      (Ptrofs.add base (Ptrofs.repr 24)) Ctypes.Full
      (Values.Vint (Int.repr (compact_large_encoded_digit0 mathematical))) m3)
      in H26.
    pose proof (compact_assign_uint_inv _ _ _ _ _ _ H26) as Hstore_digit0.
    change (Clight.assign_loc ge tuint m3 loc
      (Ptrofs.add base (Ptrofs.repr 28)) Ctypes.Full
      (Values.Vint (Int.repr (compact_large_encoded_digit1 mathematical))) m')
      in H24.
    pose proof (compact_assign_uint_inv _ _ _ _ _ _ H24) as Hstore_digit1.
    destruct (compact_large_actual_store_load_roundtrip m4 m2 m3 m' loc base
      (Int64.repr 16)
      (Int.repr (compact_large_encoded_digit0 mathematical))
      (Int.repr (compact_large_encoded_digit1 mathematical))
      Hstore_tag Hstore_digit0 Hstore_digit1) as
      (Hload_tag & Hload_digit0 & Hload_digit1).
    assert (Hencoded_tag : compact_large_encoded_tag mathematical = 16).
    { unfold compact_large_encoded_tag.
      assert (Htest : Z.ltb mathematical 0 = false) by
        (apply Z.ltb_ge; exact Hzero_le).
      rewrite Htest. reflexivity. }
    unfold compact_large_memory_relation.
    exists loc, base. repeat split; try reflexivity.
    + rewrite Hencoded_tag. exact Hload_tag.
    + exact Hload_digit0.
    + exact Hload_digit1.
Qed.

Theorem compact_large_writer_internal_result_from_clight :
  forall ge descriptor,
    compact_large_layout_receipt ge descriptor ->
    compact_large_writer_identifiers_well_formed descriptor ->
    @compact_internal_large_writer_result_spec Clight.function_entry2 ge
      (compact_large_writer_function descriptor)
      compact_large_memory_relation.
Proof.
  intros ge descriptor Hlayout Hwell m pointer machine mathematical trace
    m' result Hsigned Htwo Hlarge Hcall.
  inversion Hcall; subst.
  cbn in H0.
  inversion H0 as [Hvars Hparams Hdisjoint Halloc Hbind]; subst.
  inversion Halloc; subst.
  cbn in Hbind. inversion Hbind; subst.
  assert (Hvalue :
    Maps.PTree.get (clwd_value descriptor)
      (Maps.PTree.set (clwd_payload descriptor) (Values.Vlong machine)
        (Maps.PTree.set (clwd_value descriptor) pointer
          (Maps.PTree.set (clwd_magnitude descriptor) Values.Vundef
            (Maps.PTree.set (clwd_t2 descriptor) Values.Vundef
              (Maps.PTree.set (clwd_t1 descriptor) Values.Vundef
                (Maps.PTree.empty Values.val)))))) = Some pointer).
  { rewrite Maps.PTree.gso by (unfold
      compact_large_writer_identifiers_well_formed,
      compact_medium_writer_identifiers_well_formed,
      compact_large_writer_medium_view in Hwell; cbn in Hwell; tauto).
    rewrite Maps.PTree.gss. reflexivity. }
  assert (Hpayload :
    Maps.PTree.get (clwd_payload descriptor)
      (Maps.PTree.set (clwd_payload descriptor) (Values.Vlong machine)
        (Maps.PTree.set (clwd_value descriptor) pointer
          (Maps.PTree.set (clwd_magnitude descriptor) Values.Vundef
            (Maps.PTree.set (clwd_t2 descriptor) Values.Vundef
              (Maps.PTree.set (clwd_t1 descriptor) Values.Vundef
                (Maps.PTree.empty Values.val)))))) =
      Some (Values.Vlong machine)).
  { apply Maps.PTree.gss. }
  cbn in H4. inversion H4; subst.
  eapply compact_large_writer_body_result_from_clight; eauto.
Qed.

Section FastBoxerClightCertificate.
  Variable ge : genv.

  Lemma compact_statement_call_always_normal :
    forall result function_expression arguments,
      @statement_always_normal Clight.function_entry2 ge
        (Scall result function_expression arguments).
  Proof.
    intros result function_expression arguments
      e le m trace le' m' outcome Hexec.
    inversion Hexec. reflexivity.
  Qed.

  Section FastBoxerClightBody.
    Variable runtime : compact_boxer_runtime_descriptor.
    Variable locals : compact_fast_boxer_locals.
    Variable represents : compact_c_value_relation.

    Local Definition fast_long_pointer :=
      compact_long_pointer_type runtime.

    Local Definition compact_observed_outcome
        (memory : Memory.Mem.mem) (outcome : ClightBigstep.outcome)
        (mathematical : Z) : Prop :=
      forall result,
        ClightBigstep.outcome_result_value outcome tulong result memory ->
        result = Values.Vnullptr \/
          (result <> Values.Vnullptr /\
           represents memory result mathematical).

    Local Definition compact_fast_small_phase : statement :=
      Ssequence
        (Scall (Some (cfbl_t2 locals))
          (Evar (cbrd_is_small runtime)
            (Tfunction [tlong] tint cc_default))
          [Etempvar (cfbl_payload locals) tlong])
        (Sifthenelse (Etempvar (cfbl_t2 locals) tint)
          (Ssequence
            (compact_unary_box_statement runtime
              (cbrd_get_small runtime) (cfbl_payload locals)
              (cfbl_t1 locals))
            (Sreturn
              (Some
                (Ecast
                  (Etempvar (cfbl_t1 locals) fast_long_pointer)
                  tulong))))
          Sskip).

    Lemma compact_fast_small_phase_observation :
      forall e le m machine mathematical trace le' m' outcome,
        compact_fast_boxer_locals_well_formed locals ->
        Maps.PTree.get (cfbl_payload locals) le =
          Some (Values.Vlong machine) ->
        Int64.signed machine = mathematical ->
        e = Clight.empty_env ->
        @compact_unary_box_atom_spec Clight.function_entry2 ge runtime
          (cbrd_get_small runtime) (cfbl_payload locals) (cfbl_t1 locals)
          represents ->
        @compact_pointer_projection_atom_spec ge runtime represents ->
        @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
          compact_fast_small_phase trace le' m' outcome ->
        (outcome = ClightBigstep.Out_normal /\
         Maps.PTree.get (cfbl_payload locals) le' =
           Some (Values.Vlong machine)) \/
        (outcome <> ClightBigstep.Out_normal /\
         compact_observed_outcome m' outcome mathematical).
    Proof.
      intros e le m machine mathematical trace le' m' outcome
        Hwell Hpayload Hsigned Hempty Hsmall Hprojection Hexec.
      subst e.
      unfold compact_fast_small_phase in Hexec.
      destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
        (Scall (Some (cfbl_t2 locals))
          (Evar (cbrd_is_small runtime)
            (Tfunction [tlong] tint cc_default))
          [Etempvar (cfbl_payload locals) tlong])
        (Sifthenelse (Etempvar (cfbl_t2 locals) tint)
          (Ssequence
            (compact_unary_box_statement runtime
              (cbrd_get_small runtime) (cfbl_payload locals)
              (cfbl_t1 locals))
            (Sreturn
              (Some
                (Ecast
                  (Etempvar (cfbl_t1 locals) fast_long_pointer)
                  tulong))))
          Sskip)
        Clight.empty_env le m trace le' m' outcome
        (compact_statement_call_always_normal _ _ _) Hexec)
        as (classifier_trace & classifier_le & classifier_m & branch_trace &
            Hclassifier & Hif).
      assert (Hpayload_after_classifier :
        Maps.PTree.get (cfbl_payload locals) classifier_le =
          Some (Values.Vlong machine)).
      { eapply statement_call_preserves_lookup; eauto.
        unfold compact_fast_boxer_locals_well_formed in Hwell. tauto. }
      inversion Hif; subst.
      match goal with branch : bool |- _ => destruct branch end.
      - cbn in *.
        match goal with
        | H : @ClightBigstep.exec_stmt _ _ _ _ _
            (Ssequence
              (compact_unary_box_statement runtime _ _ _)
              (Sreturn _)) _ _ _ _ |- _ => rename H into Hbranch
        end.
        destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
          (compact_unary_box_statement runtime
            (cbrd_get_small runtime) (cfbl_payload locals) (cfbl_t1 locals))
          (Sreturn
            (Some
              (Ecast (Etempvar (cfbl_t1 locals) fast_long_pointer) tulong)))
          Clight.empty_env classifier_le classifier_m branch_trace le' m'
          outcome (compact_statement_call_always_normal _ _ _) Hbranch)
          as (small_trace & small_le & small_m & return_trace &
              Hsmall_call & Hreturn).
        destruct (Hsmall Clight.empty_env classifier_le classifier_m machine
          (Int64.signed machine) small_trace small_le small_m
          ClightBigstep.Out_normal)
          as (small_result & Hsmall_le & Hsmall_result);
          try assumption; try reflexivity.
        subst small_le. inversion Hreturn; subst.
        right. split; [congruence |]. intros result Houtcome.
        match type of Houtcome with
        | ClightBigstep.outcome_result_value
            (ClightBigstep.Out_return (Some (?projected, ?return_type)))
            tulong result m' =>
            change (ClightBigstep.outcome_result_value
              (ClightBigstep.Out_return (Some (projected, tulong)))
              tulong result m') in Houtcome;
            pose proof (outcome_result_tulong_identity
              projected m' result Houtcome) as Hresult
        end.
        subst result.
        eapply Hprojection with
          (pointer_temp := cfbl_t1 locals) (pointer := small_result).
        + apply Maps.PTree.gss.
        + exact H3.
        + exact Hsmall_result.
      - cbn in *.
        match goal with
        | H : @ClightBigstep.exec_stmt _ _ _ _ _ Sskip _ _ _ _ |- _ =>
            rename H into Hbranch
        end.
        inversion Hbranch; subst.
        left. split; [reflexivity | exact Hpayload_after_classifier].
    Qed.

    Local Definition compact_return_null_tulong : statement :=
      Sreturn
        (Some (Ecast (Econst_int (Int.repr 0) tint) tulong)).

    Lemma eval_lvalue_cast_absurd :
      forall e le m expression target block offset bitfield,
        ~ Clight.eval_lvalue ge e le m (Ecast expression target)
            block offset bitfield.
    Proof.
      intros e le m expression target block offset bitfield Heval.
      inversion Heval.
    Qed.

    Lemma eval_lvalue_const_int_absurd :
      forall e le m value target block offset bitfield,
        ~ Clight.eval_lvalue ge e le m (Econst_int value target)
            block offset bitfield.
    Proof.
      intros e le m value target block offset bitfield Heval.
      inversion Heval.
    Qed.

    Lemma compact_return_null_tulong_observation :
      forall e le m trace le' m' outcome result,
        @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
          compact_return_null_tulong trace le' m' outcome ->
        ClightBigstep.outcome_result_value outcome tulong result m' ->
        result = Values.Vnullptr.
    Proof.
      intros e le m trace le' m' outcome result Hexec Houtcome.
      unfold compact_return_null_tulong in Hexec.
      inversion Hexec; subst. inversion H3; subst.
      - match goal with
        | Hconstant : Clight.eval_expr _ _ _ _ (Econst_int _ _) _ |- _ =>
            rename Hconstant into Hconst
        end.
        inversion Hconst; subst.
        + cbn in H4. inversion H4; subst.
          destruct Houtcome as [_ Hcast].
          pose proof (sem_cast_tulong_to_tulong_identity _ _ _ Hcast)
            as Hresult.
          subst result. reflexivity.
        + exfalso. eapply eval_lvalue_const_int_absurd; eauto.
      - exfalso. eapply eval_lvalue_cast_absurd; eauto.
    Qed.

    Local Definition compact_fast_medium_phase : statement :=
      Ssequence
        (compact_medium_classifier_statement runtime
          (cfbl_payload locals) (cfbl_t3 locals))
        (Sifthenelse
          (Eunop Onotbool (Etempvar (cfbl_t3 locals) tint) tint)
          compact_return_null_tulong Sskip).

    Lemma compact_fast_medium_phase_observation :
      forall e le m machine mathematical trace le' m' outcome,
        compact_fast_boxer_locals_well_formed locals ->
        Maps.PTree.get (cfbl_payload locals) le =
          Some (Values.Vlong machine) ->
        Int64.signed machine = mathematical ->
        e = Clight.empty_env ->
        @compact_medium_classifier_atom_spec Clight.function_entry2 ge runtime
          (cfbl_payload locals) (cfbl_t3 locals) ->
        @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
          compact_fast_medium_phase trace le' m' outcome ->
        (outcome = ClightBigstep.Out_normal /\
         Maps.PTree.get (cfbl_payload locals) le' =
           Some (Values.Vlong machine) /\
         compact_payload mathematical) \/
        (outcome <> ClightBigstep.Out_normal /\
         compact_observed_outcome m' outcome mathematical).
    Proof.
      intros e le m machine mathematical trace le' m' outcome
        Hwell Hpayload Hsigned Hempty Hclassifier_atom Hexec.
      subst e. unfold compact_fast_medium_phase in Hexec.
      destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
        (compact_medium_classifier_statement runtime
          (cfbl_payload locals) (cfbl_t3 locals))
        (Sifthenelse
          (Eunop Onotbool (Etempvar (cfbl_t3 locals) tint) tint)
          compact_return_null_tulong Sskip)
        Clight.empty_env le m trace le' m' outcome
        (compact_statement_call_always_normal _ _ _) Hexec)
        as (classifier_trace & classifier_le & classifier_m & branch_trace &
            Hclassifier & Hif).
      destruct (Hclassifier_atom Clight.empty_env le m machine
        classifier_trace classifier_le classifier_m
        ClightBigstep.Out_normal eq_refl Hpayload Hclassifier)
        as [Hclassifier_le Hclassifier_memory].
      subst classifier_le. subst classifier_m.
      inversion Hif; subst.
      pose proof (@eval_classifier_notbool_branch
        ge Clight.empty_env
        (Maps.PTree.set (cfbl_t3 locals)
          (Values.Val.of_bool
            (compact_medium_classifier_machine_test machine)) le)
        m (cfbl_t3 locals)
        (compact_medium_classifier_machine_test machine)
        v1 b
        (Maps.PTree.gss (cfbl_t3 locals)
          (Values.Val.of_bool
            (compact_medium_classifier_machine_test machine)) le)
        H5 H10) as Hselected.
      subst b.
      destruct (compact_medium_classifier_machine_test machine)
        eqn:Hmedium.
      - cbn in *.
        match goal with
        | H : @ClightBigstep.exec_stmt _ _ _ _ _ Sskip _ _ _ _ |- _ =>
            inversion H; subst
        end.
        left. split.
        + reflexivity.
        + split.
          * rewrite Maps.PTree.gso.
            -- exact Hpayload.
            -- unfold compact_fast_boxer_locals_well_formed in Hwell. tauto.
          * apply compact_medium_classifier_machine_spec. exact Hmedium.
      - cbn in *.
        match goal with
        | H : @ClightBigstep.exec_stmt _ _ _ _ _
            compact_return_null_tulong _ _ _ _ |- _ =>
            pose proof H as Hreturn_null; inversion H; subst
        end.
        right. split; [congruence |]. intros result Houtcome. left.
        eapply compact_return_null_tulong_observation;
          eauto using Hreturn_null.
    Qed.

    Lemma compact_fast_call_then_set_value :
      forall e le m result_temp function_expression arguments machine
        trace le' m' outcome,
        cfbl_payload locals <> result_temp ->
        cfbl_payload locals <> cfbl_value locals ->
        Maps.PTree.get (cfbl_payload locals) le =
          Some (Values.Vlong machine) ->
        @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
          (Ssequence
            (Scall (Some result_temp) function_expression arguments)
            (Sset (cfbl_value locals)
              (Etempvar result_temp fast_long_pointer)))
          trace le' m' outcome ->
        outcome = ClightBigstep.Out_normal /\
        exists pointer,
          Maps.PTree.get (cfbl_value locals) le' = Some pointer /\
          Maps.PTree.get (cfbl_payload locals) le' =
            Some (Values.Vlong machine).
    Proof.
      intros e le m result_temp function_expression arguments machine
        trace le' m' outcome Hpayload_result Hpayload_value Hpayload Hexec.
      destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
        (Scall (Some result_temp) function_expression arguments)
        (Sset (cfbl_value locals)
          (Etempvar result_temp fast_long_pointer))
        e le m trace le' m' outcome
        (compact_statement_call_always_normal _ _ _) Hexec)
        as (call_trace & call_le & call_m & set_trace & Hcall & Hset).
      assert (Hpayload_after_call :
        Maps.PTree.get (cfbl_payload locals) call_le =
          Some (Values.Vlong machine)).
      { exact (@statement_call_preserves_lookup Clight.function_entry2 ge
          (cfbl_payload locals) (Some result_temp) function_expression
          arguments e le m call_trace call_le call_m
          ClightBigstep.Out_normal (Values.Vlong machine)
          Hpayload_result Hpayload Hcall). }
      inversion Hset; subst. split; [reflexivity |].
      eexists. split.
      - apply Maps.PTree.gss.
      - rewrite Maps.PTree.gso; assumption.
    Qed.

    Local Definition compact_fast_freelist_load : statement :=
      Ssequence
        (Scall (Some (cfbl_t4 locals))
          (Evar (cbrd_freelist_pop runtime)
            (Tfunction [] fast_long_pointer cc_default)) [])
        (Sset (cfbl_value locals)
          (Etempvar (cfbl_t4 locals) fast_long_pointer)).

    Local Definition compact_fast_malloc_load : statement :=
      Ssequence
        (Scall (Some (cfbl_t5 locals))
          (Evar (cbrd_object_malloc runtime)
            (Tfunction [tulong] fast_long_pointer cc_default))
          [Esizeof (Tstruct (cbrd_long_struct runtime) noattr) tulong])
        (Sset (cfbl_value locals)
          (Etempvar (cfbl_t5 locals) fast_long_pointer)).

    Local Definition compact_fast_null_check : statement :=
      Sifthenelse
        (Ebinop Oeq
          (Etempvar (cfbl_value locals) fast_long_pointer)
          (Ecast (Econst_int (Int.repr 0) tint) fast_long_pointer) tint)
        compact_return_null_tulong Sskip.

    Local Definition compact_fast_object_init : statement :=
      Scall None
        (Evar (cbrd_object_init runtime)
          (Tfunction [fast_long_pointer] tvoid cc_default))
        [Etempvar (cfbl_value locals) fast_long_pointer].

    Local Definition compact_fast_allocation_if : statement :=
      Sifthenelse
        (Ebinop Oeq
          (Etempvar (cfbl_value locals) fast_long_pointer)
          (Ecast (Econst_int (Int.repr 0) tint) fast_long_pointer) tint)
        (Ssequence compact_fast_malloc_load
          (Ssequence compact_fast_null_check compact_fast_object_init))
        Sskip.

    Lemma compact_fast_null_check_observation :
      forall e le m pointer machine mathematical trace le' m' outcome,
        Maps.PTree.get (cfbl_value locals) le = Some pointer ->
        Maps.PTree.get (cfbl_payload locals) le =
          Some (Values.Vlong machine) ->
        @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
          compact_fast_null_check trace le' m' outcome ->
        (outcome = ClightBigstep.Out_normal /\
         Maps.PTree.get (cfbl_value locals) le' = Some pointer /\
         Maps.PTree.get (cfbl_payload locals) le' =
           Some (Values.Vlong machine)) \/
        (outcome <> ClightBigstep.Out_normal /\
         compact_observed_outcome m' outcome mathematical).
    Proof.
      intros e le m pointer machine mathematical trace le' m' outcome
        Hpointer Hpayload Hexec.
      unfold compact_fast_null_check in Hexec. inversion Hexec; subst.
      match goal with branch : bool |- _ => destruct branch end.
      - cbn in *.
        match goal with
        | H : @ClightBigstep.exec_stmt _ _ _ _ _
            compact_return_null_tulong _ _ _ _ |- _ =>
            pose proof H as Hreturn_null; inversion H; subst
        end.
        right. split; [congruence |]. intros result Houtcome. left.
        eapply compact_return_null_tulong_observation;
          eauto using Hreturn_null.
      - cbn in *.
        match goal with
        | H : @ClightBigstep.exec_stmt _ _ _ _ _ Sskip _ _ _ _ |- _ =>
            inversion H; subst
        end.
        left. repeat split; assumption.
    Qed.

    Lemma compact_fast_allocation_if_observation :
      forall e le m pointer machine mathematical trace le' m' outcome,
        compact_fast_boxer_locals_well_formed locals ->
        Maps.PTree.get (cfbl_value locals) le = Some pointer ->
        Maps.PTree.get (cfbl_payload locals) le =
          Some (Values.Vlong machine) ->
        @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
          compact_fast_allocation_if trace le' m' outcome ->
        (outcome = ClightBigstep.Out_normal /\
         exists final_pointer,
           Maps.PTree.get (cfbl_value locals) le' = Some final_pointer /\
           Maps.PTree.get (cfbl_payload locals) le' =
             Some (Values.Vlong machine)) \/
        (outcome <> ClightBigstep.Out_normal /\
         compact_observed_outcome m' outcome mathematical).
    Proof.
      intros e le m pointer machine mathematical trace le' m' outcome
        Hwell Hpointer Hpayload Hexec.
      unfold compact_fast_allocation_if in Hexec. inversion Hexec; subst.
      match goal with branch : bool |- _ => destruct branch end.
      - cbn in *.
        match goal with
        | H : @ClightBigstep.exec_stmt _ _ _ _ _
            (Ssequence compact_fast_malloc_load
              (Ssequence compact_fast_null_check compact_fast_object_init))
            _ _ _ _ |- _ => rename H into Hbranch
        end.
        assert (Hmalloc_normal :
          @statement_always_normal Clight.function_entry2 ge
            compact_fast_malloc_load).
        { unfold compact_fast_malloc_load.
          apply statement_sequence_always_normal;
            [apply compact_statement_call_always_normal |].
          intros e0 le0 m0 trace0 le0' m0' outcome0 Hset.
          inversion Hset. reflexivity. }
        destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
          compact_fast_malloc_load
          (Ssequence compact_fast_null_check compact_fast_object_init)
          e le m trace le' m' outcome Hmalloc_normal Hbranch)
          as (malloc_trace & malloc_le & malloc_m & suffix_trace &
              Hmalloc & Hsuffix).
        assert (Hpayload_t5 : cfbl_payload locals <> cfbl_t5 locals).
        { unfold compact_fast_boxer_locals_well_formed in Hwell. tauto. }
        assert (Hpayload_value :
          cfbl_payload locals <> cfbl_value locals).
        { unfold compact_fast_boxer_locals_well_formed in Hwell. tauto. }
        pose proof (compact_fast_call_then_set_value e le m
          (cfbl_t5 locals)
          (Evar (cbrd_object_malloc runtime)
            (Tfunction [tulong] fast_long_pointer cc_default))
          [Esizeof (Tstruct (cbrd_long_struct runtime) noattr) tulong]
          machine malloc_trace malloc_le malloc_m ClightBigstep.Out_normal
          Hpayload_t5 Hpayload_value Hpayload Hmalloc) as Hmalloc_loaded.
        destruct Hmalloc_loaded
          as [_ (malloc_pointer & Hmalloc_pointer & Hmalloc_payload)].
        inversion Hsuffix; subst.
        + match goal with
          | Hcheck0 : @ClightBigstep.exec_stmt _ _ _ _ _
              compact_fast_null_check _ _ _ ClightBigstep.Out_normal,
            Hinit0 : @ClightBigstep.exec_stmt _ _ _ _ _
              compact_fast_object_init _ _ _ _ |- _ =>
              rename Hcheck0 into Hcheck; rename Hinit0 into Hinit
          end.
          destruct (compact_fast_null_check_observation e malloc_le malloc_m
            malloc_pointer machine mathematical _ _ _ _
            Hmalloc_pointer Hmalloc_payload Hcheck)
            as [[_ [Hcheck_pointer Hcheck_payload]] |
                [Hcheck_not_normal Hobserved]].
          2: { contradiction. }
          assert (Hfinal_pointer :
            Maps.PTree.get (cfbl_value locals) le' = Some malloc_pointer).
          { eapply statement_call_preserves_lookup with (result := None).
            - exact I.
            - exact Hcheck_pointer.
            - exact Hinit. }
          assert (Hfinal_payload :
            Maps.PTree.get (cfbl_payload locals) le' =
              Some (Values.Vlong machine)).
          { eapply statement_call_preserves_lookup with (result := None).
            - exact I.
            - exact Hcheck_payload.
            - exact Hinit. }
          assert (Houtcome_normal :
            outcome = ClightBigstep.Out_normal).
          { eapply compact_statement_call_always_normal; exact Hinit. }
          subst outcome. left. split; [reflexivity |]. eexists; eauto.
        + match goal with
          | Hcheck0 : @ClightBigstep.exec_stmt _ _ _ _ _
              compact_fast_null_check _ _ _ ?early_out,
            Hnot0 : ?early_out <> ClightBigstep.Out_normal |- _ =>
              rename Hcheck0 into Hcheck; rename Hnot0 into Hnot
          end.
          destruct (compact_fast_null_check_observation e malloc_le malloc_m
            malloc_pointer machine mathematical _ _ _ _
            Hmalloc_pointer Hmalloc_payload Hcheck)
            as [[Hnormal _] | [Hcheck_not_normal Hobserved]].
          * contradiction.
          * right. split; assumption.
      - cbn in *.
        match goal with
        | Hskip : @ClightBigstep.exec_stmt _ _ _ _ _ Sskip _ _ _ _ |- _ =>
            inversion Hskip; subst
        end.
        left. split; [reflexivity |]. eexists; eauto.
    Qed.

    Lemma compact_fast_write_then_return_observation :
      forall e le m pointer machine mathematical trace le' m' outcome result,
        Maps.PTree.get (cfbl_value locals) le = Some pointer ->
        Maps.PTree.get (cfbl_payload locals) le =
          Some (Values.Vlong machine) ->
        Int64.signed machine = mathematical ->
        compact_payload mathematical ->
        e = Clight.empty_env ->
        compact_c_value_relation_nonnull represents ->
        @compact_guarded_write_medium_atom_spec Clight.function_entry2 ge runtime
          (cfbl_value locals) (cfbl_payload locals) represents ->
        @compact_pointer_projection_atom_spec ge runtime represents ->
        @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
          (Ssequence
            (compact_write_medium_statement runtime
              (cfbl_value locals) (cfbl_payload locals))
            (Sreturn
              (Some
                (Ecast
                  (Etempvar (cfbl_value locals) fast_long_pointer)
                  tulong))))
          trace le' m' outcome ->
        ClightBigstep.outcome_result_value outcome tulong result m' ->
        result = Values.Vnullptr \/
          (result <> Values.Vnullptr /\
           represents m' result mathematical).
    Proof.
      intros e le m pointer machine mathematical trace le' m' outcome result
        Hpointer Hpayload Hsigned Hcompact Hempty Hrep_nonnull Hwrite Hprojection
        Hexec Houtcome.
      subst e.
      destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
        (compact_write_medium_statement runtime
          (cfbl_value locals) (cfbl_payload locals))
        (Sreturn
          (Some
            (Ecast
              (Etempvar (cfbl_value locals) fast_long_pointer)
              tulong)))
        Clight.empty_env le m trace le' m' outcome
        (compact_statement_call_always_normal None
          (Evar (cbrd_write_medium runtime)
            (Tfunction [fast_long_pointer; tlong] tvoid cc_default))
          [Etempvar (cfbl_value locals) fast_long_pointer;
           Etempvar (cfbl_payload locals) tlong])
        Hexec)
        as (writer_trace & writer_le & writer_m & return_trace &
            Hwriter & Hreturn).
      destruct (Hwrite Clight.empty_env le m pointer machine mathematical
        writer_trace writer_le writer_m ClightBigstep.Out_normal)
        as [Hwriter_le Hrepresented]; try assumption; try reflexivity.
      subst writer_le. inversion Hreturn; subst.
      pose proof (Hprojection Clight.empty_env le' m'
        (cfbl_value locals) pointer v (Int64.signed machine)
        Hpointer H3
        (or_intror
          (conj (Hrep_nonnull m' pointer _ Hrepresented) Hrepresented)))
        as Hprojected.
      cbn in Houtcome.
      pose proof (outcome_result_tulong_identity
        v m' result Houtcome) as Hresult.
      subst result. exact Hprojected.
    Qed.

    Lemma compact_fast_boxer_body_observation :
      forall e le m machine mathematical trace le' m' outcome result,
        compact_fast_boxer_locals_well_formed locals ->
        Maps.PTree.get (cfbl_payload locals) le =
          Some (Values.Vlong machine) ->
        Int64.signed machine = mathematical ->
        e = Clight.empty_env ->
        compact_c_value_relation_nonnull represents ->
        @compact_unary_box_atom_spec Clight.function_entry2 ge runtime
          (cbrd_get_small runtime) (cfbl_payload locals) (cfbl_t1 locals)
          represents ->
        @compact_medium_classifier_atom_spec Clight.function_entry2 ge runtime
          (cfbl_payload locals) (cfbl_t3 locals) ->
        @compact_guarded_write_medium_atom_spec Clight.function_entry2 ge runtime
          (cfbl_value locals) (cfbl_payload locals) represents ->
        @compact_pointer_projection_atom_spec ge runtime represents ->
        @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
          (fn_body (compact_fast_boxer_function runtime locals))
          trace le' m' outcome ->
        ClightBigstep.outcome_result_value outcome tulong result m' ->
        result = Values.Vnullptr \/
          (result <> Values.Vnullptr /\
           represents m' result mathematical).
    Proof.
      intros e le m machine mathematical trace le' m' outcome result
        Hwell Hpayload Hsigned Hempty Hrep_nonnull Hsmall Hclassifier Hwrite
        Hprojection
        Hexec Houtcome.
      subst e.
      unfold compact_fast_boxer_function in Hexec. cbn in Hexec.
      change (@ClightBigstep.exec_stmt Clight.function_entry2 ge
        Clight.empty_env le m
        (Ssequence compact_fast_small_phase
          (Ssequence compact_fast_medium_phase
            (Ssequence compact_fast_freelist_load
              (Ssequence compact_fast_allocation_if
                (Ssequence
                  (compact_write_medium_statement runtime
                    (cfbl_value locals) (cfbl_payload locals))
                  (Sreturn
                    (Some
                      (Ecast
                        (Etempvar (cfbl_value locals) fast_long_pointer)
                        tulong))))))))
        trace le' m' outcome) in Hexec.
      inversion Hexec; subst.
      - match goal with
        | Hsmall0 : @ClightBigstep.exec_stmt _ _ _ _ _
            compact_fast_small_phase _ _ _ ClightBigstep.Out_normal,
          Hafter0 : @ClightBigstep.exec_stmt _ _ _ _ _
            (Ssequence compact_fast_medium_phase _) _ _ _ _ |- _ =>
            rename Hsmall0 into Hsmall_exec;
            rename Hafter0 into Hafter_small
        end.
        destruct (compact_fast_small_phase_observation
          Clight.empty_env le m machine (Int64.signed machine)
          _ _ _ ClightBigstep.Out_normal Hwell Hpayload eq_refl eq_refl
          Hsmall Hprojection Hsmall_exec)
          as [[_ Hpayload_after_small] | [Hnot_normal Hobserved]].
        2: { contradiction. }
        inversion Hafter_small; subst.
        + match goal with
          | Hmedium0 : @ClightBigstep.exec_stmt _ _ _ _ _
              compact_fast_medium_phase _ _ _ ClightBigstep.Out_normal,
            Hafter0 : @ClightBigstep.exec_stmt _ _ _ _ _
              (Ssequence compact_fast_freelist_load _) _ _ _ _ |- _ =>
              rename Hmedium0 into Hmedium_exec;
              rename Hafter0 into Hafter_medium
          end.
          destruct (compact_fast_medium_phase_observation
            Clight.empty_env _ _ machine (Int64.signed machine)
            _ _ _ ClightBigstep.Out_normal Hwell Hpayload_after_small
            eq_refl eq_refl Hclassifier Hmedium_exec)
            as [[_ [Hpayload_after_medium Hcompact_medium]] |
                [Hnot_normal Hobserved]].
          2: { contradiction. }
          assert (Hfreelist_always_normal :
            @statement_always_normal Clight.function_entry2 ge
              compact_fast_freelist_load).
          { unfold compact_fast_freelist_load.
            apply statement_sequence_always_normal;
              [apply compact_statement_call_always_normal |].
            intros e0 le0 m0 trace0 le0' m0' outcome0 Hset.
            inversion Hset. reflexivity. }
          inversion Hafter_medium; subst.
          * match goal with
            | Hfreelist0 : @ClightBigstep.exec_stmt _ _ _ _ _
                compact_fast_freelist_load _ _ _ ClightBigstep.Out_normal,
              Hafter0 : @ClightBigstep.exec_stmt _ _ _ _ _
                (Ssequence compact_fast_allocation_if _) _ _ _ _ |- _ =>
                rename Hfreelist0 into Hfreelist_exec;
                rename Hafter0 into Hafter_freelist
            end.
            assert (Hpayload_t4 : cfbl_payload locals <> cfbl_t4 locals).
            { unfold compact_fast_boxer_locals_well_formed in Hwell. tauto. }
            assert (Hpayload_value :
              cfbl_payload locals <> cfbl_value locals).
            { unfold compact_fast_boxer_locals_well_formed in Hwell. tauto. }
            pose proof (compact_fast_call_then_set_value Clight.empty_env _ _
              (cfbl_t4 locals)
              (Evar (cbrd_freelist_pop runtime)
                (Tfunction [] fast_long_pointer cc_default)) [] machine
              _ _ _ ClightBigstep.Out_normal Hpayload_t4 Hpayload_value
              Hpayload_after_medium Hfreelist_exec) as Hfreelist_loaded.
            destruct Hfreelist_loaded
              as [_ (freelist_pointer & Hfreelist_pointer &
                     Hfreelist_payload)].
            inversion Hafter_freelist; subst.
            -- match goal with
               | Hallocation0 : @ClightBigstep.exec_stmt _ _ _ _ _
                   compact_fast_allocation_if _ _ _
                     ClightBigstep.Out_normal,
                 Hwriter0 : @ClightBigstep.exec_stmt _ _ _ _ _
                   (Ssequence
                     (compact_write_medium_statement _ _ _) _)
                   _ _ _ _ |- _ =>
                   rename Hallocation0 into Hallocation_exec;
                   rename Hwriter0 into Hwriter_return
               end.
               destruct (compact_fast_allocation_if_observation
                 Clight.empty_env _ _ freelist_pointer machine
                 (Int64.signed machine) _ _ _ ClightBigstep.Out_normal
                 Hwell Hfreelist_pointer Hfreelist_payload Hallocation_exec)
                 as [[_ (pointer & Hpointer & Hpayload_after_allocation)] |
                     [Hnot_normal Hobserved]].
               2: { contradiction. }
               eapply compact_fast_write_then_return_observation; eauto.
            -- match goal with
               | Hallocation0 : @ClightBigstep.exec_stmt _ _ _ _ _
                   compact_fast_allocation_if _ _ _ ?early_out,
                 Hnot0 : ?early_out <> ClightBigstep.Out_normal |- _ =>
                   rename Hallocation0 into Hallocation_exec;
                   rename Hnot0 into Hallocation_not_normal
               end.
               destruct (compact_fast_allocation_if_observation
                 Clight.empty_env _ _ freelist_pointer machine
                 (Int64.signed machine) _ _ _ _ Hwell Hfreelist_pointer
                 Hfreelist_payload Hallocation_exec)
                 as [[Hnormal _] | [_ Hobserved]].
               { contradiction. }
               exact (Hobserved result Houtcome).
          * match goal with
            | Hfreelist0 : @ClightBigstep.exec_stmt _ _ _ _ _
                compact_fast_freelist_load _ _ _ ?early_out,
              Hnot0 : ?early_out <> ClightBigstep.Out_normal |- _ =>
                rename Hfreelist0 into Hfreelist_exec;
                rename Hnot0 into Hfreelist_not_normal
            end.
            pose proof (Hfreelist_always_normal _ _ _ _ _ _ _
              Hfreelist_exec) as Hnormal. contradiction.
        + match goal with
          | Hmedium0 : @ClightBigstep.exec_stmt _ _ _ _ _
              compact_fast_medium_phase _ _ _ ?early_out,
            Hnot0 : ?early_out <> ClightBigstep.Out_normal |- _ =>
              rename Hmedium0 into Hmedium_exec;
              rename Hnot0 into Hmedium_not_normal
          end.
          destruct (compact_fast_medium_phase_observation
            Clight.empty_env _ _ machine (Int64.signed machine)
            _ _ _ _ Hwell Hpayload_after_small eq_refl eq_refl Hclassifier
            Hmedium_exec)
            as [[Hnormal _] | [_ Hobserved]].
          { contradiction. }
          exact (Hobserved result Houtcome).
      - match goal with
        | Hsmall0 : @ClightBigstep.exec_stmt _ _ _ _ _
            compact_fast_small_phase _ _ _ ?early_out,
          Hnot0 : ?early_out <> ClightBigstep.Out_normal |- _ =>
            rename Hsmall0 into Hsmall_exec;
            rename Hnot0 into Hsmall_not_normal
        end.
        destruct (compact_fast_small_phase_observation
          Clight.empty_env le m machine (Int64.signed machine)
          _ _ _ _ Hwell Hpayload eq_refl eq_refl Hsmall Hprojection
          Hsmall_exec) as [[Hnormal _] | [_ Hobserved]].
        { contradiction. }
        exact (Hobserved result Houtcome).
    Qed.

    (** The per-boxer result contract is now a theorem about the complete
        canonical Clight body.  The only hypotheses are common runtime
        observation atoms; no helper-specific Python denotation appears. *)
    Theorem compact_fast_internal_boxer_result_spec_from_clight :
      compact_fast_boxer_locals_well_formed locals ->
      compact_c_value_relation_nonnull represents ->
      @compact_unary_box_atom_spec Clight.function_entry2 ge runtime
        (cbrd_get_small runtime) (cfbl_payload locals) (cfbl_t1 locals)
        represents ->
      @compact_medium_classifier_atom_spec Clight.function_entry2 ge runtime
        (cfbl_payload locals) (cfbl_t3 locals) ->
      @compact_guarded_write_medium_atom_spec Clight.function_entry2 ge runtime
        (cfbl_value locals) (cfbl_payload locals) represents ->
      @compact_pointer_projection_atom_spec ge runtime represents ->
      @compact_internal_boxer_result_spec Clight.function_entry2 ge
        (compact_fast_boxer_function runtime locals) represents.
    Proof.
      intros Hwell Hrep_nonnull Hsmall Hclassifier Hwrite Hprojection
        m machine mathematical trace m' result Hsigned Htwo Hcall.
      inversion Hcall; subst.
      pose proof (compact_fast_boxer_entry_payload ge runtime locals
        _ _ _ _ machine Hwell H0)
        as [Hempty [Hentry_memory Hpayload]].
      subst e. subst m1. cbn in H4. inversion H4; subst. cbn in H2.
      eapply compact_fast_boxer_body_observation; eauto.
    Qed.
  End FastBoxerClightBody.
End FastBoxerClightCertificate.

Section GenericMediumBoxerClightCertificate.
  Variable ge : genv.
  Variable runtime : compact_boxer_runtime_descriptor.
  Variable locals : compact_generic_medium_locals.
  Variable represents : compact_c_value_relation.

  Local Definition generic_medium_long_pointer :=
    compact_long_pointer_type runtime.

  Lemma sem_cast_same_long_pointer_identity :
    forall value m result,
      Cop.sem_cast value generic_medium_long_pointer
        generic_medium_long_pointer m = Some result ->
      result = value.
  Proof.
    intros value m result Hcast.
    destruct value; cbn in Hcast; try discriminate;
      inversion Hcast; reflexivity.
  Qed.

  Lemma outcome_result_long_pointer_identity :
    forall value m result,
      ClightBigstep.outcome_result_value
        (ClightBigstep.Out_return
          (Some (value, generic_medium_long_pointer)))
        generic_medium_long_pointer result m ->
      result = value.
  Proof.
    intros value m result Houtcome.
    change (generic_medium_long_pointer <> Tvoid /\
      Cop.sem_cast value generic_medium_long_pointer
        generic_medium_long_pointer m = Some result) in Houtcome.
    destruct Houtcome as [_ Hcast].
    eapply sem_cast_same_long_pointer_identity; exact Hcast.
  Qed.

  Local Definition generic_medium_return_null : statement :=
    Sreturn
      (Some
        (Ecast (Econst_int (Int.repr 0) tint)
          generic_medium_long_pointer)).

  Lemma generic_medium_return_null_observation :
    forall e le m trace le' m' outcome result,
      @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
        generic_medium_return_null trace le' m' outcome ->
      ClightBigstep.outcome_result_value outcome
        generic_medium_long_pointer result m' ->
      result = Values.Vnullptr.
  Proof.
    intros e le m trace le' m' outcome result Hexec Houtcome.
    unfold generic_medium_return_null in Hexec. inversion Hexec; subst.
    inversion H3; subst.
    - match goal with
      | Hconstant : Clight.eval_expr _ _ _ _ (Econst_int _ _) _ |- _ =>
          rename Hconstant into Hconst
      end.
      inversion Hconst; subst.
      + cbn in H4. inversion H4; subst.
        eapply outcome_result_long_pointer_identity. exact Houtcome.
      + exfalso. eapply eval_lvalue_const_int_absurd; eauto.
    - exfalso. eapply eval_lvalue_cast_absurd; eauto.
  Qed.

  Local Definition generic_medium_observed_outcome
      (memory : Memory.Mem.mem) (outcome : ClightBigstep.outcome)
      (mathematical : Z) : Prop :=
    forall result,
      ClightBigstep.outcome_result_value outcome
        generic_medium_long_pointer result memory ->
      result = Values.Vnullptr \/
        (result <> Values.Vnullptr /\
         represents memory result mathematical).

  Lemma generic_medium_call_then_set_value :
    forall e le m result_temp function_expression arguments machine
      trace le' m' outcome,
      cgml_payload locals <> result_temp ->
      cgml_payload locals <> cgml_value locals ->
      Maps.PTree.get (cgml_payload locals) le =
        Some (Values.Vlong machine) ->
      @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
        (Ssequence
          (Scall (Some result_temp) function_expression arguments)
          (Sset (cgml_value locals)
            (Etempvar result_temp generic_medium_long_pointer)))
        trace le' m' outcome ->
      outcome = ClightBigstep.Out_normal /\
      exists pointer,
        Maps.PTree.get (cgml_value locals) le' = Some pointer /\
        Maps.PTree.get (cgml_payload locals) le' =
          Some (Values.Vlong machine).
  Proof.
    intros e le m result_temp function_expression arguments machine
      trace le' m' outcome Hpayload_result Hpayload_value Hpayload Hexec.
    destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
      (Scall (Some result_temp) function_expression arguments)
      (Sset (cgml_value locals)
        (Etempvar result_temp generic_medium_long_pointer))
      e le m trace le' m' outcome
      (compact_statement_call_always_normal ge _ _ _) Hexec)
      as (call_trace & call_le & call_m & set_trace & Hcall & Hset).
    assert (Hpayload_after_call :
      Maps.PTree.get (cgml_payload locals) call_le =
        Some (Values.Vlong machine)).
    { exact (@statement_call_preserves_lookup Clight.function_entry2 ge
        (cgml_payload locals) (Some result_temp) function_expression
        arguments e le m call_trace call_le call_m
        ClightBigstep.Out_normal (Values.Vlong machine)
        Hpayload_result Hpayload Hcall). }
    inversion Hset; subst. split; [reflexivity |]. eexists. split.
    - apply Maps.PTree.gss.
    - rewrite Maps.PTree.gso; assumption.
  Qed.

  Local Definition generic_medium_freelist_load : statement :=
    Ssequence
      (Scall (Some (cgml_t1 locals))
        (Evar (cbrd_freelist_pop runtime)
          (Tfunction [] generic_medium_long_pointer cc_default)) [])
      (Sset (cgml_value locals)
        (Etempvar (cgml_t1 locals) generic_medium_long_pointer)).

  Local Definition generic_medium_malloc_load : statement :=
    Ssequence
      (Scall (Some (cgml_t2 locals))
        (Evar (cbrd_object_malloc runtime)
          (Tfunction [tulong] generic_medium_long_pointer cc_default))
        [Esizeof (Tstruct (cbrd_long_struct runtime) noattr) tulong])
      (Sset (cgml_value locals)
        (Etempvar (cgml_t2 locals) generic_medium_long_pointer)).

  Local Definition generic_medium_no_memory_then_return : statement :=
    Ssequence
      (Scall None
        (Evar (cbrd_no_memory runtime)
          (Tfunction [] tvoid cc_default)) [])
      generic_medium_return_null.

  Local Definition generic_medium_null_check : statement :=
    Sifthenelse
      (Ebinop Oeq
        (Etempvar (cgml_value locals) generic_medium_long_pointer)
        (Ecast (Econst_int (Int.repr 0) tint)
          generic_medium_long_pointer) tint)
      generic_medium_no_memory_then_return Sskip.

  Local Definition generic_medium_object_init : statement :=
    Scall None
      (Evar (cbrd_object_init runtime)
        (Tfunction [generic_medium_long_pointer] tvoid cc_default))
      [Etempvar (cgml_value locals) generic_medium_long_pointer].

  Local Definition generic_medium_allocation_if : statement :=
    Sifthenelse
      (Ebinop Oeq
        (Etempvar (cgml_value locals) generic_medium_long_pointer)
        (Ecast (Econst_int (Int.repr 0) tint)
          generic_medium_long_pointer) tint)
      (Ssequence generic_medium_malloc_load
        (Ssequence generic_medium_null_check generic_medium_object_init))
      Sskip.

  Lemma generic_medium_no_memory_then_return_observation :
    forall e le m mathematical trace le' m' outcome,
      @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
        generic_medium_no_memory_then_return trace le' m' outcome ->
      outcome <> ClightBigstep.Out_normal /\
      generic_medium_observed_outcome m' outcome mathematical.
  Proof.
    intros e le m mathematical trace le' m' outcome Hexec.
    unfold generic_medium_no_memory_then_return in Hexec.
    destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
      (Scall None
        (Evar (cbrd_no_memory runtime)
          (Tfunction [] tvoid cc_default)) [])
      generic_medium_return_null e le m trace le' m' outcome
      (compact_statement_call_always_normal ge _ _ _) Hexec)
      as (error_trace & error_le & error_m & return_trace & Herror & Hreturn).
    inversion Hreturn; subst. split; [congruence |].
    intros result Houtcome. left.
    eapply generic_medium_return_null_observation; eauto.
  Qed.

  Lemma generic_medium_null_check_observation :
    forall e le m pointer machine mathematical trace le' m' outcome,
      Maps.PTree.get (cgml_value locals) le = Some pointer ->
      Maps.PTree.get (cgml_payload locals) le =
        Some (Values.Vlong machine) ->
      @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
        generic_medium_null_check trace le' m' outcome ->
      (outcome = ClightBigstep.Out_normal /\
       Maps.PTree.get (cgml_value locals) le' = Some pointer /\
       Maps.PTree.get (cgml_payload locals) le' =
         Some (Values.Vlong machine)) \/
      (outcome <> ClightBigstep.Out_normal /\
       generic_medium_observed_outcome m' outcome mathematical).
  Proof.
    intros e le m pointer machine mathematical trace le' m' outcome
      Hpointer Hpayload Hexec.
    unfold generic_medium_null_check in Hexec. inversion Hexec; subst.
    match goal with branch : bool |- _ => destruct branch end.
    - cbn in *. right.
      eapply generic_medium_no_memory_then_return_observation; eauto.
    - cbn in *.
      match goal with
      | H : @ClightBigstep.exec_stmt _ _ _ _ _ Sskip _ _ _ _ |- _ =>
          inversion H; subst
      end.
      left. repeat split; assumption.
  Qed.

  Lemma generic_medium_allocation_if_observation :
    forall e le m pointer machine mathematical trace le' m' outcome,
      compact_generic_medium_locals_well_formed locals ->
      Maps.PTree.get (cgml_value locals) le = Some pointer ->
      Maps.PTree.get (cgml_payload locals) le =
        Some (Values.Vlong machine) ->
      @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
        generic_medium_allocation_if trace le' m' outcome ->
      (outcome = ClightBigstep.Out_normal /\
       exists final_pointer,
         Maps.PTree.get (cgml_value locals) le' = Some final_pointer /\
         Maps.PTree.get (cgml_payload locals) le' =
           Some (Values.Vlong machine)) \/
      (outcome <> ClightBigstep.Out_normal /\
       generic_medium_observed_outcome m' outcome mathematical).
  Proof.
    intros e le m pointer machine mathematical trace le' m' outcome
      Hwell Hpointer Hpayload Hexec.
    unfold generic_medium_allocation_if in Hexec. inversion Hexec; subst.
    match goal with branch : bool |- _ => destruct branch end.
    - cbn in *.
      match goal with
      | H : @ClightBigstep.exec_stmt _ _ _ _ _
          (Ssequence generic_medium_malloc_load
            (Ssequence generic_medium_null_check
              generic_medium_object_init)) _ _ _ _ |- _ =>
          rename H into Hbranch
      end.
      assert (Hmalloc_normal :
        @statement_always_normal Clight.function_entry2 ge
          generic_medium_malloc_load).
      { unfold generic_medium_malloc_load.
        apply statement_sequence_always_normal;
          [apply compact_statement_call_always_normal |].
        intros e0 le0 m0 trace0 le0' m0' outcome0 Hset.
        inversion Hset. reflexivity. }
      destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
        generic_medium_malloc_load
        (Ssequence generic_medium_null_check generic_medium_object_init)
        e le m trace le' m' outcome Hmalloc_normal Hbranch)
        as (malloc_trace & malloc_le & malloc_m & suffix_trace &
            Hmalloc & Hsuffix).
      assert (Hpayload_t2 : cgml_payload locals <> cgml_t2 locals).
      { unfold compact_generic_medium_locals_well_formed in Hwell. tauto. }
      assert (Hpayload_value : cgml_payload locals <> cgml_value locals).
      { unfold compact_generic_medium_locals_well_formed in Hwell. tauto. }
      pose proof (generic_medium_call_then_set_value e le m
        (cgml_t2 locals)
        (Evar (cbrd_object_malloc runtime)
          (Tfunction [tulong] generic_medium_long_pointer cc_default))
        [Esizeof (Tstruct (cbrd_long_struct runtime) noattr) tulong]
        machine malloc_trace malloc_le malloc_m ClightBigstep.Out_normal
        Hpayload_t2 Hpayload_value Hpayload Hmalloc) as Hmalloc_loaded.
      destruct Hmalloc_loaded
        as [_ (malloc_pointer & Hmalloc_pointer & Hmalloc_payload)].
      inversion Hsuffix; subst.
      + match goal with
        | Hcheck0 : @ClightBigstep.exec_stmt _ _ _ _ _
            generic_medium_null_check _ _ _ ClightBigstep.Out_normal,
          Hinit0 : @ClightBigstep.exec_stmt _ _ _ _ _
            generic_medium_object_init _ _ _ _ |- _ =>
            rename Hcheck0 into Hcheck; rename Hinit0 into Hinit
        end.
        destruct (generic_medium_null_check_observation e malloc_le malloc_m
          malloc_pointer machine mathematical _ _ _ _
          Hmalloc_pointer Hmalloc_payload Hcheck)
          as [[_ [Hcheck_pointer Hcheck_payload]] |
              [Hnot_normal Hobserved]].
        2: { contradiction. }
        assert (Hfinal_pointer :
          Maps.PTree.get (cgml_value locals) le' = Some malloc_pointer).
        { eapply statement_call_preserves_lookup with (result := None);
            eauto. }
        assert (Hfinal_payload :
          Maps.PTree.get (cgml_payload locals) le' =
            Some (Values.Vlong machine)).
        { eapply statement_call_preserves_lookup with (result := None);
            eauto. }
        assert (Houtcome_normal : outcome = ClightBigstep.Out_normal).
        { eapply compact_statement_call_always_normal; exact Hinit. }
        subst outcome. left. split; [reflexivity |]. eexists; eauto.
      + match goal with
        | Hcheck0 : @ClightBigstep.exec_stmt _ _ _ _ _
            generic_medium_null_check _ _ _ ?early_out,
          Hnot0 : ?early_out <> ClightBigstep.Out_normal |- _ =>
            rename Hcheck0 into Hcheck; rename Hnot0 into Hnot
        end.
        destruct (generic_medium_null_check_observation e malloc_le malloc_m
          malloc_pointer machine mathematical _ _ _ _
          Hmalloc_pointer Hmalloc_payload Hcheck)
          as [[Hnormal _] | [Hnot_normal Hobserved]].
        * contradiction.
        * right. split; assumption.
    - cbn in *.
      match goal with
      | Hskip : @ClightBigstep.exec_stmt _ _ _ _ _ Sskip _ _ _ _ |- _ =>
          inversion Hskip; subst
      end.
      left. split; [reflexivity |]. eexists; eauto.
  Qed.

  Lemma generic_medium_write_then_return_observation :
    forall e le m pointer machine mathematical trace le' m' outcome result,
      Maps.PTree.get (cgml_value locals) le = Some pointer ->
      Maps.PTree.get (cgml_payload locals) le =
        Some (Values.Vlong machine) ->
      Int64.signed machine = mathematical ->
      compact_payload mathematical ->
      e = Clight.empty_env ->
      compact_c_value_relation_nonnull represents ->
      @compact_guarded_write_medium_atom_spec Clight.function_entry2 ge runtime
        (cgml_value locals) (cgml_payload locals) represents ->
      @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
        (Ssequence
          (compact_write_medium_statement runtime
            (cgml_value locals) (cgml_payload locals))
          (Sreturn
            (Some
              (Etempvar (cgml_value locals)
                generic_medium_long_pointer))))
        trace le' m' outcome ->
      ClightBigstep.outcome_result_value outcome
        generic_medium_long_pointer result m' ->
      result = Values.Vnullptr \/
        (result <> Values.Vnullptr /\
         represents m' result mathematical).
  Proof.
    intros e le m pointer machine mathematical trace le' m' outcome result
      Hpointer Hpayload Hsigned Hcompact Hempty Hrep_nonnull Hwrite Hexec
      Houtcome.
    subst e.
    destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
      (compact_write_medium_statement runtime
        (cgml_value locals) (cgml_payload locals))
      (Sreturn
        (Some
          (Etempvar (cgml_value locals) generic_medium_long_pointer)))
      Clight.empty_env le m trace le' m' outcome
      (compact_statement_call_always_normal ge _ _ _) Hexec)
      as (writer_trace & writer_le & writer_m & return_trace &
          Hwriter & Hreturn).
    destruct (Hwrite Clight.empty_env le m pointer machine mathematical
      writer_trace writer_le writer_m ClightBigstep.Out_normal)
      as [Hwriter_le Hrepresented]; try assumption; try reflexivity.
    subst writer_le. inversion Hreturn; subst.
    pose proof (eval_tempvar_inv ge Clight.empty_env le' m'
      (cgml_value locals) generic_medium_long_pointer v H3) as Hreturned.
    assert (v = pointer) by congruence. subst v.
    change (ClightBigstep.outcome_result_value
      (ClightBigstep.Out_return
        (Some (pointer, generic_medium_long_pointer)))
      generic_medium_long_pointer result m') in Houtcome.
    pose proof (outcome_result_long_pointer_identity
      pointer m' result Houtcome) as Hresult.
    subst result. right. split.
    - eapply Hrep_nonnull; exact Hrepresented.
    - exact Hrepresented.
  Qed.

  Lemma compact_generic_medium_boxer_body_observation :
    forall e le m machine mathematical trace le' m' outcome result,
      compact_generic_medium_locals_well_formed locals ->
      Maps.PTree.get (cgml_payload locals) le =
        Some (Values.Vlong machine) ->
      Int64.signed machine = mathematical ->
      compact_payload mathematical ->
      e = Clight.empty_env ->
      compact_c_value_relation_nonnull represents ->
      @compact_guarded_write_medium_atom_spec Clight.function_entry2 ge runtime
        (cgml_value locals) (cgml_payload locals) represents ->
      @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
        (fn_body (compact_generic_medium_function runtime locals))
        trace le' m' outcome ->
      ClightBigstep.outcome_result_value outcome
        generic_medium_long_pointer result m' ->
      result = Values.Vnullptr \/
        (result <> Values.Vnullptr /\
         represents m' result mathematical).
  Proof.
    intros e le m machine mathematical trace le' m' outcome result
      Hwell Hpayload Hsigned Hcompact Hempty Hrep_nonnull Hwrite Hexec
      Houtcome.
    subst e.
    unfold compact_generic_medium_function in Hexec. cbn in Hexec.
    change (@ClightBigstep.exec_stmt Clight.function_entry2 ge
      Clight.empty_env le m
      (Ssequence generic_medium_freelist_load
        (Ssequence generic_medium_allocation_if
          (Ssequence
            (compact_write_medium_statement runtime
              (cgml_value locals) (cgml_payload locals))
            (Sreturn
              (Some
                (Etempvar (cgml_value locals)
                  generic_medium_long_pointer))))))
      trace le' m' outcome) in Hexec.
    assert (Hfreelist_normal :
      @statement_always_normal Clight.function_entry2 ge
        generic_medium_freelist_load).
    { unfold generic_medium_freelist_load.
      apply statement_sequence_always_normal;
        [apply compact_statement_call_always_normal |].
      intros e0 le0 m0 trace0 le0' m0' outcome0 Hset.
      inversion Hset. reflexivity. }
    destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
      generic_medium_freelist_load
      (Ssequence generic_medium_allocation_if
        (Ssequence
          (compact_write_medium_statement runtime
            (cgml_value locals) (cgml_payload locals))
          (Sreturn
            (Some
              (Etempvar (cgml_value locals)
                generic_medium_long_pointer)))))
      Clight.empty_env le m trace le' m' outcome Hfreelist_normal Hexec)
      as (freelist_trace & freelist_le & freelist_m & suffix_trace &
          Hfreelist & Hsuffix).
    assert (Hpayload_t1 : cgml_payload locals <> cgml_t1 locals).
    { unfold compact_generic_medium_locals_well_formed in Hwell. tauto. }
    assert (Hpayload_value : cgml_payload locals <> cgml_value locals).
    { unfold compact_generic_medium_locals_well_formed in Hwell. tauto. }
    pose proof (generic_medium_call_then_set_value Clight.empty_env le m
      (cgml_t1 locals)
      (Evar (cbrd_freelist_pop runtime)
        (Tfunction [] generic_medium_long_pointer cc_default)) [] machine
      freelist_trace freelist_le freelist_m ClightBigstep.Out_normal
      Hpayload_t1 Hpayload_value Hpayload Hfreelist) as Hfreelist_loaded.
    destruct Hfreelist_loaded
      as [_ (freelist_pointer & Hfreelist_pointer & Hfreelist_payload)].
    inversion Hsuffix; subst.
    - match goal with
      | Hallocation0 : @ClightBigstep.exec_stmt _ _ _ _ _
          generic_medium_allocation_if _ _ _ ClightBigstep.Out_normal,
        Hwriter0 : @ClightBigstep.exec_stmt _ _ _ _ _
          (Ssequence (compact_write_medium_statement _ _ _) _) _ _ _ _ |- _ =>
          rename Hallocation0 into Hallocation;
          rename Hwriter0 into Hwriter_return
      end.
      destruct (generic_medium_allocation_if_observation
        Clight.empty_env freelist_le freelist_m freelist_pointer machine
        (Int64.signed machine) _ _ _ ClightBigstep.Out_normal
        Hwell Hfreelist_pointer Hfreelist_payload Hallocation)
        as [[_ (pointer & Hpointer & Hpayload_after)] |
            [Hnot_normal Hobserved]].
      2: { contradiction. }
      eapply generic_medium_write_then_return_observation; eauto.
    - match goal with
      | Hallocation0 : @ClightBigstep.exec_stmt _ _ _ _ _
          generic_medium_allocation_if _ _ _ ?early_out,
        Hnot0 : ?early_out <> ClightBigstep.Out_normal |- _ =>
          rename Hallocation0 into Hallocation;
          rename Hnot0 into Hallocation_not_normal
      end.
      destruct (generic_medium_allocation_if_observation
        Clight.empty_env freelist_le freelist_m freelist_pointer machine
        (Int64.signed machine) _ _ _ _ Hwell Hfreelist_pointer
        Hfreelist_payload Hallocation)
        as [[Hnormal _] | [_ Hobserved]].
      { contradiction. }
      exact (Hobserved result Houtcome).
  Qed.

  Theorem compact_generic_medium_internal_boxer_result_spec_from_clight :
    compact_generic_medium_locals_well_formed locals ->
    compact_c_value_relation_nonnull represents ->
    @compact_guarded_write_medium_atom_spec Clight.function_entry2 ge runtime
      (cgml_value locals) (cgml_payload locals) represents ->
    @compact_internal_guarded_boxer_result_spec Clight.function_entry2 ge
      (compact_generic_medium_function runtime locals) represents.
  Proof.
    intros Hwell Hrep_nonnull Hwrite
      m machine mathematical trace m' result Hsigned Hcompact Hcall.
    inversion Hcall; subst.
    pose proof (compact_generic_medium_entry_payload ge runtime locals
      _ _ _ _ machine Hwell H0) as [Hempty [Hentry_memory Hpayload]].
    subst e. subst m1. cbn in H4. inversion H4; subst. cbn in H2.
    eapply compact_generic_medium_boxer_body_observation; eauto.
  Qed.
End GenericMediumBoxerClightCertificate.

Section GenericBoxerClightCertificate.
  Variable ge : genv.
  Variable runtime : compact_boxer_runtime_descriptor.
  Variable locals : compact_generic_boxer_locals.
  Variable represents : compact_c_value_relation.

  Local Definition generic_boxer_long_pointer :=
    compact_long_pointer_type runtime.

  Local Definition generic_boxer_observed_outcome
      (memory : Memory.Mem.mem) (outcome : ClightBigstep.outcome)
      (mathematical : Z) : Prop :=
    forall result,
      ClightBigstep.outcome_result_value outcome tulong result memory ->
      result = Values.Vnullptr \/
        (result <> Values.Vnullptr /\
         represents memory result mathematical).

  Local Definition generic_boxer_phase
      (classifier classifier_temp callee result_temp : ident) : statement :=
    Ssequence
      (Scall (Some classifier_temp)
        (Evar classifier (Tfunction [tlong] tint cc_default))
        [Etempvar (cgbl_payload locals) tlong])
      (Sifthenelse (Etempvar classifier_temp tint)
        (Ssequence
          (compact_unary_box_statement runtime callee
            (cgbl_payload locals) result_temp)
          (Sreturn
            (Some
              (Ecast
                (Etempvar result_temp generic_boxer_long_pointer)
                tulong))))
        Sskip).

  Lemma generic_boxer_phase_observation :
    forall classifier classifier_temp callee result_temp
      e le m machine mathematical trace le' m' outcome,
      cgbl_payload locals <> classifier_temp ->
      Maps.PTree.get (cgbl_payload locals) le =
        Some (Values.Vlong machine) ->
      Int64.signed machine = mathematical ->
      e = Clight.empty_env ->
      @compact_unary_box_atom_spec Clight.function_entry2 ge runtime
        callee (cgbl_payload locals) result_temp represents ->
      @compact_pointer_projection_atom_spec ge runtime represents ->
      @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
        (generic_boxer_phase classifier classifier_temp callee result_temp)
        trace le' m' outcome ->
      (outcome = ClightBigstep.Out_normal /\
       Maps.PTree.get (cgbl_payload locals) le' =
         Some (Values.Vlong machine)) \/
      (outcome <> ClightBigstep.Out_normal /\
       generic_boxer_observed_outcome m' outcome mathematical).
  Proof.
    intros classifier classifier_temp callee result_temp
      e le m machine mathematical trace le' m' outcome
      Hpayload_classifier Hpayload Hsigned Hempty Hprovider Hprojection
      Hexec.
    subst e. unfold generic_boxer_phase in Hexec.
    destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
      (Scall (Some classifier_temp)
        (Evar classifier (Tfunction [tlong] tint cc_default))
        [Etempvar (cgbl_payload locals) tlong])
      (Sifthenelse (Etempvar classifier_temp tint)
        (Ssequence
          (compact_unary_box_statement runtime callee
            (cgbl_payload locals) result_temp)
          (Sreturn
            (Some
              (Ecast
                (Etempvar result_temp generic_boxer_long_pointer)
                tulong))))
        Sskip)
      Clight.empty_env le m trace le' m' outcome
      (compact_statement_call_always_normal ge _ _ _) Hexec)
      as (classifier_trace & classifier_le & classifier_m & branch_trace &
          Hclassifier & Hif).
    assert (Hpayload_after_classifier :
      Maps.PTree.get (cgbl_payload locals) classifier_le =
        Some (Values.Vlong machine)).
    { exact (@statement_call_preserves_lookup Clight.function_entry2 ge
        (cgbl_payload locals) (Some classifier_temp)
        (Evar classifier (Tfunction [tlong] tint cc_default))
        [Etempvar (cgbl_payload locals) tlong]
        Clight.empty_env le m classifier_trace classifier_le classifier_m
        ClightBigstep.Out_normal (Values.Vlong machine)
        Hpayload_classifier Hpayload Hclassifier). }
    inversion Hif; subst.
    match goal with branch : bool |- _ => destruct branch end.
    - cbn in *.
      match goal with
      | H : @ClightBigstep.exec_stmt _ _ _ _ _
          (Ssequence (compact_unary_box_statement _ _ _ _) (Sreturn _))
          _ _ _ _ |- _ => rename H into Hbranch
      end.
      destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
        (compact_unary_box_statement runtime callee
          (cgbl_payload locals) result_temp)
        (Sreturn
          (Some
            (Ecast
              (Etempvar result_temp generic_boxer_long_pointer) tulong)))
        Clight.empty_env classifier_le classifier_m branch_trace le' m'
        outcome (compact_statement_call_always_normal ge _ _ _) Hbranch)
        as (provider_trace & provider_le & provider_m & return_trace &
            Hprovider_call & Hreturn).
      destruct (Hprovider Clight.empty_env classifier_le classifier_m machine
        (Int64.signed machine) provider_trace provider_le provider_m
        ClightBigstep.Out_normal)
        as (provider_result & Hprovider_le & Hprovider_result);
        try assumption; try reflexivity.
      subst provider_le. inversion Hreturn; subst.
      right. split; [congruence |]. intros result Houtcome.
      match type of Houtcome with
      | ClightBigstep.outcome_result_value
          (ClightBigstep.Out_return (Some (?projected, ?return_type)))
          tulong result m' =>
          change (ClightBigstep.outcome_result_value
            (ClightBigstep.Out_return (Some (projected, tulong)))
            tulong result m') in Houtcome;
          pose proof (outcome_result_tulong_identity
            projected m' result Houtcome) as Hresult
      end.
      subst result.
      eapply Hprojection with
        (pointer_temp := result_temp) (pointer := provider_result).
      + apply Maps.PTree.gss.
      + exact H3.
      + exact Hprovider_result.
    - cbn in *.
      match goal with
      | H : @ClightBigstep.exec_stmt _ _ _ _ _ Sskip _ _ _ _ |- _ =>
          inversion H; subst
      end.
      left. split; [reflexivity | exact Hpayload_after_classifier].
  Qed.

  Lemma generic_boxer_medium_phase_observation :
    forall e le m machine mathematical trace le' m' outcome,
      cgbl_payload locals <> cgbl_t4 locals ->
      Maps.PTree.get (cgbl_payload locals) le =
        Some (Values.Vlong machine) ->
      Int64.signed machine = mathematical ->
      e = Clight.empty_env ->
      @compact_medium_classifier_atom_spec Clight.function_entry2 ge runtime
        (cgbl_payload locals) (cgbl_t4 locals) ->
      @compact_guarded_unary_box_atom_spec Clight.function_entry2 ge runtime
        (cbrd_long_from_medium runtime) (cgbl_payload locals)
        (cgbl_t3 locals) represents ->
      @compact_pointer_projection_atom_spec ge runtime represents ->
      @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
        (generic_boxer_phase
          (cbrd_is_medium runtime) (cgbl_t4 locals)
          (cbrd_long_from_medium runtime) (cgbl_t3 locals))
        trace le' m' outcome ->
      (outcome = ClightBigstep.Out_normal /\
       Maps.PTree.get (cgbl_payload locals) le' =
         Some (Values.Vlong machine) /\
       ~ compact_payload mathematical) \/
      (outcome <> ClightBigstep.Out_normal /\
       generic_boxer_observed_outcome m' outcome mathematical).
  Proof.
    intros e le m machine mathematical trace le' m' outcome
      Hpayload_classifier Hpayload Hsigned Hempty Hclassifier Hprovider
      Hprojection Hexec.
    subst e. unfold generic_boxer_phase in Hexec.
    destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
      (compact_medium_classifier_statement runtime
        (cgbl_payload locals) (cgbl_t4 locals))
      (Sifthenelse (Etempvar (cgbl_t4 locals) tint)
        (Ssequence
          (compact_unary_box_statement runtime
            (cbrd_long_from_medium runtime) (cgbl_payload locals)
            (cgbl_t3 locals))
          (Sreturn
            (Some
              (Ecast
                (Etempvar (cgbl_t3 locals) generic_boxer_long_pointer)
                tulong))))
        Sskip)
      Clight.empty_env le m trace le' m' outcome
      (compact_statement_call_always_normal ge _ _ _) Hexec)
      as (classifier_trace & classifier_le & classifier_m & branch_trace &
          Hclassifier_exec & Hif).
    destruct (Hclassifier Clight.empty_env le m machine classifier_trace
      classifier_le classifier_m ClightBigstep.Out_normal eq_refl Hpayload
      Hclassifier_exec) as [Hclassifier_le Hclassifier_memory].
    subst classifier_le. subst classifier_m.
    inversion Hif; subst.
    pose proof (@eval_classifier_temp_branch ge Clight.empty_env
      (Maps.PTree.set (cgbl_t4 locals)
        (Values.Val.of_bool
          (compact_medium_classifier_machine_test machine)) le)
      m (cgbl_t4 locals)
      (compact_medium_classifier_machine_test machine)
      v1 b
      (Maps.PTree.gss (cgbl_t4 locals)
        (Values.Val.of_bool
          (compact_medium_classifier_machine_test machine)) le)
      H5 H10) as Hselected.
    subst b.
    destruct (compact_medium_classifier_machine_test machine)
      eqn:Hmedium.
    - cbn in *.
      match goal with
      | H : @ClightBigstep.exec_stmt _ _ _ _ _
          (Ssequence (compact_unary_box_statement _ _ _ _) (Sreturn _))
          _ _ _ _ |- _ => rename H into Hbranch
      end.
      destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
        (compact_unary_box_statement runtime
          (cbrd_long_from_medium runtime) (cgbl_payload locals)
          (cgbl_t3 locals))
        (Sreturn
          (Some
            (Ecast
              (Etempvar (cgbl_t3 locals) generic_boxer_long_pointer)
              tulong)))
        Clight.empty_env
        (Maps.PTree.set (cgbl_t4 locals) Values.Vtrue le) m
        branch_trace le' m' outcome
        (compact_statement_call_always_normal ge _ _ _) Hbranch)
        as (provider_trace & provider_le & provider_m & return_trace &
            Hprovider_call & Hreturn).
      assert (Hpayload_after_classifier :
        Maps.PTree.get (cgbl_payload locals)
          (Maps.PTree.set (cgbl_t4 locals) Values.Vtrue le) =
          Some (Values.Vlong machine)).
      { rewrite Maps.PTree.gso; assumption. }
      assert (Hcompact : compact_payload (Int64.signed machine)).
      { apply compact_medium_classifier_machine_spec. exact Hmedium. }
      destruct (Hprovider Clight.empty_env
        (Maps.PTree.set (cgbl_t4 locals) Values.Vtrue le) m machine
        (Int64.signed machine) provider_trace provider_le provider_m
        ClightBigstep.Out_normal eq_refl Hpayload_after_classifier eq_refl
        Hcompact Hprovider_call)
        as (provider_result & Hprovider_le & Hprovider_result).
      subst provider_le. inversion Hreturn; subst.
      right. split; [congruence |]. intros result Houtcome.
      match type of Houtcome with
      | ClightBigstep.outcome_result_value
          (ClightBigstep.Out_return (Some (?projected, ?return_type)))
          tulong result m' =>
          change (ClightBigstep.outcome_result_value
            (ClightBigstep.Out_return (Some (projected, tulong)))
            tulong result m') in Houtcome;
          pose proof (outcome_result_tulong_identity
            projected m' result Houtcome) as Hresult
      end.
      subst result.
      eapply Hprojection with
        (pointer_temp := cgbl_t3 locals) (pointer := provider_result).
      + apply Maps.PTree.gss.
      + exact H3.
      + exact Hprovider_result.
    - cbn in *.
      match goal with
      | H : @ClightBigstep.exec_stmt _ _ _ _ _ Sskip _ _ _ _ |- _ =>
          inversion H; subst
      end.
      left. split; [reflexivity |]. split.
      + rewrite Maps.PTree.gso; assumption.
      + intro Hcompact.
        apply compact_medium_classifier_machine_spec in Hcompact.
        rewrite Hcompact in Hmedium. discriminate.
  Qed.

  Lemma generic_boxer_final_provider_observation :
    forall callee result_temp e le m machine mathematical
      trace le' m' outcome result,
      Maps.PTree.get (cgbl_payload locals) le =
        Some (Values.Vlong machine) ->
      Int64.signed machine = mathematical ->
      compact_two_digit_payload mathematical ->
      ~ compact_payload mathematical ->
      e = Clight.empty_env ->
      @compact_large_unary_box_atom_spec Clight.function_entry2 ge runtime
        callee (cgbl_payload locals) result_temp represents ->
      @compact_pointer_projection_atom_spec ge runtime represents ->
      @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
        (Ssequence
          (compact_unary_box_statement runtime callee
            (cgbl_payload locals) result_temp)
          (Sreturn
            (Some
              (Ecast
                (Etempvar result_temp generic_boxer_long_pointer)
                tulong))))
        trace le' m' outcome ->
      ClightBigstep.outcome_result_value outcome tulong result m' ->
      result = Values.Vnullptr \/
        (result <> Values.Vnullptr /\
         represents m' result mathematical).
  Proof.
    intros callee result_temp e le m machine mathematical
      trace le' m' outcome result Hpayload Hsigned Htwo Hlarge Hempty Hprovider
      Hprojection Hexec Houtcome.
    subst e.
    destruct (@exec_sequence_with_normal_prefix Clight.function_entry2 ge
      (compact_unary_box_statement runtime callee
        (cgbl_payload locals) result_temp)
      (Sreturn
        (Some
          (Ecast (Etempvar result_temp generic_boxer_long_pointer) tulong)))
      Clight.empty_env le m trace le' m' outcome
      (compact_statement_call_always_normal ge _ _ _) Hexec)
      as (provider_trace & provider_le & provider_m & return_trace &
          Hprovider_call & Hreturn).
    destruct (Hprovider Clight.empty_env le m machine mathematical
      provider_trace provider_le provider_m ClightBigstep.Out_normal)
      as (provider_result & Hprovider_le & Hprovider_result);
      try assumption; try reflexivity.
    subst provider_le. inversion Hreturn; subst.
    match type of Houtcome with
    | ClightBigstep.outcome_result_value
        (ClightBigstep.Out_return (Some (?projected, ?return_type)))
        tulong result m' =>
        change (ClightBigstep.outcome_result_value
          (ClightBigstep.Out_return (Some (projected, tulong)))
          tulong result m') in Houtcome;
        pose proof (outcome_result_tulong_identity
          projected m' result Houtcome) as Hresult
    end.
    subst result.
    eapply Hprojection with
      (pointer_temp := result_temp) (pointer := provider_result).
    - apply Maps.PTree.gss.
    - exact H3.
    - exact Hprovider_result.
  Qed.

  Lemma compact_generic_boxer_body_observation :
    forall e le m machine mathematical trace le' m' outcome result,
      compact_generic_boxer_locals_well_formed locals ->
      Maps.PTree.get (cgbl_payload locals) le =
        Some (Values.Vlong machine) ->
      Int64.signed machine = mathematical ->
      compact_two_digit_payload mathematical ->
      e = Clight.empty_env ->
      @compact_unary_box_atom_spec Clight.function_entry2 ge runtime
        (cbrd_get_small runtime) (cgbl_payload locals) (cgbl_t1 locals)
        represents ->
      @compact_medium_classifier_atom_spec Clight.function_entry2 ge runtime
        (cgbl_payload locals) (cgbl_t4 locals) ->
      @compact_guarded_unary_box_atom_spec Clight.function_entry2 ge runtime
        (cbrd_long_from_medium runtime) (cgbl_payload locals)
        (cgbl_t3 locals) represents ->
      @compact_large_unary_box_atom_spec Clight.function_entry2 ge runtime
        (cbrd_long_from_large runtime) (cgbl_payload locals)
        (cgbl_t5 locals) represents ->
      @compact_pointer_projection_atom_spec ge runtime represents ->
      @ClightBigstep.exec_stmt Clight.function_entry2 ge e le m
        (fn_body (compact_generic_boxer_function runtime locals))
        trace le' m' outcome ->
      ClightBigstep.outcome_result_value outcome tulong result m' ->
      result = Values.Vnullptr \/
        (result <> Values.Vnullptr /\
         represents m' result mathematical).
  Proof.
    intros e le m machine mathematical trace le' m' outcome result
      Hwell Hpayload Hsigned Htwo Hempty Hsmall Hclassifier Hmedium Hlarge
      Hprojection Hexec Houtcome.
    subst e.
    unfold compact_generic_boxer_function in Hexec. cbn in Hexec.
    change (@ClightBigstep.exec_stmt Clight.function_entry2 ge
      Clight.empty_env le m
      (Ssequence
        (generic_boxer_phase
          (cbrd_is_small runtime) (cgbl_t2 locals)
          (cbrd_get_small runtime) (cgbl_t1 locals))
        (Ssequence
          (generic_boxer_phase
            (cbrd_is_medium runtime) (cgbl_t4 locals)
            (cbrd_long_from_medium runtime) (cgbl_t3 locals))
          (Ssequence
            (compact_unary_box_statement runtime
              (cbrd_long_from_large runtime) (cgbl_payload locals)
              (cgbl_t5 locals))
            (Sreturn
              (Some
                (Ecast
                  (Etempvar (cgbl_t5 locals) generic_boxer_long_pointer)
                  tulong))))))
      trace le' m' outcome) in Hexec.
    assert (Hpayload_t2 : cgbl_payload locals <> cgbl_t2 locals).
    { unfold compact_generic_boxer_locals_well_formed in Hwell. tauto. }
    assert (Hpayload_t4 : cgbl_payload locals <> cgbl_t4 locals).
    { unfold compact_generic_boxer_locals_well_formed in Hwell. tauto. }
    inversion Hexec; subst.
    - match goal with
      | Hsmall0 : @ClightBigstep.exec_stmt _ _ _ _ _
          (generic_boxer_phase _ _ _ _) _ _ _ ClightBigstep.Out_normal,
        Hafter0 : @ClightBigstep.exec_stmt _ _ _ _ _
          (Ssequence (generic_boxer_phase _ _ _ _) _) _ _ _ _ |- _ =>
          rename Hsmall0 into Hsmall_exec;
          rename Hafter0 into Hafter_small
      end.
      destruct (generic_boxer_phase_observation
        (cbrd_is_small runtime) (cgbl_t2 locals)
        (cbrd_get_small runtime) (cgbl_t1 locals)
        Clight.empty_env le m machine (Int64.signed machine)
        _ _ _ ClightBigstep.Out_normal Hpayload_t2 Hpayload eq_refl
        eq_refl Hsmall Hprojection Hsmall_exec)
        as [[_ Hpayload_after_small] | [Hnot_normal Hobserved]].
      2: { contradiction. }
      inversion Hafter_small; subst.
      + match goal with
        | Hmedium0 : @ClightBigstep.exec_stmt _ _ _ _ _
            (generic_boxer_phase _ _ _ _) _ _ _
              ClightBigstep.Out_normal,
          Hlarge0 : @ClightBigstep.exec_stmt _ _ _ _ _
            (Ssequence (compact_unary_box_statement _ _ _ _) _)
            _ _ _ _ |- _ =>
            rename Hmedium0 into Hmedium_exec;
            rename Hlarge0 into Hlarge_exec
        end.
        destruct (generic_boxer_medium_phase_observation
          Clight.empty_env _ _ machine (Int64.signed machine)
          _ _ _ ClightBigstep.Out_normal Hpayload_t4 Hpayload_after_small
          eq_refl eq_refl Hclassifier Hmedium Hprojection Hmedium_exec)
          as [[_ [Hpayload_after_medium Hnot_compact]] |
              [Hnot_normal Hobserved]].
        2: { contradiction. }
        eapply generic_boxer_final_provider_observation; eauto.
      + match goal with
        | Hmedium0 : @ClightBigstep.exec_stmt _ _ _ _ _
            (generic_boxer_phase _ _ _ _) _ _ _ ?early_out,
          Hnot0 : ?early_out <> ClightBigstep.Out_normal |- _ =>
            rename Hmedium0 into Hmedium_exec;
            rename Hnot0 into Hmedium_not_normal
        end.
        destruct (generic_boxer_medium_phase_observation
          Clight.empty_env _ _ machine (Int64.signed machine)
          _ _ _ _ Hpayload_t4 Hpayload_after_small eq_refl eq_refl
          Hclassifier Hmedium Hprojection Hmedium_exec)
          as [[Hnormal _] | [_ Hobserved]].
        { contradiction. }
        exact (Hobserved result Houtcome).
    - match goal with
      | Hsmall0 : @ClightBigstep.exec_stmt _ _ _ _ _
          (generic_boxer_phase _ _ _ _) _ _ _ ?early_out,
        Hnot0 : ?early_out <> ClightBigstep.Out_normal |- _ =>
          rename Hsmall0 into Hsmall_exec;
          rename Hnot0 into Hsmall_not_normal
      end.
      destruct (generic_boxer_phase_observation
        (cbrd_is_small runtime) (cgbl_t2 locals)
        (cbrd_get_small runtime) (cgbl_t1 locals)
        Clight.empty_env le m machine (Int64.signed machine)
        _ _ _ _ Hpayload_t2 Hpayload eq_refl eq_refl Hsmall Hprojection
        Hsmall_exec) as [[Hnormal _] | [_ Hobserved]].
      { contradiction. }
      exact (Hobserved result Houtcome).
  Qed.

  Theorem compact_generic_internal_boxer_result_spec_from_clight :
    compact_generic_boxer_locals_well_formed locals ->
    @compact_unary_box_atom_spec Clight.function_entry2 ge runtime
      (cbrd_get_small runtime) (cgbl_payload locals) (cgbl_t1 locals)
      represents ->
    @compact_medium_classifier_atom_spec Clight.function_entry2 ge runtime
      (cgbl_payload locals) (cgbl_t4 locals) ->
    @compact_guarded_unary_box_atom_spec Clight.function_entry2 ge runtime
      (cbrd_long_from_medium runtime) (cgbl_payload locals)
      (cgbl_t3 locals) represents ->
    @compact_large_unary_box_atom_spec Clight.function_entry2 ge runtime
      (cbrd_long_from_large runtime) (cgbl_payload locals)
      (cgbl_t5 locals) represents ->
    @compact_pointer_projection_atom_spec ge runtime represents ->
    @compact_internal_boxer_result_spec Clight.function_entry2 ge
      (compact_generic_boxer_function runtime locals) represents.
  Proof.
    intros Hwell Hsmall Hclassifier Hmedium Hlarge Hprojection
      m machine mathematical trace m' result Hsigned Htwo Hcall.
    inversion Hcall; subst.
    pose proof (compact_generic_boxer_entry_payload ge runtime locals
      _ _ _ _ machine Hwell H0) as [Hempty [Hentry_memory Hpayload]].
    subst e. subst m1. cbn in H4. inversion H4; subst. cbn in H2.
    eapply compact_generic_boxer_body_observation; eauto.
  Qed.
End GenericBoxerClightCertificate.

Section ClightObservationBridge.
  Variable function_entry :
    genv -> function -> list Values.val -> Memory.Mem.mem ->
    env -> temp_env -> Memory.Mem.mem -> Prop.
  Variable ge : genv.

  Definition compact_boxer_globalenv_binding
      (descriptor : compact_binary_descriptor) (boxer : function) : Prop :=
    exists block,
      Genv.find_symbol ge (cbd_boxer descriptor) = Some block /\
      Genv.find_def ge block = Some (AST.Gfun (Internal boxer)).

  Lemma eval_single_long_temp_argument :
    forall e le m identifier machine_payload values,
      Maps.PTree.get identifier le =
        Some (Values.Vlong machine_payload) ->
      Clight.eval_exprlist ge e le m
        [Etempvar identifier tlong] [tlong] values ->
      values = [Values.Vlong machine_payload].
  Proof.
    intros e le m identifier machine_payload values Hlookup Hargs.
    inversion Hargs as
      [| a bl ty tyl source target tail Harg Hcast Htail]; subst.
    inversion Htail; subst.
    pose proof (eval_tempvar_inv _ _ _ _ _ _ _ Harg) as Hsource.
    assert (source = Values.Vlong machine_payload) by congruence.
    subst source. cbn in Hcast. inversion Hcast. reflexivity.
  Qed.

  Lemma sem_cast_same_compact_pointer_identity :
    forall runtime value m result,
      Cop.sem_cast value (compact_long_pointer_type runtime)
        (compact_long_pointer_type runtime) m = Some result ->
      result = value.
  Proof.
    intros runtime value m result Hcast.
    destruct value; cbn in Hcast; try discriminate;
      inversion Hcast; reflexivity.
  Qed.

  Lemma eval_pointer_and_long_temp_arguments :
    forall runtime e le m pointer_temp payload_temp pointer machine values,
      Maps.PTree.get pointer_temp le = Some pointer ->
      Maps.PTree.get payload_temp le = Some (Values.Vlong machine) ->
      Clight.eval_exprlist ge e le m
        [Etempvar pointer_temp (compact_long_pointer_type runtime);
         Etempvar payload_temp tlong]
        [compact_long_pointer_type runtime; tlong] values ->
      values = [pointer; Values.Vlong machine].
  Proof.
    intros runtime e le m pointer_temp payload_temp pointer machine values
      Hpointer Hpayload Hargs.
    inversion Hargs as
      [| pointer_expr tail_exprs pointer_type tail_types pointer_source
          pointer_target tail_values Hpointer_expr Hpointer_cast Htail];
      subst.
    inversion Htail as
      [| payload_expr empty_exprs payload_type empty_types payload_source
          payload_target empty_values Hpayload_expr Hpayload_cast Hempty];
      subst.
    inversion Hempty; subst.
    pose proof (eval_tempvar_inv _ _ _ _ _ _ _ Hpointer_expr)
      as Hpointer_source.
    pose proof (eval_tempvar_inv _ _ _ _ _ _ _ Hpayload_expr)
      as Hpayload_source.
    assert (pointer_source = pointer) by congruence.
    assert (payload_source = Values.Vlong machine) by congruence.
    subst pointer_source. subst payload_source.
    pose proof (sem_cast_same_compact_pointer_identity
      runtime pointer m pointer_target Hpointer_cast) as Hpointer_target.
    subst pointer_target.
    cbn in Hpayload_cast. inversion Hpayload_cast; subst.
    reflexivity.
  Qed.

  Lemma sem_cast_same_large_boxer_pointer_identity :
    forall descriptor value m result,
      Cop.sem_cast value (compact_large_boxer_pointer_type descriptor)
        (compact_large_boxer_pointer_type descriptor) m = Some result ->
      result = value.
  Proof.
    intros descriptor value m result Hcast.
    destruct value; cbn in Hcast; try discriminate;
      inversion Hcast; reflexivity.
  Qed.

  Lemma eval_large_pointer_and_long_temp_arguments :
    forall descriptor e le m pointer machine values,
      Maps.PTree.get (clbd_value descriptor) le = Some pointer ->
      Maps.PTree.get (clbd_payload descriptor) le =
        Some (Values.Vlong machine) ->
      Clight.eval_exprlist ge e le m
        [Etempvar (clbd_value descriptor)
           (compact_large_boxer_pointer_type descriptor);
         Etempvar (clbd_payload descriptor) tlong]
        [compact_large_boxer_pointer_type descriptor; tlong] values ->
      values = [pointer; Values.Vlong machine].
  Proof.
    intros descriptor e le m pointer machine values Hpointer Hpayload Hargs.
    inversion Hargs as
      [| pointer_expr tail_exprs pointer_type tail_types pointer_source
          pointer_target tail_values Hpointer_expr Hpointer_cast Htail];
      subst.
    inversion Htail as
      [| payload_expr empty_exprs payload_type empty_types payload_source
          payload_target empty_values Hpayload_expr Hpayload_cast Hempty];
      subst.
    inversion Hempty; subst.
    pose proof (eval_tempvar_inv _ _ _ _ _ _ _ Hpointer_expr)
      as Hpointer_source.
    pose proof (eval_tempvar_inv _ _ _ _ _ _ _ Hpayload_expr)
      as Hpayload_source.
    assert (pointer_source = pointer) by congruence.
    assert (payload_source = Values.Vlong machine) by congruence.
    subst pointer_source. subst payload_source.
    pose proof (sem_cast_same_large_boxer_pointer_identity
      descriptor pointer m pointer_target Hpointer_cast) as Hpointer_target.
    subst pointer_target.
    cbn in Hpayload_cast. inversion Hpayload_cast; subst.
    reflexivity.
  Qed.

  Lemma eval_single_compact_binary_argument :
    forall descriptor e le m left right values,
      Maps.PTree.get (cbd_decoded_left descriptor) le =
        Some (Values.Vlong left) ->
      Maps.PTree.get (cbd_decoded_right descriptor) le =
        Some (Values.Vlong right) ->
      Clight.eval_exprlist ge e le m
        [Ebinop (clight_binary_operator (cbd_operation descriptor))
          (Etempvar (cbd_decoded_left descriptor) tlong)
          (Etempvar (cbd_decoded_right descriptor) tlong) tlong]
        [tlong] values ->
      values =
        [Values.Vlong
          (eval_compcert_int64 (cbd_operation descriptor) left right)].
  Proof.
    intros descriptor e le m left right values Hleft Hright Hargs.
    inversion Hargs as
      [| a bl ty tyl source target tail Harg Hcast Htail]; subst.
    inversion Htail; subst.
    pose proof (eval_compact_binary_expression ge descriptor e le m
      left right source Hleft Hright Harg) as Hsource.
    subst source. cbn in Hcast. inversion Hcast. reflexivity.
  Qed.

  Lemma eval_global_function_identifier :
    forall e le m identifier arguments result callconv block value,
      Maps.PTree.get identifier e = None ->
      Genv.find_symbol ge identifier = Some block ->
      Clight.eval_expr ge e le m
        (Evar identifier (Tfunction arguments result callconv)) value ->
      value = Values.Vptr block Ptrofs.zero.
  Proof.
    intros e le m identifier arguments result callconv block value
      Hnot_local Hsymbol Heval.
    inversion Heval; subst.
    match goal with
    | Hlvalue : Clight.eval_lvalue _ _ _ _
        (Evar identifier _) ?resolved ?offset ?bitfield |- _ =>
        inversion Hlvalue; subst; clear Hlvalue
    end.
    - congruence.
    - match goal with
      | Hderef : Clight.deref_loc _ _ _ _ _ _ |- _ =>
          inversion Hderef; subst; clear Hderef
      end; cbn in *; try discriminate; congruence.
  Qed.

  Definition compact_unary_boxer_globalenv_binding
      (callee : ident) (boxer : function) : Prop :=
    exists block,
      Genv.find_symbol ge callee = Some block /\
      Genv.find_def ge block = Some (AST.Gfun (Internal boxer)).

  Definition compact_medium_writer_globalenv_binding
      (runtime : compact_boxer_runtime_descriptor)
      (writer : function) : Prop :=
    exists block,
      Genv.find_symbol ge (cbrd_write_medium runtime) = Some block /\
      Genv.find_def ge block = Some (AST.Gfun (Internal writer)).

  Definition compact_large_writer_globalenv_binding
      (descriptor : compact_large_boxer_descriptor)
      (writer : function) : Prop :=
    exists block,
      Genv.find_symbol ge (clbd_writer descriptor) = Some block /\
      Genv.find_def ge block = Some (AST.Gfun (Internal writer)).

  Definition compact_medium_classifier_globalenv_binding
      (runtime : compact_boxer_runtime_descriptor)
      (classifier : function) : Prop :=
    exists block,
      Genv.find_symbol ge (cbrd_is_medium runtime) = Some block /\
      Genv.find_def ge block = Some (AST.Gfun (Internal classifier)).

  Theorem compact_internal_medium_classifier_result_spec_lifts_to_atom :
    forall runtime payload_temp result_temp classifier,
      compact_medium_classifier_globalenv_binding runtime classifier ->
      @compact_internal_medium_classifier_result_spec function_entry ge
        classifier ->
      @compact_medium_classifier_atom_spec function_entry ge runtime
        payload_temp result_temp.
  Proof.
    intros runtime payload_temp result_temp classifier Hbinding Hinternal.
    intros e le m machine trace le' m' outcome
      Hnot_local Hpayload Hexec.
    unfold compact_medium_classifier_statement in Hexec.
    inversion Hexec; subst.
    match goal with
    | Hclass : Cop.classify_fun _ =
        Cop.fun_case_f ?arguments ?result ?callconv |- _ =>
        cbn in Hclass; inversion Hclass; subst; clear Hclass
    end.
    match goal with
    | Hargs : Clight.eval_exprlist _ _ _ _
        [Etempvar payload_temp tlong] [tlong] ?values |- _ =>
        pose proof (eval_single_long_temp_argument e le m payload_temp
          machine values Hpayload Hargs) as Hvalues;
        subst values
    end.
    destruct Hbinding as (block & Hsymbol & Hdefinition).
    match goal with
    | Hfunction : Clight.eval_expr _ _ _ _
        (Evar (cbrd_is_medium runtime) _) ?function_value |- _ =>
        pose proof (eval_global_function_identifier e le m
          (cbrd_is_medium runtime) [tlong] tint cc_default block
          function_value Hnot_local Hsymbol Hfunction) as Hfunction_value;
        subst function_value
    end.
    rewrite Genv.find_funct_find_funct_ptr in *.
    rewrite Genv.find_funct_ptr_iff in *.
    rewrite Hdefinition in *.
    match goal with
    | Hfound : Some (AST.Gfun (Internal classifier)) =
        Some (AST.Gfun ?resolved) |- _ => injection Hfound as <-
    | Hfound : Some (AST.Gfun ?resolved) =
        Some (AST.Gfun (Internal classifier)) |- _ => injection Hfound as ->
    end.
    destruct (Hinternal m machine trace m' vres H14)
      as [Hmemory Hresult].
    subst m'. subst vres. split; reflexivity.
  Qed.

  Theorem compact_internal_medium_writer_result_spec_lifts_to_guarded_atom :
    forall runtime value_temp payload_temp writer represents,
      compact_medium_writer_globalenv_binding runtime writer ->
      @compact_internal_medium_writer_result_spec function_entry ge
        writer represents ->
      @compact_guarded_write_medium_atom_spec function_entry ge runtime
        value_temp payload_temp represents.
  Proof.
    intros runtime value_temp payload_temp writer represents
      Hbinding Hinternal.
    intros e le m pointer machine_payload mathematical_payload
      trace le' m' outcome Hnot_local Hpointer Hpayload Hsigned Hcompact
      Hexec.
    unfold compact_write_medium_statement in Hexec.
    inversion Hexec; subst.
    match goal with
    | Hclass : Cop.classify_fun _ =
        Cop.fun_case_f ?arguments ?result ?callconv |- _ =>
        cbn in Hclass; inversion Hclass; subst; clear Hclass
    end.
    match goal with
    | Hargs : Clight.eval_exprlist _ _ _ _ [_; _] [_; _] ?values |- _ =>
        pose proof (eval_pointer_and_long_temp_arguments runtime e le m
          value_temp payload_temp pointer machine_payload values
          Hpointer Hpayload Hargs) as Hvalues;
        subst values
    end.
    destruct Hbinding as (block & Hsymbol & Hdefinition).
    match goal with
    | Hfunction : Clight.eval_expr _ _ _ _
        (Evar (cbrd_write_medium runtime) _) ?function_value |- _ =>
        pose proof (eval_global_function_identifier e le m
          (cbrd_write_medium runtime)
          [compact_long_pointer_type runtime; tlong] tvoid cc_default
          block function_value Hnot_local Hsymbol Hfunction)
          as Hfunction_value;
        subst function_value
    end.
    rewrite Genv.find_funct_find_funct_ptr in *.
    rewrite Genv.find_funct_ptr_iff in *.
    rewrite Hdefinition in *.
    match goal with
    | Hfound : Some (AST.Gfun (Internal writer)) =
        Some (AST.Gfun ?resolved) |- _ => injection Hfound as <-
    | Hfound : Some (AST.Gfun ?resolved) =
        Some (AST.Gfun (Internal writer)) |- _ => injection Hfound as ->
    end.
    split; [reflexivity |].
    eapply Hinternal; eauto.
  Qed.

  Theorem compact_internal_large_writer_result_spec_lifts_to_guarded_atom :
    forall descriptor writer represents,
      compact_large_writer_globalenv_binding descriptor writer ->
      @compact_internal_large_writer_result_spec function_entry ge
        writer represents ->
      @compact_guarded_write_large_atom_spec function_entry ge
        descriptor represents.
  Proof.
    intros descriptor writer represents Hbinding Hinternal.
    intros e le m pointer machine_payload mathematical_payload
      trace le' m' outcome Hnot_local Hpointer Hpayload Hsigned Htwo Hlarge
      Hexec.
    unfold compact_write_large_statement in Hexec.
    inversion Hexec; subst.
    match goal with
    | Hclass : Cop.classify_fun _ =
        Cop.fun_case_f ?arguments ?result ?callconv |- _ =>
        cbn in Hclass; inversion Hclass; subst; clear Hclass
    end.
    match goal with
    | Hargs : Clight.eval_exprlist _ _ _ _ [_; _] [_; _] ?values |- _ =>
        pose proof (eval_large_pointer_and_long_temp_arguments descriptor
          e le m pointer machine_payload values Hpointer Hpayload Hargs)
          as Hvalues;
        subst values
    end.
    destruct Hbinding as (block & Hsymbol & Hdefinition).
    match goal with
    | Hfunction : Clight.eval_expr _ _ _ _
        (Evar (clbd_writer descriptor) _) ?function_value |- _ =>
        pose proof (eval_global_function_identifier e le m
          (clbd_writer descriptor)
          [compact_large_boxer_pointer_type descriptor; tlong]
          tvoid cc_default block function_value Hnot_local Hsymbol Hfunction)
          as Hfunction_value;
        subst function_value
    end.
    rewrite Genv.find_funct_find_funct_ptr in *.
    rewrite Genv.find_funct_ptr_iff in *.
    rewrite Hdefinition in *.
    match goal with
    | Hfound : Some (AST.Gfun (Internal writer)) =
        Some (AST.Gfun ?resolved) |- _ => injection Hfound as <-
    | Hfound : Some (AST.Gfun ?resolved) =
        Some (AST.Gfun (Internal writer)) |- _ => injection Hfound as ->
    end.
    split; [reflexivity |].
    eapply Hinternal; eauto.
  Qed.

  Theorem compact_large_boxer_internal_result_from_clight :
    forall descriptor represents,
      compact_large_boxer_identifiers_well_formed descriptor ->
      compact_c_value_relation_nonnull represents ->
      @compact_guarded_write_large_atom_spec Clight.function_entry2 ge
        descriptor represents ->
      @compact_internal_large_boxer_result_spec Clight.function_entry2 ge
        (compact_large_boxer_function descriptor) represents.
  Proof.
    intros descriptor represents Hwell Hnonnull Hwrite m machine mathematical
      trace m' result Hsigned Htwo Hlarge Hcall.
    inversion Hcall; subst.
    cbn in H0.
    inversion H0 as [Hvars Hparams Hdisjoint Halloc Hbind]; subst.
    inversion Halloc; subst.
    cbn in Hbind. inversion Hbind; subst.
    assert (Hpayload :
      Maps.PTree.get (clbd_payload descriptor)
        (Maps.PTree.set (clbd_payload descriptor) (Values.Vlong machine)
          (Maps.PTree.set (clbd_value descriptor) Values.Vundef
            (Maps.PTree.set (clbd_t1 descriptor) Values.Vundef
              (Maps.PTree.empty Values.val)))) =
        Some (Values.Vlong machine)).
    { apply Maps.PTree.gss. }
    cbn in H4. inversion H4; subst.
    cbn in H1.
    repeat match goal with
    | H : ClightBigstep.exec_stmt _ _ _ _ _ (Ssequence _ _) _ _ _ _ |- _ =>
        inversion H; subst; clear H
    | H : ClightBigstep.exec_stmt _ _ _ _ _ (Sset _ _) _ _ _ _ |- _ =>
        inversion H; subst; clear H
    | H : ClightBigstep.exec_stmt _ _ _ _ _ (Sifthenelse _ _ _) _ _ _ _ |- _ =>
        inversion H; subst; clear H
    | H : ClightBigstep.exec_stmt _ _ _ _ _ (Sreturn _) _ _ _ _ |- _ =>
        inversion H; subst; clear H
    | H : ClightBigstep.exec_stmt _ _ _ _ _
        (if ?branch then _ else _) _ _ _ _ |- _ =>
        destruct branch; cbn in H; inversion H; subst; clear H
    end; try contradiction.
    - assert (Hpayload_after_allocator :
        Maps.PTree.get (clbd_payload descriptor) le4 =
          Some (Values.Vlong machine)).
      { eapply statement_call_preserves_lookup; eauto.
        unfold compact_large_boxer_identifiers_well_formed in Hwell. tauto. }
      assert (Hpointer_before_writer :
        Maps.PTree.get (clbd_value descriptor)
          (Maps.PTree.set (clbd_value descriptor) v le4) = Some v)
        by apply Maps.PTree.gss.
      assert (Hpayload_before_writer :
        Maps.PTree.get (clbd_payload descriptor)
          (Maps.PTree.set (clbd_value descriptor) v le4) =
          Some (Values.Vlong machine)).
      { rewrite Maps.PTree.gso by
          (unfold compact_large_boxer_identifiers_well_formed in Hwell; tauto).
        exact Hpayload_after_allocator. }
      destruct (Hwrite Clight.empty_env
        (Maps.PTree.set (clbd_value descriptor) v le4) m2 v machine
        (Int64.signed machine) t2 le2 m' ClightBigstep.Out_normal
        eq_refl Hpointer_before_writer Hpayload_before_writer eq_refl
        Htwo Hlarge H9) as [Hwriter_le Hrepresented].
      subst le2.
      pose proof (eval_tempvar_inv ge Clight.empty_env _ m'
        (clbd_value descriptor) (compact_large_boxer_pointer_type descriptor)
        v0 H6) as Hreturned_lookup.
      rewrite Maps.PTree.gss in Hreturned_lookup.
      inversion Hreturned_lookup; subst v0.
      destruct H2 as [_ Hcast].
      pose proof (sem_cast_same_large_boxer_pointer_identity
        descriptor v m' result Hcast) as Hresult.
      subst result. right. split.
      + eapply Hnonnull; exact Hrepresented.
      + exact Hrepresented.
    - inversion H9; subst. contradiction.
    - destruct (eval_cast_inv _ _ _ _ _ _ _ H6)
        as (zero & Hzero & Hzero_cast).
      pose proof (eval_const_int_inv _ _ _ _ _ _ _ Hzero) as ->.
      cbn in Hzero_cast. inversion Hzero_cast; subst v0.
      destruct H2 as [_ Hreturn_cast].
      pose proof (sem_cast_same_large_boxer_pointer_identity descriptor
        Values.Vnullptr m' result Hreturn_cast) as Hresult.
      left. exact Hresult.
    - inversion H7; subst. contradiction.
  Qed.

  Theorem compact_internal_unary_provider_result_spec_lifts_to_atom :
    forall runtime callee payload_temp result_temp provider represents,
      compact_unary_boxer_globalenv_binding callee provider ->
      @compact_internal_unary_provider_result_spec function_entry ge
        provider represents ->
      @compact_unary_box_atom_spec function_entry ge runtime
        callee payload_temp result_temp represents.
  Proof.
    intros runtime callee payload_temp result_temp provider represents
      Hbinding Hinternal.
    intros e le m machine_payload mathematical_payload trace le' m' outcome
      Hnot_local Hpayload Hsigned Hexec.
    unfold compact_unary_box_statement in Hexec.
    inversion Hexec; subst.
    match goal with
    | Hclass : Cop.classify_fun _ =
        Cop.fun_case_f ?arguments ?result ?callconv |- _ =>
        cbn in Hclass; inversion Hclass; subst; clear Hclass
    end.
    match goal with
    | Hargs : Clight.eval_exprlist _ _ _ _
        [Etempvar payload_temp tlong] [tlong] ?values |- _ =>
        pose proof (eval_single_long_temp_argument e le m
          payload_temp machine_payload values Hpayload Hargs) as Hvalues;
        subst values
    end.
    destruct Hbinding as (block & Hsymbol & Hdefinition).
    match goal with
    | Hfunction : Clight.eval_expr _ _ _ _
        (Evar callee
          (Tfunction [tlong] (compact_long_pointer_type runtime) cc_default))
        ?function_value |- _ =>
        pose proof (eval_global_function_identifier e le m callee
          [tlong] (compact_long_pointer_type runtime) cc_default block
          function_value Hnot_local Hsymbol Hfunction) as Hfunction_value;
        subst function_value
    end.
    rewrite Genv.find_funct_find_funct_ptr in *.
    rewrite Genv.find_funct_ptr_iff in *.
    rewrite Hdefinition in *.
    match goal with
    | Hfound : Some (AST.Gfun (Internal provider)) =
        Some (AST.Gfun ?resolved) |- _ => injection Hfound as <-
    | Hfound : Some (AST.Gfun ?resolved) =
        Some (AST.Gfun (Internal provider)) |- _ => injection Hfound as ->
    end.
    destruct (Hinternal m machine_payload (Int64.signed machine_payload)
      trace m' vres eq_refl H14)
      as [Hnull | [Hnonnull Hrepresents]].
    - exists vres. split; [reflexivity |]. left. exact Hnull.
    - exists vres. split; [reflexivity |].
      right. split; assumption.
  Qed.

  Theorem compact_internal_boxer_result_spec_lifts_to_unary_atom :
    forall runtime callee payload_temp result_temp boxer represents,
      compact_unary_boxer_globalenv_binding callee boxer ->
      @compact_internal_boxer_result_spec function_entry ge
        boxer represents ->
      @compact_two_digit_unary_box_atom_spec function_entry ge runtime
        callee payload_temp result_temp represents.
  Proof.
    intros runtime callee payload_temp result_temp boxer represents
      Hbinding Hinternal.
    intros e le m machine_payload mathematical_payload trace le' m' outcome
      Hnot_local Hpayload Hsigned Htwo Hexec.
    unfold compact_unary_box_statement in Hexec.
    inversion Hexec; subst.
    match goal with
    | Hclass : Cop.classify_fun _ =
        Cop.fun_case_f ?arguments ?result ?callconv |- _ =>
        cbn in Hclass; inversion Hclass; subst; clear Hclass
    end.
    match goal with
    | Hargs : Clight.eval_exprlist _ _ _ _
        [Etempvar payload_temp tlong] [tlong] ?values |- _ =>
        pose proof (eval_single_long_temp_argument e le m
          payload_temp machine_payload values Hpayload Hargs) as Hvalues;
        subst values
    end.
    destruct Hbinding as (block & Hsymbol & Hdefinition).
    match goal with
    | Hfunction : Clight.eval_expr _ _ _ _
        (Evar callee
          (Tfunction [tlong] (compact_long_pointer_type runtime) cc_default))
        ?function_value |- _ =>
        pose proof (eval_global_function_identifier e le m callee
          [tlong] (compact_long_pointer_type runtime) cc_default block
          function_value Hnot_local Hsymbol Hfunction) as Hfunction_value;
        subst function_value
    end.
    rewrite Genv.find_funct_find_funct_ptr in *.
    rewrite Genv.find_funct_ptr_iff in *.
    rewrite Hdefinition in *.
    match goal with
    | Hfound : Some (AST.Gfun (Internal boxer)) =
        Some (AST.Gfun ?resolved) |- _ => injection Hfound as <-
    | Hfound : Some (AST.Gfun ?resolved) =
        Some (AST.Gfun (Internal boxer)) |- _ => injection Hfound as ->
    end.
    destruct (Hinternal m machine_payload (Int64.signed machine_payload)
      trace m' vres eq_refl Htwo H14)
      as [Hnull | [Hnonnull Hrepresents]].
    - exists vres. split; [reflexivity |]. left. exact Hnull.
    - exists vres. split; [reflexivity |].
      right. split; assumption.
  Qed.

  Theorem compact_internal_guarded_boxer_result_spec_lifts_to_unary_atom :
    forall runtime callee payload_temp result_temp boxer represents,
      compact_unary_boxer_globalenv_binding callee boxer ->
      @compact_internal_guarded_boxer_result_spec function_entry ge
        boxer represents ->
      @compact_guarded_unary_box_atom_spec function_entry ge runtime
        callee payload_temp result_temp represents.
  Proof.
    intros runtime callee payload_temp result_temp boxer represents
      Hbinding Hinternal.
    intros e le m machine_payload mathematical_payload trace le' m' outcome
      Hnot_local Hpayload Hsigned Hcompact Hexec.
    unfold compact_unary_box_statement in Hexec.
    inversion Hexec; subst.
    match goal with
    | Hclass : Cop.classify_fun _ =
        Cop.fun_case_f ?arguments ?result ?callconv |- _ =>
        cbn in Hclass; inversion Hclass; subst; clear Hclass
    end.
    match goal with
    | Hargs : Clight.eval_exprlist _ _ _ _
        [Etempvar payload_temp tlong] [tlong] ?values |- _ =>
        pose proof (eval_single_long_temp_argument e le m
          payload_temp machine_payload values Hpayload Hargs) as Hvalues;
        subst values
    end.
    destruct Hbinding as (block & Hsymbol & Hdefinition).
    match goal with
    | Hfunction : Clight.eval_expr _ _ _ _
        (Evar callee
          (Tfunction [tlong] (compact_long_pointer_type runtime) cc_default))
        ?function_value |- _ =>
        pose proof (eval_global_function_identifier e le m callee
          [tlong] (compact_long_pointer_type runtime) cc_default block
          function_value Hnot_local Hsymbol Hfunction) as Hfunction_value;
        subst function_value
    end.
    rewrite Genv.find_funct_find_funct_ptr in *.
    rewrite Genv.find_funct_ptr_iff in *.
    rewrite Hdefinition in *.
    match goal with
    | Hfound : Some (AST.Gfun (Internal boxer)) =
        Some (AST.Gfun ?resolved) |- _ => injection Hfound as <-
    | Hfound : Some (AST.Gfun ?resolved) =
        Some (AST.Gfun (Internal boxer)) |- _ => injection Hfound as ->
    end.
    destruct (Hinternal m machine_payload (Int64.signed machine_payload)
      trace m' vres eq_refl Hcompact H14)
      as [Hnull | [Hnonnull Hrepresents]].
    - exists vres. split; [reflexivity |]. left. exact Hnull.
    - exists vres. split; [reflexivity |].
      right. split; assumption.
  Qed.

  Theorem compact_internal_large_boxer_result_spec_lifts_to_unary_atom :
    forall runtime callee payload_temp result_temp boxer represents,
      compact_unary_boxer_globalenv_binding callee boxer ->
      @compact_internal_large_boxer_result_spec function_entry ge
        boxer represents ->
      @compact_large_unary_box_atom_spec function_entry ge runtime
        callee payload_temp result_temp represents.
  Proof.
    intros runtime callee payload_temp result_temp boxer represents
      Hbinding Hinternal.
    intros e le m machine_payload mathematical_payload trace le' m' outcome
      Hnot_local Hpayload Hsigned Htwo Hlarge Hexec.
    unfold compact_unary_box_statement in Hexec.
    inversion Hexec; subst.
    match goal with
    | Hclass : Cop.classify_fun _ =
        Cop.fun_case_f ?arguments ?result ?callconv |- _ =>
        cbn in Hclass; inversion Hclass; subst; clear Hclass
    end.
    match goal with
    | Hargs : Clight.eval_exprlist _ _ _ _
        [Etempvar payload_temp tlong] [tlong] ?values |- _ =>
        pose proof (eval_single_long_temp_argument e le m
          payload_temp machine_payload values Hpayload Hargs) as Hvalues;
        subst values
    end.
    destruct Hbinding as (block & Hsymbol & Hdefinition).
    match goal with
    | Hfunction : Clight.eval_expr _ _ _ _
        (Evar callee
          (Tfunction [tlong] (compact_long_pointer_type runtime) cc_default))
        ?function_value |- _ =>
        pose proof (eval_global_function_identifier e le m callee
          [tlong] (compact_long_pointer_type runtime) cc_default block
          function_value Hnot_local Hsymbol Hfunction) as Hfunction_value;
        subst function_value
    end.
    rewrite Genv.find_funct_find_funct_ptr in *.
    rewrite Genv.find_funct_ptr_iff in *.
    rewrite Hdefinition in *.
    match goal with
    | Hfound : Some (AST.Gfun (Internal boxer)) =
        Some (AST.Gfun ?resolved) |- _ => injection Hfound as <-
    | Hfound : Some (AST.Gfun ?resolved) =
        Some (AST.Gfun (Internal boxer)) |- _ => injection Hfound as ->
    end.
    destruct (Hinternal m machine_payload (Int64.signed machine_payload)
      trace m' vres eq_refl Htwo Hlarge H14)
      as [Hnull | [Hnonnull Hrepresents]].
    - exists vres. split; [reflexivity |]. left. exact Hnull.
    - exists vres. split; [reflexivity |].
      right. split; assumption.
  Qed.

  Theorem compact_internal_boxer_result_spec_lifts_to_call :
    forall descriptor boxer represents,
      compact_boxer_globalenv_binding descriptor boxer ->
      @compact_internal_boxer_result_spec function_entry ge
        boxer represents ->
      @compact_boxer_atom_spec function_entry ge descriptor represents.
  Proof.
    intros descriptor boxer represents Hbinding Hinternal.
    intros e le m machine_payload mathematical_payload trace le' m' outcome
      Hnot_local Hpayload Hsigned Htwo Hexec.
    unfold compact_box_call in Hexec.
    inversion Hexec; subst.
    match goal with
    | Hclass : Cop.classify_fun _ =
        Cop.fun_case_f ?arguments ?result ?callconv |- _ =>
        cbn in Hclass; inversion Hclass; subst; clear Hclass
    end.
    match goal with
    | Hargs : Clight.eval_exprlist _ _ _ _
        [Etempvar (cbd_value descriptor) tlong] [tlong] ?values |- _ =>
        pose proof (eval_single_long_temp_argument e le m
          (cbd_value descriptor) machine_payload values Hpayload Hargs)
          as Hvalues;
        subst values
    end.
    destruct Hbinding as (block & Hsymbol & Hdefinition).
    match goal with
    | Hfunction : Clight.eval_expr _ _ _ _
        (Evar (cbd_boxer descriptor) compact_boxer_type) ?function_value |- _ =>
        pose proof (eval_global_function_identifier e le m
          (cbd_boxer descriptor) [tlong] tulong cc_default block
          function_value Hnot_local Hsymbol Hfunction) as Hfunction_value;
        subst function_value
    end.
    rewrite Genv.find_funct_find_funct_ptr in *.
    rewrite Genv.find_funct_ptr_iff in *.
    rewrite Hdefinition in *.
    match goal with
    | Hfound : Some (AST.Gfun (Internal boxer)) =
        Some (AST.Gfun ?resolved) |- _ =>
        injection Hfound as <-
    | Hfound : Some (AST.Gfun ?resolved) =
        Some (AST.Gfun (Internal boxer)) |- _ =>
        injection Hfound as ->
    end.
    destruct (Hinternal m machine_payload (Int64.signed machine_payload)
      trace m' vres eq_refl Htwo H14)
      as [Hnull | [Hnonnull Hrepresents]].
    - left. unfold Clight.set_opttemp. rewrite Hnull. reflexivity.
    - right. exists vres. repeat split; try assumption.
  Qed.

  Theorem compact_internal_boxer_result_spec_lifts_to_direct_call :
    forall descriptor boxer represents,
      compact_boxer_globalenv_binding descriptor boxer ->
      @compact_internal_boxer_result_spec function_entry ge
        boxer represents ->
      @compact_direct_boxer_atom_spec function_entry ge
        descriptor represents.
  Proof.
    intros descriptor boxer represents Hbinding Hinternal.
    intros e le m left right trace le' m' outcome
      Hnot_local Hleft Hright Htwo Hexec.
    unfold compact_direct_box_call in Hexec.
    inversion Hexec; subst.
    match goal with
    | Hclass : Cop.classify_fun _ =
        Cop.fun_case_f ?arguments ?result ?callconv |- _ =>
        cbn in Hclass; inversion Hclass; subst; clear Hclass
    end.
    match goal with
    | Hargs : Clight.eval_exprlist _ _ _ _ [_] [tlong] ?values |- _ =>
        pose proof (eval_single_compact_binary_argument descriptor e le m
          left right values Hleft Hright Hargs) as Hvalues;
        subst values
    end.
    destruct Hbinding as (block & Hsymbol & Hdefinition).
    match goal with
    | Hfunction : Clight.eval_expr _ _ _ _
        (Evar (cbd_boxer descriptor) compact_boxer_type) ?function_value |- _ =>
        pose proof (eval_global_function_identifier e le m
          (cbd_boxer descriptor) [tlong] tulong cc_default block
          function_value Hnot_local Hsymbol Hfunction) as Hfunction_value;
        subst function_value
    end.
    rewrite Genv.find_funct_find_funct_ptr in *.
    rewrite Genv.find_funct_ptr_iff in *.
    rewrite Hdefinition in *.
    match goal with
    | Hfound : Some (AST.Gfun (Internal boxer)) =
        Some (AST.Gfun ?resolved) |- _ =>
        injection Hfound as <-
    | Hfound : Some (AST.Gfun ?resolved) =
        Some (AST.Gfun (Internal boxer)) |- _ =>
        injection Hfound as ->
    end.
    destruct (Hinternal m
      (eval_compcert_int64 (cbd_operation descriptor) left right)
      (Int64.signed
        (eval_compcert_int64 (cbd_operation descriptor) left right))
      trace m' vres eq_refl Htwo H14)
      as [Hnull | [Hnonnull Hrepresents]].
    - left. unfold Clight.set_opttemp. rewrite Hnull. reflexivity.
    - right. exists vres. repeat split; try assumption.
  Qed.

  Definition compact_binary_descriptor_well_formed
      (descriptor : compact_binary_descriptor) : Prop :=
    cbd_right descriptor <> cbd_decoded_left descriptor /\
    cbd_decoded_left descriptor <> cbd_decoded_right descriptor.

  Lemma compact_binary_prefix_always_normal :
    forall descriptor,
      @statement_always_normal function_entry ge
        (Ssequence
          (Ssequence
            (compact_decode_call descriptor
              (cbd_decoded_left descriptor) (cbd_left descriptor))
            (compact_decode_call descriptor
              (cbd_decoded_right descriptor) (cbd_right descriptor)))
          (Sset (cbd_value descriptor)
            (Ebinop (clight_binary_operator (cbd_operation descriptor))
              (Etempvar (cbd_decoded_left descriptor) tlong)
              (Etempvar (cbd_decoded_right descriptor) tlong)
              tlong))).
  Proof.
    intros descriptor.
    apply (@statement_sequence_always_normal function_entry ge).
    - apply (@statement_sequence_always_normal function_entry ge);
        apply (@compact_decode_call_always_normal function_entry ge).
    - apply (@compact_set_always_normal function_entry ge).
  Qed.

  Lemma compact_direct_box_call_always_normal :
    forall descriptor,
      @statement_always_normal function_entry ge
        (compact_direct_box_call descriptor).
  Proof.
    intros descriptor e le m trace le' m' outcome Hexec.
    inversion Hexec. reflexivity.
  Qed.

  Lemma compact_binary_direct_prefix_always_normal :
    forall descriptor,
      @statement_always_normal function_entry ge
        (Ssequence
          (Ssequence
            (compact_decode_call descriptor
              (cbd_decoded_left descriptor) (cbd_left descriptor))
            (compact_decode_call descriptor
              (cbd_decoded_right descriptor) (cbd_right descriptor)))
          (compact_direct_box_call descriptor)).
  Proof.
    intros descriptor.
    apply (@statement_sequence_always_normal function_entry ge).
    - apply (@statement_sequence_always_normal function_entry ge);
        apply (@compact_decode_call_always_normal function_entry ge).
    - apply compact_direct_box_call_always_normal.
  Qed.

  (** The helper-local contract is now a theorem about execution of the
      Clight body, rather than a handwritten interpretation of the helper
      name.  Only the two common runtime atoms above remain parameters. *)
  Theorem compact_binary_body_observes_mathematical_operation :
    forall descriptor input_represents output_represents e le m
      left_pointer right_pointer left right trace le' m' outcome,
      compact_binary_descriptor_well_formed descriptor ->
      compact_payload left ->
      compact_payload right ->
      Maps.PTree.get (cbd_left descriptor) le = Some left_pointer ->
      Maps.PTree.get (cbd_right descriptor) le = Some right_pointer ->
      input_represents m left_pointer left ->
      input_represents m right_pointer right ->
      Maps.PTree.get (cbd_boxer descriptor) e = None ->
      @compact_decoder_atom_spec function_entry ge descriptor
        input_represents ->
      @compact_boxer_atom_spec function_entry ge descriptor
        output_represents ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (compact_binary_body descriptor) trace le' m' outcome ->
      exists result,
        outcome = ClightBigstep.Out_return (Some (result, tulong)) /\
        (result = Values.Vnullptr \/
         (result <> Values.Vnullptr /\
          output_represents m' result
            (denote_compact_binary (cbd_operation descriptor) left right))).
  Proof.
    intros descriptor input_represents output_represents e le m
      left_pointer right_pointer left right trace le' m' outcome
      Hwell_formed Hleft_compact Hright_compact
      Hleft_lookup Hright_lookup Hleft_rep Hright_rep
      Hboxer_not_local Hdecoder Hboxer Hbody.
    destruct Hwell_formed as [Hright_decoded_left Hdecoded_distinct].

    destruct (@exec_sequence_with_normal_prefix function_entry ge
      _ _ _ _ _ _ _ _ _
      (compact_binary_prefix_always_normal descriptor) Hbody)
      as (prefix_trace & prefix_le & prefix_m & suffix_trace &
          Hprefix & Hsuffix).
    destruct (@exec_sequence_with_normal_prefix function_entry ge
      _ _ _ _ _ _ _ _ _
      (@statement_sequence_always_normal function_entry ge _ _
        (@compact_decode_call_always_normal function_entry ge descriptor
          (cbd_decoded_left descriptor) (cbd_left descriptor))
        (@compact_decode_call_always_normal function_entry ge descriptor
          (cbd_decoded_right descriptor) (cbd_right descriptor)))
      Hprefix)
      as (decode_trace & decoded_le & decoded_m & set_trace &
          Hdecodes & Hset).
    destruct (@exec_sequence_with_normal_prefix function_entry ge
      _ _ _ _ _ _ _ _ _
      (@compact_decode_call_always_normal function_entry ge descriptor
        (cbd_decoded_left descriptor) (cbd_left descriptor))
      Hdecodes)
      as (left_trace & left_le & left_m & right_trace &
          Hdecode_left & Hdecode_right).

    destruct (Hdecoder e le m
      (cbd_left descriptor) (cbd_decoded_left descriptor)
      left_pointer left left_trace left_le left_m
      ClightBigstep.Out_normal
      Hleft_lookup Hleft_rep Hdecode_left)
      as [Hleft_le Hleft_m].
    subst left_le. subst left_m.

    assert (Hright_after_left :
      Maps.PTree.get (cbd_right descriptor)
        (Maps.PTree.set (cbd_decoded_left descriptor)
          (Values.Vlong (Int64.repr left)) le) = Some right_pointer).
    { rewrite Maps.PTree.gso by exact Hright_decoded_left.
      exact Hright_lookup. }
    destruct (Hdecoder e
      (Maps.PTree.set (cbd_decoded_left descriptor)
        (Values.Vlong (Int64.repr left)) le)
      m (cbd_right descriptor) (cbd_decoded_right descriptor)
      right_pointer right right_trace decoded_le decoded_m
      ClightBigstep.Out_normal
      Hright_after_left Hright_rep Hdecode_right)
      as [Hdecoded_le Hdecoded_m].
    subst decoded_le. subst decoded_m.

    assert (Hdecoded_left_lookup :
      Maps.PTree.get (cbd_decoded_left descriptor)
        (Maps.PTree.set (cbd_decoded_right descriptor)
          (Values.Vlong (Int64.repr right))
          (Maps.PTree.set (cbd_decoded_left descriptor)
            (Values.Vlong (Int64.repr left)) le)) =
      Some (Values.Vlong (Int64.repr left))).
    { rewrite Maps.PTree.gso by exact Hdecoded_distinct.
      apply Maps.PTree.gss. }
    assert (Hdecoded_right_lookup :
      Maps.PTree.get (cbd_decoded_right descriptor)
        (Maps.PTree.set (cbd_decoded_right descriptor)
          (Values.Vlong (Int64.repr right))
          (Maps.PTree.set (cbd_decoded_left descriptor)
            (Values.Vlong (Int64.repr left)) le)) =
      Some (Values.Vlong (Int64.repr right))).
    { apply Maps.PTree.gss. }

    inversion Hset; subst.
    match goal with
    | Hexpr : Clight.eval_expr _ _ _ _
        (Ebinop _ _ _ _) ?computed |- _ =>
        pose proof (eval_compact_binary_expression ge descriptor _ _ _
          (Int64.repr left) (Int64.repr right) computed
          Hdecoded_left_lookup Hdecoded_right_lookup Hexpr)
          as Hcomputed
    end.
    subst.

    destruct (@exec_sequence_with_normal_prefix function_entry ge
      _ _ _ _ _ _ _ _ _
      (@compact_box_call_always_normal function_entry ge descriptor) Hsuffix)
      as (box_trace & boxed_le & boxed_m & return_trace &
          Hbox & Hreturn).
    assert (Hmachine_lookup :
      Maps.PTree.get (cbd_value descriptor)
        (Maps.PTree.set (cbd_value descriptor)
          (Values.Vlong
            (eval_compcert_int64 (cbd_operation descriptor)
              (Int64.repr left) (Int64.repr right)))
          (Maps.PTree.set (cbd_decoded_right descriptor)
            (Values.Vlong (Int64.repr right))
            (Maps.PTree.set (cbd_decoded_left descriptor)
              (Values.Vlong (Int64.repr left)) le))) =
      Some (Values.Vlong
        (eval_compcert_int64 (cbd_operation descriptor)
          (Int64.repr left) (Int64.repr right)))).
    { apply Maps.PTree.gss. }
    pose proof (compcert_int64_denotes_compact_binary
      (cbd_operation descriptor) left right
      Hleft_compact Hright_compact) as Hmathematical.
    pose proof (compact_binary_result_fits_two_digits
      (cbd_operation descriptor) left right
      Hleft_compact Hright_compact) as Htwo_digits.
    destruct (Hboxer e _ _
      (eval_compcert_int64 (cbd_operation descriptor)
        (Int64.repr left) (Int64.repr right))
      (denote_compact_binary (cbd_operation descriptor) left right)
      box_trace boxed_le boxed_m ClightBigstep.Out_normal
      Hboxer_not_local Hmachine_lookup Hmathematical Htwo_digits Hbox)
      as [Hboxed_null |
          (boxed_pointer & Hboxed_nonnull & Hboxed_le & Hboxed_rep)].
    - subst boxed_le.
      inversion Hreturn; subst.
      match goal with
      | Hexpr : Clight.eval_expr _ _ _ _
          (Etempvar (cbd_boxed descriptor) tulong) ?returned |- _ =>
          pose proof (eval_tempvar_inv _ _ _ _ _ _ _ Hexpr) as Hreturned
      end.
      rewrite Maps.PTree.gss in Hreturned.
      injection Hreturned as Hreturned_value. subst.
      eexists. split.
      + reflexivity.
      + left. reflexivity.
    - subst boxed_le.
      inversion Hreturn; subst.
      match goal with
      | Hexpr : Clight.eval_expr _ _ _ _
          (Etempvar (cbd_boxed descriptor) tulong) ?returned |- _ =>
          pose proof (eval_tempvar_inv _ _ _ _ _ _ _ Hexpr) as Hreturned
      end.
      rewrite Maps.PTree.gss in Hreturned.
      injection Hreturned as Hreturned_value. subst.
      eexists. split.
      + reflexivity.
      + right. split; assumption.
  Qed.

  (** This is the reusable certificate type emitted for each extracted C
      helper.  Notice that it quantifies over the two runtime-atom
      specifications: the helper-specific arithmetic contract is derived,
      while CPython object decoding/boxing is stated once at the shared
      runtime boundary. *)
  Definition compact_binary_helper_contract
      (helper : function) (descriptor : compact_binary_descriptor) : Prop :=
    helper = compact_binary_function descriptor /\
    compact_binary_descriptor_well_formed descriptor /\
    forall input_represents output_represents e le m
      left_pointer right_pointer left right
      trace le' m' outcome,
      compact_payload left ->
      compact_payload right ->
      Maps.PTree.get (cbd_left descriptor) le = Some left_pointer ->
      Maps.PTree.get (cbd_right descriptor) le = Some right_pointer ->
      input_represents m left_pointer left ->
      input_represents m right_pointer right ->
      Maps.PTree.get (cbd_boxer descriptor) e = None ->
      @compact_decoder_atom_spec function_entry ge descriptor
        input_represents ->
      @compact_boxer_atom_spec function_entry ge descriptor
        output_represents ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (fn_body helper) trace le' m' outcome ->
      exists result,
        outcome = ClightBigstep.Out_return (Some (result, tulong)) /\
        (result = Values.Vnullptr \/
         (result <> Values.Vnullptr /\
          output_represents m' result
            (denote_compact_binary (cbd_operation descriptor) left right))).

  Theorem canonical_compact_binary_helper_contract :
    forall descriptor,
      compact_binary_descriptor_well_formed descriptor ->
      compact_binary_helper_contract
        (compact_binary_function descriptor) descriptor.
  Proof.
    intros descriptor Hwell_formed.
    split; [reflexivity|]. split; [exact Hwell_formed|].
    intros input_represents output_represents e le m
      left_pointer right_pointer left right
      trace le' m' outcome Hleft_compact Hright_compact
      Hleft_lookup Hright_lookup Hleft_rep Hright_rep
      Hboxer_not_local Hdecoder Hboxer Hexec.
    eapply compact_binary_body_observes_mathematical_operation; eauto.
  Qed.

  Theorem compact_binary_direct_body_observes_mathematical_operation :
    forall descriptor input_represents output_represents e le m
      left_pointer right_pointer left right trace le' m' outcome,
      compact_binary_descriptor_well_formed descriptor ->
      compact_payload left ->
      compact_payload right ->
      Maps.PTree.get (cbd_left descriptor) le = Some left_pointer ->
      Maps.PTree.get (cbd_right descriptor) le = Some right_pointer ->
      input_represents m left_pointer left ->
      input_represents m right_pointer right ->
      Maps.PTree.get (cbd_boxer descriptor) e = None ->
      @compact_decoder_atom_spec function_entry ge descriptor
        input_represents ->
      @compact_direct_boxer_atom_spec function_entry ge
        descriptor output_represents ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (compact_binary_direct_body descriptor) trace le' m' outcome ->
      exists result,
        outcome = ClightBigstep.Out_return (Some (result, tulong)) /\
        (result = Values.Vnullptr \/
         (result <> Values.Vnullptr /\
          output_represents m' result
            (denote_compact_binary (cbd_operation descriptor) left right))).
  Proof.
    intros descriptor input_represents output_represents e le m
      left_pointer right_pointer left right trace le' m' outcome
      Hwell_formed Hleft_compact Hright_compact
      Hleft_lookup Hright_lookup Hleft_rep Hright_rep
      Hboxer_not_local Hdecoder Hboxer Hbody.
    destruct Hwell_formed as [Hright_decoded_left Hdecoded_distinct].
    destruct (@exec_sequence_with_normal_prefix function_entry ge
      _ _ _ _ _ _ _ _ _
      (compact_binary_direct_prefix_always_normal descriptor) Hbody)
      as (prefix_trace & prefix_le & prefix_m & return_trace &
          Hprefix & Hreturn).
    destruct (@exec_sequence_with_normal_prefix function_entry ge
      _ _ _ _ _ _ _ _ _
      (@statement_sequence_always_normal function_entry ge _ _
        (@compact_decode_call_always_normal function_entry ge descriptor
          (cbd_decoded_left descriptor) (cbd_left descriptor))
        (@compact_decode_call_always_normal function_entry ge descriptor
          (cbd_decoded_right descriptor) (cbd_right descriptor)))
      Hprefix)
      as (decode_trace & decoded_le & decoded_m & box_trace &
          Hdecodes & Hbox).
    destruct (@exec_sequence_with_normal_prefix function_entry ge
      _ _ _ _ _ _ _ _ _
      (@compact_decode_call_always_normal function_entry ge descriptor
        (cbd_decoded_left descriptor) (cbd_left descriptor))
      Hdecodes)
      as (left_trace & left_le & left_m & right_trace &
          Hdecode_left & Hdecode_right).
    destruct (Hdecoder e le m
      (cbd_left descriptor) (cbd_decoded_left descriptor)
      left_pointer left left_trace left_le left_m
      ClightBigstep.Out_normal
      Hleft_lookup Hleft_rep Hdecode_left)
      as [Hleft_le Hleft_m].
    subst left_le. subst left_m.
    assert (Hright_after_left :
      Maps.PTree.get (cbd_right descriptor)
        (Maps.PTree.set (cbd_decoded_left descriptor)
          (Values.Vlong (Int64.repr left)) le) = Some right_pointer).
    { rewrite Maps.PTree.gso by exact Hright_decoded_left.
      exact Hright_lookup. }
    destruct (Hdecoder e
      (Maps.PTree.set (cbd_decoded_left descriptor)
        (Values.Vlong (Int64.repr left)) le)
      m (cbd_right descriptor) (cbd_decoded_right descriptor)
      right_pointer right right_trace decoded_le decoded_m
      ClightBigstep.Out_normal
      Hright_after_left Hright_rep Hdecode_right)
      as [Hdecoded_le Hdecoded_m].
    subst decoded_le. subst decoded_m.
    assert (Hdecoded_left_lookup :
      Maps.PTree.get (cbd_decoded_left descriptor)
        (Maps.PTree.set (cbd_decoded_right descriptor)
          (Values.Vlong (Int64.repr right))
          (Maps.PTree.set (cbd_decoded_left descriptor)
            (Values.Vlong (Int64.repr left)) le)) =
      Some (Values.Vlong (Int64.repr left))).
    { rewrite Maps.PTree.gso by exact Hdecoded_distinct.
      apply Maps.PTree.gss. }
    assert (Hdecoded_right_lookup :
      Maps.PTree.get (cbd_decoded_right descriptor)
        (Maps.PTree.set (cbd_decoded_right descriptor)
          (Values.Vlong (Int64.repr right))
          (Maps.PTree.set (cbd_decoded_left descriptor)
            (Values.Vlong (Int64.repr left)) le)) =
      Some (Values.Vlong (Int64.repr right))).
    { apply Maps.PTree.gss. }
    pose proof (compcert_int64_denotes_compact_binary
      (cbd_operation descriptor) left right Hleft_compact Hright_compact)
      as Hmathematical.
    assert (Htwo_digits : compact_two_digit_payload
      (Int64.signed
        (eval_compcert_int64 (cbd_operation descriptor)
          (Int64.repr left) (Int64.repr right)))).
    { rewrite Hmathematical.
      exact (compact_binary_result_fits_two_digits
        (cbd_operation descriptor) left right Hleft_compact Hright_compact). }
    destruct (Hboxer e _ m (Int64.repr left) (Int64.repr right)
      box_trace prefix_le prefix_m ClightBigstep.Out_normal
      Hboxer_not_local Hdecoded_left_lookup Hdecoded_right_lookup
      Htwo_digits Hbox)
      as [Hboxed_null |
          (boxed_pointer & Hboxed_nonnull & Hboxed_le & Hboxed_rep)].
    - subst prefix_le.
      inversion Hreturn; subst.
      match goal with
      | Hexpr : Clight.eval_expr _ _ _ _
          (Etempvar (cbd_boxed descriptor) tulong) ?returned |- _ =>
          pose proof (eval_tempvar_inv _ _ _ _ _ _ _ Hexpr) as Hreturned
      end.
      rewrite Maps.PTree.gss in Hreturned.
      injection Hreturned as Hreturned_value. subst.
      eexists. split.
      + reflexivity.
      + left. reflexivity.
    - rewrite Hmathematical in Hboxed_rep.
      subst prefix_le.
      inversion Hreturn; subst.
      match goal with
      | Hexpr : Clight.eval_expr _ _ _ _
          (Etempvar (cbd_boxed descriptor) tulong) ?returned |- _ =>
          pose proof (eval_tempvar_inv _ _ _ _ _ _ _ Hexpr) as Hreturned
      end.
      rewrite Maps.PTree.gss in Hreturned.
      injection Hreturned as Hreturned_value. subst.
      eexists. split.
      + reflexivity.
      + right. split; assumption.
  Qed.

  Definition compact_binary_direct_helper_contract
      (helper : function) (descriptor : compact_binary_descriptor) : Prop :=
    helper = compact_binary_direct_function descriptor /\
    compact_binary_descriptor_well_formed descriptor /\
    forall input_represents output_represents e le m
      left_pointer right_pointer left right
      trace le' m' outcome,
      compact_payload left ->
      compact_payload right ->
      Maps.PTree.get (cbd_left descriptor) le = Some left_pointer ->
      Maps.PTree.get (cbd_right descriptor) le = Some right_pointer ->
      input_represents m left_pointer left ->
      input_represents m right_pointer right ->
      Maps.PTree.get (cbd_boxer descriptor) e = None ->
      @compact_decoder_atom_spec function_entry ge descriptor
        input_represents ->
      @compact_direct_boxer_atom_spec function_entry ge
        descriptor output_represents ->
      ClightBigstep.exec_stmt function_entry ge e le m
        (fn_body helper) trace le' m' outcome ->
      exists result,
        outcome = ClightBigstep.Out_return (Some (result, tulong)) /\
        (result = Values.Vnullptr \/
         (result <> Values.Vnullptr /\
          output_represents m' result
            (denote_compact_binary (cbd_operation descriptor) left right))).

  Theorem canonical_compact_binary_direct_helper_contract :
    forall descriptor,
      compact_binary_descriptor_well_formed descriptor ->
      compact_binary_direct_helper_contract
        (compact_binary_direct_function descriptor) descriptor.
  Proof.
    intros descriptor Hwell_formed.
    split; [reflexivity|]. split; [exact Hwell_formed|].
    intros input_represents output_represents e le m
      left_pointer right_pointer left right
      trace le' m' outcome Hleft_compact Hright_compact
      Hleft_lookup Hright_lookup Hleft_rep Hright_rep
      Hboxer_not_local Hdecoder Hboxer Hexec.
    eapply compact_binary_direct_body_observes_mathematical_operation; eauto.
  Qed.

  (** A concrete execution witness contains only CompCert execution evidence
      and the two shared runtime-atom specifications.  In particular, it does
      not contain a helper-specific arithmetic contract or a preselected
      abstract observation.  The initial memory is an index so that a caller
      can make the after-fallback generic run start in the actual final memory
      of the fast run. *)
  Record compact_binary_named_execution
      (helper : function) (descriptor : compact_binary_descriptor)
      (input_represents : compact_c_value_relation)
      (left right : Z) (initial_memory : Memory.Mem.mem) : Type := {
    cbne_environment : env;
    cbne_initial_temps : temp_env;
    cbne_left_pointer : Values.val;
    cbne_right_pointer : Values.val;
    cbne_trace : Events.trace;
    cbne_final_temps : temp_env;
    cbne_final_memory : Memory.Mem.mem;
    cbne_outcome : ClightBigstep.outcome;
    cbne_left_compact : compact_payload left;
    cbne_right_compact : compact_payload right;
    cbne_left_lookup :
      Maps.PTree.get (cbd_left descriptor) cbne_initial_temps =
        Some cbne_left_pointer;
    cbne_right_lookup :
      Maps.PTree.get (cbd_right descriptor) cbne_initial_temps =
        Some cbne_right_pointer;
    cbne_left_represents :
      input_represents initial_memory cbne_left_pointer left;
    cbne_right_represents :
      input_represents initial_memory cbne_right_pointer right;
    cbne_boxer_not_local :
      Maps.PTree.get (cbd_boxer descriptor) cbne_environment = None;
    cbne_exec :
      ClightBigstep.exec_stmt function_entry ge cbne_environment
        cbne_initial_temps initial_memory (fn_body helper) cbne_trace
        cbne_final_temps cbne_final_memory cbne_outcome;
  }.

  Arguments cbne_environment {_ _ _ _ _ _} _.
  Arguments cbne_initial_temps {_ _ _ _ _ _} _.
  Arguments cbne_left_pointer {_ _ _ _ _ _} _.
  Arguments cbne_right_pointer {_ _ _ _ _ _} _.
  Arguments cbne_trace {_ _ _ _ _ _} _.
  Arguments cbne_final_temps {_ _ _ _ _ _} _.
  Arguments cbne_final_memory {_ _ _ _ _ _} _.
  Arguments cbne_outcome {_ _ _ _ _ _} _.
  Arguments cbne_left_compact {_ _ _ _ _ _} _.
  Arguments cbne_right_compact {_ _ _ _ _ _} _.
  Arguments cbne_left_lookup {_ _ _ _ _ _} _.
  Arguments cbne_right_lookup {_ _ _ _ _ _} _.
  Arguments cbne_left_represents {_ _ _ _ _ _} _.
  Arguments cbne_right_represents {_ _ _ _ _ _} _.
  Arguments cbne_boxer_not_local {_ _ _ _ _ _} _.
  Arguments cbne_exec {_ _ _ _ _ _} _.

  Record compact_binary_direct_execution
      (helper : function) (descriptor : compact_binary_descriptor)
      (input_represents : compact_c_value_relation)
      (left right : Z) (initial_memory : Memory.Mem.mem) : Type := {
    cbde_environment : env;
    cbde_initial_temps : temp_env;
    cbde_left_pointer : Values.val;
    cbde_right_pointer : Values.val;
    cbde_trace : Events.trace;
    cbde_final_temps : temp_env;
    cbde_final_memory : Memory.Mem.mem;
    cbde_outcome : ClightBigstep.outcome;
    cbde_left_compact : compact_payload left;
    cbde_right_compact : compact_payload right;
    cbde_left_lookup :
      Maps.PTree.get (cbd_left descriptor) cbde_initial_temps =
        Some cbde_left_pointer;
    cbde_right_lookup :
      Maps.PTree.get (cbd_right descriptor) cbde_initial_temps =
        Some cbde_right_pointer;
    cbde_left_represents :
      input_represents initial_memory cbde_left_pointer left;
    cbde_right_represents :
      input_represents initial_memory cbde_right_pointer right;
    cbde_boxer_not_local :
      Maps.PTree.get (cbd_boxer descriptor) cbde_environment = None;
    cbde_exec :
      ClightBigstep.exec_stmt function_entry ge cbde_environment
        cbde_initial_temps initial_memory (fn_body helper) cbde_trace
        cbde_final_temps cbde_final_memory cbde_outcome;
  }.

  Arguments cbde_environment {_ _ _ _ _ _} _.
  Arguments cbde_initial_temps {_ _ _ _ _ _} _.
  Arguments cbde_left_pointer {_ _ _ _ _ _} _.
  Arguments cbde_right_pointer {_ _ _ _ _ _} _.
  Arguments cbde_trace {_ _ _ _ _ _} _.
  Arguments cbde_final_temps {_ _ _ _ _ _} _.
  Arguments cbde_final_memory {_ _ _ _ _ _} _.
  Arguments cbde_outcome {_ _ _ _ _ _} _.
  Arguments cbde_left_compact {_ _ _ _ _ _} _.
  Arguments cbde_right_compact {_ _ _ _ _ _} _.
  Arguments cbde_left_lookup {_ _ _ _ _ _} _.
  Arguments cbde_right_lookup {_ _ _ _ _ _} _.
  Arguments cbde_left_represents {_ _ _ _ _ _} _.
  Arguments cbde_right_represents {_ _ _ _ _ _} _.
  Arguments cbde_boxer_not_local {_ _ _ _ _ _} _.
  Arguments cbde_exec {_ _ _ _ _ _} _.

  (** Compose the kernel-checked Clight helper body with the concrete return
      projection.  There is no helper-specific denotation and no abstract
      boxer model in this step: the result is NULL or is decoded by the same
      compiled CPython value reader used for the inputs. *)
  Theorem compact_named_execution_builds_observed_contract :
    forall helper descriptor input_represents output_represents
      left right initial_memory
      (execution : compact_binary_named_execution helper descriptor
        input_represents left right initial_memory),
      compact_binary_helper_contract helper descriptor ->
      @compact_decoder_atom_spec function_entry ge descriptor
        input_represents ->
      @compact_boxer_atom_spec function_entry ge descriptor
        output_represents ->
      exists result,
        cbne_outcome execution =
          ClightBigstep.Out_return (Some (result, tulong)) /\
        compact_binary_return_observes output_represents
          (cbne_final_memory execution) result
          (denote_compact_binary (cbd_operation descriptor) left right)
          (compact_result_observation result
            (denote_compact_binary
              (cbd_operation descriptor) left right)) /\
        compact_binary_contract (cbd_operation descriptor) left right
          (compact_result_observation result
            (denote_compact_binary
              (cbd_operation descriptor) left right)).
  Proof.
    intros helper descriptor input_represents output_represents
      left right initial_memory execution Hhelper Hdecoder Hboxer.
    destruct Hhelper as [_ [_ Hbody]].
    destruct (Hbody input_represents output_represents
      (cbne_environment execution) (cbne_initial_temps execution)
      initial_memory (cbne_left_pointer execution)
      (cbne_right_pointer execution) left right
      (cbne_trace execution) (cbne_final_temps execution)
      (cbne_final_memory execution) (cbne_outcome execution)
      (cbne_left_compact execution) (cbne_right_compact execution)
      (cbne_left_lookup execution) (cbne_right_lookup execution)
      (cbne_left_represents execution) (cbne_right_represents execution)
      (cbne_boxer_not_local execution) Hdecoder Hboxer
      (cbne_exec execution)) as (result & Houtcome & Hresult).
    exists result. split; [exact Houtcome|]. split.
    - apply compact_binary_result_observes_concrete_projection.
      exact Hresult.
    - apply compact_result_observation_builds_contract with
        (represents := output_represents)
        (memory := cbne_final_memory execution).
      exact Hresult.
  Qed.

  Theorem compact_direct_execution_builds_observed_contract :
    forall helper descriptor input_represents output_represents
      left right initial_memory
      (execution : compact_binary_direct_execution helper descriptor
        input_represents left right initial_memory),
      compact_binary_direct_helper_contract helper descriptor ->
      @compact_decoder_atom_spec function_entry ge descriptor
        input_represents ->
      @compact_direct_boxer_atom_spec function_entry ge
        descriptor output_represents ->
      exists result,
        cbde_outcome execution =
          ClightBigstep.Out_return (Some (result, tulong)) /\
        compact_binary_return_observes output_represents
          (cbde_final_memory execution) result
          (denote_compact_binary (cbd_operation descriptor) left right)
          (compact_result_observation result
            (denote_compact_binary
              (cbd_operation descriptor) left right)) /\
        compact_binary_contract (cbd_operation descriptor) left right
          (compact_result_observation result
            (denote_compact_binary
              (cbd_operation descriptor) left right)).
  Proof.
    intros helper descriptor input_represents output_represents
      left right initial_memory execution Hhelper Hdecoder Hboxer.
    destruct Hhelper as [_ [_ Hbody]].
    destruct (Hbody input_represents output_represents
      (cbde_environment execution) (cbde_initial_temps execution)
      initial_memory (cbde_left_pointer execution)
      (cbde_right_pointer execution) left right
      (cbde_trace execution) (cbde_final_temps execution)
      (cbde_final_memory execution) (cbde_outcome execution)
      (cbde_left_compact execution) (cbde_right_compact execution)
      (cbde_left_lookup execution) (cbde_right_lookup execution)
      (cbde_left_represents execution) (cbde_right_represents execution)
      (cbde_boxer_not_local execution) Hdecoder Hboxer
      (cbde_exec execution)) as (result & Houtcome & Hresult).
    exists result. split; [exact Houtcome|]. split.
    - apply compact_binary_result_observes_concrete_projection.
      exact Hresult.
    - apply compact_result_observation_builds_contract with
        (represents := output_represents)
        (memory := cbde_final_memory execution).
      exact Hresult.
  Qed.
End ClightObservationBridge.

Arguments cbne_environment {_ _ _ _ _ _ _ _} _.
Arguments cbne_initial_temps {_ _ _ _ _ _ _ _} _.
Arguments cbne_left_pointer {_ _ _ _ _ _ _ _} _.
Arguments cbne_right_pointer {_ _ _ _ _ _ _ _} _.
Arguments cbne_trace {_ _ _ _ _ _ _ _} _.
Arguments cbne_final_temps {_ _ _ _ _ _ _ _} _.
Arguments cbne_final_memory {_ _ _ _ _ _ _ _} _.
Arguments cbne_outcome {_ _ _ _ _ _ _ _} _.
Arguments cbne_left_compact {_ _ _ _ _ _ _ _} _.
Arguments cbne_right_compact {_ _ _ _ _ _ _ _} _.
Arguments cbne_left_lookup {_ _ _ _ _ _ _ _} _.
Arguments cbne_right_lookup {_ _ _ _ _ _ _ _} _.
Arguments cbne_left_represents {_ _ _ _ _ _ _ _} _.
Arguments cbne_right_represents {_ _ _ _ _ _ _ _} _.
Arguments cbne_boxer_not_local {_ _ _ _ _ _ _ _} _.
Arguments cbne_exec {_ _ _ _ _ _ _ _} _.
Arguments cbde_environment {_ _ _ _ _ _ _ _} _.
Arguments cbde_initial_temps {_ _ _ _ _ _ _ _} _.
Arguments cbde_left_pointer {_ _ _ _ _ _ _ _} _.
Arguments cbde_right_pointer {_ _ _ _ _ _ _ _} _.
Arguments cbde_trace {_ _ _ _ _ _ _ _} _.
Arguments cbde_final_temps {_ _ _ _ _ _ _ _} _.
Arguments cbde_final_memory {_ _ _ _ _ _ _ _} _.
Arguments cbde_outcome {_ _ _ _ _ _ _ _} _.
Arguments cbde_left_compact {_ _ _ _ _ _ _ _} _.
Arguments cbde_right_compact {_ _ _ _ _ _ _ _} _.
Arguments cbde_left_lookup {_ _ _ _ _ _ _ _} _.
Arguments cbde_right_lookup {_ _ _ _ _ _ _ _} _.
Arguments cbde_left_represents {_ _ _ _ _ _ _ _} _.
Arguments cbde_right_represents {_ _ _ _ _ _ _ _} _.
Arguments cbde_boxer_not_local {_ _ _ _ _ _ _ _} _.
Arguments cbde_exec {_ _ _ _ _ _ _ _} _.

(** A generated specialization consumes one value of this type.  Unlike a
    loose collection of theorem names, the value packages the two concrete
    Clight functions, their result-or-NULL observation contracts, and their
    operation agreement.  The abstract CRIS helper projects its operation
    from this checked package. *)
Inductive compact_binary_clight_contract
    (function_entry :
      genv -> function -> list Values.val -> Memory.Mem.mem ->
      env -> temp_env -> Memory.Mem.mem -> Prop)
    (ge : genv) (helper : function)
    (descriptor : compact_binary_descriptor) : Prop :=
| CBCCNamed :
    compact_binary_helper_contract function_entry ge helper descriptor ->
    compact_binary_clight_contract
      function_entry ge helper descriptor
| CBCCDirect :
    compact_binary_direct_helper_contract
      function_entry ge helper descriptor ->
    compact_binary_clight_contract
      function_entry ge helper descriptor.

Record checked_compact_binary_pair : Type := {
  ccbp_fast_descriptor : compact_binary_descriptor;
  ccbp_generic_descriptor : compact_binary_descriptor;
  ccbp_fast_function : function;
  ccbp_generic_function : function;
  ccbp_fast_contract :
    forall function_entry ge,
      compact_binary_clight_contract function_entry ge
        ccbp_fast_function ccbp_fast_descriptor;
  ccbp_generic_contract :
    forall function_entry ge,
      compact_binary_clight_contract function_entry ge
        ccbp_generic_function ccbp_generic_descriptor;
  ccbp_operation_agreement :
    forall left right,
      denote_compact_binary (cbd_operation ccbp_fast_descriptor)
        left right =
      denote_compact_binary (cbd_operation ccbp_generic_descriptor)
        left right;
}.

Print Assumptions same_visible_observation_agrees.
Print Assumptions compact_decoder_body_preserves_memory.
Print Assumptions compact_decoder_observation_relation_establishes_atom_spec.
Print Assumptions compact_medium_tag_digit_store_load_roundtrip.
Print Assumptions compact_medium_encoding_roundtrip.
Print Assumptions compact_medium_classifier_machine_spec.
Print Assumptions compact_medium_classifier_body_result.
Print Assumptions compact_medium_classifier_internal_result_from_clight.
Print Assumptions compact_small_provider_internal_result_from_clight.
Print Assumptions compact_internal_unary_provider_result_spec_lifts_to_atom.
Print Assumptions compact_internal_medium_classifier_result_spec_lifts_to_atom.
Print Assumptions compact_medium_actual_store_load_roundtrip.
Print Assumptions compact_medium_writer_body_result_from_clight.
Print Assumptions compact_medium_writer_internal_result_from_clight.
Print Assumptions compact_internal_medium_writer_result_spec_lifts_to_guarded_atom.
Print Assumptions compact_internal_guarded_boxer_result_spec_lifts_to_unary_atom.
Print Assumptions compact_pointer_projection_atom_spec_from_clight.
Print Assumptions compact_stackref_observation_normalization.
Print Assumptions compact_transient_allocation_failure_counterexample.
Print Assumptions compact_binary_three_run_dispatch_agreement.
Print Assumptions compact_binary_resource_abstracted_dispatch_contract.
Print Assumptions compact_binary_result_observes_concrete_projection.
Print Assumptions compact_result_observation_builds_contract.
Print Assumptions compact_internal_boxer_result_spec_lifts_to_call.
Print Assumptions compact_internal_boxer_result_spec_lifts_to_direct_call.
Print Assumptions compact_named_execution_builds_observed_contract.
Print Assumptions compact_direct_execution_builds_observed_contract.
Print Assumptions compact_binary_body_observes_mathematical_operation.
Print Assumptions canonical_compact_binary_helper_contract.
Print Assumptions canonical_compact_binary_direct_helper_contract.
