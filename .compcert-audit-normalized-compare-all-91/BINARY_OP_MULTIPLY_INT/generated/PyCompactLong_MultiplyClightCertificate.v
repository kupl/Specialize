From Stdlib Require Import ZArith List String.
From compcert Require Import Clight ClightBigstep Globalenvs.
From CRISCompCert Require Import CompCertBinaryObservation.
From ClightGenerated Require Import PyCompactLong_MultiplyClight CRISGuarded_long_mulClight
  PyLongSTwoDigitsObserverClight.

Local Open Scope string_scope.

Definition extracted_decoder_descriptor : compact_decoder_descriptor :=
  {| cdd_object_struct := PyLongSTwoDigitsObserverClight.__longobject;
     cdd_value_struct := PyLongSTwoDigitsObserverClight.__PyLongValue;
     cdd_operand := PyLongSTwoDigitsObserverClight._op;
     cdd_tag := PyLongSTwoDigitsObserverClight._tag;
     cdd_sign := PyLongSTwoDigitsObserverClight._sign;
     cdd_magnitude := PyLongSTwoDigitsObserverClight._magnitude;
     cdd_digit0_temp := PyLongSTwoDigitsObserverClight._t'2;
     cdd_digit1_temp := PyLongSTwoDigitsObserverClight._t'1;
     cdd_long_value_field := PyLongSTwoDigitsObserverClight._long_value;
     cdd_tag_field := PyLongSTwoDigitsObserverClight._lv_tag;
     cdd_digit_field := PyLongSTwoDigitsObserverClight._ob_digit |}.

Definition extracted_release_decoder_descriptor :
    compact_release_decoder_descriptor :=
  {| crdd_object_struct := PyLongSTwoDigitsObserverClight.__longobject;
     crdd_value_struct := PyLongSTwoDigitsObserverClight.__PyLongValue;
     crdd_operand := PyLongSTwoDigitsObserverClight._op;
     crdd_sign := PyLongSTwoDigitsObserverClight._sign;
     crdd_tag_temp := PyLongSTwoDigitsObserverClight._t'2;
     crdd_digit_temp := PyLongSTwoDigitsObserverClight._t'1;
     crdd_long_value_field := PyLongSTwoDigitsObserverClight._long_value;
     crdd_tag_field := PyLongSTwoDigitsObserverClight._lv_tag;
     crdd_digit_field := PyLongSTwoDigitsObserverClight._ob_digit |}.

Definition extracted_output_observer_call_descriptor :
    compact_observer_call_descriptor :=
  {| cocd_struct := PyLongSTwoDigitsObserverClight.__longobject;
     cocd_callee :=
       PyLongSTwoDigitsObserverClight.__CRIS_observe_stwodigits |}.

Theorem PyLongReleaseCompactValue_clight_shape :
  PyLongSTwoDigitsObserverClight.f__CRIS_release_compact_value =
    compact_release_decoder_function extracted_release_decoder_descriptor.
Proof. reflexivity. Qed.

Theorem PyLongSTwoDigitsObserver_clight_shape :
  PyLongSTwoDigitsObserverClight.f__CRIS_observe_stwodigits =
    compact_decoder_function extracted_decoder_descriptor.
Proof. reflexivity. Qed.

Theorem PyLongSTwoDigitsObserver_clight_shape_memory_purity :
  forall function_entry ge e le m trace le' m' outcome,
    ClightBigstep.exec_stmt function_entry ge e le m
      (fn_body PyLongSTwoDigitsObserverClight.f__CRIS_observe_stwodigits)
      trace le' m' outcome ->
    m' = m.
Proof.
  intros function_entry ge e le m trace le' m' outcome Hexec.
  rewrite PyLongSTwoDigitsObserver_clight_shape in Hexec.
  exact (compact_decoder_body_preserves_memory
    function_entry ge extracted_decoder_descriptor
    e le m trace le' m' outcome Hexec).
Qed.

Definition extracted_fast_decoder_descriptor : compact_decoder_descriptor :=
  {| cdd_object_struct := PyCompactLong_MultiplyClight.__longobject;
     cdd_value_struct := PyCompactLong_MultiplyClight.__PyLongValue;
     cdd_operand := PyCompactLong_MultiplyClight._op;
     cdd_tag := PyCompactLong_MultiplyClight._tag;
     cdd_sign := PyCompactLong_MultiplyClight._sign;
     cdd_magnitude := PyCompactLong_MultiplyClight._magnitude;
     cdd_digit0_temp := PyCompactLong_MultiplyClight._t'2;
     cdd_digit1_temp := PyCompactLong_MultiplyClight._t'1;
     cdd_long_value_field := PyCompactLong_MultiplyClight._long_value;
     cdd_tag_field := PyCompactLong_MultiplyClight._lv_tag;
     cdd_digit_field := PyCompactLong_MultiplyClight._ob_digit |}.

Definition extracted_generic_decoder_descriptor : compact_decoder_descriptor :=
  {| cdd_object_struct := CRISGuarded_long_mulClight.__longobject;
     cdd_value_struct := CRISGuarded_long_mulClight.__PyLongValue;
     cdd_operand := CRISGuarded_long_mulClight._op;
     cdd_tag := CRISGuarded_long_mulClight._tag;
     cdd_sign := CRISGuarded_long_mulClight._sign;
     cdd_magnitude := CRISGuarded_long_mulClight._magnitude;
     cdd_digit0_temp := CRISGuarded_long_mulClight._t'2;
     cdd_digit1_temp := CRISGuarded_long_mulClight._t'1;
     cdd_long_value_field := CRISGuarded_long_mulClight._long_value;
     cdd_tag_field := CRISGuarded_long_mulClight._lv_tag;
     cdd_digit_field := CRISGuarded_long_mulClight._ob_digit |}.

Definition extracted_fast_release_decoder_descriptor :
    compact_release_decoder_descriptor :=
  {| crdd_object_struct := PyCompactLong_MultiplyClight.__longobject;
     crdd_value_struct := PyCompactLong_MultiplyClight.__PyLongValue;
     crdd_operand := PyCompactLong_MultiplyClight._op;
     crdd_sign := PyCompactLong_MultiplyClight._sign;
     crdd_tag_temp := PyCompactLong_MultiplyClight._t'2;
     crdd_digit_temp := PyCompactLong_MultiplyClight._t'1;
     crdd_long_value_field := PyCompactLong_MultiplyClight._long_value;
     crdd_tag_field := PyCompactLong_MultiplyClight._lv_tag;
     crdd_digit_field := PyCompactLong_MultiplyClight._ob_digit |}.

Definition extracted_generic_release_decoder_descriptor :
    compact_release_decoder_descriptor :=
  {| crdd_object_struct := CRISGuarded_long_mulClight.__longobject;
     crdd_value_struct := CRISGuarded_long_mulClight.__PyLongValue;
     crdd_operand := CRISGuarded_long_mulClight._op;
     crdd_sign := CRISGuarded_long_mulClight._sign;
     crdd_tag_temp := CRISGuarded_long_mulClight._t'2;
     crdd_digit_temp := CRISGuarded_long_mulClight._t'1;
     crdd_long_value_field := CRISGuarded_long_mulClight._long_value;
     crdd_tag_field := CRISGuarded_long_mulClight._lv_tag;
     crdd_digit_field := CRISGuarded_long_mulClight._ob_digit |}.

Definition extracted_fast_medium_writer_descriptor :
    compact_medium_writer_descriptor :=
  {| cmwd_object_struct := PyCompactLong_MultiplyClight.__longobject;
     cmwd_value_struct := PyCompactLong_MultiplyClight.__PyLongValue;
     cmwd_value := PyCompactLong_MultiplyClight._value;
     cmwd_payload := PyCompactLong_MultiplyClight._payload;
     cmwd_sign := PyCompactLong_MultiplyClight._sign;
     cmwd_t1 := PyCompactLong_MultiplyClight._t'1;
     cmwd_t2 := PyCompactLong_MultiplyClight._t'2;
     cmwd_long_value_field := PyCompactLong_MultiplyClight._long_value;
     cmwd_tag_field := PyCompactLong_MultiplyClight._lv_tag;
     cmwd_digit_field := PyCompactLong_MultiplyClight._ob_digit |}.

Definition extracted_generic_medium_writer_descriptor :
    compact_medium_writer_descriptor :=
  {| cmwd_object_struct := CRISGuarded_long_mulClight.__longobject;
     cmwd_value_struct := CRISGuarded_long_mulClight.__PyLongValue;
     cmwd_value := CRISGuarded_long_mulClight._value;
     cmwd_payload := CRISGuarded_long_mulClight._payload;
     cmwd_sign := CRISGuarded_long_mulClight._sign;
     cmwd_t1 := CRISGuarded_long_mulClight._t'1;
     cmwd_t2 := CRISGuarded_long_mulClight._t'2;
     cmwd_long_value_field := CRISGuarded_long_mulClight._long_value;
     cmwd_tag_field := CRISGuarded_long_mulClight._lv_tag;
     cmwd_digit_field := CRISGuarded_long_mulClight._ob_digit |}.

Definition extracted_generic_large_writer_descriptor :
    compact_large_writer_descriptor :=
  {| clwd_object_struct := CRISGuarded_long_mulClight.__longobject;
     clwd_value_struct := CRISGuarded_long_mulClight.__PyLongValue;
     clwd_value := CRISGuarded_long_mulClight._value;
     clwd_payload := CRISGuarded_long_mulClight._payload;
     clwd_magnitude := CRISGuarded_long_mulClight._magnitude;
     clwd_t1 := CRISGuarded_long_mulClight._t'1;
     clwd_t2 := CRISGuarded_long_mulClight._t'2;
     clwd_long_value_field := CRISGuarded_long_mulClight._long_value;
     clwd_tag_field := CRISGuarded_long_mulClight._lv_tag;
     clwd_digit_field := CRISGuarded_long_mulClight._ob_digit |}.

Definition extracted_generic_large_boxer_descriptor :
    compact_large_boxer_descriptor :=
  {| clbd_long_struct := CRISGuarded_long_mulClight.__longobject;
     clbd_allocator :=
       CRISGuarded_long_mulClight.__CRIS_long_alloc_two_digits;
     clbd_writer := CRISGuarded_long_mulClight.__CRIS_write_large;
     clbd_payload := CRISGuarded_long_mulClight._payload;
     clbd_value := CRISGuarded_long_mulClight._value;
     clbd_t1 := CRISGuarded_long_mulClight._t'1 |}.

Theorem extracted_fast_medium_writer_clight_shape :
  PyCompactLong_MultiplyClight.f__CRIS_write_medium =
    compact_medium_writer_function
      extracted_fast_medium_writer_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_generic_medium_writer_clight_shape :
  CRISGuarded_long_mulClight.f__CRIS_write_medium =
    compact_medium_writer_function
      extracted_generic_medium_writer_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_generic_large_writer_clight_shape :
  CRISGuarded_long_mulClight.f__CRIS_write_large =
    compact_large_writer_function
      extracted_generic_large_writer_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_generic_large_boxer_clight_shape :
  CRISGuarded_long_mulClight.f__CRIS_long_from_large =
    compact_large_boxer_function
      extracted_generic_large_boxer_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_fast_release_decoder_clight_shape :
  PyCompactLong_MultiplyClight.f__CRIS_release_compact_value =
    compact_release_decoder_function
      extracted_fast_release_decoder_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_generic_release_decoder_clight_shape :
  CRISGuarded_long_mulClight.f__CRIS_release_compact_value =
    compact_release_decoder_function
      extracted_generic_release_decoder_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_fast_decoder_clight_shape :
  PyCompactLong_MultiplyClight.f__CRIS_observe_stwodigits =
    compact_decoder_function extracted_fast_decoder_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_generic_decoder_clight_shape :
  CRISGuarded_long_mulClight.f__CRIS_observe_stwodigits =
    compact_decoder_function extracted_generic_decoder_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_fast_decoder_clight_memory_purity :
  forall function_entry ge e le m trace le' m' outcome,
    ClightBigstep.exec_stmt function_entry ge e le m
      (fn_body PyCompactLong_MultiplyClight.f__CRIS_observe_stwodigits)
      trace le' m' outcome ->
    m' = m.
Proof.
  intros function_entry ge e le m trace le' m' outcome Hexec.
  rewrite extracted_fast_decoder_clight_shape in Hexec.
  exact (compact_decoder_body_preserves_memory
    function_entry ge extracted_fast_decoder_descriptor
    e le m trace le' m' outcome Hexec).
Qed.

Theorem extracted_generic_decoder_clight_memory_purity :
  forall function_entry ge e le m trace le' m' outcome,
    ClightBigstep.exec_stmt function_entry ge e le m
      (fn_body CRISGuarded_long_mulClight.f__CRIS_observe_stwodigits)
      trace le' m' outcome ->
    m' = m.
Proof.
  intros function_entry ge e le m trace le' m' outcome Hexec.
  rewrite extracted_generic_decoder_clight_shape in Hexec.
  exact (compact_decoder_body_preserves_memory
    function_entry ge extracted_generic_decoder_descriptor
    e le m trace le' m' outcome Hexec).
Qed.

Definition extracted_fast_small_classifier_descriptor :
    compact_small_classifier_descriptor :=
  {| cscd_value := PyCompactLong_MultiplyClight._value;
     cscd_result := PyCompactLong_MultiplyClight._t'1 |}.

Definition extracted_generic_small_classifier_descriptor :
    compact_small_classifier_descriptor :=
  {| cscd_value := CRISGuarded_long_mulClight._value;
     cscd_result := CRISGuarded_long_mulClight._t'1 |}.

Definition extracted_fast_small_provider_descriptor :
    compact_small_provider_descriptor :=
  {| cspd_object_struct := PyCompactLong_MultiplyClight.__longobject;
     cspd_table := PyCompactLong_MultiplyClight.__CRIS_small_ints;
     cspd_value := PyCompactLong_MultiplyClight._value |}.

Definition extracted_generic_small_provider_descriptor :
    compact_small_provider_descriptor :=
  {| cspd_object_struct := CRISGuarded_long_mulClight.__longobject;
     cspd_table := CRISGuarded_long_mulClight.__CRIS_small_ints;
     cspd_value := CRISGuarded_long_mulClight._value |}.

Definition extracted_fast_medium_classifier_descriptor :
    compact_medium_classifier_descriptor :=
  {| cmcd_value := PyCompactLong_MultiplyClight._value;
     cmcd_value_plus_mask :=
       PyCompactLong_MultiplyClight._value_plus_mask |}.

Definition extracted_generic_medium_classifier_descriptor :
    compact_medium_classifier_descriptor :=
  {| cmcd_value := CRISGuarded_long_mulClight._value;
     cmcd_value_plus_mask :=
       CRISGuarded_long_mulClight._value_plus_mask |}.

Definition extracted_fast_boxer_runtime_descriptor :
    compact_boxer_runtime_descriptor :=
  {| cbrd_long_struct := PyCompactLong_MultiplyClight.__longobject;
     cbrd_is_small := PyCompactLong_MultiplyClight.__CRIS_is_small_int;
     cbrd_is_medium := PyCompactLong_MultiplyClight.__CRIS_is_medium_int;
     cbrd_get_small := PyCompactLong_MultiplyClight.__CRIS_get_small_int;
     cbrd_freelist_pop :=
       PyCompactLong_MultiplyClight.__CRIS_freelist_pop_ints;
     cbrd_object_malloc :=
       PyCompactLong_MultiplyClight.__CRIS_object_malloc;
     cbrd_object_init :=
       PyCompactLong_MultiplyClight.__CRIS_object_init_long;
     cbrd_write_medium :=
       PyCompactLong_MultiplyClight.__CRIS_write_medium;
     cbrd_long_from_medium :=
       PyCompactLong_MultiplyClight.__CRIS_get_small_int;
     cbrd_long_from_large :=
       PyCompactLong_MultiplyClight.__CRIS_get_small_int;
     cbrd_no_memory :=
       PyCompactLong_MultiplyClight.__CRIS_get_small_int |}.

Definition extracted_generic_boxer_runtime_descriptor :
    compact_boxer_runtime_descriptor :=
  {| cbrd_long_struct := CRISGuarded_long_mulClight.__longobject;
     cbrd_is_small := CRISGuarded_long_mulClight.__CRIS_is_small_int;
     cbrd_is_medium := CRISGuarded_long_mulClight.__CRIS_is_medium_int;
     cbrd_get_small := CRISGuarded_long_mulClight.__CRIS_get_small_int;
     cbrd_freelist_pop :=
       CRISGuarded_long_mulClight.__CRIS_freelist_pop_ints;
     cbrd_object_malloc :=
       CRISGuarded_long_mulClight.__CRIS_object_malloc;
     cbrd_object_init :=
       CRISGuarded_long_mulClight.__CRIS_object_init_long;
     cbrd_write_medium :=
       CRISGuarded_long_mulClight.__CRIS_write_medium;
     cbrd_long_from_medium :=
       CRISGuarded_long_mulClight.__CRIS_long_from_medium;
     cbrd_long_from_large :=
       CRISGuarded_long_mulClight.__CRIS_long_from_large;
     cbrd_no_memory :=
       CRISGuarded_long_mulClight.__CRIS_no_memory |}.

Definition extracted_fast_boxer_locals : compact_fast_boxer_locals :=
  {| cfbl_payload := PyCompactLong_MultiplyClight._payload;
     cfbl_value := PyCompactLong_MultiplyClight._value;
     cfbl_t1 := PyCompactLong_MultiplyClight._t'1;
     cfbl_t2 := PyCompactLong_MultiplyClight._t'2;
     cfbl_t3 := PyCompactLong_MultiplyClight._t'3;
     cfbl_t4 := PyCompactLong_MultiplyClight._t'4;
     cfbl_t5 := PyCompactLong_MultiplyClight._t'5 |}.

Definition extracted_generic_medium_locals : compact_generic_medium_locals :=
  {| cgml_payload := CRISGuarded_long_mulClight._payload;
     cgml_value := CRISGuarded_long_mulClight._value;
     cgml_t1 := CRISGuarded_long_mulClight._t'1;
     cgml_t2 := CRISGuarded_long_mulClight._t'2 |}.

Definition extracted_generic_boxer_locals : compact_generic_boxer_locals :=
  {| cgbl_payload := CRISGuarded_long_mulClight._payload;
     cgbl_t1 := CRISGuarded_long_mulClight._t'1;
     cgbl_t2 := CRISGuarded_long_mulClight._t'2;
     cgbl_t3 := CRISGuarded_long_mulClight._t'3;
     cgbl_t4 := CRISGuarded_long_mulClight._t'4;
     cgbl_t5 := CRISGuarded_long_mulClight._t'5 |}.

Theorem extracted_fast_small_classifier_clight_shape :
  PyCompactLong_MultiplyClight.f__CRIS_is_small_int =
    compact_small_classifier_function
      extracted_fast_small_classifier_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_generic_small_classifier_clight_shape :
  CRISGuarded_long_mulClight.f__CRIS_is_small_int =
    compact_small_classifier_function
      extracted_generic_small_classifier_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_fast_small_provider_clight_shape :
  PyCompactLong_MultiplyClight.f__CRIS_get_small_int =
    compact_small_provider_function
      extracted_fast_small_provider_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_generic_small_provider_clight_shape :
  CRISGuarded_long_mulClight.f__CRIS_get_small_int =
    compact_small_provider_function
      extracted_generic_small_provider_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_fast_medium_classifier_clight_shape :
  PyCompactLong_MultiplyClight.f__CRIS_is_medium_int =
    compact_medium_classifier_function
      extracted_fast_medium_classifier_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_generic_medium_classifier_clight_shape :
  CRISGuarded_long_mulClight.f__CRIS_is_medium_int =
    compact_medium_classifier_function
      extracted_generic_medium_classifier_descriptor.
Proof. reflexivity. Qed.

Theorem extracted_fast_object_header_abi_size :
  Ctypes.sizeof (Ctypes.prog_comp_env PyCompactLong_MultiplyClight.prog)
    (Ctypes.Tstruct PyCompactLong_MultiplyClight.__object Ctypes.noattr) = 16%Z.
Proof. reflexivity. Qed.

Theorem extracted_fast_long_object_abi_size :
  Ctypes.sizeof (Ctypes.prog_comp_env PyCompactLong_MultiplyClight.prog)
    (Ctypes.Tstruct PyCompactLong_MultiplyClight.__longobject Ctypes.noattr) = 32%Z.
Proof. reflexivity. Qed.

Theorem extracted_fast_long_value_abi_offset :
  Ctypes.field_offset (Ctypes.prog_comp_env PyCompactLong_MultiplyClight.prog)
    PyCompactLong_MultiplyClight._long_value
    (Ctypes.Member_plain PyCompactLong_MultiplyClight._ob_base
       (Ctypes.Tstruct PyCompactLong_MultiplyClight.__object Ctypes.noattr) ::
     Ctypes.Member_plain PyCompactLong_MultiplyClight._long_value
       (Ctypes.Tstruct PyCompactLong_MultiplyClight.__PyLongValue Ctypes.noattr) :: nil) =
    Errors.OK (16%Z, Ctypes.Full).
Proof. reflexivity. Qed.

Theorem extracted_generic_object_header_abi_size :
  Ctypes.sizeof (Ctypes.prog_comp_env CRISGuarded_long_mulClight.prog)
    (Ctypes.Tstruct CRISGuarded_long_mulClight.__object Ctypes.noattr) = 16%Z.
Proof. reflexivity. Qed.

Theorem extracted_generic_long_object_abi_size :
  Ctypes.sizeof (Ctypes.prog_comp_env CRISGuarded_long_mulClight.prog)
    (Ctypes.Tstruct CRISGuarded_long_mulClight.__longobject Ctypes.noattr) = 32%Z.
Proof. reflexivity. Qed.

Theorem extracted_generic_long_value_abi_offset :
  Ctypes.field_offset (Ctypes.prog_comp_env CRISGuarded_long_mulClight.prog)
    CRISGuarded_long_mulClight._long_value
    (Ctypes.Member_plain CRISGuarded_long_mulClight._ob_base
       (Ctypes.Tstruct CRISGuarded_long_mulClight.__object Ctypes.noattr) ::
     Ctypes.Member_plain CRISGuarded_long_mulClight._long_value
       (Ctypes.Tstruct CRISGuarded_long_mulClight.__PyLongValue Ctypes.noattr) :: nil) =
    Errors.OK (16%Z, Ctypes.Full).
Proof. reflexivity. Qed.

Definition extracted_fast_globalenv : genv :=
  Clight.globalenv PyCompactLong_MultiplyClight.prog.

Definition extracted_generic_globalenv : genv :=
  Clight.globalenv CRISGuarded_long_mulClight.prog.

Definition extracted_output_observer_globalenv : genv :=
  Clight.globalenv PyLongSTwoDigitsObserverClight.prog.

(** Concrete internal boxer bodies extracted by clightgen.  Upper proof
    generation asks only for their result-observation contracts; the common
    lifting lemmas derive call-expression evaluation and result-temp updates. *)
Definition extracted_fast_boxer_function : function :=
  PyCompactLong_MultiplyClight.f_medium_from_stwodigits.

Definition extracted_generic_medium_boxer_function : function :=
  CRISGuarded_long_mulClight.f__CRIS_long_from_medium.

Definition extracted_generic_large_boxer_function : function :=
  CRISGuarded_long_mulClight.f__CRIS_long_from_large.

Definition extracted_generic_boxer_function : function :=
  CRISGuarded_long_mulClight.f__PyLong_FromSTwoDigits.

Definition extracted_fast_medium_writer_function : function :=
  PyCompactLong_MultiplyClight.f__CRIS_write_medium.

Definition extracted_generic_medium_writer_function : function :=
  CRISGuarded_long_mulClight.f__CRIS_write_medium.

Definition extracted_generic_large_writer_function : function :=
  CRISGuarded_long_mulClight.f__CRIS_write_large.

Definition extracted_fast_medium_classifier_function : function :=
  PyCompactLong_MultiplyClight.f__CRIS_is_medium_int.

Definition extracted_generic_medium_classifier_function : function :=
  CRISGuarded_long_mulClight.f__CRIS_is_medium_int.

Definition extracted_fast_small_provider_function : function :=
  PyCompactLong_MultiplyClight.f__CRIS_get_small_int.

Definition extracted_generic_small_provider_function : function :=
  CRISGuarded_long_mulClight.f__CRIS_get_small_int.

Theorem extracted_fast_medium_writer_layout_receipt :
  compact_medium_layout_receipt extracted_fast_globalenv
    extracted_fast_medium_writer_descriptor.
Proof.
  unfold compact_medium_layout_receipt, extracted_fast_globalenv,
    extracted_fast_medium_writer_descriptor.
  do 2 eexists. repeat split; reflexivity.
Qed.

Theorem extracted_generic_medium_writer_layout_receipt :
  compact_medium_layout_receipt extracted_generic_globalenv
    extracted_generic_medium_writer_descriptor.
Proof.
  unfold compact_medium_layout_receipt, extracted_generic_globalenv,
    extracted_generic_medium_writer_descriptor.
  do 2 eexists. repeat split; reflexivity.
Qed.

Theorem extracted_generic_large_writer_layout_receipt :
  compact_large_layout_receipt extracted_generic_globalenv
    extracted_generic_large_writer_descriptor.
Proof.
  unfold compact_large_layout_receipt, compact_medium_layout_receipt,
    compact_large_writer_medium_view, extracted_generic_globalenv,
    extracted_generic_large_writer_descriptor.
  do 2 eexists. repeat split; reflexivity.
Qed.

Theorem extracted_fast_medium_writer_identifiers_well_formed :
  compact_medium_writer_identifiers_well_formed
    extracted_fast_medium_writer_descriptor.
Proof.
  unfold compact_medium_writer_identifiers_well_formed,
    extracted_fast_medium_writer_descriptor.
  cbn. repeat split; discriminate.
Qed.

Theorem extracted_generic_medium_writer_identifiers_well_formed :
  compact_medium_writer_identifiers_well_formed
    extracted_generic_medium_writer_descriptor.
Proof.
  unfold compact_medium_writer_identifiers_well_formed,
    extracted_generic_medium_writer_descriptor.
  cbn. repeat split; discriminate.
Qed.

Theorem extracted_generic_large_writer_identifiers_well_formed :
  compact_large_writer_identifiers_well_formed
    extracted_generic_large_writer_descriptor.
Proof.
  unfold compact_large_writer_identifiers_well_formed,
    compact_medium_writer_identifiers_well_formed,
    compact_large_writer_medium_view,
    extracted_generic_large_writer_descriptor.
  cbn. repeat split; discriminate.
Qed.

Theorem extracted_generic_large_boxer_identifiers_well_formed :
  compact_large_boxer_identifiers_well_formed
    extracted_generic_large_boxer_descriptor.
Proof.
  unfold compact_large_boxer_identifiers_well_formed,
    extracted_generic_large_boxer_descriptor.
  cbn. repeat split; discriminate.
Qed.

Definition extracted_fast_medium_writer_internal_memory_contract :
  @compact_internal_medium_writer_result_spec Clight.function_entry2
    extracted_fast_globalenv extracted_fast_medium_writer_function
    compact_medium_memory_relation.
Proof.
  unfold extracted_fast_medium_writer_function.
  rewrite extracted_fast_medium_writer_clight_shape.
  exact (compact_medium_writer_internal_result_from_clight
    extracted_fast_globalenv extracted_fast_medium_writer_descriptor
    extracted_fast_medium_writer_layout_receipt
    extracted_fast_medium_writer_identifiers_well_formed).
Defined.

Definition extracted_generic_medium_writer_internal_memory_contract :
  @compact_internal_medium_writer_result_spec Clight.function_entry2
    extracted_generic_globalenv extracted_generic_medium_writer_function
    compact_medium_memory_relation.
Proof.
  unfold extracted_generic_medium_writer_function.
  rewrite extracted_generic_medium_writer_clight_shape.
  exact (compact_medium_writer_internal_result_from_clight
    extracted_generic_globalenv extracted_generic_medium_writer_descriptor
    extracted_generic_medium_writer_layout_receipt
    extracted_generic_medium_writer_identifiers_well_formed).
Defined.

Definition extracted_generic_large_writer_internal_memory_contract :
  @compact_internal_large_writer_result_spec Clight.function_entry2
    extracted_generic_globalenv extracted_generic_large_writer_function
    compact_large_memory_relation.
Proof.
  unfold extracted_generic_large_writer_function.
  rewrite extracted_generic_large_writer_clight_shape.
  exact (compact_large_writer_internal_result_from_clight
    extracted_generic_globalenv extracted_generic_large_writer_descriptor
    extracted_generic_large_writer_layout_receipt
    extracted_generic_large_writer_identifiers_well_formed).
Defined.

Theorem extracted_fast_boxer_clight_shape :
  extracted_fast_boxer_function =
    compact_fast_boxer_function
      extracted_fast_boxer_runtime_descriptor extracted_fast_boxer_locals.
Proof. reflexivity. Qed.

Theorem extracted_generic_medium_clight_shape :
  extracted_generic_medium_boxer_function =
    compact_generic_medium_function
      extracted_generic_boxer_runtime_descriptor
      extracted_generic_medium_locals.
Proof. reflexivity. Qed.

Theorem extracted_generic_boxer_clight_shape :
  extracted_generic_boxer_function =
    compact_generic_boxer_function
      extracted_generic_boxer_runtime_descriptor
      extracted_generic_boxer_locals.
Proof. reflexivity. Qed.

Theorem extracted_fast_medium_writer_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_fast_globalenv
      PyCompactLong_MultiplyClight.__CRIS_write_medium = Some block /\
    Genv.find_def extracted_fast_globalenv block =
      Some
        (AST.Gfun
          (Ctypes.Internal extracted_fast_medium_writer_function)).
Proof.
  unfold extracted_fast_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_medium_writer_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_generic_globalenv
      CRISGuarded_long_mulClight.__CRIS_write_medium = Some block /\
    Genv.find_def extracted_generic_globalenv block =
      Some
        (AST.Gfun
          (Ctypes.Internal extracted_generic_medium_writer_function)).
Proof.
  unfold extracted_generic_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_large_writer_globalenv_binding :
  @compact_large_writer_globalenv_binding extracted_generic_globalenv
    extracted_generic_large_boxer_descriptor
    extracted_generic_large_writer_function.
Proof.
  unfold compact_large_writer_globalenv_binding,
    extracted_generic_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_fast_medium_classifier_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_fast_globalenv
      PyCompactLong_MultiplyClight.__CRIS_is_medium_int = Some block /\
    Genv.find_def extracted_fast_globalenv block =
      Some
        (AST.Gfun
          (Ctypes.Internal extracted_fast_medium_classifier_function)).
Proof.
  unfold extracted_fast_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_medium_classifier_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_generic_globalenv
      CRISGuarded_long_mulClight.__CRIS_is_medium_int = Some block /\
    Genv.find_def extracted_generic_globalenv block =
      Some
        (AST.Gfun
          (Ctypes.Internal extracted_generic_medium_classifier_function)).
Proof.
  unfold extracted_generic_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_fast_decoder_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_fast_globalenv
      PyCompactLong_MultiplyClight.__CRIS_release_compact_value = Some block /\
    Genv.find_def extracted_fast_globalenv block =
      Some (AST.Gfun
        (Ctypes.Internal
          PyCompactLong_MultiplyClight.f__CRIS_release_compact_value)).
Proof.
  unfold extracted_fast_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_decoder_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_generic_globalenv
      CRISGuarded_long_mulClight.__CRIS_release_compact_value = Some block /\
    Genv.find_def extracted_generic_globalenv block =
      Some (AST.Gfun
        (Ctypes.Internal
          CRISGuarded_long_mulClight.f__CRIS_release_compact_value)).
Proof.
  unfold extracted_generic_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_output_observer_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_output_observer_globalenv
      PyLongSTwoDigitsObserverClight.__CRIS_observe_stwodigits = Some block /\
    Genv.find_def extracted_output_observer_globalenv block =
      Some
        (AST.Gfun
          (Ctypes.Internal
            PyLongSTwoDigitsObserverClight.f__CRIS_observe_stwodigits)).
Proof.
  unfold extracted_output_observer_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_fast_boxer_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_fast_globalenv
      PyCompactLong_MultiplyClight._medium_from_stwodigits = Some block /\
    Genv.find_def extracted_fast_globalenv block =
      Some (AST.Gfun (Ctypes.Internal extracted_fast_boxer_function)).
Proof.
  unfold extracted_fast_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_boxer_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_generic_globalenv
      CRISGuarded_long_mulClight.__PyLong_FromSTwoDigits = Some block /\
    Genv.find_def extracted_generic_globalenv block =
      Some (AST.Gfun (Ctypes.Internal extracted_generic_boxer_function)).
Proof.
  unfold extracted_generic_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_medium_boxer_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_generic_globalenv
      CRISGuarded_long_mulClight.__CRIS_long_from_medium = Some block /\
    Genv.find_def extracted_generic_globalenv block =
      Some
        (AST.Gfun
          (Ctypes.Internal extracted_generic_medium_boxer_function)).
Proof.
  unfold extracted_generic_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_large_boxer_globalenv_binding :
  @compact_unary_boxer_globalenv_binding extracted_generic_globalenv
    (cbrd_long_from_large extracted_generic_boxer_runtime_descriptor)
    extracted_generic_large_boxer_function.
Proof.
  unfold compact_unary_boxer_globalenv_binding,
    extracted_generic_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_fast_small_provider_globalenv_binding :
  @compact_unary_boxer_globalenv_binding extracted_fast_globalenv
    (cbrd_get_small extracted_fast_boxer_runtime_descriptor)
    extracted_fast_small_provider_function.
Proof.
  unfold compact_unary_boxer_globalenv_binding,
    extracted_fast_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_small_provider_globalenv_binding :
  @compact_unary_boxer_globalenv_binding extracted_generic_globalenv
    (cbrd_get_small extracted_generic_boxer_runtime_descriptor)
    extracted_generic_small_provider_function.
Proof.
  unfold compact_unary_boxer_globalenv_binding,
    extracted_generic_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_fast_runtime_freelist_pop_ints_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_fast_globalenv
      PyCompactLong_MultiplyClight.__CRIS_freelist_pop_ints = Some block /\
    Genv.find_def extracted_fast_globalenv block =
      Some (AST.Gfun
        (Ctypes.External
          (AST.EF_external "_CRIS_freelist_pop_ints"
            (AST.mksignature (nil)
              AST.Xptr AST.cc_default))
          (nil)
          (Ctypes.Tpointer (Ctypes.Tstruct PyCompactLong_MultiplyClight.__longobject Ctypes.noattr) Ctypes.noattr) AST.cc_default)).
Proof.
  unfold extracted_fast_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_fast_runtime_object_malloc_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_fast_globalenv
      PyCompactLong_MultiplyClight.__CRIS_object_malloc = Some block /\
    Genv.find_def extracted_fast_globalenv block =
      Some (AST.Gfun
        (Ctypes.External
          (AST.EF_external "_CRIS_object_malloc"
            (AST.mksignature (AST.Xlong :: nil)
              AST.Xptr AST.cc_default))
          ((Ctypes.Tlong Ctypes.Unsigned Ctypes.noattr) :: nil)
          (Ctypes.Tpointer (Ctypes.Tstruct PyCompactLong_MultiplyClight.__longobject Ctypes.noattr) Ctypes.noattr) AST.cc_default)).
Proof.
  unfold extracted_fast_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_fast_runtime_object_init_long_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_fast_globalenv
      PyCompactLong_MultiplyClight.__CRIS_object_init_long = Some block /\
    Genv.find_def extracted_fast_globalenv block =
      Some (AST.Gfun
        (Ctypes.External
          (AST.EF_external "_CRIS_object_init_long"
            (AST.mksignature (AST.Xptr :: nil)
              AST.Xvoid AST.cc_default))
          ((Ctypes.Tpointer (Ctypes.Tstruct PyCompactLong_MultiplyClight.__longobject Ctypes.noattr) Ctypes.noattr) :: nil)
          Ctypes.Tvoid AST.cc_default)).
Proof.
  unfold extracted_fast_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_runtime_freelist_pop_ints_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_generic_globalenv
      CRISGuarded_long_mulClight.__CRIS_freelist_pop_ints = Some block /\
    Genv.find_def extracted_generic_globalenv block =
      Some (AST.Gfun
        (Ctypes.External
          (AST.EF_external "_CRIS_freelist_pop_ints"
            (AST.mksignature (nil)
              AST.Xptr AST.cc_default))
          (nil)
          (Ctypes.Tpointer (Ctypes.Tstruct CRISGuarded_long_mulClight.__longobject Ctypes.noattr) Ctypes.noattr) AST.cc_default)).
Proof.
  unfold extracted_generic_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_runtime_object_malloc_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_generic_globalenv
      CRISGuarded_long_mulClight.__CRIS_object_malloc = Some block /\
    Genv.find_def extracted_generic_globalenv block =
      Some (AST.Gfun
        (Ctypes.External
          (AST.EF_external "_CRIS_object_malloc"
            (AST.mksignature (AST.Xlong :: nil)
              AST.Xptr AST.cc_default))
          ((Ctypes.Tlong Ctypes.Unsigned Ctypes.noattr) :: nil)
          (Ctypes.Tpointer (Ctypes.Tstruct CRISGuarded_long_mulClight.__longobject Ctypes.noattr) Ctypes.noattr) AST.cc_default)).
Proof.
  unfold extracted_generic_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_runtime_object_init_long_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_generic_globalenv
      CRISGuarded_long_mulClight.__CRIS_object_init_long = Some block /\
    Genv.find_def extracted_generic_globalenv block =
      Some (AST.Gfun
        (Ctypes.External
          (AST.EF_external "_CRIS_object_init_long"
            (AST.mksignature (AST.Xptr :: nil)
              AST.Xvoid AST.cc_default))
          ((Ctypes.Tpointer (Ctypes.Tstruct CRISGuarded_long_mulClight.__longobject Ctypes.noattr) Ctypes.noattr) :: nil)
          Ctypes.Tvoid AST.cc_default)).
Proof.
  unfold extracted_generic_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_runtime_long_alloc_two_digits_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_generic_globalenv
      CRISGuarded_long_mulClight.__CRIS_long_alloc_two_digits = Some block /\
    Genv.find_def extracted_generic_globalenv block =
      Some (AST.Gfun
        (Ctypes.External
          (AST.EF_external "_CRIS_long_alloc_two_digits"
            (AST.mksignature (nil)
              AST.Xptr AST.cc_default))
          (nil)
          (Ctypes.Tpointer (Ctypes.Tstruct CRISGuarded_long_mulClight.__longobject Ctypes.noattr) Ctypes.noattr) AST.cc_default)).
Proof.
  unfold extracted_generic_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_runtime_no_memory_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_generic_globalenv
      CRISGuarded_long_mulClight.__CRIS_no_memory = Some block /\
    Genv.find_def extracted_generic_globalenv block =
      Some (AST.Gfun
        (Ctypes.External
          (AST.EF_external "_CRIS_no_memory"
            (AST.mksignature (nil)
              AST.Xvoid AST.cc_default))
          (nil)
          Ctypes.Tvoid AST.cc_default)).
Proof.
  unfold extracted_generic_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.


Definition extracted_fast_descriptor : compact_binary_descriptor :=
  {| cbd_operation := CBMultiply;
     cbd_struct := PyCompactLong_MultiplyClight.__longobject;
     cbd_left := PyCompactLong_MultiplyClight._a;
     cbd_right := PyCompactLong_MultiplyClight._b;
     cbd_value := PyCompactLong_MultiplyClight._v;
     cbd_decoded_left := PyCompactLong_MultiplyClight._t'1;
     cbd_decoded_right := PyCompactLong_MultiplyClight._t'2;
     cbd_boxed := PyCompactLong_MultiplyClight._t'3;
     cbd_decoder :=
       PyCompactLong_MultiplyClight.__CRIS_release_compact_value;
     cbd_boxer := PyCompactLong_MultiplyClight._medium_from_stwodigits |}.

Definition extracted_generic_descriptor : compact_binary_descriptor :=
  {| cbd_operation := CBMultiply;
     cbd_struct := CRISGuarded_long_mulClight.__longobject;
     cbd_left := CRISGuarded_long_mulClight._a;
     cbd_right := CRISGuarded_long_mulClight._b;
     cbd_value := CRISGuarded_long_mulClight._v;
     cbd_decoded_left := CRISGuarded_long_mulClight._t'1;
     cbd_decoded_right := CRISGuarded_long_mulClight._t'2;
     cbd_boxed := CRISGuarded_long_mulClight._t'3;
     cbd_decoder :=
       CRISGuarded_long_mulClight.__CRIS_release_compact_value;
     cbd_boxer := CRISGuarded_long_mulClight.__PyLong_FromSTwoDigits |}.

Theorem PyCompactLong_Multiply_clight_shape :
  PyCompactLong_MultiplyClight.f__PyCompactLong_Multiply =
    compact_binary_function extracted_fast_descriptor.
Proof. reflexivity. Qed.

Theorem PyCompactLong_Multiply_clight_shape_operation :
  cbd_operation extracted_fast_descriptor = CBMultiply.
Proof. reflexivity. Qed.

Theorem PyCompactLong_Multiply_clight_shape_descriptor_well_formed :
  compact_binary_descriptor_well_formed extracted_fast_descriptor.
Proof.
  unfold compact_binary_descriptor_well_formed. cbn.
  unfold PyCompactLong_MultiplyClight._b, PyCompactLong_MultiplyClight._t'1, PyCompactLong_MultiplyClight._t'2.
  split; discriminate.
Qed.

Theorem PyCompactLong_Multiply_clight_shape_observation :
  forall function_entry ge,
    compact_binary_helper_contract function_entry ge
      PyCompactLong_MultiplyClight.f__PyCompactLong_Multiply extracted_fast_descriptor.
Proof.
  intros function_entry ge.
  rewrite PyCompactLong_Multiply_clight_shape.
  apply canonical_compact_binary_helper_contract.
  exact PyCompactLong_Multiply_clight_shape_descriptor_well_formed.
Qed.

Theorem CRISGuarded_long_mul_clight_shape :
  CRISGuarded_long_mulClight.f__CRISGuarded_long_mul =
    compact_binary_function extracted_generic_descriptor.
Proof. reflexivity. Qed.

Theorem CRISGuarded_long_mul_clight_shape_descriptor_well_formed :
  compact_binary_descriptor_well_formed extracted_generic_descriptor.
Proof.
  unfold compact_binary_descriptor_well_formed. cbn.
  unfold CRISGuarded_long_mulClight._b,
    CRISGuarded_long_mulClight._t'1, CRISGuarded_long_mulClight._t'2.
  split; discriminate.
Qed.

Theorem CRISGuarded_long_mul_clight_shape_observation :
  forall function_entry ge,
    compact_binary_helper_contract function_entry ge
      CRISGuarded_long_mulClight.f__CRISGuarded_long_mul
      extracted_generic_descriptor.
Proof.
  intros function_entry ge.
  rewrite CRISGuarded_long_mul_clight_shape.
  apply canonical_compact_binary_helper_contract.
  exact CRISGuarded_long_mul_clight_shape_descriptor_well_formed.
Qed.

Theorem PyCompactLong_Multiply_clight_shape_guarded_generic_agreement :
  forall left right,
    denote_compact_binary (cbd_operation extracted_fast_descriptor)
      left right =
    denote_compact_binary (cbd_operation extracted_generic_descriptor)
      left right.
Proof. reflexivity. Qed.

Theorem extracted_guard_scoped_result_fits_two_digits :
  forall left right,
    compact_payload left ->
    compact_payload right ->
    compact_two_digit_payload
      (denote_compact_binary
        (cbd_operation extracted_generic_descriptor) left right).
Proof.
  intros left right Hleft Hright.
  apply compact_binary_result_fits_two_digits; assumption.
Qed.

Definition extracted_checked_pair : checked_compact_binary_pair.
Proof.
  refine {| ccbp_fast_descriptor := extracted_fast_descriptor;
             ccbp_generic_descriptor := extracted_generic_descriptor;
             ccbp_fast_function := PyCompactLong_MultiplyClight.f__PyCompactLong_Multiply;
             ccbp_generic_function :=
               CRISGuarded_long_mulClight.f__CRISGuarded_long_mul |}.
  - intros function_entry ge. apply CBCCNamed.
    apply PyCompactLong_Multiply_clight_shape_observation.
  - intros function_entry ge. apply CBCCNamed.
    apply CRISGuarded_long_mul_clight_shape_observation.
  - apply PyCompactLong_Multiply_clight_shape_guarded_generic_agreement.
Defined.

Print Assumptions PyCompactLong_Multiply_clight_shape.
Print Assumptions PyLongSTwoDigitsObserver_clight_shape.
Print Assumptions PyLongSTwoDigitsObserver_clight_shape_memory_purity.
Print Assumptions PyLongReleaseCompactValue_clight_shape.
Print Assumptions extracted_fast_release_decoder_clight_shape.
Print Assumptions extracted_generic_release_decoder_clight_shape.
Print Assumptions extracted_fast_decoder_clight_shape.
Print Assumptions extracted_generic_decoder_clight_shape.
Print Assumptions extracted_fast_decoder_clight_memory_purity.
Print Assumptions extracted_generic_decoder_clight_memory_purity.
Print Assumptions extracted_fast_small_classifier_clight_shape.
Print Assumptions extracted_generic_small_classifier_clight_shape.
Print Assumptions extracted_fast_medium_classifier_clight_shape.
Print Assumptions extracted_generic_medium_classifier_clight_shape.
Print Assumptions extracted_fast_medium_writer_clight_shape.
Print Assumptions extracted_generic_medium_writer_clight_shape.
Print Assumptions extracted_generic_large_writer_clight_shape.
Print Assumptions extracted_generic_large_boxer_clight_shape.
Print Assumptions extracted_fast_object_header_abi_size.
Print Assumptions extracted_fast_long_object_abi_size.
Print Assumptions extracted_fast_long_value_abi_offset.
Print Assumptions extracted_generic_object_header_abi_size.
Print Assumptions extracted_generic_long_object_abi_size.
Print Assumptions extracted_generic_long_value_abi_offset.
Print Assumptions extracted_fast_decoder_globalenv_binding.
Print Assumptions extracted_generic_decoder_globalenv_binding.
Print Assumptions extracted_output_observer_globalenv_binding.
Print Assumptions extracted_fast_medium_writer_globalenv_binding.
Print Assumptions extracted_generic_medium_writer_globalenv_binding.
Print Assumptions extracted_generic_large_writer_globalenv_binding.
Print Assumptions extracted_generic_large_boxer_globalenv_binding.
Print Assumptions extracted_fast_medium_classifier_globalenv_binding.
Print Assumptions extracted_generic_medium_classifier_globalenv_binding.
Print Assumptions extracted_fast_medium_writer_layout_receipt.
Print Assumptions extracted_generic_medium_writer_layout_receipt.
Print Assumptions extracted_generic_large_writer_layout_receipt.
Print Assumptions extracted_fast_medium_writer_identifiers_well_formed.
Print Assumptions extracted_generic_medium_writer_identifiers_well_formed.
Print Assumptions extracted_generic_large_writer_identifiers_well_formed.
Print Assumptions extracted_generic_large_boxer_identifiers_well_formed.
Print Assumptions extracted_fast_medium_writer_internal_memory_contract.
Print Assumptions extracted_generic_medium_writer_internal_memory_contract.
Print Assumptions extracted_generic_large_writer_internal_memory_contract.
Print Assumptions extracted_fast_boxer_globalenv_binding.
Print Assumptions extracted_generic_boxer_globalenv_binding.
Print Assumptions extracted_fast_boxer_clight_shape.
Print Assumptions extracted_generic_medium_clight_shape.
Print Assumptions extracted_generic_boxer_clight_shape.
Print Assumptions PyCompactLong_Multiply_clight_shape_operation.
Print Assumptions PyCompactLong_Multiply_clight_shape_observation.
Print Assumptions CRISGuarded_long_mul_clight_shape.
Print Assumptions CRISGuarded_long_mul_clight_shape_observation.
Print Assumptions PyCompactLong_Multiply_clight_shape_guarded_generic_agreement.
Print Assumptions extracted_guard_scoped_result_fits_two_digits.
Print Assumptions extracted_checked_pair.
