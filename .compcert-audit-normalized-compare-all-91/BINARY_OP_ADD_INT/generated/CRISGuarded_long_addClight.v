From Coq Require Import String List ZArith.
From compcert Require Import Coqlib Integers Floats AST Ctypes Cop Clight Clightdefs.
Import Clightdefs.ClightNotations.
Local Open Scope Z_scope.
Local Open Scope string_scope.
Local Open Scope clight_scope.

Module Info.
  Definition version := "3.17".
  Definition build_number := "".
  Definition build_tag := "".
  Definition build_branch := "".
  Definition arch := "x86".
  Definition model := "64".
  Definition abi := "standard".
  Definition bitsize := 64.
  Definition big_endian := false.
  Definition source_file := "CRISGuarded_long_addClight.c".
  Definition normalized := true.
End Info.

Definition __CRISGuarded_long_add : ident := $"_CRISGuarded_long_add".
Definition __CRIS_freelist_pop_ints : ident := $"_CRIS_freelist_pop_ints".
Definition __CRIS_get_small_int : ident := $"_CRIS_get_small_int".
Definition __CRIS_is_medium_int : ident := $"_CRIS_is_medium_int".
Definition __CRIS_is_small_int : ident := $"_CRIS_is_small_int".
Definition __CRIS_long_alloc_two_digits : ident := $"_CRIS_long_alloc_two_digits".
Definition __CRIS_long_from_large : ident := $"_CRIS_long_from_large".
Definition __CRIS_long_from_medium : ident := $"_CRIS_long_from_medium".
Definition __CRIS_no_memory : ident := $"_CRIS_no_memory".
Definition __CRIS_object_init_long : ident := $"_CRIS_object_init_long".
Definition __CRIS_object_malloc : ident := $"_CRIS_object_malloc".
Definition __CRIS_observe_stwodigits : ident := $"_CRIS_observe_stwodigits".
Definition __CRIS_release_compact_value : ident := $"_CRIS_release_compact_value".
Definition __CRIS_small_ints : ident := $"_CRIS_small_ints".
Definition __CRIS_write_large : ident := $"_CRIS_write_large".
Definition __CRIS_write_medium : ident := $"_CRIS_write_medium".
Definition __PyLongValue : ident := $"_PyLongValue".
Definition __PyLong_FromSTwoDigits : ident := $"_PyLong_FromSTwoDigits".
Definition ___builtin_ais_annot : ident := $"__builtin_ais_annot".
Definition ___builtin_annot : ident := $"__builtin_annot".
Definition ___builtin_annot_intval : ident := $"__builtin_annot_intval".
Definition ___builtin_bswap : ident := $"__builtin_bswap".
Definition ___builtin_bswap16 : ident := $"__builtin_bswap16".
Definition ___builtin_bswap32 : ident := $"__builtin_bswap32".
Definition ___builtin_bswap64 : ident := $"__builtin_bswap64".
Definition ___builtin_clz : ident := $"__builtin_clz".
Definition ___builtin_clzl : ident := $"__builtin_clzl".
Definition ___builtin_clzll : ident := $"__builtin_clzll".
Definition ___builtin_ctz : ident := $"__builtin_ctz".
Definition ___builtin_ctzl : ident := $"__builtin_ctzl".
Definition ___builtin_ctzll : ident := $"__builtin_ctzll".
Definition ___builtin_debug : ident := $"__builtin_debug".
Definition ___builtin_expect : ident := $"__builtin_expect".
Definition ___builtin_fabs : ident := $"__builtin_fabs".
Definition ___builtin_fabsf : ident := $"__builtin_fabsf".
Definition ___builtin_fmadd : ident := $"__builtin_fmadd".
Definition ___builtin_fmax : ident := $"__builtin_fmax".
Definition ___builtin_fmin : ident := $"__builtin_fmin".
Definition ___builtin_fmsub : ident := $"__builtin_fmsub".
Definition ___builtin_fnmadd : ident := $"__builtin_fnmadd".
Definition ___builtin_fnmsub : ident := $"__builtin_fnmsub".
Definition ___builtin_fsqrt : ident := $"__builtin_fsqrt".
Definition ___builtin_membar : ident := $"__builtin_membar".
Definition ___builtin_memcpy_aligned : ident := $"__builtin_memcpy_aligned".
Definition ___builtin_read16_reversed : ident := $"__builtin_read16_reversed".
Definition ___builtin_read32_reversed : ident := $"__builtin_read32_reversed".
Definition ___builtin_sel : ident := $"__builtin_sel".
Definition ___builtin_sqrt : ident := $"__builtin_sqrt".
Definition ___builtin_unreachable : ident := $"__builtin_unreachable".
Definition ___builtin_va_arg : ident := $"__builtin_va_arg".
Definition ___builtin_va_copy : ident := $"__builtin_va_copy".
Definition ___builtin_va_end : ident := $"__builtin_va_end".
Definition ___builtin_va_start : ident := $"__builtin_va_start".
Definition ___builtin_write16_reversed : ident := $"__builtin_write16_reversed".
Definition ___builtin_write32_reversed : ident := $"__builtin_write32_reversed".
Definition ___compcert_i64_dtos : ident := $"__compcert_i64_dtos".
Definition ___compcert_i64_dtou : ident := $"__compcert_i64_dtou".
Definition ___compcert_i64_sar : ident := $"__compcert_i64_sar".
Definition ___compcert_i64_sdiv : ident := $"__compcert_i64_sdiv".
Definition ___compcert_i64_shl : ident := $"__compcert_i64_shl".
Definition ___compcert_i64_shr : ident := $"__compcert_i64_shr".
Definition ___compcert_i64_smod : ident := $"__compcert_i64_smod".
Definition ___compcert_i64_smulh : ident := $"__compcert_i64_smulh".
Definition ___compcert_i64_stod : ident := $"__compcert_i64_stod".
Definition ___compcert_i64_stof : ident := $"__compcert_i64_stof".
Definition ___compcert_i64_udiv : ident := $"__compcert_i64_udiv".
Definition ___compcert_i64_umod : ident := $"__compcert_i64_umod".
Definition ___compcert_i64_umulh : ident := $"__compcert_i64_umulh".
Definition ___compcert_i64_utod : ident := $"__compcert_i64_utod".
Definition ___compcert_i64_utof : ident := $"__compcert_i64_utof".
Definition ___compcert_va_composite : ident := $"__compcert_va_composite".
Definition ___compcert_va_float64 : ident := $"__compcert_va_float64".
Definition ___compcert_va_int32 : ident := $"__compcert_va_int32".
Definition ___compcert_va_int64 : ident := $"__compcert_va_int64".
Definition __longobject : ident := $"_longobject".
Definition __object : ident := $"_object".
Definition _a : ident := $"a".
Definition _b : ident := $"b".
Definition _long_value : ident := $"long_value".
Definition _lv_tag : ident := $"lv_tag".
Definition _magnitude : ident := $"magnitude".
Definition _main : ident := $"main".
Definition _ob_base : ident := $"ob_base".
Definition _ob_digit : ident := $"ob_digit".
Definition _ob_refcnt_full : ident := $"ob_refcnt_full".
Definition _ob_type : ident := $"ob_type".
Definition _op : ident := $"op".
Definition _payload : ident := $"payload".
Definition _sign : ident := $"sign".
Definition _tag : ident := $"tag".
Definition _value : ident := $"value".
Definition _value_plus_mask : ident := $"value_plus_mask".
Definition _z : ident := $"z".
Definition _t'1 : ident := 128%positive.
Definition _t'2 : ident := 129%positive.
Definition _t'3 : ident := 130%positive.
Definition _t'4 : ident := 131%positive.
Definition _t'5 : ident := 132%positive.

Definition f__CRIS_release_compact_value := {|
  fn_return := tlong;
  fn_callconv := cc_default;
  fn_params := ((_op, (tptr (Tstruct __longobject noattr))) :: nil);
  fn_vars := nil;
  fn_temps := ((_sign, tlong) :: (_t'2, tulong) :: (_t'1, tuint) :: nil);
  fn_body :=
(Ssequence
  (Ssequence
    (Sset _t'2
      (Efield
        (Efield
          (Ederef (Etempvar _op (tptr (Tstruct __longobject noattr)))
            (Tstruct __longobject noattr)) _long_value
          (Tstruct __PyLongValue noattr)) _lv_tag tulong))
    (Sset _sign
      (Ebinop Osub (Econst_int (Int.repr 1) tint)
        (Ebinop Oand (Etempvar _t'2 tulong)
          (Econst_long (Int64.repr 3) tulong) tulong) tulong)))
  (Ssequence
    (Sset _t'1
      (Ederef
        (Ebinop Oadd
          (Efield
            (Efield
              (Ederef (Etempvar _op (tptr (Tstruct __longobject noattr)))
                (Tstruct __longobject noattr)) _long_value
              (Tstruct __PyLongValue noattr)) _ob_digit (tarray tuint 1))
          (Econst_int (Int.repr 0) tint) (tptr tuint)) tuint))
    (Sreturn (Some (Ebinop Omul (Etempvar _sign tlong)
                     (Ecast (Etempvar _t'1 tuint) tlong) tlong)))))
|}.

Definition f__CRIS_observe_stwodigits := {|
  fn_return := tlong;
  fn_callconv := cc_default;
  fn_params := ((_op, (tptr (Tstruct __longobject noattr))) :: nil);
  fn_vars := nil;
  fn_temps := ((_tag, tulong) :: (_sign, tlong) :: (_magnitude, tulong) ::
               (_t'2, tuint) :: (_t'1, tuint) :: nil);
  fn_body :=
(Ssequence
  (Sset _tag
    (Efield
      (Efield
        (Ederef (Etempvar _op (tptr (Tstruct __longobject noattr)))
          (Tstruct __longobject noattr)) _long_value
        (Tstruct __PyLongValue noattr)) _lv_tag tulong))
  (Ssequence
    (Sset _sign
      (Ebinop Osub (Econst_int (Int.repr 1) tint)
        (Ebinop Oand (Etempvar _tag tulong)
          (Econst_long (Int64.repr 3) tulong) tulong) tulong))
    (Ssequence
      (Ssequence
        (Sset _t'2
          (Ederef
            (Ebinop Oadd
              (Efield
                (Efield
                  (Ederef (Etempvar _op (tptr (Tstruct __longobject noattr)))
                    (Tstruct __longobject noattr)) _long_value
                  (Tstruct __PyLongValue noattr)) _ob_digit (tarray tuint 1))
              (Econst_int (Int.repr 0) tint) (tptr tuint)) tuint))
        (Sset _magnitude (Ecast (Etempvar _t'2 tuint) tulong)))
      (Ssequence
        (Sifthenelse (Ebinop Ogt
                       (Ebinop Oshr (Etempvar _tag tulong)
                         (Econst_int (Int.repr 3) tint) tulong)
                       (Econst_int (Int.repr 1) tint) tint)
          (Ssequence
            (Sset _t'1
              (Ederef
                (Ebinop Oadd
                  (Efield
                    (Efield
                      (Ederef
                        (Etempvar _op (tptr (Tstruct __longobject noattr)))
                        (Tstruct __longobject noattr)) _long_value
                      (Tstruct __PyLongValue noattr)) _ob_digit
                    (tarray tuint 1)) (Econst_int (Int.repr 1) tint)
                  (tptr tuint)) tuint))
            (Sset _magnitude
              (Ebinop Oadd (Etempvar _magnitude tulong)
                (Ebinop Oshl (Ecast (Etempvar _t'1 tuint) tulong)
                  (Econst_long (Int64.repr 30) tulong) tulong) tulong)))
          Sskip)
        (Sreturn (Some (Ebinop Omul (Etempvar _sign tlong)
                         (Ecast (Etempvar _magnitude tulong) tlong) tlong)))))))
|}.

Definition f__CRISGuarded_long_add := {|
  fn_return := tulong;
  fn_callconv := cc_default;
  fn_params := ((_a, (tptr (Tstruct __longobject noattr))) ::
                (_b, (tptr (Tstruct __longobject noattr))) :: nil);
  fn_vars := nil;
  fn_temps := ((_z, tlong) :: (_t'3, tulong) :: (_t'2, tlong) ::
               (_t'1, tlong) :: nil);
  fn_body :=
(Ssequence
  (Ssequence
    (Ssequence
      (Scall (Some _t'1)
        (Evar __CRIS_release_compact_value (Tfunction
                                             ((tptr (Tstruct __longobject noattr)) ::
                                              nil) tlong cc_default))
        ((Etempvar _a (tptr (Tstruct __longobject noattr))) :: nil))
      (Scall (Some _t'2)
        (Evar __CRIS_release_compact_value (Tfunction
                                             ((tptr (Tstruct __longobject noattr)) ::
                                              nil) tlong cc_default))
        ((Etempvar _b (tptr (Tstruct __longobject noattr))) :: nil)))
    (Sset _z (Ebinop Oadd (Etempvar _t'1 tlong) (Etempvar _t'2 tlong) tlong)))
  (Ssequence
    (Scall (Some _t'3)
      (Evar __PyLong_FromSTwoDigits (Tfunction (tlong :: nil) tulong
                                      cc_default))
      ((Etempvar _z tlong) :: nil))
    (Sreturn (Some (Etempvar _t'3 tulong)))))
|}.

Definition v__CRIS_small_ints := {|
  gvar_info := (tarray (Tstruct __longobject noattr) 1030);
  gvar_init := (Init_space 32960 :: nil);
  gvar_readonly := false;
  gvar_volatile := false
|}.

Definition f__CRIS_get_small_int := {|
  fn_return := (tptr (Tstruct __longobject noattr));
  fn_callconv := cc_default;
  fn_params := ((_value, tlong) :: nil);
  fn_vars := nil;
  fn_temps := nil;
  fn_body :=
(Sreturn (Some (Ebinop Oadd
                 (Evar __CRIS_small_ints (tarray (Tstruct __longobject noattr) 1030))
                 (Ebinop Oadd (Econst_int (Int.repr 5) tint)
                   (Etempvar _value tlong) tlong)
                 (tptr (Tstruct __longobject noattr)))))
|}.

Definition f__CRIS_is_small_int := {|
  fn_return := tint;
  fn_callconv := cc_default;
  fn_params := ((_value, tlong) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'1, tint) :: nil);
  fn_body :=
(Ssequence
  (Sifthenelse (Ebinop Ole (Eunop Oneg (Econst_int (Int.repr 5) tint) tint)
                 (Etempvar _value tlong) tint)
    (Sset _t'1
      (Ecast
        (Ebinop Olt (Etempvar _value tlong) (Econst_int (Int.repr 1025) tint)
          tint) tbool))
    (Sset _t'1 (Econst_int (Int.repr 0) tint)))
  (Sreturn (Some (Etempvar _t'1 tint))))
|}.

Definition f__CRIS_is_medium_int := {|
  fn_return := tint;
  fn_callconv := cc_default;
  fn_params := ((_value, tlong) :: nil);
  fn_vars := nil;
  fn_temps := ((_value_plus_mask, tulong) :: nil);
  fn_body :=
(Ssequence
  (Sset _value_plus_mask
    (Ebinop Oadd (Ecast (Etempvar _value tlong) tulong)
      (Econst_long (Int64.repr 1073741823) tulong) tulong))
  (Sreturn (Some (Ebinop Olt (Etempvar _value_plus_mask tulong)
                   (Econst_long (Int64.repr 2147483647) tulong) tint))))
|}.

Definition f__CRIS_write_medium := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_value, (tptr (Tstruct __longobject noattr))) ::
                (_payload, tlong) :: nil);
  fn_vars := nil;
  fn_temps := ((_sign, tint) :: (_t'2, tuint) :: (_t'1, tint) :: nil);
  fn_body :=
(Ssequence
  (Ssequence
    (Sifthenelse (Ebinop Olt (Etempvar _payload tlong)
                   (Econst_int (Int.repr 0) tint) tint)
      (Sset _t'1
        (Ecast (Eunop Oneg (Econst_int (Int.repr 1) tint) tint) tint))
      (Sset _t'1 (Ecast (Econst_int (Int.repr 1) tint) tint)))
    (Sset _sign (Etempvar _t'1 tint)))
  (Ssequence
    (Sassign
      (Efield
        (Efield
          (Ederef (Etempvar _value (tptr (Tstruct __longobject noattr)))
            (Tstruct __longobject noattr)) _long_value
          (Tstruct __PyLongValue noattr)) _lv_tag tulong)
      (Ebinop Oor
        (Ecast
          (Ebinop Osub (Econst_int (Int.repr 1) tint) (Etempvar _sign tint)
            tint) tulong)
        (Ebinop Oshl (Econst_long (Int64.repr 1) tulong)
          (Econst_int (Int.repr 3) tint) tulong) tulong))
    (Ssequence
      (Sifthenelse (Ebinop Olt (Etempvar _payload tlong)
                     (Econst_int (Int.repr 0) tint) tint)
        (Sset _t'2
          (Ecast (Ecast (Eunop Oneg (Etempvar _payload tlong) tlong) tuint)
            tuint))
        (Sset _t'2 (Ecast (Ecast (Etempvar _payload tlong) tuint) tuint)))
      (Sassign
        (Ederef
          (Ebinop Oadd
            (Efield
              (Efield
                (Ederef
                  (Etempvar _value (tptr (Tstruct __longobject noattr)))
                  (Tstruct __longobject noattr)) _long_value
                (Tstruct __PyLongValue noattr)) _ob_digit (tarray tuint 1))
            (Econst_int (Int.repr 0) tint) (tptr tuint)) tuint)
        (Etempvar _t'2 tuint)))))
|}.

Definition f__CRIS_write_large := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_value, (tptr (Tstruct __longobject noattr))) ::
                (_payload, tlong) :: nil);
  fn_vars := nil;
  fn_temps := ((_magnitude, tulong) :: (_t'2, tulong) :: (_t'1, tulong) ::
               nil);
  fn_body :=
(Ssequence
  (Ssequence
    (Sifthenelse (Ebinop Olt (Etempvar _payload tlong)
                   (Econst_int (Int.repr 0) tint) tint)
      (Sset _t'1
        (Ecast (Ecast (Eunop Oneg (Etempvar _payload tlong) tlong) tulong)
          tulong))
      (Sset _t'1 (Ecast (Ecast (Etempvar _payload tlong) tulong) tulong)))
    (Sset _magnitude (Etempvar _t'1 tulong)))
  (Ssequence
    (Ssequence
      (Sifthenelse (Ebinop Olt (Etempvar _payload tlong)
                     (Econst_int (Int.repr 0) tint) tint)
        (Sset _t'2 (Ecast (Econst_long (Int64.repr 18) tulong) tulong))
        (Sset _t'2 (Ecast (Econst_long (Int64.repr 16) tulong) tulong)))
      (Sassign
        (Efield
          (Efield
            (Ederef (Etempvar _value (tptr (Tstruct __longobject noattr)))
              (Tstruct __longobject noattr)) _long_value
            (Tstruct __PyLongValue noattr)) _lv_tag tulong)
        (Etempvar _t'2 tulong)))
    (Ssequence
      (Sassign
        (Ederef
          (Ebinop Oadd
            (Efield
              (Efield
                (Ederef
                  (Etempvar _value (tptr (Tstruct __longobject noattr)))
                  (Tstruct __longobject noattr)) _long_value
                (Tstruct __PyLongValue noattr)) _ob_digit (tarray tuint 1))
            (Econst_int (Int.repr 0) tint) (tptr tuint)) tuint)
        (Ecast
          (Ebinop Oand (Etempvar _magnitude tulong)
            (Econst_long (Int64.repr 1073741823) tulong) tulong) tuint))
      (Sassign
        (Ederef
          (Ebinop Oadd
            (Efield
              (Efield
                (Ederef
                  (Etempvar _value (tptr (Tstruct __longobject noattr)))
                  (Tstruct __longobject noattr)) _long_value
                (Tstruct __PyLongValue noattr)) _ob_digit (tarray tuint 1))
            (Econst_int (Int.repr 1) tint) (tptr tuint)) tuint)
        (Ecast
          (Ebinop Oshr (Etempvar _magnitude tulong)
            (Econst_long (Int64.repr 30) tulong) tulong) tuint)))))
|}.

Definition f__CRIS_long_from_medium := {|
  fn_return := (tptr (Tstruct __longobject noattr));
  fn_callconv := cc_default;
  fn_params := ((_payload, tlong) :: nil);
  fn_vars := nil;
  fn_temps := ((_value, (tptr (Tstruct __longobject noattr))) ::
               (_t'2, (tptr (Tstruct __longobject noattr))) ::
               (_t'1, (tptr (Tstruct __longobject noattr))) :: nil);
  fn_body :=
(Ssequence
  (Ssequence
    (Scall (Some _t'1)
      (Evar __CRIS_freelist_pop_ints (Tfunction nil
                                       (tptr (Tstruct __longobject noattr))
                                       cc_default)) nil)
    (Sset _value (Etempvar _t'1 (tptr (Tstruct __longobject noattr)))))
  (Ssequence
    (Sifthenelse (Ebinop Oeq
                   (Etempvar _value (tptr (Tstruct __longobject noattr)))
                   (Ecast (Econst_int (Int.repr 0) tint)
                     (tptr (Tstruct __longobject noattr))) tint)
      (Ssequence
        (Ssequence
          (Scall (Some _t'2)
            (Evar __CRIS_object_malloc (Tfunction (tulong :: nil)
                                         (tptr (Tstruct __longobject noattr))
                                         cc_default))
            ((Esizeof (Tstruct __longobject noattr) tulong) :: nil))
          (Sset _value (Etempvar _t'2 (tptr (Tstruct __longobject noattr)))))
        (Ssequence
          (Sifthenelse (Ebinop Oeq
                         (Etempvar _value (tptr (Tstruct __longobject noattr)))
                         (Ecast (Econst_int (Int.repr 0) tint)
                           (tptr (Tstruct __longobject noattr))) tint)
            (Ssequence
              (Scall None
                (Evar __CRIS_no_memory (Tfunction nil tvoid cc_default)) nil)
              (Sreturn (Some (Ecast (Econst_int (Int.repr 0) tint)
                               (tptr (Tstruct __longobject noattr))))))
            Sskip)
          (Scall None
            (Evar __CRIS_object_init_long (Tfunction
                                            ((tptr (Tstruct __longobject noattr)) ::
                                             nil) tvoid cc_default))
            ((Etempvar _value (tptr (Tstruct __longobject noattr))) :: nil))))
      Sskip)
    (Ssequence
      (Scall None
        (Evar __CRIS_write_medium (Tfunction
                                    ((tptr (Tstruct __longobject noattr)) ::
                                     tlong :: nil) tvoid cc_default))
        ((Etempvar _value (tptr (Tstruct __longobject noattr))) ::
         (Etempvar _payload tlong) :: nil))
      (Sreturn (Some (Etempvar _value (tptr (Tstruct __longobject noattr))))))))
|}.

Definition f__CRIS_long_from_large := {|
  fn_return := (tptr (Tstruct __longobject noattr));
  fn_callconv := cc_default;
  fn_params := ((_payload, tlong) :: nil);
  fn_vars := nil;
  fn_temps := ((_value, (tptr (Tstruct __longobject noattr))) ::
               (_t'1, (tptr (Tstruct __longobject noattr))) :: nil);
  fn_body :=
(Ssequence
  (Ssequence
    (Scall (Some _t'1)
      (Evar __CRIS_long_alloc_two_digits (Tfunction nil
                                           (tptr (Tstruct __longobject noattr))
                                           cc_default)) nil)
    (Sset _value (Etempvar _t'1 (tptr (Tstruct __longobject noattr)))))
  (Ssequence
    (Sifthenelse (Ebinop Oeq
                   (Etempvar _value (tptr (Tstruct __longobject noattr)))
                   (Ecast (Econst_int (Int.repr 0) tint)
                     (tptr (Tstruct __longobject noattr))) tint)
      (Sreturn (Some (Ecast (Econst_int (Int.repr 0) tint)
                       (tptr (Tstruct __longobject noattr)))))
      Sskip)
    (Ssequence
      (Scall None
        (Evar __CRIS_write_large (Tfunction
                                   ((tptr (Tstruct __longobject noattr)) ::
                                    tlong :: nil) tvoid cc_default))
        ((Etempvar _value (tptr (Tstruct __longobject noattr))) ::
         (Etempvar _payload tlong) :: nil))
      (Sreturn (Some (Etempvar _value (tptr (Tstruct __longobject noattr))))))))
|}.

Definition f__PyLong_FromSTwoDigits := {|
  fn_return := tulong;
  fn_callconv := cc_default;
  fn_params := ((_payload, tlong) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'5, (tptr (Tstruct __longobject noattr))) ::
               (_t'4, tint) ::
               (_t'3, (tptr (Tstruct __longobject noattr))) ::
               (_t'2, tint) ::
               (_t'1, (tptr (Tstruct __longobject noattr))) :: nil);
  fn_body :=
(Ssequence
  (Ssequence
    (Scall (Some _t'2)
      (Evar __CRIS_is_small_int (Tfunction (tlong :: nil) tint cc_default))
      ((Etempvar _payload tlong) :: nil))
    (Sifthenelse (Etempvar _t'2 tint)
      (Ssequence
        (Scall (Some _t'1)
          (Evar __CRIS_get_small_int (Tfunction (tlong :: nil)
                                       (tptr (Tstruct __longobject noattr))
                                       cc_default))
          ((Etempvar _payload tlong) :: nil))
        (Sreturn (Some (Ecast
                         (Etempvar _t'1 (tptr (Tstruct __longobject noattr)))
                         tulong))))
      Sskip))
  (Ssequence
    (Ssequence
      (Scall (Some _t'4)
        (Evar __CRIS_is_medium_int (Tfunction (tlong :: nil) tint cc_default))
        ((Etempvar _payload tlong) :: nil))
      (Sifthenelse (Etempvar _t'4 tint)
        (Ssequence
          (Scall (Some _t'3)
            (Evar __CRIS_long_from_medium (Tfunction (tlong :: nil)
                                            (tptr (Tstruct __longobject noattr))
                                            cc_default))
            ((Etempvar _payload tlong) :: nil))
          (Sreturn (Some (Ecast
                           (Etempvar _t'3 (tptr (Tstruct __longobject noattr)))
                           tulong))))
        Sskip))
    (Ssequence
      (Scall (Some _t'5)
        (Evar __CRIS_long_from_large (Tfunction (tlong :: nil)
                                       (tptr (Tstruct __longobject noattr))
                                       cc_default))
        ((Etempvar _payload tlong) :: nil))
      (Sreturn (Some (Ecast
                       (Etempvar _t'5 (tptr (Tstruct __longobject noattr)))
                       tulong))))))
|}.

Definition composites : list composite_definition :=
(Composite __PyLongValue Struct
   (Member_plain _lv_tag tulong :: Member_plain _ob_digit (tarray tuint 1) ::
    nil)
   noattr ::
 Composite __object Struct
   (Member_plain _ob_refcnt_full tlong ::
    Member_plain _ob_type (tptr tvoid) :: nil)
   noattr ::
 Composite __longobject Struct
   (Member_plain _ob_base (Tstruct __object noattr) ::
    Member_plain _long_value (Tstruct __PyLongValue noattr) :: nil)
   noattr :: nil).

Definition global_definitions : list (ident * globdef fundef type) :=
((___compcert_va_int32,
   Gfun(External (EF_runtime "__compcert_va_int32"
                   (mksignature (AST.Xptr :: nil) AST.Xint cc_default))
     ((tptr tvoid) :: nil) tuint cc_default)) ::
 (___compcert_va_int64,
   Gfun(External (EF_runtime "__compcert_va_int64"
                   (mksignature (AST.Xptr :: nil) AST.Xlong cc_default))
     ((tptr tvoid) :: nil) tulong cc_default)) ::
 (___compcert_va_float64,
   Gfun(External (EF_runtime "__compcert_va_float64"
                   (mksignature (AST.Xptr :: nil) AST.Xfloat cc_default))
     ((tptr tvoid) :: nil) tdouble cc_default)) ::
 (___compcert_va_composite,
   Gfun(External (EF_runtime "__compcert_va_composite"
                   (mksignature (AST.Xptr :: AST.Xlong :: nil) AST.Xptr
                     cc_default)) ((tptr tvoid) :: tulong :: nil)
     (tptr tvoid) cc_default)) ::
 (___compcert_i64_dtos,
   Gfun(External (EF_runtime "__compcert_i64_dtos"
                   (mksignature (AST.Xfloat :: nil) AST.Xlong cc_default))
     (tdouble :: nil) tlong cc_default)) ::
 (___compcert_i64_dtou,
   Gfun(External (EF_runtime "__compcert_i64_dtou"
                   (mksignature (AST.Xfloat :: nil) AST.Xlong cc_default))
     (tdouble :: nil) tulong cc_default)) ::
 (___compcert_i64_stod,
   Gfun(External (EF_runtime "__compcert_i64_stod"
                   (mksignature (AST.Xlong :: nil) AST.Xfloat cc_default))
     (tlong :: nil) tdouble cc_default)) ::
 (___compcert_i64_utod,
   Gfun(External (EF_runtime "__compcert_i64_utod"
                   (mksignature (AST.Xlong :: nil) AST.Xfloat cc_default))
     (tulong :: nil) tdouble cc_default)) ::
 (___compcert_i64_stof,
   Gfun(External (EF_runtime "__compcert_i64_stof"
                   (mksignature (AST.Xlong :: nil) AST.Xsingle cc_default))
     (tlong :: nil) tfloat cc_default)) ::
 (___compcert_i64_utof,
   Gfun(External (EF_runtime "__compcert_i64_utof"
                   (mksignature (AST.Xlong :: nil) AST.Xsingle cc_default))
     (tulong :: nil) tfloat cc_default)) ::
 (___compcert_i64_sdiv,
   Gfun(External (EF_runtime "__compcert_i64_sdiv"
                   (mksignature (AST.Xlong :: AST.Xlong :: nil) AST.Xlong
                     cc_default)) (tlong :: tlong :: nil) tlong cc_default)) ::
 (___compcert_i64_udiv,
   Gfun(External (EF_runtime "__compcert_i64_udiv"
                   (mksignature (AST.Xlong :: AST.Xlong :: nil) AST.Xlong
                     cc_default)) (tulong :: tulong :: nil) tulong
     cc_default)) ::
 (___compcert_i64_smod,
   Gfun(External (EF_runtime "__compcert_i64_smod"
                   (mksignature (AST.Xlong :: AST.Xlong :: nil) AST.Xlong
                     cc_default)) (tlong :: tlong :: nil) tlong cc_default)) ::
 (___compcert_i64_umod,
   Gfun(External (EF_runtime "__compcert_i64_umod"
                   (mksignature (AST.Xlong :: AST.Xlong :: nil) AST.Xlong
                     cc_default)) (tulong :: tulong :: nil) tulong
     cc_default)) ::
 (___compcert_i64_shl,
   Gfun(External (EF_runtime "__compcert_i64_shl"
                   (mksignature (AST.Xlong :: AST.Xint :: nil) AST.Xlong
                     cc_default)) (tlong :: tint :: nil) tlong cc_default)) ::
 (___compcert_i64_shr,
   Gfun(External (EF_runtime "__compcert_i64_shr"
                   (mksignature (AST.Xlong :: AST.Xint :: nil) AST.Xlong
                     cc_default)) (tulong :: tint :: nil) tulong cc_default)) ::
 (___compcert_i64_sar,
   Gfun(External (EF_runtime "__compcert_i64_sar"
                   (mksignature (AST.Xlong :: AST.Xint :: nil) AST.Xlong
                     cc_default)) (tlong :: tint :: nil) tlong cc_default)) ::
 (___compcert_i64_smulh,
   Gfun(External (EF_runtime "__compcert_i64_smulh"
                   (mksignature (AST.Xlong :: AST.Xlong :: nil) AST.Xlong
                     cc_default)) (tlong :: tlong :: nil) tlong cc_default)) ::
 (___compcert_i64_umulh,
   Gfun(External (EF_runtime "__compcert_i64_umulh"
                   (mksignature (AST.Xlong :: AST.Xlong :: nil) AST.Xlong
                     cc_default)) (tulong :: tulong :: nil) tulong
     cc_default)) ::
 (___builtin_ais_annot,
   Gfun(External (EF_builtin "__builtin_ais_annot"
                   (mksignature (AST.Xptr :: nil) AST.Xvoid
                     {|cc_vararg:=(Some 1); cc_unproto:=false; cc_structret:=false|}))
     ((tptr tschar) :: nil) tvoid
     {|cc_vararg:=(Some 1); cc_unproto:=false; cc_structret:=false|})) ::
 (___builtin_bswap64,
   Gfun(External (EF_builtin "__builtin_bswap64"
                   (mksignature (AST.Xlong :: nil) AST.Xlong cc_default))
     (tulong :: nil) tulong cc_default)) ::
 (___builtin_bswap,
   Gfun(External (EF_builtin "__builtin_bswap"
                   (mksignature (AST.Xint :: nil) AST.Xint cc_default))
     (tuint :: nil) tuint cc_default)) ::
 (___builtin_bswap32,
   Gfun(External (EF_builtin "__builtin_bswap32"
                   (mksignature (AST.Xint :: nil) AST.Xint cc_default))
     (tuint :: nil) tuint cc_default)) ::
 (___builtin_bswap16,
   Gfun(External (EF_builtin "__builtin_bswap16"
                   (mksignature (AST.Xint16unsigned :: nil)
                     AST.Xint16unsigned cc_default)) (tushort :: nil) tushort
     cc_default)) ::
 (___builtin_clz,
   Gfun(External (EF_builtin "__builtin_clz"
                   (mksignature (AST.Xint :: nil) AST.Xint cc_default))
     (tuint :: nil) tint cc_default)) ::
 (___builtin_clzl,
   Gfun(External (EF_builtin "__builtin_clzl"
                   (mksignature (AST.Xlong :: nil) AST.Xint cc_default))
     (tulong :: nil) tint cc_default)) ::
 (___builtin_clzll,
   Gfun(External (EF_builtin "__builtin_clzll"
                   (mksignature (AST.Xlong :: nil) AST.Xint cc_default))
     (tulong :: nil) tint cc_default)) ::
 (___builtin_ctz,
   Gfun(External (EF_builtin "__builtin_ctz"
                   (mksignature (AST.Xint :: nil) AST.Xint cc_default))
     (tuint :: nil) tint cc_default)) ::
 (___builtin_ctzl,
   Gfun(External (EF_builtin "__builtin_ctzl"
                   (mksignature (AST.Xlong :: nil) AST.Xint cc_default))
     (tulong :: nil) tint cc_default)) ::
 (___builtin_ctzll,
   Gfun(External (EF_builtin "__builtin_ctzll"
                   (mksignature (AST.Xlong :: nil) AST.Xint cc_default))
     (tulong :: nil) tint cc_default)) ::
 (___builtin_fabs,
   Gfun(External (EF_builtin "__builtin_fabs"
                   (mksignature (AST.Xfloat :: nil) AST.Xfloat cc_default))
     (tdouble :: nil) tdouble cc_default)) ::
 (___builtin_fabsf,
   Gfun(External (EF_builtin "__builtin_fabsf"
                   (mksignature (AST.Xsingle :: nil) AST.Xsingle cc_default))
     (tfloat :: nil) tfloat cc_default)) ::
 (___builtin_fsqrt,
   Gfun(External (EF_builtin "__builtin_fsqrt"
                   (mksignature (AST.Xfloat :: nil) AST.Xfloat cc_default))
     (tdouble :: nil) tdouble cc_default)) ::
 (___builtin_sqrt,
   Gfun(External (EF_builtin "__builtin_sqrt"
                   (mksignature (AST.Xfloat :: nil) AST.Xfloat cc_default))
     (tdouble :: nil) tdouble cc_default)) ::
 (___builtin_memcpy_aligned,
   Gfun(External (EF_builtin "__builtin_memcpy_aligned"
                   (mksignature
                     (AST.Xptr :: AST.Xptr :: AST.Xlong :: AST.Xlong :: nil)
                     AST.Xvoid cc_default))
     ((tptr tvoid) :: (tptr tvoid) :: tulong :: tulong :: nil) tvoid
     cc_default)) ::
 (___builtin_sel,
   Gfun(External (EF_builtin "__builtin_sel"
                   (mksignature (AST.Xbool :: nil) AST.Xvoid
                     {|cc_vararg:=(Some 1); cc_unproto:=false; cc_structret:=false|}))
     (tbool :: nil) tvoid
     {|cc_vararg:=(Some 1); cc_unproto:=false; cc_structret:=false|})) ::
 (___builtin_annot,
   Gfun(External (EF_builtin "__builtin_annot"
                   (mksignature (AST.Xptr :: nil) AST.Xvoid
                     {|cc_vararg:=(Some 1); cc_unproto:=false; cc_structret:=false|}))
     ((tptr tschar) :: nil) tvoid
     {|cc_vararg:=(Some 1); cc_unproto:=false; cc_structret:=false|})) ::
 (___builtin_annot_intval,
   Gfun(External (EF_builtin "__builtin_annot_intval"
                   (mksignature (AST.Xptr :: AST.Xint :: nil) AST.Xint
                     cc_default)) ((tptr tschar) :: tint :: nil) tint
     cc_default)) ::
 (___builtin_membar,
   Gfun(External (EF_builtin "__builtin_membar"
                   (mksignature nil AST.Xvoid cc_default)) nil tvoid
     cc_default)) ::
 (___builtin_va_start,
   Gfun(External (EF_builtin "__builtin_va_start"
                   (mksignature (AST.Xptr :: nil) AST.Xvoid cc_default))
     ((tptr tvoid) :: nil) tvoid cc_default)) ::
 (___builtin_va_arg,
   Gfun(External (EF_builtin "__builtin_va_arg"
                   (mksignature (AST.Xptr :: AST.Xint :: nil) AST.Xvoid
                     cc_default)) ((tptr tvoid) :: tuint :: nil) tvoid
     cc_default)) ::
 (___builtin_va_copy,
   Gfun(External (EF_builtin "__builtin_va_copy"
                   (mksignature (AST.Xptr :: AST.Xptr :: nil) AST.Xvoid
                     cc_default)) ((tptr tvoid) :: (tptr tvoid) :: nil) tvoid
     cc_default)) ::
 (___builtin_va_end,
   Gfun(External (EF_builtin "__builtin_va_end"
                   (mksignature (AST.Xptr :: nil) AST.Xvoid cc_default))
     ((tptr tvoid) :: nil) tvoid cc_default)) ::
 (___builtin_unreachable,
   Gfun(External (EF_builtin "__builtin_unreachable"
                   (mksignature nil AST.Xvoid cc_default)) nil tvoid
     cc_default)) ::
 (___builtin_expect,
   Gfun(External (EF_builtin "__builtin_expect"
                   (mksignature (AST.Xlong :: AST.Xlong :: nil) AST.Xlong
                     cc_default)) (tlong :: tlong :: nil) tlong cc_default)) ::
 (___builtin_fmax,
   Gfun(External (EF_builtin "__builtin_fmax"
                   (mksignature (AST.Xfloat :: AST.Xfloat :: nil) AST.Xfloat
                     cc_default)) (tdouble :: tdouble :: nil) tdouble
     cc_default)) ::
 (___builtin_fmin,
   Gfun(External (EF_builtin "__builtin_fmin"
                   (mksignature (AST.Xfloat :: AST.Xfloat :: nil) AST.Xfloat
                     cc_default)) (tdouble :: tdouble :: nil) tdouble
     cc_default)) ::
 (___builtin_fmadd,
   Gfun(External (EF_builtin "__builtin_fmadd"
                   (mksignature
                     (AST.Xfloat :: AST.Xfloat :: AST.Xfloat :: nil)
                     AST.Xfloat cc_default))
     (tdouble :: tdouble :: tdouble :: nil) tdouble cc_default)) ::
 (___builtin_fmsub,
   Gfun(External (EF_builtin "__builtin_fmsub"
                   (mksignature
                     (AST.Xfloat :: AST.Xfloat :: AST.Xfloat :: nil)
                     AST.Xfloat cc_default))
     (tdouble :: tdouble :: tdouble :: nil) tdouble cc_default)) ::
 (___builtin_fnmadd,
   Gfun(External (EF_builtin "__builtin_fnmadd"
                   (mksignature
                     (AST.Xfloat :: AST.Xfloat :: AST.Xfloat :: nil)
                     AST.Xfloat cc_default))
     (tdouble :: tdouble :: tdouble :: nil) tdouble cc_default)) ::
 (___builtin_fnmsub,
   Gfun(External (EF_builtin "__builtin_fnmsub"
                   (mksignature
                     (AST.Xfloat :: AST.Xfloat :: AST.Xfloat :: nil)
                     AST.Xfloat cc_default))
     (tdouble :: tdouble :: tdouble :: nil) tdouble cc_default)) ::
 (___builtin_read16_reversed,
   Gfun(External (EF_builtin "__builtin_read16_reversed"
                   (mksignature (AST.Xptr :: nil) AST.Xint16unsigned
                     cc_default)) ((tptr tushort) :: nil) tushort
     cc_default)) ::
 (___builtin_read32_reversed,
   Gfun(External (EF_builtin "__builtin_read32_reversed"
                   (mksignature (AST.Xptr :: nil) AST.Xint cc_default))
     ((tptr tuint) :: nil) tuint cc_default)) ::
 (___builtin_write16_reversed,
   Gfun(External (EF_builtin "__builtin_write16_reversed"
                   (mksignature (AST.Xptr :: AST.Xint16unsigned :: nil)
                     AST.Xvoid cc_default))
     ((tptr tushort) :: tushort :: nil) tvoid cc_default)) ::
 (___builtin_write32_reversed,
   Gfun(External (EF_builtin "__builtin_write32_reversed"
                   (mksignature (AST.Xptr :: AST.Xint :: nil) AST.Xvoid
                     cc_default)) ((tptr tuint) :: tuint :: nil) tvoid
     cc_default)) ::
 (___builtin_debug,
   Gfun(External (EF_external "__builtin_debug"
                   (mksignature (AST.Xint :: nil) AST.Xvoid
                     {|cc_vararg:=(Some 1); cc_unproto:=false; cc_structret:=false|}))
     (tint :: nil) tvoid
     {|cc_vararg:=(Some 1); cc_unproto:=false; cc_structret:=false|})) ::
 (__CRIS_release_compact_value, Gfun(Internal f__CRIS_release_compact_value)) ::
 (__CRIS_observe_stwodigits, Gfun(Internal f__CRIS_observe_stwodigits)) ::
 (__CRISGuarded_long_add, Gfun(Internal f__CRISGuarded_long_add)) ::
 (__CRIS_small_ints, Gvar v__CRIS_small_ints) ::
 (__CRIS_get_small_int, Gfun(Internal f__CRIS_get_small_int)) ::
 (__CRIS_freelist_pop_ints,
   Gfun(External (EF_external "_CRIS_freelist_pop_ints"
                   (mksignature nil AST.Xptr cc_default)) nil
     (tptr (Tstruct __longobject noattr)) cc_default)) ::
 (__CRIS_object_malloc,
   Gfun(External (EF_external "_CRIS_object_malloc"
                   (mksignature (AST.Xlong :: nil) AST.Xptr cc_default))
     (tulong :: nil) (tptr (Tstruct __longobject noattr)) cc_default)) ::
 (__CRIS_object_init_long,
   Gfun(External (EF_external "_CRIS_object_init_long"
                   (mksignature (AST.Xptr :: nil) AST.Xvoid cc_default))
     ((tptr (Tstruct __longobject noattr)) :: nil) tvoid cc_default)) ::
 (__CRIS_long_alloc_two_digits,
   Gfun(External (EF_external "_CRIS_long_alloc_two_digits"
                   (mksignature nil AST.Xptr cc_default)) nil
     (tptr (Tstruct __longobject noattr)) cc_default)) ::
 (__CRIS_no_memory,
   Gfun(External (EF_external "_CRIS_no_memory"
                   (mksignature nil AST.Xvoid cc_default)) nil tvoid
     cc_default)) ::
 (__CRIS_is_small_int, Gfun(Internal f__CRIS_is_small_int)) ::
 (__CRIS_is_medium_int, Gfun(Internal f__CRIS_is_medium_int)) ::
 (__CRIS_write_medium, Gfun(Internal f__CRIS_write_medium)) ::
 (__CRIS_write_large, Gfun(Internal f__CRIS_write_large)) ::
 (__CRIS_long_from_medium, Gfun(Internal f__CRIS_long_from_medium)) ::
 (__CRIS_long_from_large, Gfun(Internal f__CRIS_long_from_large)) ::
 (__PyLong_FromSTwoDigits, Gfun(Internal f__PyLong_FromSTwoDigits)) :: nil).

Definition public_idents : list ident :=
(__PyLong_FromSTwoDigits :: __CRIS_no_memory ::
 __CRIS_long_alloc_two_digits :: __CRIS_object_init_long ::
 __CRIS_object_malloc :: __CRIS_freelist_pop_ints ::
 __CRISGuarded_long_add :: __CRIS_observe_stwodigits ::
 __CRIS_release_compact_value :: ___builtin_debug ::
 ___builtin_write32_reversed :: ___builtin_write16_reversed ::
 ___builtin_read32_reversed :: ___builtin_read16_reversed ::
 ___builtin_fnmsub :: ___builtin_fnmadd :: ___builtin_fmsub ::
 ___builtin_fmadd :: ___builtin_fmin :: ___builtin_fmax ::
 ___builtin_expect :: ___builtin_unreachable :: ___builtin_va_end ::
 ___builtin_va_copy :: ___builtin_va_arg :: ___builtin_va_start ::
 ___builtin_membar :: ___builtin_annot_intval :: ___builtin_annot ::
 ___builtin_sel :: ___builtin_memcpy_aligned :: ___builtin_sqrt ::
 ___builtin_fsqrt :: ___builtin_fabsf :: ___builtin_fabs ::
 ___builtin_ctzll :: ___builtin_ctzl :: ___builtin_ctz :: ___builtin_clzll ::
 ___builtin_clzl :: ___builtin_clz :: ___builtin_bswap16 ::
 ___builtin_bswap32 :: ___builtin_bswap :: ___builtin_bswap64 ::
 ___builtin_ais_annot :: ___compcert_i64_umulh :: ___compcert_i64_smulh ::
 ___compcert_i64_sar :: ___compcert_i64_shr :: ___compcert_i64_shl ::
 ___compcert_i64_umod :: ___compcert_i64_smod :: ___compcert_i64_udiv ::
 ___compcert_i64_sdiv :: ___compcert_i64_utof :: ___compcert_i64_stof ::
 ___compcert_i64_utod :: ___compcert_i64_stod :: ___compcert_i64_dtou ::
 ___compcert_i64_dtos :: ___compcert_va_composite ::
 ___compcert_va_float64 :: ___compcert_va_int64 :: ___compcert_va_int32 ::
 nil).

Definition prog : Clight.program := 
  mkprogram composites global_definitions public_idents _main Logic.I.


