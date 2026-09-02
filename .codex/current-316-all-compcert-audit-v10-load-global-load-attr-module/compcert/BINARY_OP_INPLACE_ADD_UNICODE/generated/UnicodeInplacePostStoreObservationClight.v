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
  Definition source_file := "UnicodeInplacePostStoreObservationClight.c".
  Definition normalized := true.
End Info.

Definition empty_ident : ident := $"".
Definition _CRISPyASCIIObject : ident := $"CRISPyASCIIObject".
Definition _CRISPyCompactUnicodeObject : ident := $"CRISPyCompactUnicodeObject".
Definition _CRISPyObject : ident := $"CRISPyObject".
Definition _CRISPyUnicodeData : ident := $"CRISPyUnicodeData".
Definition _CRISPyUnicodeObject : ident := $"CRISPyUnicodeObject".
Definition _CRISUnicodeState : ident := $"CRISUnicodeState".
Definition __CRISCanonical : ident := $"_CRISCanonical".
Definition __CRISCanonicalCopyCell1To1 : ident := $"_CRISCanonicalCopyCell1To1".
Definition __CRISCanonicalCopyCell1To2 : ident := $"_CRISCanonicalCopyCell1To2".
Definition __CRISCanonicalCopyCell1To4 : ident := $"_CRISCanonicalCopyCell1To4".
Definition __CRISCanonicalCopyCell2To2 : ident := $"_CRISCanonicalCopyCell2To2".
Definition __CRISCanonicalCopyCell2To4 : ident := $"_CRISCanonicalCopyCell2To4".
Definition __CRISCanonicalCopyCell4To4 : ident := $"_CRISCanonicalCopyCell4To4".
Definition __CRISCanonicalCopyFour1To2 : ident := $"_CRISCanonicalCopyFour1To2".
Definition __CRISCanonicalCopyFour1To4 : ident := $"_CRISCanonicalCopyFour1To4".
Definition __CRISCanonicalCopyFour2To4 : ident := $"_CRISCanonicalCopyFour2To4".
Definition __CRISCanonicalCopyFourObject1To2 : ident := $"_CRISCanonicalCopyFourObject1To2".
Definition __CRISCanonicalCopyFourObject1To4 : ident := $"_CRISCanonicalCopyFourObject1To4".
Definition __CRISCanonicalCopyFourObject2To4 : ident := $"_CRISCanonicalCopyFourObject2To4".
Definition __CRISCanonicalCopyKernel : ident := $"_CRISCanonicalCopyKernel".
Definition __CRISCanonicalCopyLoopObject1To2 : ident := $"_CRISCanonicalCopyLoopObject1To2".
Definition __CRISCanonicalCopyLoopObject1To4 : ident := $"_CRISCanonicalCopyLoopObject1To4".
Definition __CRISCanonicalCopyLoopObject2To4 : ident := $"_CRISCanonicalCopyLoopObject2To4".
Definition __CRISCanonicalCopySameKindObject : ident := $"_CRISCanonicalCopySameKindObject".
Definition __CRISCanonicalLayout : ident := $"_CRISCanonicalLayout".
Definition __CRISCopyCell1To1 : ident := $"_CRISCopyCell1To1".
Definition __CRISCopyCell1To2 : ident := $"_CRISCopyCell1To2".
Definition __CRISCopyCell1To4 : ident := $"_CRISCopyCell1To4".
Definition __CRISCopyCell2To2 : ident := $"_CRISCopyCell2To2".
Definition __CRISCopyCell2To4 : ident := $"_CRISCopyCell2To4".
Definition __CRISCopyCell4To4 : ident := $"_CRISCopyCell4To4".
Definition __CRISCopyFour1To2 : ident := $"_CRISCopyFour1To2".
Definition __CRISCopyFour1To4 : ident := $"_CRISCopyFour1To4".
Definition __CRISCopyFour2To4 : ident := $"_CRISCopyFour2To4".
Definition __CRISCopyFourObject1To2 : ident := $"_CRISCopyFourObject1To2".
Definition __CRISCopyFourObject1To4 : ident := $"_CRISCopyFourObject1To4".
Definition __CRISCopyFourObject2To4 : ident := $"_CRISCopyFourObject2To4".
Definition __CRISCopyKernel : ident := $"_CRISCopyKernel".
Definition __CRISCopyLoopObject1To2 : ident := $"_CRISCopyLoopObject1To2".
Definition __CRISCopyLoopObject1To4 : ident := $"_CRISCopyLoopObject1To4".
Definition __CRISCopyLoopObject2To4 : ident := $"_CRISCopyLoopObject2To4".
Definition __CRISCopySameKindObject : ident := $"_CRISCopySameKindObject".
Definition __CRISFast : ident := $"_CRISFast".
Definition __CRISFastLayout : ident := $"_CRISFastLayout".
Definition __CRISGeneric : ident := $"_CRISGeneric".
Definition __CRISGenericLayout : ident := $"_CRISGenericLayout".
Definition __CRISObjectReallocCallback : ident := $"_CRISObjectReallocCallback".
Definition __CRISResizeAllocatorClassify : ident := $"_CRISResizeAllocatorClassify".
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
Definition __base : ident := $"_base".
Definition _any : ident := $"any".
Definition _append_strategy : ident := $"append_strategy".
Definition _ascii : ident := $"ascii".
Definition _compact : ident := $"compact".
Definition _context : ident := $"context".
Definition _data : ident := $"data".
Definition _destination0 : ident := $"destination0".
Definition _destination1 : ident := $"destination1".
Definition _destination2 : ident := $"destination2".
Definition _destination3 : ident := $"destination3".
Definition _end : ident := $"end".
Definition _from : ident := $"from".
Definition _from_ascii : ident := $"from_ascii".
Definition _from_data : ident := $"from_data".
Definition _from_kind : ident := $"from_kind".
Definition _from_object : ident := $"from_object".
Definition _from_start : ident := $"from_start".
Definition _hash : ident := $"hash".
Definition _how_many : ident := $"how_many".
Definition _interned : ident := $"interned".
Definition _iter : ident := $"iter".
Definition _kind : ident := $"kind".
Definition _latin1 : ident := $"latin1".
Definition _left_length : ident := $"left_length".
Definition _length : ident := $"length".
Definition _main : ident := $"main".
Definition _maximum_length : ident := $"maximum_length".
Definition _memcpy : ident := $"memcpy".
Definition _memcpy_count : ident := $"memcpy_count".
Definition _memcpy_destination : ident := $"memcpy_destination".
Definition _memcpy_source : ident := $"memcpy_source".
Definition _new_size : ident := $"new_size".
Definition _ob_base : ident := $"ob_base".
Definition _ob_refcnt_full : ident := $"ob_refcnt_full".
Definition _ob_type : ident := $"ob_type".
Definition _pointer : ident := $"pointer".
Definition _resource_failure : ident := $"resource_failure".
Definition _result : ident := $"result".
Definition _right_length : ident := $"right_length".
Definition _source0 : ident := $"source0".
Definition _source1 : ident := $"source1".
Definition _source2 : ident := $"source2".
Definition _source3 : ident := $"source3".
Definition _state : ident := $"state".
Definition _statically_allocated : ident := $"statically_allocated".
Definition _to : ident := $"to".
Definition _to_ascii : ident := $"to_ascii".
Definition _to_data : ident := $"to_data".
Definition _to_kind : ident := $"to_kind".
Definition _to_object : ident := $"to_object".
Definition _to_start : ident := $"to_start".
Definition _ucs2 : ident := $"ucs2".
Definition _ucs4 : ident := $"ucs4".
Definition _unrolled_count : ident := $"unrolled_count".
Definition _unrolled_end : ident := $"unrolled_end".
Definition _utf8 : ident := $"utf8".
Definition _utf8_length : ident := $"utf8_length".
Definition _t'1 : ident := 128%positive.
Definition _t'2 : ident := 129%positive.
Definition _t'3 : ident := 130%positive.
Definition _t'4 : ident := 131%positive.
Definition _t'5 : ident := 132%positive.
Definition _t'6 : ident := 133%positive.
Definition _t'7 : ident := 134%positive.
Definition _t'8 : ident := 135%positive.
Definition _t'9 : ident := 136%positive.

Definition f__CRISFast := {|
  fn_return := tlong;
  fn_callconv := cc_default;
  fn_params := ((_left_length, tlong) :: (_right_length, tlong) ::
                (_maximum_length, tlong) :: (_resource_failure, tint) ::
                (_append_strategy, tint) :: nil);
  fn_vars := nil;
  fn_temps := nil;
  fn_body :=
(Ssequence
  (Sifthenelse (Ebinop Ogt (Etempvar _right_length tlong)
                 (Etempvar _maximum_length tlong) tint)
    (Sreturn (Some (Eunop Oneg (Econst_int (Int.repr 1) tint) tint)))
    Sskip)
  (Ssequence
    (Sifthenelse (Ebinop Ogt (Etempvar _left_length tlong)
                   (Ebinop Osub (Etempvar _maximum_length tlong)
                     (Etempvar _right_length tlong) tlong) tint)
      (Sreturn (Some (Eunop Oneg (Econst_int (Int.repr 1) tint) tint)))
      Sskip)
    (Ssequence
      (Sifthenelse (Ebinop One (Etempvar _left_length tlong)
                     (Econst_int (Int.repr 0) tint) tint)
        (Sifthenelse (Ebinop One (Etempvar _right_length tlong)
                       (Econst_int (Int.repr 0) tint) tint)
          (Sifthenelse (Etempvar _resource_failure tint)
            (Sreturn (Some (Eunop Oneg (Econst_int (Int.repr 2) tint) tint)))
            Sskip)
          Sskip)
        Sskip)
      (Ssequence
        (Sifthenelse (Etempvar _append_strategy tint)
          (Sreturn (Some (Ebinop Oadd (Etempvar _left_length tlong)
                           (Etempvar _right_length tlong) tlong)))
          Sskip)
        (Sreturn (Some (Ebinop Oadd (Etempvar _left_length tlong)
                         (Etempvar _right_length tlong) tlong)))))))
|}.

Definition f__CRISGeneric := {|
  fn_return := tlong;
  fn_callconv := cc_default;
  fn_params := ((_left_length, tlong) :: (_right_length, tlong) ::
                (_maximum_length, tlong) :: (_resource_failure, tint) ::
                (_append_strategy, tint) :: nil);
  fn_vars := nil;
  fn_temps := nil;
  fn_body :=
(Ssequence
  (Sifthenelse (Ebinop Ogt (Etempvar _right_length tlong)
                 (Etempvar _maximum_length tlong) tint)
    (Sreturn (Some (Eunop Oneg (Econst_int (Int.repr 1) tint) tint)))
    Sskip)
  (Ssequence
    (Sifthenelse (Ebinop Ogt (Etempvar _left_length tlong)
                   (Ebinop Osub (Etempvar _maximum_length tlong)
                     (Etempvar _right_length tlong) tlong) tint)
      (Sreturn (Some (Eunop Oneg (Econst_int (Int.repr 1) tint) tint)))
      Sskip)
    (Ssequence
      (Sifthenelse (Ebinop One (Etempvar _left_length tlong)
                     (Econst_int (Int.repr 0) tint) tint)
        (Sifthenelse (Ebinop One (Etempvar _right_length tlong)
                       (Econst_int (Int.repr 0) tint) tint)
          (Sifthenelse (Etempvar _resource_failure tint)
            (Sreturn (Some (Eunop Oneg (Econst_int (Int.repr 2) tint) tint)))
            Sskip)
          Sskip)
        Sskip)
      (Sreturn (Some (Ebinop Oadd (Etempvar _left_length tlong)
                       (Etempvar _right_length tlong) tlong))))))
|}.

Definition f__CRISCanonical := {|
  fn_return := tlong;
  fn_callconv := cc_default;
  fn_params := ((_left_length, tlong) :: (_right_length, tlong) ::
                (_maximum_length, tlong) :: (_resource_failure, tint) ::
                (_append_strategy, tint) :: nil);
  fn_vars := nil;
  fn_temps := nil;
  fn_body :=
(Ssequence
  (Sifthenelse (Ebinop Ogt (Etempvar _right_length tlong)
                 (Etempvar _maximum_length tlong) tint)
    (Sreturn (Some (Eunop Oneg (Econst_int (Int.repr 1) tint) tint)))
    Sskip)
  (Ssequence
    (Sifthenelse (Ebinop Ogt (Etempvar _left_length tlong)
                   (Ebinop Osub (Etempvar _maximum_length tlong)
                     (Etempvar _right_length tlong) tlong) tint)
      (Sreturn (Some (Eunop Oneg (Econst_int (Int.repr 1) tint) tint)))
      Sskip)
    (Ssequence
      (Sifthenelse (Ebinop One (Etempvar _left_length tlong)
                     (Econst_int (Int.repr 0) tint) tint)
        (Sifthenelse (Ebinop One (Etempvar _right_length tlong)
                       (Econst_int (Int.repr 0) tint) tint)
          (Sifthenelse (Etempvar _resource_failure tint)
            (Sreturn (Some (Eunop Oneg (Econst_int (Int.repr 2) tint) tint)))
            Sskip)
          Sskip)
        Sskip)
      (Sreturn (Some (Ebinop Oadd (Etempvar _left_length tlong)
                       (Etempvar _right_length tlong) tlong))))))
|}.

Definition f__CRISFastLayout := {|
  fn_return := tlong;
  fn_callconv := cc_default;
  fn_params := ((_left_length, tlong) :: (_right_length, tlong) ::
                (_append_strategy, tint) :: nil);
  fn_vars := nil;
  fn_temps := nil;
  fn_body :=
(Ssequence
  (Sifthenelse (Etempvar _append_strategy tint)
    (Sreturn (Some (Ebinop Oadd
                     (Ebinop Omul
                       (Ebinop Oadd
                         (Ebinop Omul
                           (Ebinop Oadd
                             (Ebinop Omul
                               (Ebinop Oadd
                                 (Ebinop Omul
                                   (Ebinop Oadd
                                     (Ebinop Omul
                                       (Econst_int (Int.repr 0) tint)
                                       (Econst_int (Int.repr 7) tint) tint)
                                     (Econst_int (Int.repr 0) tint) tint)
                                   (Econst_int (Int.repr 7) tint) tint)
                                 (Etempvar _left_length tlong) tlong)
                               (Econst_int (Int.repr 7) tint) tlong)
                             (Etempvar _left_length tlong) tlong)
                           (Econst_int (Int.repr 7) tint) tlong)
                         (Econst_int (Int.repr 0) tint) tlong)
                       (Econst_int (Int.repr 7) tint) tlong)
                     (Etempvar _right_length tlong) tlong)))
    Sskip)
  (Sreturn (Some (Ebinop Oadd
                   (Ebinop Omul
                     (Ebinop Oadd
                       (Ebinop Omul
                         (Ebinop Oadd
                           (Ebinop Omul
                             (Ebinop Oadd
                               (Ebinop Omul
                                 (Ebinop Oadd
                                   (Ebinop Omul
                                     (Econst_int (Int.repr 0) tint)
                                     (Econst_int (Int.repr 7) tint) tint)
                                   (Econst_int (Int.repr 0) tint) tint)
                                 (Econst_int (Int.repr 7) tint) tint)
                               (Etempvar _left_length tlong) tlong)
                             (Econst_int (Int.repr 7) tint) tlong)
                           (Etempvar _left_length tlong) tlong)
                         (Econst_int (Int.repr 7) tint) tlong)
                       (Econst_int (Int.repr 0) tint) tlong)
                     (Econst_int (Int.repr 7) tint) tlong)
                   (Etempvar _right_length tlong) tlong))))
|}.

Definition f__CRISGenericLayout := {|
  fn_return := tlong;
  fn_callconv := cc_default;
  fn_params := ((_left_length, tlong) :: (_right_length, tlong) ::
                (_append_strategy, tint) :: nil);
  fn_vars := nil;
  fn_temps := nil;
  fn_body :=
(Sreturn (Some (Ebinop Oadd
                 (Ebinop Omul
                   (Ebinop Oadd
                     (Ebinop Omul
                       (Ebinop Oadd
                         (Ebinop Omul
                           (Ebinop Oadd
                             (Ebinop Omul
                               (Ebinop Oadd
                                 (Ebinop Omul (Econst_int (Int.repr 0) tint)
                                   (Econst_int (Int.repr 7) tint) tint)
                                 (Econst_int (Int.repr 0) tint) tint)
                               (Econst_int (Int.repr 7) tint) tint)
                             (Etempvar _left_length tlong) tlong)
                           (Econst_int (Int.repr 7) tint) tlong)
                         (Etempvar _left_length tlong) tlong)
                       (Econst_int (Int.repr 7) tint) tlong)
                     (Econst_int (Int.repr 0) tint) tlong)
                   (Econst_int (Int.repr 7) tint) tlong)
                 (Etempvar _right_length tlong) tlong)))
|}.

Definition f__CRISCanonicalLayout := {|
  fn_return := tlong;
  fn_callconv := cc_default;
  fn_params := ((_left_length, tlong) :: (_right_length, tlong) ::
                (_append_strategy, tint) :: nil);
  fn_vars := nil;
  fn_temps := nil;
  fn_body :=
(Sreturn (Some (Ebinop Oadd
                 (Ebinop Omul
                   (Ebinop Oadd
                     (Ebinop Omul
                       (Ebinop Oadd
                         (Ebinop Omul
                           (Ebinop Oadd
                             (Ebinop Omul
                               (Ebinop Oadd
                                 (Ebinop Omul (Econst_int (Int.repr 0) tint)
                                   (Econst_int (Int.repr 7) tint) tint)
                                 (Econst_int (Int.repr 0) tint) tint)
                               (Econst_int (Int.repr 7) tint) tint)
                             (Etempvar _left_length tlong) tlong)
                           (Econst_int (Int.repr 7) tint) tlong)
                         (Etempvar _left_length tlong) tlong)
                       (Econst_int (Int.repr 7) tint) tlong)
                     (Econst_int (Int.repr 0) tint) tlong)
                   (Econst_int (Int.repr 7) tint) tlong)
                 (Etempvar _right_length tlong) tlong)))
|}.

Definition f__CRISCopyKernel := {|
  fn_return := tulong;
  fn_callconv := cc_default;
  fn_params := ((_source0, tulong) :: (_source1, tulong) ::
                (_source2, tulong) :: (_source3, tulong) ::
                (_from_kind, tulong) :: (_to_kind, tulong) ::
                (_from_start, tulong) :: (_to_start, tulong) ::
                (_how_many, tulong) :: nil);
  fn_vars := nil;
  fn_temps := ((_destination0, tulong) :: (_destination1, tulong) ::
               (_destination2, tulong) :: (_destination3, tulong) ::
               (_memcpy_destination, tulong) :: (_memcpy_source, tulong) ::
               (_memcpy_count, tulong) :: nil);
  fn_body :=
(Ssequence
  (Sset _destination0 (Ecast (Econst_int (Int.repr 0) tint) tulong))
  (Ssequence
    (Sset _destination1 (Ecast (Econst_int (Int.repr 0) tint) tulong))
    (Ssequence
      (Sset _destination2 (Ecast (Econst_int (Int.repr 0) tint) tulong))
      (Ssequence
        (Sset _destination3 (Ecast (Econst_int (Int.repr 0) tint) tulong))
        (Ssequence
          (Sset _memcpy_destination
            (Ebinop Omul (Etempvar _to_kind tulong)
              (Etempvar _to_start tulong) tulong))
          (Ssequence
            (Sset _memcpy_source
              (Ebinop Omul (Etempvar _from_kind tulong)
                (Etempvar _from_start tulong) tulong))
            (Ssequence
              (Sset _memcpy_count
                (Ebinop Omul (Etempvar _to_kind tulong)
                  (Etempvar _how_many tulong) tulong))
              (Ssequence
                (Sset _destination0 (Etempvar _source0 tulong))
                (Ssequence
                  (Sset _destination1 (Etempvar _source1 tulong))
                  (Ssequence
                    (Sset _destination2 (Etempvar _source2 tulong))
                    (Ssequence
                      (Sset _destination3 (Etempvar _source3 tulong))
                      (Ssequence
                        (Sset _from_start
                          (Ebinop Oadd (Etempvar _from_start tulong)
                            (Econst_int (Int.repr 4) tint) tulong))
                        (Ssequence
                          (Sset _to_start
                            (Ebinop Oadd (Etempvar _to_start tulong)
                              (Econst_int (Int.repr 4) tint) tulong))
                          (Sreturn (Some (Ebinop Oadd
                                           (Ebinop Omul
                                             (Ebinop Oadd
                                               (Ebinop Omul
                                                 (Ebinop Oadd
                                                   (Ebinop Omul
                                                     (Ebinop Oadd
                                                       (Ebinop Omul
                                                         (Ebinop Oadd
                                                           (Ebinop Omul
                                                             (Ebinop Oadd
                                                               (Ebinop Omul
                                                                 (Ebinop Oadd
                                                                   (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Etempvar _destination0 tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _destination1 tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _destination2 tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _destination3 tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _from_start tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _to_start tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _memcpy_destination tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _memcpy_source tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _memcpy_count tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 1) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 2) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 1) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 4) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                   (Econst_int (Int.repr 2) tint)
                                                                   tulong)
                                                                 (Econst_int (Int.repr 11) tint)
                                                                 tulong)
                                                               (Econst_int (Int.repr 4) tint)
                                                               tulong)
                                                             (Econst_int (Int.repr 11) tint)
                                                             tulong)
                                                           (Econst_int (Int.repr 0) tint)
                                                           tulong)
                                                         (Econst_int (Int.repr 11) tint)
                                                         tulong)
                                                       (Econst_int (Int.repr 0) tint)
                                                       tulong)
                                                     (Econst_int (Int.repr 11) tint)
                                                     tulong)
                                                   (Econst_int (Int.repr 1) tint)
                                                   tulong)
                                                 (Econst_int (Int.repr 11) tint)
                                                 tulong)
                                               (Econst_int (Int.repr 1) tint)
                                               tulong)
                                             (Econst_int (Int.repr 11) tint)
                                             tulong)
                                           (Econst_int (Int.repr 0) tint)
                                           tulong))))))))))))))))
|}.

Definition f__CRISCanonicalCopyKernel := {|
  fn_return := tulong;
  fn_callconv := cc_default;
  fn_params := ((_source0, tulong) :: (_source1, tulong) ::
                (_source2, tulong) :: (_source3, tulong) ::
                (_from_kind, tulong) :: (_to_kind, tulong) ::
                (_from_start, tulong) :: (_to_start, tulong) ::
                (_how_many, tulong) :: nil);
  fn_vars := nil;
  fn_temps := ((_destination0, tulong) :: (_destination1, tulong) ::
               (_destination2, tulong) :: (_destination3, tulong) ::
               (_memcpy_destination, tulong) :: (_memcpy_source, tulong) ::
               (_memcpy_count, tulong) :: nil);
  fn_body :=
(Ssequence
  (Sset _destination0 (Ecast (Econst_int (Int.repr 0) tint) tulong))
  (Ssequence
    (Sset _destination1 (Ecast (Econst_int (Int.repr 0) tint) tulong))
    (Ssequence
      (Sset _destination2 (Ecast (Econst_int (Int.repr 0) tint) tulong))
      (Ssequence
        (Sset _destination3 (Ecast (Econst_int (Int.repr 0) tint) tulong))
        (Ssequence
          (Sset _memcpy_destination
            (Ebinop Omul (Etempvar _to_kind tulong)
              (Etempvar _to_start tulong) tulong))
          (Ssequence
            (Sset _memcpy_source
              (Ebinop Omul (Etempvar _from_kind tulong)
                (Etempvar _from_start tulong) tulong))
            (Ssequence
              (Sset _memcpy_count
                (Ebinop Omul (Etempvar _to_kind tulong)
                  (Etempvar _how_many tulong) tulong))
              (Ssequence
                (Sset _destination0 (Etempvar _source0 tulong))
                (Ssequence
                  (Sset _destination1 (Etempvar _source1 tulong))
                  (Ssequence
                    (Sset _destination2 (Etempvar _source2 tulong))
                    (Ssequence
                      (Sset _destination3 (Etempvar _source3 tulong))
                      (Ssequence
                        (Sset _from_start
                          (Ebinop Oadd (Etempvar _from_start tulong)
                            (Econst_int (Int.repr 4) tint) tulong))
                        (Ssequence
                          (Sset _to_start
                            (Ebinop Oadd (Etempvar _to_start tulong)
                              (Econst_int (Int.repr 4) tint) tulong))
                          (Sreturn (Some (Ebinop Oadd
                                           (Ebinop Omul
                                             (Ebinop Oadd
                                               (Ebinop Omul
                                                 (Ebinop Oadd
                                                   (Ebinop Omul
                                                     (Ebinop Oadd
                                                       (Ebinop Omul
                                                         (Ebinop Oadd
                                                           (Ebinop Omul
                                                             (Ebinop Oadd
                                                               (Ebinop Omul
                                                                 (Ebinop Oadd
                                                                   (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Ebinop Oadd
                                                                    (Ebinop Omul
                                                                    (Etempvar _destination0 tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _destination1 tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _destination2 tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _destination3 tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _from_start tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _to_start tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _memcpy_destination tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _memcpy_source tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Etempvar _memcpy_count tulong)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 1) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 2) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 1) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 4) tint)
                                                                    tulong)
                                                                    (Econst_int (Int.repr 11) tint)
                                                                    tulong)
                                                                   (Econst_int (Int.repr 2) tint)
                                                                   tulong)
                                                                 (Econst_int (Int.repr 11) tint)
                                                                 tulong)
                                                               (Econst_int (Int.repr 4) tint)
                                                               tulong)
                                                             (Econst_int (Int.repr 11) tint)
                                                             tulong)
                                                           (Econst_int (Int.repr 0) tint)
                                                           tulong)
                                                         (Econst_int (Int.repr 11) tint)
                                                         tulong)
                                                       (Econst_int (Int.repr 0) tint)
                                                       tulong)
                                                     (Econst_int (Int.repr 11) tint)
                                                     tulong)
                                                   (Econst_int (Int.repr 1) tint)
                                                   tulong)
                                                 (Econst_int (Int.repr 11) tint)
                                                 tulong)
                                               (Econst_int (Int.repr 1) tint)
                                               tulong)
                                             (Econst_int (Int.repr 11) tint)
                                             tulong)
                                           (Econst_int (Int.repr 0) tint)
                                           tulong))))))))))))))))
|}.

Definition f__CRISCopyCell1To1 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tuchar)) :: (_from, (tptr tuchar)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Sset _t'1 (Ederef (Etempvar _from (tptr tuchar)) tuchar))
  (Sassign (Ederef (Etempvar _to (tptr tuchar)) tuchar)
    (Etempvar _t'1 tuchar)))
|}.

Definition f__CRISCopyCell2To2 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tushort)) :: (_from, (tptr tushort)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'1, tushort) :: nil);
  fn_body :=
(Ssequence
  (Sset _t'1 (Ederef (Etempvar _from (tptr tushort)) tushort))
  (Sassign (Ederef (Etempvar _to (tptr tushort)) tushort)
    (Etempvar _t'1 tushort)))
|}.

Definition f__CRISCopyCell4To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tuint)) :: (_from, (tptr tuint)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'1, tuint) :: nil);
  fn_body :=
(Ssequence
  (Sset _t'1 (Ederef (Etempvar _from (tptr tuint)) tuint))
  (Sassign (Ederef (Etempvar _to (tptr tuint)) tuint) (Etempvar _t'1 tuint)))
|}.

Definition f__CRISCopyCell1To2 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tushort)) :: (_from, (tptr tuchar)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Sset _t'1 (Ederef (Etempvar _from (tptr tuchar)) tuchar))
  (Sassign (Ederef (Etempvar _to (tptr tushort)) tushort)
    (Etempvar _t'1 tuchar)))
|}.

Definition f__CRISCopyCell1To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tuint)) :: (_from, (tptr tuchar)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Sset _t'1 (Ederef (Etempvar _from (tptr tuchar)) tuchar))
  (Sassign (Ederef (Etempvar _to (tptr tuint)) tuint) (Etempvar _t'1 tuchar)))
|}.

Definition f__CRISCopyCell2To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tuint)) :: (_from, (tptr tushort)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'1, tushort) :: nil);
  fn_body :=
(Ssequence
  (Sset _t'1 (Ederef (Etempvar _from (tptr tushort)) tushort))
  (Sassign (Ederef (Etempvar _to (tptr tuint)) tuint)
    (Etempvar _t'1 tushort)))
|}.

Definition f__CRISCanonicalCopyCell1To1 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tuchar)) :: (_from, (tptr tuchar)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Sset _t'1 (Ederef (Etempvar _from (tptr tuchar)) tuchar))
  (Sassign (Ederef (Etempvar _to (tptr tuchar)) tuchar)
    (Etempvar _t'1 tuchar)))
|}.

Definition f__CRISCanonicalCopyCell2To2 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tushort)) :: (_from, (tptr tushort)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'1, tushort) :: nil);
  fn_body :=
(Ssequence
  (Sset _t'1 (Ederef (Etempvar _from (tptr tushort)) tushort))
  (Sassign (Ederef (Etempvar _to (tptr tushort)) tushort)
    (Etempvar _t'1 tushort)))
|}.

Definition f__CRISCanonicalCopyCell4To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tuint)) :: (_from, (tptr tuint)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'1, tuint) :: nil);
  fn_body :=
(Ssequence
  (Sset _t'1 (Ederef (Etempvar _from (tptr tuint)) tuint))
  (Sassign (Ederef (Etempvar _to (tptr tuint)) tuint) (Etempvar _t'1 tuint)))
|}.

Definition f__CRISCanonicalCopyCell1To2 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tushort)) :: (_from, (tptr tuchar)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Sset _t'1 (Ederef (Etempvar _from (tptr tuchar)) tuchar))
  (Sassign (Ederef (Etempvar _to (tptr tushort)) tushort)
    (Etempvar _t'1 tuchar)))
|}.

Definition f__CRISCanonicalCopyCell1To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tuint)) :: (_from, (tptr tuchar)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Sset _t'1 (Ederef (Etempvar _from (tptr tuchar)) tuchar))
  (Sassign (Ederef (Etempvar _to (tptr tuint)) tuint) (Etempvar _t'1 tuchar)))
|}.

Definition f__CRISCanonicalCopyCell2To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tuint)) :: (_from, (tptr tushort)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'1, tushort) :: nil);
  fn_body :=
(Ssequence
  (Sset _t'1 (Ederef (Etempvar _from (tptr tushort)) tushort))
  (Sassign (Ederef (Etempvar _to (tptr tuint)) tuint)
    (Etempvar _t'1 tushort)))
|}.

Definition f__CRISCopyFour1To2 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tushort)) :: (_from, (tptr tuchar)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'4, tuchar) :: (_t'3, tuchar) :: (_t'2, tuchar) ::
               (_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Ssequence
    (Sset _t'4
      (Ederef
        (Ebinop Oadd (Etempvar _from (tptr tuchar))
          (Econst_int (Int.repr 0) tint) (tptr tuchar)) tuchar))
    (Sassign
      (Ederef
        (Ebinop Oadd (Etempvar _to (tptr tushort))
          (Econst_int (Int.repr 0) tint) (tptr tushort)) tushort)
      (Etempvar _t'4 tuchar)))
  (Ssequence
    (Ssequence
      (Sset _t'3
        (Ederef
          (Ebinop Oadd (Etempvar _from (tptr tuchar))
            (Econst_int (Int.repr 1) tint) (tptr tuchar)) tuchar))
      (Sassign
        (Ederef
          (Ebinop Oadd (Etempvar _to (tptr tushort))
            (Econst_int (Int.repr 1) tint) (tptr tushort)) tushort)
        (Etempvar _t'3 tuchar)))
    (Ssequence
      (Ssequence
        (Sset _t'2
          (Ederef
            (Ebinop Oadd (Etempvar _from (tptr tuchar))
              (Econst_int (Int.repr 2) tint) (tptr tuchar)) tuchar))
        (Sassign
          (Ederef
            (Ebinop Oadd (Etempvar _to (tptr tushort))
              (Econst_int (Int.repr 2) tint) (tptr tushort)) tushort)
          (Etempvar _t'2 tuchar)))
      (Ssequence
        (Sset _t'1
          (Ederef
            (Ebinop Oadd (Etempvar _from (tptr tuchar))
              (Econst_int (Int.repr 3) tint) (tptr tuchar)) tuchar))
        (Sassign
          (Ederef
            (Ebinop Oadd (Etempvar _to (tptr tushort))
              (Econst_int (Int.repr 3) tint) (tptr tushort)) tushort)
          (Etempvar _t'1 tuchar))))))
|}.

Definition f__CRISCopyFour1To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tuint)) :: (_from, (tptr tuchar)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'4, tuchar) :: (_t'3, tuchar) :: (_t'2, tuchar) ::
               (_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Ssequence
    (Sset _t'4
      (Ederef
        (Ebinop Oadd (Etempvar _from (tptr tuchar))
          (Econst_int (Int.repr 0) tint) (tptr tuchar)) tuchar))
    (Sassign
      (Ederef
        (Ebinop Oadd (Etempvar _to (tptr tuint))
          (Econst_int (Int.repr 0) tint) (tptr tuint)) tuint)
      (Etempvar _t'4 tuchar)))
  (Ssequence
    (Ssequence
      (Sset _t'3
        (Ederef
          (Ebinop Oadd (Etempvar _from (tptr tuchar))
            (Econst_int (Int.repr 1) tint) (tptr tuchar)) tuchar))
      (Sassign
        (Ederef
          (Ebinop Oadd (Etempvar _to (tptr tuint))
            (Econst_int (Int.repr 1) tint) (tptr tuint)) tuint)
        (Etempvar _t'3 tuchar)))
    (Ssequence
      (Ssequence
        (Sset _t'2
          (Ederef
            (Ebinop Oadd (Etempvar _from (tptr tuchar))
              (Econst_int (Int.repr 2) tint) (tptr tuchar)) tuchar))
        (Sassign
          (Ederef
            (Ebinop Oadd (Etempvar _to (tptr tuint))
              (Econst_int (Int.repr 2) tint) (tptr tuint)) tuint)
          (Etempvar _t'2 tuchar)))
      (Ssequence
        (Sset _t'1
          (Ederef
            (Ebinop Oadd (Etempvar _from (tptr tuchar))
              (Econst_int (Int.repr 3) tint) (tptr tuchar)) tuchar))
        (Sassign
          (Ederef
            (Ebinop Oadd (Etempvar _to (tptr tuint))
              (Econst_int (Int.repr 3) tint) (tptr tuint)) tuint)
          (Etempvar _t'1 tuchar))))))
|}.

Definition f__CRISCopyFour2To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tuint)) :: (_from, (tptr tushort)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'4, tushort) :: (_t'3, tushort) :: (_t'2, tushort) ::
               (_t'1, tushort) :: nil);
  fn_body :=
(Ssequence
  (Ssequence
    (Sset _t'4
      (Ederef
        (Ebinop Oadd (Etempvar _from (tptr tushort))
          (Econst_int (Int.repr 0) tint) (tptr tushort)) tushort))
    (Sassign
      (Ederef
        (Ebinop Oadd (Etempvar _to (tptr tuint))
          (Econst_int (Int.repr 0) tint) (tptr tuint)) tuint)
      (Etempvar _t'4 tushort)))
  (Ssequence
    (Ssequence
      (Sset _t'3
        (Ederef
          (Ebinop Oadd (Etempvar _from (tptr tushort))
            (Econst_int (Int.repr 1) tint) (tptr tushort)) tushort))
      (Sassign
        (Ederef
          (Ebinop Oadd (Etempvar _to (tptr tuint))
            (Econst_int (Int.repr 1) tint) (tptr tuint)) tuint)
        (Etempvar _t'3 tushort)))
    (Ssequence
      (Ssequence
        (Sset _t'2
          (Ederef
            (Ebinop Oadd (Etempvar _from (tptr tushort))
              (Econst_int (Int.repr 2) tint) (tptr tushort)) tushort))
        (Sassign
          (Ederef
            (Ebinop Oadd (Etempvar _to (tptr tuint))
              (Econst_int (Int.repr 2) tint) (tptr tuint)) tuint)
          (Etempvar _t'2 tushort)))
      (Ssequence
        (Sset _t'1
          (Ederef
            (Ebinop Oadd (Etempvar _from (tptr tushort))
              (Econst_int (Int.repr 3) tint) (tptr tushort)) tushort))
        (Sassign
          (Ederef
            (Ebinop Oadd (Etempvar _to (tptr tuint))
              (Econst_int (Int.repr 3) tint) (tptr tuint)) tuint)
          (Etempvar _t'1 tushort))))))
|}.

Definition f__CRISCanonicalCopyFour1To2 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tushort)) :: (_from, (tptr tuchar)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'4, tuchar) :: (_t'3, tuchar) :: (_t'2, tuchar) ::
               (_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Ssequence
    (Sset _t'4
      (Ederef
        (Ebinop Oadd (Etempvar _from (tptr tuchar))
          (Econst_int (Int.repr 0) tint) (tptr tuchar)) tuchar))
    (Sassign
      (Ederef
        (Ebinop Oadd (Etempvar _to (tptr tushort))
          (Econst_int (Int.repr 0) tint) (tptr tushort)) tushort)
      (Etempvar _t'4 tuchar)))
  (Ssequence
    (Ssequence
      (Sset _t'3
        (Ederef
          (Ebinop Oadd (Etempvar _from (tptr tuchar))
            (Econst_int (Int.repr 1) tint) (tptr tuchar)) tuchar))
      (Sassign
        (Ederef
          (Ebinop Oadd (Etempvar _to (tptr tushort))
            (Econst_int (Int.repr 1) tint) (tptr tushort)) tushort)
        (Etempvar _t'3 tuchar)))
    (Ssequence
      (Ssequence
        (Sset _t'2
          (Ederef
            (Ebinop Oadd (Etempvar _from (tptr tuchar))
              (Econst_int (Int.repr 2) tint) (tptr tuchar)) tuchar))
        (Sassign
          (Ederef
            (Ebinop Oadd (Etempvar _to (tptr tushort))
              (Econst_int (Int.repr 2) tint) (tptr tushort)) tushort)
          (Etempvar _t'2 tuchar)))
      (Ssequence
        (Sset _t'1
          (Ederef
            (Ebinop Oadd (Etempvar _from (tptr tuchar))
              (Econst_int (Int.repr 3) tint) (tptr tuchar)) tuchar))
        (Sassign
          (Ederef
            (Ebinop Oadd (Etempvar _to (tptr tushort))
              (Econst_int (Int.repr 3) tint) (tptr tushort)) tushort)
          (Etempvar _t'1 tuchar))))))
|}.

Definition f__CRISCanonicalCopyFour1To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tuint)) :: (_from, (tptr tuchar)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'4, tuchar) :: (_t'3, tuchar) :: (_t'2, tuchar) ::
               (_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Ssequence
    (Sset _t'4
      (Ederef
        (Ebinop Oadd (Etempvar _from (tptr tuchar))
          (Econst_int (Int.repr 0) tint) (tptr tuchar)) tuchar))
    (Sassign
      (Ederef
        (Ebinop Oadd (Etempvar _to (tptr tuint))
          (Econst_int (Int.repr 0) tint) (tptr tuint)) tuint)
      (Etempvar _t'4 tuchar)))
  (Ssequence
    (Ssequence
      (Sset _t'3
        (Ederef
          (Ebinop Oadd (Etempvar _from (tptr tuchar))
            (Econst_int (Int.repr 1) tint) (tptr tuchar)) tuchar))
      (Sassign
        (Ederef
          (Ebinop Oadd (Etempvar _to (tptr tuint))
            (Econst_int (Int.repr 1) tint) (tptr tuint)) tuint)
        (Etempvar _t'3 tuchar)))
    (Ssequence
      (Ssequence
        (Sset _t'2
          (Ederef
            (Ebinop Oadd (Etempvar _from (tptr tuchar))
              (Econst_int (Int.repr 2) tint) (tptr tuchar)) tuchar))
        (Sassign
          (Ederef
            (Ebinop Oadd (Etempvar _to (tptr tuint))
              (Econst_int (Int.repr 2) tint) (tptr tuint)) tuint)
          (Etempvar _t'2 tuchar)))
      (Ssequence
        (Sset _t'1
          (Ederef
            (Ebinop Oadd (Etempvar _from (tptr tuchar))
              (Econst_int (Int.repr 3) tint) (tptr tuchar)) tuchar))
        (Sassign
          (Ederef
            (Ebinop Oadd (Etempvar _to (tptr tuint))
              (Econst_int (Int.repr 3) tint) (tptr tuint)) tuint)
          (Etempvar _t'1 tuchar))))))
|}.

Definition f__CRISCanonicalCopyFour2To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to, (tptr tuint)) :: (_from, (tptr tushort)) :: nil);
  fn_vars := nil;
  fn_temps := ((_t'4, tushort) :: (_t'3, tushort) :: (_t'2, tushort) ::
               (_t'1, tushort) :: nil);
  fn_body :=
(Ssequence
  (Ssequence
    (Sset _t'4
      (Ederef
        (Ebinop Oadd (Etempvar _from (tptr tushort))
          (Econst_int (Int.repr 0) tint) (tptr tushort)) tushort))
    (Sassign
      (Ederef
        (Ebinop Oadd (Etempvar _to (tptr tuint))
          (Econst_int (Int.repr 0) tint) (tptr tuint)) tuint)
      (Etempvar _t'4 tushort)))
  (Ssequence
    (Ssequence
      (Sset _t'3
        (Ederef
          (Ebinop Oadd (Etempvar _from (tptr tushort))
            (Econst_int (Int.repr 1) tint) (tptr tushort)) tushort))
      (Sassign
        (Ederef
          (Ebinop Oadd (Etempvar _to (tptr tuint))
            (Econst_int (Int.repr 1) tint) (tptr tuint)) tuint)
        (Etempvar _t'3 tushort)))
    (Ssequence
      (Ssequence
        (Sset _t'2
          (Ederef
            (Ebinop Oadd (Etempvar _from (tptr tushort))
              (Econst_int (Int.repr 2) tint) (tptr tushort)) tushort))
        (Sassign
          (Ederef
            (Ebinop Oadd (Etempvar _to (tptr tuint))
              (Econst_int (Int.repr 2) tint) (tptr tuint)) tuint)
          (Etempvar _t'2 tushort)))
      (Ssequence
        (Sset _t'1
          (Ederef
            (Ebinop Oadd (Etempvar _from (tptr tushort))
              (Econst_int (Int.repr 3) tint) (tptr tushort)) tushort))
        (Sassign
          (Ederef
            (Ebinop Oadd (Etempvar _to (tptr tuint))
              (Econst_int (Int.repr 3) tint) (tptr tuint)) tuint)
          (Etempvar _t'1 tushort))))))
|}.

Definition f__CRISCopyFourObject1To2 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_object, (tptr (Tstruct _CRISPyObject noattr))) :: nil);
  fn_vars := nil;
  fn_temps := ((_to_data, (tptr tvoid)) :: (_from_data, (tptr tvoid)) ::
               (_to_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_from_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_to, (tptr tushort)) :: (_from, (tptr tuchar)) ::
               (_t'8, tint) :: (_t'7, tint) :: (_t'6, tint) ::
               (_t'5, tint) :: (_t'4, tuchar) :: (_t'3, tuchar) ::
               (_t'2, tuchar) :: (_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Sset _to_ascii
    (Ecast (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
      (tptr (Tstruct _CRISPyASCIIObject noattr))))
  (Ssequence
    (Sset _from_ascii
      (Ecast (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
        (tptr (Tstruct _CRISPyASCIIObject noattr))))
    (Ssequence
      (Ssequence
        (Sset _t'7
          (Efield
            (Efield
              (Ederef
                (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                (Tstruct _CRISPyASCIIObject noattr)) _state
              (Tstruct _CRISUnicodeState noattr)) _compact tint))
        (Sifthenelse (Etempvar _t'7 tint)
          (Ssequence
            (Sset _t'8
              (Efield
                (Efield
                  (Ederef
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Tstruct _CRISPyASCIIObject noattr)) _state
                  (Tstruct _CRISUnicodeState noattr)) _ascii tint))
            (Sifthenelse (Etempvar _t'8 tint)
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyASCIIObject noattr))) (tptr tvoid)))
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Ecast
                      (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                  (tptr tvoid)))))
          (Sset _to_data
            (Efield
              (Efield
                (Ederef
                  (Ecast
                    (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                    (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                  (Tstruct _CRISPyUnicodeObject noattr)) _data
                (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
      (Ssequence
        (Ssequence
          (Sset _t'5
            (Efield
              (Efield
                (Ederef
                  (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                  (Tstruct _CRISPyASCIIObject noattr)) _state
                (Tstruct _CRISUnicodeState noattr)) _compact tint))
          (Sifthenelse (Etempvar _t'5 tint)
            (Ssequence
              (Sset _t'6
                (Efield
                  (Efield
                    (Ederef
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Tstruct _CRISPyASCIIObject noattr)) _state
                    (Tstruct _CRISUnicodeState noattr)) _ascii tint))
              (Sifthenelse (Etempvar _t'6 tint)
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (tptr tvoid)))
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Ecast
                        (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                        (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (tptr tvoid)))))
            (Sset _from_data
              (Efield
                (Efield
                  (Ederef
                    (Ecast
                      (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                    (Tstruct _CRISPyUnicodeObject noattr)) _data
                  (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
        (Ssequence
          (Sset _to (Ecast (Etempvar _to_data (tptr tvoid)) (tptr tushort)))
          (Ssequence
            (Sset _from
              (Ecast (Etempvar _from_data (tptr tvoid)) (tptr tuchar)))
            (Ssequence
              (Ssequence
                (Sset _t'4
                  (Ederef
                    (Ebinop Oadd (Etempvar _from (tptr tuchar))
                      (Econst_int (Int.repr 0) tint) (tptr tuchar)) tuchar))
                (Sassign
                  (Ederef
                    (Ebinop Oadd (Etempvar _to (tptr tushort))
                      (Econst_int (Int.repr 0) tint) (tptr tushort)) tushort)
                  (Etempvar _t'4 tuchar)))
              (Ssequence
                (Ssequence
                  (Sset _t'3
                    (Ederef
                      (Ebinop Oadd (Etempvar _from (tptr tuchar))
                        (Econst_int (Int.repr 1) tint) (tptr tuchar)) tuchar))
                  (Sassign
                    (Ederef
                      (Ebinop Oadd (Etempvar _to (tptr tushort))
                        (Econst_int (Int.repr 1) tint) (tptr tushort))
                      tushort) (Etempvar _t'3 tuchar)))
                (Ssequence
                  (Ssequence
                    (Sset _t'2
                      (Ederef
                        (Ebinop Oadd (Etempvar _from (tptr tuchar))
                          (Econst_int (Int.repr 2) tint) (tptr tuchar))
                        tuchar))
                    (Sassign
                      (Ederef
                        (Ebinop Oadd (Etempvar _to (tptr tushort))
                          (Econst_int (Int.repr 2) tint) (tptr tushort))
                        tushort) (Etempvar _t'2 tuchar)))
                  (Ssequence
                    (Sset _t'1
                      (Ederef
                        (Ebinop Oadd (Etempvar _from (tptr tuchar))
                          (Econst_int (Int.repr 3) tint) (tptr tuchar))
                        tuchar))
                    (Sassign
                      (Ederef
                        (Ebinop Oadd (Etempvar _to (tptr tushort))
                          (Econst_int (Int.repr 3) tint) (tptr tushort))
                        tushort) (Etempvar _t'1 tuchar))))))))))))
|}.

Definition f__CRISCopyFourObject1To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_object, (tptr (Tstruct _CRISPyObject noattr))) :: nil);
  fn_vars := nil;
  fn_temps := ((_to_data, (tptr tvoid)) :: (_from_data, (tptr tvoid)) ::
               (_to_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_from_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_to, (tptr tuint)) :: (_from, (tptr tuchar)) ::
               (_t'8, tint) :: (_t'7, tint) :: (_t'6, tint) ::
               (_t'5, tint) :: (_t'4, tuchar) :: (_t'3, tuchar) ::
               (_t'2, tuchar) :: (_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Sset _to_ascii
    (Ecast (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
      (tptr (Tstruct _CRISPyASCIIObject noattr))))
  (Ssequence
    (Sset _from_ascii
      (Ecast (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
        (tptr (Tstruct _CRISPyASCIIObject noattr))))
    (Ssequence
      (Ssequence
        (Sset _t'7
          (Efield
            (Efield
              (Ederef
                (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                (Tstruct _CRISPyASCIIObject noattr)) _state
              (Tstruct _CRISUnicodeState noattr)) _compact tint))
        (Sifthenelse (Etempvar _t'7 tint)
          (Ssequence
            (Sset _t'8
              (Efield
                (Efield
                  (Ederef
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Tstruct _CRISPyASCIIObject noattr)) _state
                  (Tstruct _CRISUnicodeState noattr)) _ascii tint))
            (Sifthenelse (Etempvar _t'8 tint)
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyASCIIObject noattr))) (tptr tvoid)))
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Ecast
                      (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                  (tptr tvoid)))))
          (Sset _to_data
            (Efield
              (Efield
                (Ederef
                  (Ecast
                    (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                    (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                  (Tstruct _CRISPyUnicodeObject noattr)) _data
                (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
      (Ssequence
        (Ssequence
          (Sset _t'5
            (Efield
              (Efield
                (Ederef
                  (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                  (Tstruct _CRISPyASCIIObject noattr)) _state
                (Tstruct _CRISUnicodeState noattr)) _compact tint))
          (Sifthenelse (Etempvar _t'5 tint)
            (Ssequence
              (Sset _t'6
                (Efield
                  (Efield
                    (Ederef
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Tstruct _CRISPyASCIIObject noattr)) _state
                    (Tstruct _CRISUnicodeState noattr)) _ascii tint))
              (Sifthenelse (Etempvar _t'6 tint)
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (tptr tvoid)))
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Ecast
                        (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                        (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (tptr tvoid)))))
            (Sset _from_data
              (Efield
                (Efield
                  (Ederef
                    (Ecast
                      (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                    (Tstruct _CRISPyUnicodeObject noattr)) _data
                  (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
        (Ssequence
          (Sset _to (Ecast (Etempvar _to_data (tptr tvoid)) (tptr tuint)))
          (Ssequence
            (Sset _from
              (Ecast (Etempvar _from_data (tptr tvoid)) (tptr tuchar)))
            (Ssequence
              (Ssequence
                (Sset _t'4
                  (Ederef
                    (Ebinop Oadd (Etempvar _from (tptr tuchar))
                      (Econst_int (Int.repr 0) tint) (tptr tuchar)) tuchar))
                (Sassign
                  (Ederef
                    (Ebinop Oadd (Etempvar _to (tptr tuint))
                      (Econst_int (Int.repr 0) tint) (tptr tuint)) tuint)
                  (Etempvar _t'4 tuchar)))
              (Ssequence
                (Ssequence
                  (Sset _t'3
                    (Ederef
                      (Ebinop Oadd (Etempvar _from (tptr tuchar))
                        (Econst_int (Int.repr 1) tint) (tptr tuchar)) tuchar))
                  (Sassign
                    (Ederef
                      (Ebinop Oadd (Etempvar _to (tptr tuint))
                        (Econst_int (Int.repr 1) tint) (tptr tuint)) tuint)
                    (Etempvar _t'3 tuchar)))
                (Ssequence
                  (Ssequence
                    (Sset _t'2
                      (Ederef
                        (Ebinop Oadd (Etempvar _from (tptr tuchar))
                          (Econst_int (Int.repr 2) tint) (tptr tuchar))
                        tuchar))
                    (Sassign
                      (Ederef
                        (Ebinop Oadd (Etempvar _to (tptr tuint))
                          (Econst_int (Int.repr 2) tint) (tptr tuint)) tuint)
                      (Etempvar _t'2 tuchar)))
                  (Ssequence
                    (Sset _t'1
                      (Ederef
                        (Ebinop Oadd (Etempvar _from (tptr tuchar))
                          (Econst_int (Int.repr 3) tint) (tptr tuchar))
                        tuchar))
                    (Sassign
                      (Ederef
                        (Ebinop Oadd (Etempvar _to (tptr tuint))
                          (Econst_int (Int.repr 3) tint) (tptr tuint)) tuint)
                      (Etempvar _t'1 tuchar))))))))))))
|}.

Definition f__CRISCopyFourObject2To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_object, (tptr (Tstruct _CRISPyObject noattr))) :: nil);
  fn_vars := nil;
  fn_temps := ((_to_data, (tptr tvoid)) :: (_from_data, (tptr tvoid)) ::
               (_to_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_from_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_to, (tptr tuint)) :: (_from, (tptr tushort)) ::
               (_t'8, tint) :: (_t'7, tint) :: (_t'6, tint) ::
               (_t'5, tint) :: (_t'4, tushort) :: (_t'3, tushort) ::
               (_t'2, tushort) :: (_t'1, tushort) :: nil);
  fn_body :=
(Ssequence
  (Sset _to_ascii
    (Ecast (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
      (tptr (Tstruct _CRISPyASCIIObject noattr))))
  (Ssequence
    (Sset _from_ascii
      (Ecast (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
        (tptr (Tstruct _CRISPyASCIIObject noattr))))
    (Ssequence
      (Ssequence
        (Sset _t'7
          (Efield
            (Efield
              (Ederef
                (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                (Tstruct _CRISPyASCIIObject noattr)) _state
              (Tstruct _CRISUnicodeState noattr)) _compact tint))
        (Sifthenelse (Etempvar _t'7 tint)
          (Ssequence
            (Sset _t'8
              (Efield
                (Efield
                  (Ederef
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Tstruct _CRISPyASCIIObject noattr)) _state
                  (Tstruct _CRISUnicodeState noattr)) _ascii tint))
            (Sifthenelse (Etempvar _t'8 tint)
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyASCIIObject noattr))) (tptr tvoid)))
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Ecast
                      (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                  (tptr tvoid)))))
          (Sset _to_data
            (Efield
              (Efield
                (Ederef
                  (Ecast
                    (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                    (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                  (Tstruct _CRISPyUnicodeObject noattr)) _data
                (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
      (Ssequence
        (Ssequence
          (Sset _t'5
            (Efield
              (Efield
                (Ederef
                  (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                  (Tstruct _CRISPyASCIIObject noattr)) _state
                (Tstruct _CRISUnicodeState noattr)) _compact tint))
          (Sifthenelse (Etempvar _t'5 tint)
            (Ssequence
              (Sset _t'6
                (Efield
                  (Efield
                    (Ederef
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Tstruct _CRISPyASCIIObject noattr)) _state
                    (Tstruct _CRISUnicodeState noattr)) _ascii tint))
              (Sifthenelse (Etempvar _t'6 tint)
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (tptr tvoid)))
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Ecast
                        (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                        (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (tptr tvoid)))))
            (Sset _from_data
              (Efield
                (Efield
                  (Ederef
                    (Ecast
                      (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                    (Tstruct _CRISPyUnicodeObject noattr)) _data
                  (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
        (Ssequence
          (Sset _to (Ecast (Etempvar _to_data (tptr tvoid)) (tptr tuint)))
          (Ssequence
            (Sset _from
              (Ecast (Etempvar _from_data (tptr tvoid)) (tptr tushort)))
            (Ssequence
              (Ssequence
                (Sset _t'4
                  (Ederef
                    (Ebinop Oadd (Etempvar _from (tptr tushort))
                      (Econst_int (Int.repr 0) tint) (tptr tushort)) tushort))
                (Sassign
                  (Ederef
                    (Ebinop Oadd (Etempvar _to (tptr tuint))
                      (Econst_int (Int.repr 0) tint) (tptr tuint)) tuint)
                  (Etempvar _t'4 tushort)))
              (Ssequence
                (Ssequence
                  (Sset _t'3
                    (Ederef
                      (Ebinop Oadd (Etempvar _from (tptr tushort))
                        (Econst_int (Int.repr 1) tint) (tptr tushort))
                      tushort))
                  (Sassign
                    (Ederef
                      (Ebinop Oadd (Etempvar _to (tptr tuint))
                        (Econst_int (Int.repr 1) tint) (tptr tuint)) tuint)
                    (Etempvar _t'3 tushort)))
                (Ssequence
                  (Ssequence
                    (Sset _t'2
                      (Ederef
                        (Ebinop Oadd (Etempvar _from (tptr tushort))
                          (Econst_int (Int.repr 2) tint) (tptr tushort))
                        tushort))
                    (Sassign
                      (Ederef
                        (Ebinop Oadd (Etempvar _to (tptr tuint))
                          (Econst_int (Int.repr 2) tint) (tptr tuint)) tuint)
                      (Etempvar _t'2 tushort)))
                  (Ssequence
                    (Sset _t'1
                      (Ederef
                        (Ebinop Oadd (Etempvar _from (tptr tushort))
                          (Econst_int (Int.repr 3) tint) (tptr tushort))
                        tushort))
                    (Sassign
                      (Ederef
                        (Ebinop Oadd (Etempvar _to (tptr tuint))
                          (Econst_int (Int.repr 3) tint) (tptr tuint)) tuint)
                      (Etempvar _t'1 tushort))))))))))))
|}.

Definition f__CRISCanonicalCopyFourObject1To2 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_object, (tptr (Tstruct _CRISPyObject noattr))) :: nil);
  fn_vars := nil;
  fn_temps := ((_to_data, (tptr tvoid)) :: (_from_data, (tptr tvoid)) ::
               (_to_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_from_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_to, (tptr tushort)) :: (_from, (tptr tuchar)) ::
               (_t'8, tint) :: (_t'7, tint) :: (_t'6, tint) ::
               (_t'5, tint) :: (_t'4, tuchar) :: (_t'3, tuchar) ::
               (_t'2, tuchar) :: (_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Sset _to_ascii
    (Ecast (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
      (tptr (Tstruct _CRISPyASCIIObject noattr))))
  (Ssequence
    (Sset _from_ascii
      (Ecast (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
        (tptr (Tstruct _CRISPyASCIIObject noattr))))
    (Ssequence
      (Ssequence
        (Sset _t'7
          (Efield
            (Efield
              (Ederef
                (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                (Tstruct _CRISPyASCIIObject noattr)) _state
              (Tstruct _CRISUnicodeState noattr)) _compact tint))
        (Sifthenelse (Etempvar _t'7 tint)
          (Ssequence
            (Sset _t'8
              (Efield
                (Efield
                  (Ederef
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Tstruct _CRISPyASCIIObject noattr)) _state
                  (Tstruct _CRISUnicodeState noattr)) _ascii tint))
            (Sifthenelse (Etempvar _t'8 tint)
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyASCIIObject noattr))) (tptr tvoid)))
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Ecast
                      (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                  (tptr tvoid)))))
          (Sset _to_data
            (Efield
              (Efield
                (Ederef
                  (Ecast
                    (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                    (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                  (Tstruct _CRISPyUnicodeObject noattr)) _data
                (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
      (Ssequence
        (Ssequence
          (Sset _t'5
            (Efield
              (Efield
                (Ederef
                  (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                  (Tstruct _CRISPyASCIIObject noattr)) _state
                (Tstruct _CRISUnicodeState noattr)) _compact tint))
          (Sifthenelse (Etempvar _t'5 tint)
            (Ssequence
              (Sset _t'6
                (Efield
                  (Efield
                    (Ederef
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Tstruct _CRISPyASCIIObject noattr)) _state
                    (Tstruct _CRISUnicodeState noattr)) _ascii tint))
              (Sifthenelse (Etempvar _t'6 tint)
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (tptr tvoid)))
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Ecast
                        (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                        (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (tptr tvoid)))))
            (Sset _from_data
              (Efield
                (Efield
                  (Ederef
                    (Ecast
                      (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                    (Tstruct _CRISPyUnicodeObject noattr)) _data
                  (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
        (Ssequence
          (Sset _to (Ecast (Etempvar _to_data (tptr tvoid)) (tptr tushort)))
          (Ssequence
            (Sset _from
              (Ecast (Etempvar _from_data (tptr tvoid)) (tptr tuchar)))
            (Ssequence
              (Ssequence
                (Sset _t'4
                  (Ederef
                    (Ebinop Oadd (Etempvar _from (tptr tuchar))
                      (Econst_int (Int.repr 0) tint) (tptr tuchar)) tuchar))
                (Sassign
                  (Ederef
                    (Ebinop Oadd (Etempvar _to (tptr tushort))
                      (Econst_int (Int.repr 0) tint) (tptr tushort)) tushort)
                  (Etempvar _t'4 tuchar)))
              (Ssequence
                (Ssequence
                  (Sset _t'3
                    (Ederef
                      (Ebinop Oadd (Etempvar _from (tptr tuchar))
                        (Econst_int (Int.repr 1) tint) (tptr tuchar)) tuchar))
                  (Sassign
                    (Ederef
                      (Ebinop Oadd (Etempvar _to (tptr tushort))
                        (Econst_int (Int.repr 1) tint) (tptr tushort))
                      tushort) (Etempvar _t'3 tuchar)))
                (Ssequence
                  (Ssequence
                    (Sset _t'2
                      (Ederef
                        (Ebinop Oadd (Etempvar _from (tptr tuchar))
                          (Econst_int (Int.repr 2) tint) (tptr tuchar))
                        tuchar))
                    (Sassign
                      (Ederef
                        (Ebinop Oadd (Etempvar _to (tptr tushort))
                          (Econst_int (Int.repr 2) tint) (tptr tushort))
                        tushort) (Etempvar _t'2 tuchar)))
                  (Ssequence
                    (Sset _t'1
                      (Ederef
                        (Ebinop Oadd (Etempvar _from (tptr tuchar))
                          (Econst_int (Int.repr 3) tint) (tptr tuchar))
                        tuchar))
                    (Sassign
                      (Ederef
                        (Ebinop Oadd (Etempvar _to (tptr tushort))
                          (Econst_int (Int.repr 3) tint) (tptr tushort))
                        tushort) (Etempvar _t'1 tuchar))))))))))))
|}.

Definition f__CRISCanonicalCopyFourObject1To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_object, (tptr (Tstruct _CRISPyObject noattr))) :: nil);
  fn_vars := nil;
  fn_temps := ((_to_data, (tptr tvoid)) :: (_from_data, (tptr tvoid)) ::
               (_to_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_from_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_to, (tptr tuint)) :: (_from, (tptr tuchar)) ::
               (_t'8, tint) :: (_t'7, tint) :: (_t'6, tint) ::
               (_t'5, tint) :: (_t'4, tuchar) :: (_t'3, tuchar) ::
               (_t'2, tuchar) :: (_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Sset _to_ascii
    (Ecast (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
      (tptr (Tstruct _CRISPyASCIIObject noattr))))
  (Ssequence
    (Sset _from_ascii
      (Ecast (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
        (tptr (Tstruct _CRISPyASCIIObject noattr))))
    (Ssequence
      (Ssequence
        (Sset _t'7
          (Efield
            (Efield
              (Ederef
                (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                (Tstruct _CRISPyASCIIObject noattr)) _state
              (Tstruct _CRISUnicodeState noattr)) _compact tint))
        (Sifthenelse (Etempvar _t'7 tint)
          (Ssequence
            (Sset _t'8
              (Efield
                (Efield
                  (Ederef
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Tstruct _CRISPyASCIIObject noattr)) _state
                  (Tstruct _CRISUnicodeState noattr)) _ascii tint))
            (Sifthenelse (Etempvar _t'8 tint)
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyASCIIObject noattr))) (tptr tvoid)))
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Ecast
                      (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                  (tptr tvoid)))))
          (Sset _to_data
            (Efield
              (Efield
                (Ederef
                  (Ecast
                    (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                    (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                  (Tstruct _CRISPyUnicodeObject noattr)) _data
                (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
      (Ssequence
        (Ssequence
          (Sset _t'5
            (Efield
              (Efield
                (Ederef
                  (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                  (Tstruct _CRISPyASCIIObject noattr)) _state
                (Tstruct _CRISUnicodeState noattr)) _compact tint))
          (Sifthenelse (Etempvar _t'5 tint)
            (Ssequence
              (Sset _t'6
                (Efield
                  (Efield
                    (Ederef
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Tstruct _CRISPyASCIIObject noattr)) _state
                    (Tstruct _CRISUnicodeState noattr)) _ascii tint))
              (Sifthenelse (Etempvar _t'6 tint)
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (tptr tvoid)))
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Ecast
                        (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                        (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (tptr tvoid)))))
            (Sset _from_data
              (Efield
                (Efield
                  (Ederef
                    (Ecast
                      (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                    (Tstruct _CRISPyUnicodeObject noattr)) _data
                  (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
        (Ssequence
          (Sset _to (Ecast (Etempvar _to_data (tptr tvoid)) (tptr tuint)))
          (Ssequence
            (Sset _from
              (Ecast (Etempvar _from_data (tptr tvoid)) (tptr tuchar)))
            (Ssequence
              (Ssequence
                (Sset _t'4
                  (Ederef
                    (Ebinop Oadd (Etempvar _from (tptr tuchar))
                      (Econst_int (Int.repr 0) tint) (tptr tuchar)) tuchar))
                (Sassign
                  (Ederef
                    (Ebinop Oadd (Etempvar _to (tptr tuint))
                      (Econst_int (Int.repr 0) tint) (tptr tuint)) tuint)
                  (Etempvar _t'4 tuchar)))
              (Ssequence
                (Ssequence
                  (Sset _t'3
                    (Ederef
                      (Ebinop Oadd (Etempvar _from (tptr tuchar))
                        (Econst_int (Int.repr 1) tint) (tptr tuchar)) tuchar))
                  (Sassign
                    (Ederef
                      (Ebinop Oadd (Etempvar _to (tptr tuint))
                        (Econst_int (Int.repr 1) tint) (tptr tuint)) tuint)
                    (Etempvar _t'3 tuchar)))
                (Ssequence
                  (Ssequence
                    (Sset _t'2
                      (Ederef
                        (Ebinop Oadd (Etempvar _from (tptr tuchar))
                          (Econst_int (Int.repr 2) tint) (tptr tuchar))
                        tuchar))
                    (Sassign
                      (Ederef
                        (Ebinop Oadd (Etempvar _to (tptr tuint))
                          (Econst_int (Int.repr 2) tint) (tptr tuint)) tuint)
                      (Etempvar _t'2 tuchar)))
                  (Ssequence
                    (Sset _t'1
                      (Ederef
                        (Ebinop Oadd (Etempvar _from (tptr tuchar))
                          (Econst_int (Int.repr 3) tint) (tptr tuchar))
                        tuchar))
                    (Sassign
                      (Ederef
                        (Ebinop Oadd (Etempvar _to (tptr tuint))
                          (Econst_int (Int.repr 3) tint) (tptr tuint)) tuint)
                      (Etempvar _t'1 tuchar))))))))))))
|}.

Definition f__CRISCanonicalCopyFourObject2To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_object, (tptr (Tstruct _CRISPyObject noattr))) :: nil);
  fn_vars := nil;
  fn_temps := ((_to_data, (tptr tvoid)) :: (_from_data, (tptr tvoid)) ::
               (_to_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_from_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_to, (tptr tuint)) :: (_from, (tptr tushort)) ::
               (_t'8, tint) :: (_t'7, tint) :: (_t'6, tint) ::
               (_t'5, tint) :: (_t'4, tushort) :: (_t'3, tushort) ::
               (_t'2, tushort) :: (_t'1, tushort) :: nil);
  fn_body :=
(Ssequence
  (Sset _to_ascii
    (Ecast (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
      (tptr (Tstruct _CRISPyASCIIObject noattr))))
  (Ssequence
    (Sset _from_ascii
      (Ecast (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
        (tptr (Tstruct _CRISPyASCIIObject noattr))))
    (Ssequence
      (Ssequence
        (Sset _t'7
          (Efield
            (Efield
              (Ederef
                (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                (Tstruct _CRISPyASCIIObject noattr)) _state
              (Tstruct _CRISUnicodeState noattr)) _compact tint))
        (Sifthenelse (Etempvar _t'7 tint)
          (Ssequence
            (Sset _t'8
              (Efield
                (Efield
                  (Ederef
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Tstruct _CRISPyASCIIObject noattr)) _state
                  (Tstruct _CRISUnicodeState noattr)) _ascii tint))
            (Sifthenelse (Etempvar _t'8 tint)
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyASCIIObject noattr))) (tptr tvoid)))
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Ecast
                      (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                  (tptr tvoid)))))
          (Sset _to_data
            (Efield
              (Efield
                (Ederef
                  (Ecast
                    (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                    (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                  (Tstruct _CRISPyUnicodeObject noattr)) _data
                (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
      (Ssequence
        (Ssequence
          (Sset _t'5
            (Efield
              (Efield
                (Ederef
                  (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                  (Tstruct _CRISPyASCIIObject noattr)) _state
                (Tstruct _CRISUnicodeState noattr)) _compact tint))
          (Sifthenelse (Etempvar _t'5 tint)
            (Ssequence
              (Sset _t'6
                (Efield
                  (Efield
                    (Ederef
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Tstruct _CRISPyASCIIObject noattr)) _state
                    (Tstruct _CRISUnicodeState noattr)) _ascii tint))
              (Sifthenelse (Etempvar _t'6 tint)
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (tptr tvoid)))
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Ecast
                        (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                        (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (tptr tvoid)))))
            (Sset _from_data
              (Efield
                (Efield
                  (Ederef
                    (Ecast
                      (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                    (Tstruct _CRISPyUnicodeObject noattr)) _data
                  (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
        (Ssequence
          (Sset _to (Ecast (Etempvar _to_data (tptr tvoid)) (tptr tuint)))
          (Ssequence
            (Sset _from
              (Ecast (Etempvar _from_data (tptr tvoid)) (tptr tushort)))
            (Ssequence
              (Ssequence
                (Sset _t'4
                  (Ederef
                    (Ebinop Oadd (Etempvar _from (tptr tushort))
                      (Econst_int (Int.repr 0) tint) (tptr tushort)) tushort))
                (Sassign
                  (Ederef
                    (Ebinop Oadd (Etempvar _to (tptr tuint))
                      (Econst_int (Int.repr 0) tint) (tptr tuint)) tuint)
                  (Etempvar _t'4 tushort)))
              (Ssequence
                (Ssequence
                  (Sset _t'3
                    (Ederef
                      (Ebinop Oadd (Etempvar _from (tptr tushort))
                        (Econst_int (Int.repr 1) tint) (tptr tushort))
                      tushort))
                  (Sassign
                    (Ederef
                      (Ebinop Oadd (Etempvar _to (tptr tuint))
                        (Econst_int (Int.repr 1) tint) (tptr tuint)) tuint)
                    (Etempvar _t'3 tushort)))
                (Ssequence
                  (Ssequence
                    (Sset _t'2
                      (Ederef
                        (Ebinop Oadd (Etempvar _from (tptr tushort))
                          (Econst_int (Int.repr 2) tint) (tptr tushort))
                        tushort))
                    (Sassign
                      (Ederef
                        (Ebinop Oadd (Etempvar _to (tptr tuint))
                          (Econst_int (Int.repr 2) tint) (tptr tuint)) tuint)
                      (Etempvar _t'2 tushort)))
                  (Ssequence
                    (Sset _t'1
                      (Ederef
                        (Ebinop Oadd (Etempvar _from (tptr tushort))
                          (Econst_int (Int.repr 3) tint) (tptr tushort))
                        tushort))
                    (Sassign
                      (Ederef
                        (Ebinop Oadd (Etempvar _to (tptr tuint))
                          (Econst_int (Int.repr 3) tint) (tptr tuint)) tuint)
                      (Etempvar _t'1 tushort))))))))))))
|}.

Definition f__CRISCopyLoopObject1To2 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_start, tulong) :: (_to_start, tulong) ::
                (_how_many, tulong) :: nil);
  fn_vars := nil;
  fn_temps := ((_to_data, (tptr tvoid)) :: (_from_data, (tptr tvoid)) ::
               (_to_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_from_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_to, (tptr tushort)) :: (_iter, (tptr tuchar)) ::
               (_end, (tptr tuchar)) :: (_unrolled_count, tulong) ::
               (_unrolled_end, (tptr tuchar)) :: (_t'9, tint) ::
               (_t'8, tint) :: (_t'7, tint) :: (_t'6, tint) ::
               (_t'5, tuchar) :: (_t'4, tuchar) :: (_t'3, tuchar) ::
               (_t'2, tuchar) :: (_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Sset _to_ascii
    (Ecast (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
      (tptr (Tstruct _CRISPyASCIIObject noattr))))
  (Ssequence
    (Sset _from_ascii
      (Ecast (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
        (tptr (Tstruct _CRISPyASCIIObject noattr))))
    (Ssequence
      (Ssequence
        (Sset _t'8
          (Efield
            (Efield
              (Ederef
                (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                (Tstruct _CRISPyASCIIObject noattr)) _state
              (Tstruct _CRISUnicodeState noattr)) _compact tint))
        (Sifthenelse (Etempvar _t'8 tint)
          (Ssequence
            (Sset _t'9
              (Efield
                (Efield
                  (Ederef
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Tstruct _CRISPyASCIIObject noattr)) _state
                  (Tstruct _CRISUnicodeState noattr)) _ascii tint))
            (Sifthenelse (Etempvar _t'9 tint)
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyASCIIObject noattr))) (tptr tvoid)))
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Ecast
                      (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                  (tptr tvoid)))))
          (Sset _to_data
            (Efield
              (Efield
                (Ederef
                  (Ecast
                    (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                    (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                  (Tstruct _CRISPyUnicodeObject noattr)) _data
                (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
      (Ssequence
        (Ssequence
          (Sset _t'6
            (Efield
              (Efield
                (Ederef
                  (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                  (Tstruct _CRISPyASCIIObject noattr)) _state
                (Tstruct _CRISUnicodeState noattr)) _compact tint))
          (Sifthenelse (Etempvar _t'6 tint)
            (Ssequence
              (Sset _t'7
                (Efield
                  (Efield
                    (Ederef
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Tstruct _CRISPyASCIIObject noattr)) _state
                    (Tstruct _CRISUnicodeState noattr)) _ascii tint))
              (Sifthenelse (Etempvar _t'7 tint)
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (tptr tvoid)))
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Ecast
                        (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                        (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (tptr tvoid)))))
            (Sset _from_data
              (Efield
                (Efield
                  (Ederef
                    (Ecast
                      (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                    (Tstruct _CRISPyUnicodeObject noattr)) _data
                  (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
        (Ssequence
          (Sset _to
            (Ebinop Oadd
              (Ecast (Etempvar _to_data (tptr tvoid)) (tptr tushort))
              (Etempvar _to_start tulong) (tptr tushort)))
          (Ssequence
            (Sset _iter
              (Ebinop Oadd
                (Ecast (Etempvar _from_data (tptr tvoid)) (tptr tuchar))
                (Etempvar _from_start tulong) (tptr tuchar)))
            (Ssequence
              (Sset _end
                (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                  (Etempvar _how_many tulong) (tptr tuchar)))
              (Ssequence
                (Sset _unrolled_count
                  (Ebinop Osub (Etempvar _how_many tulong)
                    (Ebinop Omod (Etempvar _how_many tulong)
                      (Econst_long (Int64.repr 4) tulong) tulong) tulong))
                (Ssequence
                  (Sset _unrolled_end
                    (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                      (Etempvar _unrolled_count tulong) (tptr tuchar)))
                  (Ssequence
                    (Swhile
                      (Ebinop Olt (Etempvar _iter (tptr tuchar))
                        (Etempvar _unrolled_end (tptr tuchar)) tint)
                      (Ssequence
                        (Ssequence
                          (Sset _t'5
                            (Ederef
                              (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                (Econst_int (Int.repr 0) tint) (tptr tuchar))
                              tuchar))
                          (Sassign
                            (Ederef
                              (Ebinop Oadd (Etempvar _to (tptr tushort))
                                (Econst_int (Int.repr 0) tint)
                                (tptr tushort)) tushort)
                            (Etempvar _t'5 tuchar)))
                        (Ssequence
                          (Ssequence
                            (Sset _t'4
                              (Ederef
                                (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                  (Econst_int (Int.repr 1) tint)
                                  (tptr tuchar)) tuchar))
                            (Sassign
                              (Ederef
                                (Ebinop Oadd (Etempvar _to (tptr tushort))
                                  (Econst_int (Int.repr 1) tint)
                                  (tptr tushort)) tushort)
                              (Etempvar _t'4 tuchar)))
                          (Ssequence
                            (Ssequence
                              (Sset _t'3
                                (Ederef
                                  (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                    (Econst_int (Int.repr 2) tint)
                                    (tptr tuchar)) tuchar))
                              (Sassign
                                (Ederef
                                  (Ebinop Oadd (Etempvar _to (tptr tushort))
                                    (Econst_int (Int.repr 2) tint)
                                    (tptr tushort)) tushort)
                                (Etempvar _t'3 tuchar)))
                            (Ssequence
                              (Ssequence
                                (Sset _t'2
                                  (Ederef
                                    (Ebinop Oadd
                                      (Etempvar _iter (tptr tuchar))
                                      (Econst_int (Int.repr 3) tint)
                                      (tptr tuchar)) tuchar))
                                (Sassign
                                  (Ederef
                                    (Ebinop Oadd
                                      (Etempvar _to (tptr tushort))
                                      (Econst_int (Int.repr 3) tint)
                                      (tptr tushort)) tushort)
                                  (Etempvar _t'2 tuchar)))
                              (Ssequence
                                (Sset _iter
                                  (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                    (Econst_int (Int.repr 4) tint)
                                    (tptr tuchar)))
                                (Sset _to
                                  (Ebinop Oadd (Etempvar _to (tptr tushort))
                                    (Econst_int (Int.repr 4) tint)
                                    (tptr tushort)))))))))
                    (Swhile
                      (Ebinop Olt (Etempvar _iter (tptr tuchar))
                        (Etempvar _end (tptr tuchar)) tint)
                      (Ssequence
                        (Ssequence
                          (Sset _t'1
                            (Ederef (Etempvar _iter (tptr tuchar)) tuchar))
                          (Sassign
                            (Ederef (Etempvar _to (tptr tushort)) tushort)
                            (Etempvar _t'1 tuchar)))
                        (Ssequence
                          (Sset _to
                            (Ebinop Oadd (Etempvar _to (tptr tushort))
                              (Econst_int (Int.repr 1) tint) (tptr tushort)))
                          (Sset _iter
                            (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                              (Econst_int (Int.repr 1) tint) (tptr tuchar))))))))))))))))
|}.

Definition f__CRISCopyLoopObject1To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_start, tulong) :: (_to_start, tulong) ::
                (_how_many, tulong) :: nil);
  fn_vars := nil;
  fn_temps := ((_to_data, (tptr tvoid)) :: (_from_data, (tptr tvoid)) ::
               (_to_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_from_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_to, (tptr tuint)) :: (_iter, (tptr tuchar)) ::
               (_end, (tptr tuchar)) :: (_unrolled_count, tulong) ::
               (_unrolled_end, (tptr tuchar)) :: (_t'9, tint) ::
               (_t'8, tint) :: (_t'7, tint) :: (_t'6, tint) ::
               (_t'5, tuchar) :: (_t'4, tuchar) :: (_t'3, tuchar) ::
               (_t'2, tuchar) :: (_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Sset _to_ascii
    (Ecast (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
      (tptr (Tstruct _CRISPyASCIIObject noattr))))
  (Ssequence
    (Sset _from_ascii
      (Ecast (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
        (tptr (Tstruct _CRISPyASCIIObject noattr))))
    (Ssequence
      (Ssequence
        (Sset _t'8
          (Efield
            (Efield
              (Ederef
                (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                (Tstruct _CRISPyASCIIObject noattr)) _state
              (Tstruct _CRISUnicodeState noattr)) _compact tint))
        (Sifthenelse (Etempvar _t'8 tint)
          (Ssequence
            (Sset _t'9
              (Efield
                (Efield
                  (Ederef
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Tstruct _CRISPyASCIIObject noattr)) _state
                  (Tstruct _CRISUnicodeState noattr)) _ascii tint))
            (Sifthenelse (Etempvar _t'9 tint)
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyASCIIObject noattr))) (tptr tvoid)))
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Ecast
                      (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                  (tptr tvoid)))))
          (Sset _to_data
            (Efield
              (Efield
                (Ederef
                  (Ecast
                    (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                    (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                  (Tstruct _CRISPyUnicodeObject noattr)) _data
                (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
      (Ssequence
        (Ssequence
          (Sset _t'6
            (Efield
              (Efield
                (Ederef
                  (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                  (Tstruct _CRISPyASCIIObject noattr)) _state
                (Tstruct _CRISUnicodeState noattr)) _compact tint))
          (Sifthenelse (Etempvar _t'6 tint)
            (Ssequence
              (Sset _t'7
                (Efield
                  (Efield
                    (Ederef
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Tstruct _CRISPyASCIIObject noattr)) _state
                    (Tstruct _CRISUnicodeState noattr)) _ascii tint))
              (Sifthenelse (Etempvar _t'7 tint)
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (tptr tvoid)))
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Ecast
                        (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                        (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (tptr tvoid)))))
            (Sset _from_data
              (Efield
                (Efield
                  (Ederef
                    (Ecast
                      (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                    (Tstruct _CRISPyUnicodeObject noattr)) _data
                  (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
        (Ssequence
          (Sset _to
            (Ebinop Oadd
              (Ecast (Etempvar _to_data (tptr tvoid)) (tptr tuint))
              (Etempvar _to_start tulong) (tptr tuint)))
          (Ssequence
            (Sset _iter
              (Ebinop Oadd
                (Ecast (Etempvar _from_data (tptr tvoid)) (tptr tuchar))
                (Etempvar _from_start tulong) (tptr tuchar)))
            (Ssequence
              (Sset _end
                (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                  (Etempvar _how_many tulong) (tptr tuchar)))
              (Ssequence
                (Sset _unrolled_count
                  (Ebinop Osub (Etempvar _how_many tulong)
                    (Ebinop Omod (Etempvar _how_many tulong)
                      (Econst_long (Int64.repr 4) tulong) tulong) tulong))
                (Ssequence
                  (Sset _unrolled_end
                    (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                      (Etempvar _unrolled_count tulong) (tptr tuchar)))
                  (Ssequence
                    (Swhile
                      (Ebinop Olt (Etempvar _iter (tptr tuchar))
                        (Etempvar _unrolled_end (tptr tuchar)) tint)
                      (Ssequence
                        (Ssequence
                          (Sset _t'5
                            (Ederef
                              (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                (Econst_int (Int.repr 0) tint) (tptr tuchar))
                              tuchar))
                          (Sassign
                            (Ederef
                              (Ebinop Oadd (Etempvar _to (tptr tuint))
                                (Econst_int (Int.repr 0) tint) (tptr tuint))
                              tuint) (Etempvar _t'5 tuchar)))
                        (Ssequence
                          (Ssequence
                            (Sset _t'4
                              (Ederef
                                (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                  (Econst_int (Int.repr 1) tint)
                                  (tptr tuchar)) tuchar))
                            (Sassign
                              (Ederef
                                (Ebinop Oadd (Etempvar _to (tptr tuint))
                                  (Econst_int (Int.repr 1) tint)
                                  (tptr tuint)) tuint)
                              (Etempvar _t'4 tuchar)))
                          (Ssequence
                            (Ssequence
                              (Sset _t'3
                                (Ederef
                                  (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                    (Econst_int (Int.repr 2) tint)
                                    (tptr tuchar)) tuchar))
                              (Sassign
                                (Ederef
                                  (Ebinop Oadd (Etempvar _to (tptr tuint))
                                    (Econst_int (Int.repr 2) tint)
                                    (tptr tuint)) tuint)
                                (Etempvar _t'3 tuchar)))
                            (Ssequence
                              (Ssequence
                                (Sset _t'2
                                  (Ederef
                                    (Ebinop Oadd
                                      (Etempvar _iter (tptr tuchar))
                                      (Econst_int (Int.repr 3) tint)
                                      (tptr tuchar)) tuchar))
                                (Sassign
                                  (Ederef
                                    (Ebinop Oadd (Etempvar _to (tptr tuint))
                                      (Econst_int (Int.repr 3) tint)
                                      (tptr tuint)) tuint)
                                  (Etempvar _t'2 tuchar)))
                              (Ssequence
                                (Sset _iter
                                  (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                    (Econst_int (Int.repr 4) tint)
                                    (tptr tuchar)))
                                (Sset _to
                                  (Ebinop Oadd (Etempvar _to (tptr tuint))
                                    (Econst_int (Int.repr 4) tint)
                                    (tptr tuint)))))))))
                    (Swhile
                      (Ebinop Olt (Etempvar _iter (tptr tuchar))
                        (Etempvar _end (tptr tuchar)) tint)
                      (Ssequence
                        (Ssequence
                          (Sset _t'1
                            (Ederef (Etempvar _iter (tptr tuchar)) tuchar))
                          (Sassign (Ederef (Etempvar _to (tptr tuint)) tuint)
                            (Etempvar _t'1 tuchar)))
                        (Ssequence
                          (Sset _to
                            (Ebinop Oadd (Etempvar _to (tptr tuint))
                              (Econst_int (Int.repr 1) tint) (tptr tuint)))
                          (Sset _iter
                            (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                              (Econst_int (Int.repr 1) tint) (tptr tuchar))))))))))))))))
|}.

Definition f__CRISCopyLoopObject2To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_start, tulong) :: (_to_start, tulong) ::
                (_how_many, tulong) :: nil);
  fn_vars := nil;
  fn_temps := ((_to_data, (tptr tvoid)) :: (_from_data, (tptr tvoid)) ::
               (_to_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_from_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_to, (tptr tuint)) :: (_iter, (tptr tushort)) ::
               (_end, (tptr tushort)) :: (_unrolled_count, tulong) ::
               (_unrolled_end, (tptr tushort)) :: (_t'9, tint) ::
               (_t'8, tint) :: (_t'7, tint) :: (_t'6, tint) ::
               (_t'5, tushort) :: (_t'4, tushort) :: (_t'3, tushort) ::
               (_t'2, tushort) :: (_t'1, tushort) :: nil);
  fn_body :=
(Ssequence
  (Sset _to_ascii
    (Ecast (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
      (tptr (Tstruct _CRISPyASCIIObject noattr))))
  (Ssequence
    (Sset _from_ascii
      (Ecast (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
        (tptr (Tstruct _CRISPyASCIIObject noattr))))
    (Ssequence
      (Ssequence
        (Sset _t'8
          (Efield
            (Efield
              (Ederef
                (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                (Tstruct _CRISPyASCIIObject noattr)) _state
              (Tstruct _CRISUnicodeState noattr)) _compact tint))
        (Sifthenelse (Etempvar _t'8 tint)
          (Ssequence
            (Sset _t'9
              (Efield
                (Efield
                  (Ederef
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Tstruct _CRISPyASCIIObject noattr)) _state
                  (Tstruct _CRISUnicodeState noattr)) _ascii tint))
            (Sifthenelse (Etempvar _t'9 tint)
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyASCIIObject noattr))) (tptr tvoid)))
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Ecast
                      (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                  (tptr tvoid)))))
          (Sset _to_data
            (Efield
              (Efield
                (Ederef
                  (Ecast
                    (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                    (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                  (Tstruct _CRISPyUnicodeObject noattr)) _data
                (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
      (Ssequence
        (Ssequence
          (Sset _t'6
            (Efield
              (Efield
                (Ederef
                  (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                  (Tstruct _CRISPyASCIIObject noattr)) _state
                (Tstruct _CRISUnicodeState noattr)) _compact tint))
          (Sifthenelse (Etempvar _t'6 tint)
            (Ssequence
              (Sset _t'7
                (Efield
                  (Efield
                    (Ederef
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Tstruct _CRISPyASCIIObject noattr)) _state
                    (Tstruct _CRISUnicodeState noattr)) _ascii tint))
              (Sifthenelse (Etempvar _t'7 tint)
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (tptr tvoid)))
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Ecast
                        (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                        (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (tptr tvoid)))))
            (Sset _from_data
              (Efield
                (Efield
                  (Ederef
                    (Ecast
                      (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                    (Tstruct _CRISPyUnicodeObject noattr)) _data
                  (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
        (Ssequence
          (Sset _to
            (Ebinop Oadd
              (Ecast (Etempvar _to_data (tptr tvoid)) (tptr tuint))
              (Etempvar _to_start tulong) (tptr tuint)))
          (Ssequence
            (Sset _iter
              (Ebinop Oadd
                (Ecast (Etempvar _from_data (tptr tvoid)) (tptr tushort))
                (Etempvar _from_start tulong) (tptr tushort)))
            (Ssequence
              (Sset _end
                (Ebinop Oadd (Etempvar _iter (tptr tushort))
                  (Etempvar _how_many tulong) (tptr tushort)))
              (Ssequence
                (Sset _unrolled_count
                  (Ebinop Osub (Etempvar _how_many tulong)
                    (Ebinop Omod (Etempvar _how_many tulong)
                      (Econst_long (Int64.repr 4) tulong) tulong) tulong))
                (Ssequence
                  (Sset _unrolled_end
                    (Ebinop Oadd (Etempvar _iter (tptr tushort))
                      (Etempvar _unrolled_count tulong) (tptr tushort)))
                  (Ssequence
                    (Swhile
                      (Ebinop Olt (Etempvar _iter (tptr tushort))
                        (Etempvar _unrolled_end (tptr tushort)) tint)
                      (Ssequence
                        (Ssequence
                          (Sset _t'5
                            (Ederef
                              (Ebinop Oadd (Etempvar _iter (tptr tushort))
                                (Econst_int (Int.repr 0) tint)
                                (tptr tushort)) tushort))
                          (Sassign
                            (Ederef
                              (Ebinop Oadd (Etempvar _to (tptr tuint))
                                (Econst_int (Int.repr 0) tint) (tptr tuint))
                              tuint) (Etempvar _t'5 tushort)))
                        (Ssequence
                          (Ssequence
                            (Sset _t'4
                              (Ederef
                                (Ebinop Oadd (Etempvar _iter (tptr tushort))
                                  (Econst_int (Int.repr 1) tint)
                                  (tptr tushort)) tushort))
                            (Sassign
                              (Ederef
                                (Ebinop Oadd (Etempvar _to (tptr tuint))
                                  (Econst_int (Int.repr 1) tint)
                                  (tptr tuint)) tuint)
                              (Etempvar _t'4 tushort)))
                          (Ssequence
                            (Ssequence
                              (Sset _t'3
                                (Ederef
                                  (Ebinop Oadd
                                    (Etempvar _iter (tptr tushort))
                                    (Econst_int (Int.repr 2) tint)
                                    (tptr tushort)) tushort))
                              (Sassign
                                (Ederef
                                  (Ebinop Oadd (Etempvar _to (tptr tuint))
                                    (Econst_int (Int.repr 2) tint)
                                    (tptr tuint)) tuint)
                                (Etempvar _t'3 tushort)))
                            (Ssequence
                              (Ssequence
                                (Sset _t'2
                                  (Ederef
                                    (Ebinop Oadd
                                      (Etempvar _iter (tptr tushort))
                                      (Econst_int (Int.repr 3) tint)
                                      (tptr tushort)) tushort))
                                (Sassign
                                  (Ederef
                                    (Ebinop Oadd (Etempvar _to (tptr tuint))
                                      (Econst_int (Int.repr 3) tint)
                                      (tptr tuint)) tuint)
                                  (Etempvar _t'2 tushort)))
                              (Ssequence
                                (Sset _iter
                                  (Ebinop Oadd
                                    (Etempvar _iter (tptr tushort))
                                    (Econst_int (Int.repr 4) tint)
                                    (tptr tushort)))
                                (Sset _to
                                  (Ebinop Oadd (Etempvar _to (tptr tuint))
                                    (Econst_int (Int.repr 4) tint)
                                    (tptr tuint)))))))))
                    (Swhile
                      (Ebinop Olt (Etempvar _iter (tptr tushort))
                        (Etempvar _end (tptr tushort)) tint)
                      (Ssequence
                        (Ssequence
                          (Sset _t'1
                            (Ederef (Etempvar _iter (tptr tushort)) tushort))
                          (Sassign (Ederef (Etempvar _to (tptr tuint)) tuint)
                            (Etempvar _t'1 tushort)))
                        (Ssequence
                          (Sset _to
                            (Ebinop Oadd (Etempvar _to (tptr tuint))
                              (Econst_int (Int.repr 1) tint) (tptr tuint)))
                          (Sset _iter
                            (Ebinop Oadd (Etempvar _iter (tptr tushort))
                              (Econst_int (Int.repr 1) tint) (tptr tushort))))))))))))))))
|}.

Definition f__CRISCanonicalCopyLoopObject1To2 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_start, tulong) :: (_to_start, tulong) ::
                (_how_many, tulong) :: nil);
  fn_vars := nil;
  fn_temps := ((_to_data, (tptr tvoid)) :: (_from_data, (tptr tvoid)) ::
               (_to_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_from_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_to, (tptr tushort)) :: (_iter, (tptr tuchar)) ::
               (_end, (tptr tuchar)) :: (_unrolled_count, tulong) ::
               (_unrolled_end, (tptr tuchar)) :: (_t'9, tint) ::
               (_t'8, tint) :: (_t'7, tint) :: (_t'6, tint) ::
               (_t'5, tuchar) :: (_t'4, tuchar) :: (_t'3, tuchar) ::
               (_t'2, tuchar) :: (_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Sset _to_ascii
    (Ecast (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
      (tptr (Tstruct _CRISPyASCIIObject noattr))))
  (Ssequence
    (Sset _from_ascii
      (Ecast (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
        (tptr (Tstruct _CRISPyASCIIObject noattr))))
    (Ssequence
      (Ssequence
        (Sset _t'8
          (Efield
            (Efield
              (Ederef
                (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                (Tstruct _CRISPyASCIIObject noattr)) _state
              (Tstruct _CRISUnicodeState noattr)) _compact tint))
        (Sifthenelse (Etempvar _t'8 tint)
          (Ssequence
            (Sset _t'9
              (Efield
                (Efield
                  (Ederef
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Tstruct _CRISPyASCIIObject noattr)) _state
                  (Tstruct _CRISUnicodeState noattr)) _ascii tint))
            (Sifthenelse (Etempvar _t'9 tint)
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyASCIIObject noattr))) (tptr tvoid)))
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Ecast
                      (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                  (tptr tvoid)))))
          (Sset _to_data
            (Efield
              (Efield
                (Ederef
                  (Ecast
                    (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                    (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                  (Tstruct _CRISPyUnicodeObject noattr)) _data
                (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
      (Ssequence
        (Ssequence
          (Sset _t'6
            (Efield
              (Efield
                (Ederef
                  (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                  (Tstruct _CRISPyASCIIObject noattr)) _state
                (Tstruct _CRISUnicodeState noattr)) _compact tint))
          (Sifthenelse (Etempvar _t'6 tint)
            (Ssequence
              (Sset _t'7
                (Efield
                  (Efield
                    (Ederef
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Tstruct _CRISPyASCIIObject noattr)) _state
                    (Tstruct _CRISUnicodeState noattr)) _ascii tint))
              (Sifthenelse (Etempvar _t'7 tint)
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (tptr tvoid)))
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Ecast
                        (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                        (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (tptr tvoid)))))
            (Sset _from_data
              (Efield
                (Efield
                  (Ederef
                    (Ecast
                      (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                    (Tstruct _CRISPyUnicodeObject noattr)) _data
                  (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
        (Ssequence
          (Sset _to
            (Ebinop Oadd
              (Ecast (Etempvar _to_data (tptr tvoid)) (tptr tushort))
              (Etempvar _to_start tulong) (tptr tushort)))
          (Ssequence
            (Sset _iter
              (Ebinop Oadd
                (Ecast (Etempvar _from_data (tptr tvoid)) (tptr tuchar))
                (Etempvar _from_start tulong) (tptr tuchar)))
            (Ssequence
              (Sset _end
                (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                  (Etempvar _how_many tulong) (tptr tuchar)))
              (Ssequence
                (Sset _unrolled_count
                  (Ebinop Osub (Etempvar _how_many tulong)
                    (Ebinop Omod (Etempvar _how_many tulong)
                      (Econst_long (Int64.repr 4) tulong) tulong) tulong))
                (Ssequence
                  (Sset _unrolled_end
                    (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                      (Etempvar _unrolled_count tulong) (tptr tuchar)))
                  (Ssequence
                    (Swhile
                      (Ebinop Olt (Etempvar _iter (tptr tuchar))
                        (Etempvar _unrolled_end (tptr tuchar)) tint)
                      (Ssequence
                        (Ssequence
                          (Sset _t'5
                            (Ederef
                              (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                (Econst_int (Int.repr 0) tint) (tptr tuchar))
                              tuchar))
                          (Sassign
                            (Ederef
                              (Ebinop Oadd (Etempvar _to (tptr tushort))
                                (Econst_int (Int.repr 0) tint)
                                (tptr tushort)) tushort)
                            (Etempvar _t'5 tuchar)))
                        (Ssequence
                          (Ssequence
                            (Sset _t'4
                              (Ederef
                                (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                  (Econst_int (Int.repr 1) tint)
                                  (tptr tuchar)) tuchar))
                            (Sassign
                              (Ederef
                                (Ebinop Oadd (Etempvar _to (tptr tushort))
                                  (Econst_int (Int.repr 1) tint)
                                  (tptr tushort)) tushort)
                              (Etempvar _t'4 tuchar)))
                          (Ssequence
                            (Ssequence
                              (Sset _t'3
                                (Ederef
                                  (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                    (Econst_int (Int.repr 2) tint)
                                    (tptr tuchar)) tuchar))
                              (Sassign
                                (Ederef
                                  (Ebinop Oadd (Etempvar _to (tptr tushort))
                                    (Econst_int (Int.repr 2) tint)
                                    (tptr tushort)) tushort)
                                (Etempvar _t'3 tuchar)))
                            (Ssequence
                              (Ssequence
                                (Sset _t'2
                                  (Ederef
                                    (Ebinop Oadd
                                      (Etempvar _iter (tptr tuchar))
                                      (Econst_int (Int.repr 3) tint)
                                      (tptr tuchar)) tuchar))
                                (Sassign
                                  (Ederef
                                    (Ebinop Oadd
                                      (Etempvar _to (tptr tushort))
                                      (Econst_int (Int.repr 3) tint)
                                      (tptr tushort)) tushort)
                                  (Etempvar _t'2 tuchar)))
                              (Ssequence
                                (Sset _iter
                                  (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                    (Econst_int (Int.repr 4) tint)
                                    (tptr tuchar)))
                                (Sset _to
                                  (Ebinop Oadd (Etempvar _to (tptr tushort))
                                    (Econst_int (Int.repr 4) tint)
                                    (tptr tushort)))))))))
                    (Swhile
                      (Ebinop Olt (Etempvar _iter (tptr tuchar))
                        (Etempvar _end (tptr tuchar)) tint)
                      (Ssequence
                        (Ssequence
                          (Sset _t'1
                            (Ederef (Etempvar _iter (tptr tuchar)) tuchar))
                          (Sassign
                            (Ederef (Etempvar _to (tptr tushort)) tushort)
                            (Etempvar _t'1 tuchar)))
                        (Ssequence
                          (Sset _to
                            (Ebinop Oadd (Etempvar _to (tptr tushort))
                              (Econst_int (Int.repr 1) tint) (tptr tushort)))
                          (Sset _iter
                            (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                              (Econst_int (Int.repr 1) tint) (tptr tuchar))))))))))))))))
|}.

Definition f__CRISCanonicalCopyLoopObject1To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_start, tulong) :: (_to_start, tulong) ::
                (_how_many, tulong) :: nil);
  fn_vars := nil;
  fn_temps := ((_to_data, (tptr tvoid)) :: (_from_data, (tptr tvoid)) ::
               (_to_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_from_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_to, (tptr tuint)) :: (_iter, (tptr tuchar)) ::
               (_end, (tptr tuchar)) :: (_unrolled_count, tulong) ::
               (_unrolled_end, (tptr tuchar)) :: (_t'9, tint) ::
               (_t'8, tint) :: (_t'7, tint) :: (_t'6, tint) ::
               (_t'5, tuchar) :: (_t'4, tuchar) :: (_t'3, tuchar) ::
               (_t'2, tuchar) :: (_t'1, tuchar) :: nil);
  fn_body :=
(Ssequence
  (Sset _to_ascii
    (Ecast (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
      (tptr (Tstruct _CRISPyASCIIObject noattr))))
  (Ssequence
    (Sset _from_ascii
      (Ecast (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
        (tptr (Tstruct _CRISPyASCIIObject noattr))))
    (Ssequence
      (Ssequence
        (Sset _t'8
          (Efield
            (Efield
              (Ederef
                (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                (Tstruct _CRISPyASCIIObject noattr)) _state
              (Tstruct _CRISUnicodeState noattr)) _compact tint))
        (Sifthenelse (Etempvar _t'8 tint)
          (Ssequence
            (Sset _t'9
              (Efield
                (Efield
                  (Ederef
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Tstruct _CRISPyASCIIObject noattr)) _state
                  (Tstruct _CRISUnicodeState noattr)) _ascii tint))
            (Sifthenelse (Etempvar _t'9 tint)
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyASCIIObject noattr))) (tptr tvoid)))
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Ecast
                      (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                  (tptr tvoid)))))
          (Sset _to_data
            (Efield
              (Efield
                (Ederef
                  (Ecast
                    (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                    (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                  (Tstruct _CRISPyUnicodeObject noattr)) _data
                (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
      (Ssequence
        (Ssequence
          (Sset _t'6
            (Efield
              (Efield
                (Ederef
                  (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                  (Tstruct _CRISPyASCIIObject noattr)) _state
                (Tstruct _CRISUnicodeState noattr)) _compact tint))
          (Sifthenelse (Etempvar _t'6 tint)
            (Ssequence
              (Sset _t'7
                (Efield
                  (Efield
                    (Ederef
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Tstruct _CRISPyASCIIObject noattr)) _state
                    (Tstruct _CRISUnicodeState noattr)) _ascii tint))
              (Sifthenelse (Etempvar _t'7 tint)
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (tptr tvoid)))
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Ecast
                        (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                        (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (tptr tvoid)))))
            (Sset _from_data
              (Efield
                (Efield
                  (Ederef
                    (Ecast
                      (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                    (Tstruct _CRISPyUnicodeObject noattr)) _data
                  (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
        (Ssequence
          (Sset _to
            (Ebinop Oadd
              (Ecast (Etempvar _to_data (tptr tvoid)) (tptr tuint))
              (Etempvar _to_start tulong) (tptr tuint)))
          (Ssequence
            (Sset _iter
              (Ebinop Oadd
                (Ecast (Etempvar _from_data (tptr tvoid)) (tptr tuchar))
                (Etempvar _from_start tulong) (tptr tuchar)))
            (Ssequence
              (Sset _end
                (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                  (Etempvar _how_many tulong) (tptr tuchar)))
              (Ssequence
                (Sset _unrolled_count
                  (Ebinop Osub (Etempvar _how_many tulong)
                    (Ebinop Omod (Etempvar _how_many tulong)
                      (Econst_long (Int64.repr 4) tulong) tulong) tulong))
                (Ssequence
                  (Sset _unrolled_end
                    (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                      (Etempvar _unrolled_count tulong) (tptr tuchar)))
                  (Ssequence
                    (Swhile
                      (Ebinop Olt (Etempvar _iter (tptr tuchar))
                        (Etempvar _unrolled_end (tptr tuchar)) tint)
                      (Ssequence
                        (Ssequence
                          (Sset _t'5
                            (Ederef
                              (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                (Econst_int (Int.repr 0) tint) (tptr tuchar))
                              tuchar))
                          (Sassign
                            (Ederef
                              (Ebinop Oadd (Etempvar _to (tptr tuint))
                                (Econst_int (Int.repr 0) tint) (tptr tuint))
                              tuint) (Etempvar _t'5 tuchar)))
                        (Ssequence
                          (Ssequence
                            (Sset _t'4
                              (Ederef
                                (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                  (Econst_int (Int.repr 1) tint)
                                  (tptr tuchar)) tuchar))
                            (Sassign
                              (Ederef
                                (Ebinop Oadd (Etempvar _to (tptr tuint))
                                  (Econst_int (Int.repr 1) tint)
                                  (tptr tuint)) tuint)
                              (Etempvar _t'4 tuchar)))
                          (Ssequence
                            (Ssequence
                              (Sset _t'3
                                (Ederef
                                  (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                    (Econst_int (Int.repr 2) tint)
                                    (tptr tuchar)) tuchar))
                              (Sassign
                                (Ederef
                                  (Ebinop Oadd (Etempvar _to (tptr tuint))
                                    (Econst_int (Int.repr 2) tint)
                                    (tptr tuint)) tuint)
                                (Etempvar _t'3 tuchar)))
                            (Ssequence
                              (Ssequence
                                (Sset _t'2
                                  (Ederef
                                    (Ebinop Oadd
                                      (Etempvar _iter (tptr tuchar))
                                      (Econst_int (Int.repr 3) tint)
                                      (tptr tuchar)) tuchar))
                                (Sassign
                                  (Ederef
                                    (Ebinop Oadd (Etempvar _to (tptr tuint))
                                      (Econst_int (Int.repr 3) tint)
                                      (tptr tuint)) tuint)
                                  (Etempvar _t'2 tuchar)))
                              (Ssequence
                                (Sset _iter
                                  (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                                    (Econst_int (Int.repr 4) tint)
                                    (tptr tuchar)))
                                (Sset _to
                                  (Ebinop Oadd (Etempvar _to (tptr tuint))
                                    (Econst_int (Int.repr 4) tint)
                                    (tptr tuint)))))))))
                    (Swhile
                      (Ebinop Olt (Etempvar _iter (tptr tuchar))
                        (Etempvar _end (tptr tuchar)) tint)
                      (Ssequence
                        (Ssequence
                          (Sset _t'1
                            (Ederef (Etempvar _iter (tptr tuchar)) tuchar))
                          (Sassign (Ederef (Etempvar _to (tptr tuint)) tuint)
                            (Etempvar _t'1 tuchar)))
                        (Ssequence
                          (Sset _to
                            (Ebinop Oadd (Etempvar _to (tptr tuint))
                              (Econst_int (Int.repr 1) tint) (tptr tuint)))
                          (Sset _iter
                            (Ebinop Oadd (Etempvar _iter (tptr tuchar))
                              (Econst_int (Int.repr 1) tint) (tptr tuchar))))))))))))))))
|}.

Definition f__CRISCanonicalCopyLoopObject2To4 := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_start, tulong) :: (_to_start, tulong) ::
                (_how_many, tulong) :: nil);
  fn_vars := nil;
  fn_temps := ((_to_data, (tptr tvoid)) :: (_from_data, (tptr tvoid)) ::
               (_to_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_from_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_to, (tptr tuint)) :: (_iter, (tptr tushort)) ::
               (_end, (tptr tushort)) :: (_unrolled_count, tulong) ::
               (_unrolled_end, (tptr tushort)) :: (_t'9, tint) ::
               (_t'8, tint) :: (_t'7, tint) :: (_t'6, tint) ::
               (_t'5, tushort) :: (_t'4, tushort) :: (_t'3, tushort) ::
               (_t'2, tushort) :: (_t'1, tushort) :: nil);
  fn_body :=
(Ssequence
  (Sset _to_ascii
    (Ecast (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
      (tptr (Tstruct _CRISPyASCIIObject noattr))))
  (Ssequence
    (Sset _from_ascii
      (Ecast (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
        (tptr (Tstruct _CRISPyASCIIObject noattr))))
    (Ssequence
      (Ssequence
        (Sset _t'8
          (Efield
            (Efield
              (Ederef
                (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                (Tstruct _CRISPyASCIIObject noattr)) _state
              (Tstruct _CRISUnicodeState noattr)) _compact tint))
        (Sifthenelse (Etempvar _t'8 tint)
          (Ssequence
            (Sset _t'9
              (Efield
                (Efield
                  (Ederef
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Tstruct _CRISPyASCIIObject noattr)) _state
                  (Tstruct _CRISUnicodeState noattr)) _ascii tint))
            (Sifthenelse (Etempvar _t'9 tint)
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyASCIIObject noattr))) (tptr tvoid)))
              (Sset _to_data
                (Ecast
                  (Ebinop Oadd
                    (Ecast
                      (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (Econst_int (Int.repr 1) tint)
                    (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                  (tptr tvoid)))))
          (Sset _to_data
            (Efield
              (Efield
                (Ederef
                  (Ecast
                    (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                    (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                  (Tstruct _CRISPyUnicodeObject noattr)) _data
                (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
      (Ssequence
        (Ssequence
          (Sset _t'6
            (Efield
              (Efield
                (Ederef
                  (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                  (Tstruct _CRISPyASCIIObject noattr)) _state
                (Tstruct _CRISUnicodeState noattr)) _compact tint))
          (Sifthenelse (Etempvar _t'6 tint)
            (Ssequence
              (Sset _t'7
                (Efield
                  (Efield
                    (Ederef
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Tstruct _CRISPyASCIIObject noattr)) _state
                    (Tstruct _CRISUnicodeState noattr)) _ascii tint))
              (Sifthenelse (Etempvar _t'7 tint)
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (tptr tvoid)))
                (Sset _from_data
                  (Ecast
                    (Ebinop Oadd
                      (Ecast
                        (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                        (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                      (Econst_int (Int.repr 1) tint)
                      (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                    (tptr tvoid)))))
            (Sset _from_data
              (Efield
                (Efield
                  (Ederef
                    (Ecast
                      (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                      (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                    (Tstruct _CRISPyUnicodeObject noattr)) _data
                  (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
        (Ssequence
          (Sset _to
            (Ebinop Oadd
              (Ecast (Etempvar _to_data (tptr tvoid)) (tptr tuint))
              (Etempvar _to_start tulong) (tptr tuint)))
          (Ssequence
            (Sset _iter
              (Ebinop Oadd
                (Ecast (Etempvar _from_data (tptr tvoid)) (tptr tushort))
                (Etempvar _from_start tulong) (tptr tushort)))
            (Ssequence
              (Sset _end
                (Ebinop Oadd (Etempvar _iter (tptr tushort))
                  (Etempvar _how_many tulong) (tptr tushort)))
              (Ssequence
                (Sset _unrolled_count
                  (Ebinop Osub (Etempvar _how_many tulong)
                    (Ebinop Omod (Etempvar _how_many tulong)
                      (Econst_long (Int64.repr 4) tulong) tulong) tulong))
                (Ssequence
                  (Sset _unrolled_end
                    (Ebinop Oadd (Etempvar _iter (tptr tushort))
                      (Etempvar _unrolled_count tulong) (tptr tushort)))
                  (Ssequence
                    (Swhile
                      (Ebinop Olt (Etempvar _iter (tptr tushort))
                        (Etempvar _unrolled_end (tptr tushort)) tint)
                      (Ssequence
                        (Ssequence
                          (Sset _t'5
                            (Ederef
                              (Ebinop Oadd (Etempvar _iter (tptr tushort))
                                (Econst_int (Int.repr 0) tint)
                                (tptr tushort)) tushort))
                          (Sassign
                            (Ederef
                              (Ebinop Oadd (Etempvar _to (tptr tuint))
                                (Econst_int (Int.repr 0) tint) (tptr tuint))
                              tuint) (Etempvar _t'5 tushort)))
                        (Ssequence
                          (Ssequence
                            (Sset _t'4
                              (Ederef
                                (Ebinop Oadd (Etempvar _iter (tptr tushort))
                                  (Econst_int (Int.repr 1) tint)
                                  (tptr tushort)) tushort))
                            (Sassign
                              (Ederef
                                (Ebinop Oadd (Etempvar _to (tptr tuint))
                                  (Econst_int (Int.repr 1) tint)
                                  (tptr tuint)) tuint)
                              (Etempvar _t'4 tushort)))
                          (Ssequence
                            (Ssequence
                              (Sset _t'3
                                (Ederef
                                  (Ebinop Oadd
                                    (Etempvar _iter (tptr tushort))
                                    (Econst_int (Int.repr 2) tint)
                                    (tptr tushort)) tushort))
                              (Sassign
                                (Ederef
                                  (Ebinop Oadd (Etempvar _to (tptr tuint))
                                    (Econst_int (Int.repr 2) tint)
                                    (tptr tuint)) tuint)
                                (Etempvar _t'3 tushort)))
                            (Ssequence
                              (Ssequence
                                (Sset _t'2
                                  (Ederef
                                    (Ebinop Oadd
                                      (Etempvar _iter (tptr tushort))
                                      (Econst_int (Int.repr 3) tint)
                                      (tptr tushort)) tushort))
                                (Sassign
                                  (Ederef
                                    (Ebinop Oadd (Etempvar _to (tptr tuint))
                                      (Econst_int (Int.repr 3) tint)
                                      (tptr tuint)) tuint)
                                  (Etempvar _t'2 tushort)))
                              (Ssequence
                                (Sset _iter
                                  (Ebinop Oadd
                                    (Etempvar _iter (tptr tushort))
                                    (Econst_int (Int.repr 4) tint)
                                    (tptr tushort)))
                                (Sset _to
                                  (Ebinop Oadd (Etempvar _to (tptr tuint))
                                    (Econst_int (Int.repr 4) tint)
                                    (tptr tuint)))))))))
                    (Swhile
                      (Ebinop Olt (Etempvar _iter (tptr tushort))
                        (Etempvar _end (tptr tushort)) tint)
                      (Ssequence
                        (Ssequence
                          (Sset _t'1
                            (Ederef (Etempvar _iter (tptr tushort)) tushort))
                          (Sassign (Ederef (Etempvar _to (tptr tuint)) tuint)
                            (Etempvar _t'1 tushort)))
                        (Ssequence
                          (Sset _to
                            (Ebinop Oadd (Etempvar _to (tptr tuint))
                              (Econst_int (Int.repr 1) tint) (tptr tuint)))
                          (Sset _iter
                            (Ebinop Oadd (Etempvar _iter (tptr tushort))
                              (Econst_int (Int.repr 1) tint) (tptr tushort))))))))))))))))
|}.

Definition f__CRISCopySameKindObject := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_start, tulong) :: (_to_start, tulong) ::
                (_how_many, tulong) :: nil);
  fn_vars := nil;
  fn_temps := ((_from_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_to_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_from_kind, tulong) :: (_to_kind, tulong) ::
               (_from_data, (tptr tvoid)) :: (_to_data, (tptr tvoid)) ::
               (_t'6, tint) :: (_t'5, tint) :: (_t'4, tint) ::
               (_t'3, tint) :: (_t'2, tint) :: (_t'1, tint) :: nil);
  fn_body :=
(Ssequence
  (Sset _from_ascii
    (Ecast (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
      (tptr (Tstruct _CRISPyASCIIObject noattr))))
  (Ssequence
    (Sset _to_ascii
      (Ecast (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
        (tptr (Tstruct _CRISPyASCIIObject noattr))))
    (Ssequence
      (Ssequence
        (Sset _t'6
          (Efield
            (Efield
              (Ederef
                (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                (Tstruct _CRISPyASCIIObject noattr)) _state
              (Tstruct _CRISUnicodeState noattr)) _kind tint))
        (Sset _from_kind (Ecast (Etempvar _t'6 tint) tulong)))
      (Ssequence
        (Ssequence
          (Sset _t'5
            (Efield
              (Efield
                (Ederef
                  (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                  (Tstruct _CRISPyASCIIObject noattr)) _state
                (Tstruct _CRISUnicodeState noattr)) _kind tint))
          (Sset _to_kind (Ecast (Etempvar _t'5 tint) tulong)))
        (Ssequence
          (Ssequence
            (Sset _t'3
              (Efield
                (Efield
                  (Ederef
                    (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Tstruct _CRISPyASCIIObject noattr)) _state
                  (Tstruct _CRISUnicodeState noattr)) _compact tint))
            (Sifthenelse (Etempvar _t'3 tint)
              (Ssequence
                (Sset _t'4
                  (Efield
                    (Efield
                      (Ederef
                        (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                        (Tstruct _CRISPyASCIIObject noattr)) _state
                      (Tstruct _CRISUnicodeState noattr)) _ascii tint))
                (Sifthenelse (Etempvar _t'4 tint)
                  (Sset _from_data
                    (Ecast
                      (Ebinop Oadd
                        (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                        (Econst_int (Int.repr 1) tint)
                        (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (tptr tvoid)))
                  (Sset _from_data
                    (Ecast
                      (Ebinop Oadd
                        (Ecast
                          (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                          (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                        (Econst_int (Int.repr 1) tint)
                        (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                      (tptr tvoid)))))
              (Sset _from_data
                (Efield
                  (Efield
                    (Ederef
                      (Ecast
                        (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                        (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                      (Tstruct _CRISPyUnicodeObject noattr)) _data
                    (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
          (Ssequence
            (Ssequence
              (Sset _t'1
                (Efield
                  (Efield
                    (Ederef
                      (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Tstruct _CRISPyASCIIObject noattr)) _state
                    (Tstruct _CRISUnicodeState noattr)) _compact tint))
              (Sifthenelse (Etempvar _t'1 tint)
                (Ssequence
                  (Sset _t'2
                    (Efield
                      (Efield
                        (Ederef
                          (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                          (Tstruct _CRISPyASCIIObject noattr)) _state
                        (Tstruct _CRISUnicodeState noattr)) _ascii tint))
                  (Sifthenelse (Etempvar _t'2 tint)
                    (Sset _to_data
                      (Ecast
                        (Ebinop Oadd
                          (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                          (Econst_int (Int.repr 1) tint)
                          (tptr (Tstruct _CRISPyASCIIObject noattr)))
                        (tptr tvoid)))
                    (Sset _to_data
                      (Ecast
                        (Ebinop Oadd
                          (Ecast
                            (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                            (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                          (Econst_int (Int.repr 1) tint)
                          (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                        (tptr tvoid)))))
                (Sset _to_data
                  (Efield
                    (Efield
                      (Ederef
                        (Ecast
                          (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                          (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                        (Tstruct _CRISPyUnicodeObject noattr)) _data
                      (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
            (Sifthenelse (Ebinop Oeq (Etempvar _from_kind tulong)
                           (Etempvar _to_kind tulong) tint)
              (Scall None
                (Evar _memcpy (Tfunction
                                ((tptr tvoid) :: (tptr tvoid) :: tulong ::
                                 nil) (tptr tvoid) cc_default))
                ((Ebinop Oadd
                   (Ecast (Etempvar _to_data (tptr tvoid)) (tptr tuchar))
                   (Ebinop Omul (Etempvar _to_kind tulong)
                     (Etempvar _to_start tulong) tulong) (tptr tuchar)) ::
                 (Ebinop Oadd
                   (Ecast (Etempvar _from_data (tptr tvoid)) (tptr tuchar))
                   (Ebinop Omul (Etempvar _from_kind tulong)
                     (Etempvar _from_start tulong) tulong) (tptr tuchar)) ::
                 (Ebinop Omul (Etempvar _to_kind tulong)
                   (Etempvar _how_many tulong) tulong) :: nil))
              Sskip)))))))
|}.

Definition f__CRISCanonicalCopySameKindObject := {|
  fn_return := tvoid;
  fn_callconv := cc_default;
  fn_params := ((_to_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_object, (tptr (Tstruct _CRISPyObject noattr))) ::
                (_from_start, tulong) :: (_to_start, tulong) ::
                (_how_many, tulong) :: nil);
  fn_vars := nil;
  fn_temps := ((_from_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_to_ascii, (tptr (Tstruct _CRISPyASCIIObject noattr))) ::
               (_from_kind, tulong) :: (_to_kind, tulong) ::
               (_from_data, (tptr tvoid)) :: (_to_data, (tptr tvoid)) ::
               (_t'6, tint) :: (_t'5, tint) :: (_t'4, tint) ::
               (_t'3, tint) :: (_t'2, tint) :: (_t'1, tint) :: nil);
  fn_body :=
(Ssequence
  (Sset _from_ascii
    (Ecast (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
      (tptr (Tstruct _CRISPyASCIIObject noattr))))
  (Ssequence
    (Sset _to_ascii
      (Ecast (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
        (tptr (Tstruct _CRISPyASCIIObject noattr))))
    (Ssequence
      (Ssequence
        (Sset _t'6
          (Efield
            (Efield
              (Ederef
                (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                (Tstruct _CRISPyASCIIObject noattr)) _state
              (Tstruct _CRISUnicodeState noattr)) _kind tint))
        (Sset _from_kind (Ecast (Etempvar _t'6 tint) tulong)))
      (Ssequence
        (Ssequence
          (Sset _t'5
            (Efield
              (Efield
                (Ederef
                  (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                  (Tstruct _CRISPyASCIIObject noattr)) _state
                (Tstruct _CRISUnicodeState noattr)) _kind tint))
          (Sset _to_kind (Ecast (Etempvar _t'5 tint) tulong)))
        (Ssequence
          (Ssequence
            (Sset _t'3
              (Efield
                (Efield
                  (Ederef
                    (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                    (Tstruct _CRISPyASCIIObject noattr)) _state
                  (Tstruct _CRISUnicodeState noattr)) _compact tint))
            (Sifthenelse (Etempvar _t'3 tint)
              (Ssequence
                (Sset _t'4
                  (Efield
                    (Efield
                      (Ederef
                        (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                        (Tstruct _CRISPyASCIIObject noattr)) _state
                      (Tstruct _CRISUnicodeState noattr)) _ascii tint))
                (Sifthenelse (Etempvar _t'4 tint)
                  (Sset _from_data
                    (Ecast
                      (Ebinop Oadd
                        (Etempvar _from_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                        (Econst_int (Int.repr 1) tint)
                        (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (tptr tvoid)))
                  (Sset _from_data
                    (Ecast
                      (Ebinop Oadd
                        (Ecast
                          (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                          (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                        (Econst_int (Int.repr 1) tint)
                        (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                      (tptr tvoid)))))
              (Sset _from_data
                (Efield
                  (Efield
                    (Ederef
                      (Ecast
                        (Etempvar _from_object (tptr (Tstruct _CRISPyObject noattr)))
                        (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                      (Tstruct _CRISPyUnicodeObject noattr)) _data
                    (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
          (Ssequence
            (Ssequence
              (Sset _t'1
                (Efield
                  (Efield
                    (Ederef
                      (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                      (Tstruct _CRISPyASCIIObject noattr)) _state
                    (Tstruct _CRISUnicodeState noattr)) _compact tint))
              (Sifthenelse (Etempvar _t'1 tint)
                (Ssequence
                  (Sset _t'2
                    (Efield
                      (Efield
                        (Ederef
                          (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                          (Tstruct _CRISPyASCIIObject noattr)) _state
                        (Tstruct _CRISUnicodeState noattr)) _ascii tint))
                  (Sifthenelse (Etempvar _t'2 tint)
                    (Sset _to_data
                      (Ecast
                        (Ebinop Oadd
                          (Etempvar _to_ascii (tptr (Tstruct _CRISPyASCIIObject noattr)))
                          (Econst_int (Int.repr 1) tint)
                          (tptr (Tstruct _CRISPyASCIIObject noattr)))
                        (tptr tvoid)))
                    (Sset _to_data
                      (Ecast
                        (Ebinop Oadd
                          (Ecast
                            (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                            (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                          (Econst_int (Int.repr 1) tint)
                          (tptr (Tstruct _CRISPyCompactUnicodeObject noattr)))
                        (tptr tvoid)))))
                (Sset _to_data
                  (Efield
                    (Efield
                      (Ederef
                        (Ecast
                          (Etempvar _to_object (tptr (Tstruct _CRISPyObject noattr)))
                          (tptr (Tstruct _CRISPyUnicodeObject noattr)))
                        (Tstruct _CRISPyUnicodeObject noattr)) _data
                      (Tunion _CRISPyUnicodeData noattr)) _any (tptr tvoid)))))
            (Sifthenelse (Ebinop Oeq (Etempvar _from_kind tulong)
                           (Etempvar _to_kind tulong) tint)
              (Scall None
                (Evar _memcpy (Tfunction
                                ((tptr tvoid) :: (tptr tvoid) :: tulong ::
                                 nil) (tptr tvoid) cc_default))
                ((Ebinop Oadd
                   (Ecast (Etempvar _to_data (tptr tvoid)) (tptr tuchar))
                   (Ebinop Omul (Etempvar _to_kind tulong)
                     (Etempvar _to_start tulong) tulong) (tptr tuchar)) ::
                 (Ebinop Oadd
                   (Ecast (Etempvar _from_data (tptr tvoid)) (tptr tuchar))
                   (Ebinop Omul (Etempvar _from_kind tulong)
                     (Etempvar _from_start tulong) tulong) (tptr tuchar)) ::
                 (Ebinop Omul (Etempvar _to_kind tulong)
                   (Etempvar _how_many tulong) tulong) :: nil))
              Sskip)))))))
|}.

Definition f__CRISResizeAllocatorClassify := {|
  fn_return := tint;
  fn_callconv := cc_default;
  fn_params := ((_context, (tptr tvoid)) :: (_pointer, (tptr tvoid)) ::
                (_new_size, tulong) :: nil);
  fn_vars := nil;
  fn_temps := ((_result, (tptr tvoid)) :: (_t'1, (tptr tvoid)) :: nil);
  fn_body :=
(Ssequence
  (Ssequence
    (Scall (Some _t'1)
      (Evar __CRISObjectReallocCallback (Tfunction
                                          ((tptr tvoid) :: (tptr tvoid) ::
                                           tulong :: nil) (tptr tvoid)
                                          cc_default))
      ((Etempvar _context (tptr tvoid)) ::
       (Etempvar _pointer (tptr tvoid)) :: (Etempvar _new_size tulong) ::
       nil))
    (Sset _result (Etempvar _t'1 (tptr tvoid))))
  (Ssequence
    (Sifthenelse (Ebinop Oeq (Etempvar _result (tptr tvoid))
                   (Ecast (Econst_int (Int.repr 0) tint) (tptr tvoid)) tint)
      (Sreturn (Some (Econst_int (Int.repr 1) tint)))
      Sskip)
    (Sreturn (Some (Econst_int (Int.repr 0) tint)))))
|}.

Definition composites : list composite_definition :=
(Composite _CRISPyObject Struct
   (Member_plain _ob_refcnt_full tlong ::
    Member_plain _ob_type (tptr tvoid) :: nil)
   noattr ::
 Composite _CRISUnicodeState Struct
   (Member_bitfield _interned I32 Unsigned noattr 2 false ::
    Member_bitfield _kind I32 Unsigned noattr 3 false ::
    Member_bitfield _compact I32 Unsigned noattr 1 false ::
    Member_bitfield _ascii I32 Unsigned noattr 1 false ::
    Member_bitfield _statically_allocated I32 Unsigned noattr 1 false ::
    Member_bitfield empty_ident I32 Unsigned noattr 24 true :: nil)
   noattr ::
 Composite _CRISPyASCIIObject Struct
   (Member_plain _ob_base (Tstruct _CRISPyObject noattr) ::
    Member_plain _length tlong :: Member_plain _hash tlong ::
    Member_plain _state (Tstruct _CRISUnicodeState noattr) :: nil)
   noattr ::
 Composite _CRISPyCompactUnicodeObject Struct
   (Member_plain __base (Tstruct _CRISPyASCIIObject noattr) ::
    Member_plain _utf8_length tlong :: Member_plain _utf8 (tptr tschar) ::
    nil)
   noattr ::
 Composite _CRISPyUnicodeData Union
   (Member_plain _any (tptr tvoid) :: Member_plain _latin1 (tptr tuchar) ::
    Member_plain _ucs2 (tptr tushort) :: Member_plain _ucs4 (tptr tuint) ::
    nil)
   noattr ::
 Composite _CRISPyUnicodeObject Struct
   (Member_plain __base (Tstruct _CRISPyCompactUnicodeObject noattr) ::
    Member_plain _data (Tunion _CRISPyUnicodeData noattr) :: nil)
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
 (_memcpy,
   Gfun(External (EF_external "memcpy"
                   (mksignature (AST.Xptr :: AST.Xptr :: AST.Xlong :: nil)
                     AST.Xptr cc_default))
     ((tptr tvoid) :: (tptr tvoid) :: tulong :: nil) (tptr tvoid)
     cc_default)) ::
 (__CRISObjectReallocCallback,
   Gfun(External (EF_external "_CRISObjectReallocCallback"
                   (mksignature (AST.Xptr :: AST.Xptr :: AST.Xlong :: nil)
                     AST.Xptr cc_default))
     ((tptr tvoid) :: (tptr tvoid) :: tulong :: nil) (tptr tvoid)
     cc_default)) :: (__CRISFast, Gfun(Internal f__CRISFast)) ::
 (__CRISGeneric, Gfun(Internal f__CRISGeneric)) ::
 (__CRISCanonical, Gfun(Internal f__CRISCanonical)) ::
 (__CRISFastLayout, Gfun(Internal f__CRISFastLayout)) ::
 (__CRISGenericLayout, Gfun(Internal f__CRISGenericLayout)) ::
 (__CRISCanonicalLayout, Gfun(Internal f__CRISCanonicalLayout)) ::
 (__CRISCopyKernel, Gfun(Internal f__CRISCopyKernel)) ::
 (__CRISCanonicalCopyKernel, Gfun(Internal f__CRISCanonicalCopyKernel)) ::
 (__CRISCopyCell1To1, Gfun(Internal f__CRISCopyCell1To1)) ::
 (__CRISCopyCell2To2, Gfun(Internal f__CRISCopyCell2To2)) ::
 (__CRISCopyCell4To4, Gfun(Internal f__CRISCopyCell4To4)) ::
 (__CRISCopyCell1To2, Gfun(Internal f__CRISCopyCell1To2)) ::
 (__CRISCopyCell1To4, Gfun(Internal f__CRISCopyCell1To4)) ::
 (__CRISCopyCell2To4, Gfun(Internal f__CRISCopyCell2To4)) ::
 (__CRISCanonicalCopyCell1To1, Gfun(Internal f__CRISCanonicalCopyCell1To1)) ::
 (__CRISCanonicalCopyCell2To2, Gfun(Internal f__CRISCanonicalCopyCell2To2)) ::
 (__CRISCanonicalCopyCell4To4, Gfun(Internal f__CRISCanonicalCopyCell4To4)) ::
 (__CRISCanonicalCopyCell1To2, Gfun(Internal f__CRISCanonicalCopyCell1To2)) ::
 (__CRISCanonicalCopyCell1To4, Gfun(Internal f__CRISCanonicalCopyCell1To4)) ::
 (__CRISCanonicalCopyCell2To4, Gfun(Internal f__CRISCanonicalCopyCell2To4)) ::
 (__CRISCopyFour1To2, Gfun(Internal f__CRISCopyFour1To2)) ::
 (__CRISCopyFour1To4, Gfun(Internal f__CRISCopyFour1To4)) ::
 (__CRISCopyFour2To4, Gfun(Internal f__CRISCopyFour2To4)) ::
 (__CRISCanonicalCopyFour1To2, Gfun(Internal f__CRISCanonicalCopyFour1To2)) ::
 (__CRISCanonicalCopyFour1To4, Gfun(Internal f__CRISCanonicalCopyFour1To4)) ::
 (__CRISCanonicalCopyFour2To4, Gfun(Internal f__CRISCanonicalCopyFour2To4)) ::
 (__CRISCopyFourObject1To2, Gfun(Internal f__CRISCopyFourObject1To2)) ::
 (__CRISCopyFourObject1To4, Gfun(Internal f__CRISCopyFourObject1To4)) ::
 (__CRISCopyFourObject2To4, Gfun(Internal f__CRISCopyFourObject2To4)) ::
 (__CRISCanonicalCopyFourObject1To2, Gfun(Internal f__CRISCanonicalCopyFourObject1To2)) ::
 (__CRISCanonicalCopyFourObject1To4, Gfun(Internal f__CRISCanonicalCopyFourObject1To4)) ::
 (__CRISCanonicalCopyFourObject2To4, Gfun(Internal f__CRISCanonicalCopyFourObject2To4)) ::
 (__CRISCopyLoopObject1To2, Gfun(Internal f__CRISCopyLoopObject1To2)) ::
 (__CRISCopyLoopObject1To4, Gfun(Internal f__CRISCopyLoopObject1To4)) ::
 (__CRISCopyLoopObject2To4, Gfun(Internal f__CRISCopyLoopObject2To4)) ::
 (__CRISCanonicalCopyLoopObject1To2, Gfun(Internal f__CRISCanonicalCopyLoopObject1To2)) ::
 (__CRISCanonicalCopyLoopObject1To4, Gfun(Internal f__CRISCanonicalCopyLoopObject1To4)) ::
 (__CRISCanonicalCopyLoopObject2To4, Gfun(Internal f__CRISCanonicalCopyLoopObject2To4)) ::
 (__CRISCopySameKindObject, Gfun(Internal f__CRISCopySameKindObject)) ::
 (__CRISCanonicalCopySameKindObject, Gfun(Internal f__CRISCanonicalCopySameKindObject)) ::
 (__CRISResizeAllocatorClassify, Gfun(Internal f__CRISResizeAllocatorClassify)) ::
 nil).

Definition public_idents : list ident :=
(__CRISResizeAllocatorClassify :: __CRISCanonicalCopySameKindObject ::
 __CRISCopySameKindObject :: __CRISCanonicalCopyLoopObject2To4 ::
 __CRISCanonicalCopyLoopObject1To4 :: __CRISCanonicalCopyLoopObject1To2 ::
 __CRISCopyLoopObject2To4 :: __CRISCopyLoopObject1To4 ::
 __CRISCopyLoopObject1To2 :: __CRISCanonicalCopyFourObject2To4 ::
 __CRISCanonicalCopyFourObject1To4 :: __CRISCanonicalCopyFourObject1To2 ::
 __CRISCopyFourObject2To4 :: __CRISCopyFourObject1To4 ::
 __CRISCopyFourObject1To2 :: __CRISCanonicalCopyFour2To4 ::
 __CRISCanonicalCopyFour1To4 :: __CRISCanonicalCopyFour1To2 ::
 __CRISCopyFour2To4 :: __CRISCopyFour1To4 :: __CRISCopyFour1To2 ::
 __CRISCanonicalCopyCell2To4 :: __CRISCanonicalCopyCell1To4 ::
 __CRISCanonicalCopyCell1To2 :: __CRISCanonicalCopyCell4To4 ::
 __CRISCanonicalCopyCell2To2 :: __CRISCanonicalCopyCell1To1 ::
 __CRISCopyCell2To4 :: __CRISCopyCell1To4 :: __CRISCopyCell1To2 ::
 __CRISCopyCell4To4 :: __CRISCopyCell2To2 :: __CRISCopyCell1To1 ::
 __CRISCanonicalCopyKernel :: __CRISCopyKernel :: __CRISCanonicalLayout ::
 __CRISGenericLayout :: __CRISFastLayout :: __CRISCanonical ::
 __CRISGeneric :: __CRISFast :: __CRISObjectReallocCallback :: _memcpy ::
 ___builtin_debug :: ___builtin_write32_reversed ::
 ___builtin_write16_reversed :: ___builtin_read32_reversed ::
 ___builtin_read16_reversed :: ___builtin_fnmsub :: ___builtin_fnmadd ::
 ___builtin_fmsub :: ___builtin_fmadd :: ___builtin_fmin ::
 ___builtin_fmax :: ___builtin_expect :: ___builtin_unreachable ::
 ___builtin_va_end :: ___builtin_va_copy :: ___builtin_va_arg ::
 ___builtin_va_start :: ___builtin_membar :: ___builtin_annot_intval ::
 ___builtin_annot :: ___builtin_sel :: ___builtin_memcpy_aligned ::
 ___builtin_sqrt :: ___builtin_fsqrt :: ___builtin_fabsf ::
 ___builtin_fabs :: ___builtin_ctzll :: ___builtin_ctzl :: ___builtin_ctz ::
 ___builtin_clzll :: ___builtin_clzl :: ___builtin_clz ::
 ___builtin_bswap16 :: ___builtin_bswap32 :: ___builtin_bswap ::
 ___builtin_bswap64 :: ___builtin_ais_annot :: ___compcert_i64_umulh ::
 ___compcert_i64_smulh :: ___compcert_i64_sar :: ___compcert_i64_shr ::
 ___compcert_i64_shl :: ___compcert_i64_umod :: ___compcert_i64_smod ::
 ___compcert_i64_udiv :: ___compcert_i64_sdiv :: ___compcert_i64_utof ::
 ___compcert_i64_stof :: ___compcert_i64_utod :: ___compcert_i64_stod ::
 ___compcert_i64_dtou :: ___compcert_i64_dtos :: ___compcert_va_composite ::
 ___compcert_va_float64 :: ___compcert_va_int64 :: ___compcert_va_int32 ::
 nil).

Definition prog : Clight.program := 
  mkprogram composites global_definitions public_idents _main Logic.I.


