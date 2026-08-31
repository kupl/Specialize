From Stdlib Require Import Lia List String.
From compcert Require Import Clight ClightBigstep Events Memory.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import BinaryExtendRow0compactlongs_orClightCertificate.
From ClightGenerated Require Import BinaryExtendRow1compactlongs_andClightCertificate.
From ClightGenerated Require Import BinaryExtendRow2compactlongs_xorClightCertificate.
From ClightGenerated Require Import BinaryExtendRow3compactlongs_orClightCertificate.
From ClightGenerated Require Import BinaryExtendRow4compactlongs_andClightCertificate.
From ClightGenerated Require Import BinaryExtendRow5compactlongs_xorClightCertificate.
From ClightGenerated Require Import BinaryExtendRow6float_compactlong_addClightCertificate.
From ClightGenerated Require Import BinaryExtendRow7float_compactlong_subtractClightCertificate.
From ClightGenerated Require Import BinaryExtendRow8float_compactlong_true_divClightCertificate.
From ClightGenerated Require Import BinaryExtendRow9float_compactlong_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow10compactlong_float_addClightCertificate.
From ClightGenerated Require Import BinaryExtendRow11compactlong_float_subtractClightCertificate.
From ClightGenerated Require Import BinaryExtendRow12compactlong_float_true_divClightCertificate.
From ClightGenerated Require Import BinaryExtendRow13compactlong_float_multiplyClightCertificate.

Open Scope string_scope.

Inductive certified_descriptor_row : Type :=
  | CertifiedDescriptorRow0 : certified_descriptor_row
  | CertifiedDescriptorRow1 : certified_descriptor_row
  | CertifiedDescriptorRow2 : certified_descriptor_row
  | CertifiedDescriptorRow3 : certified_descriptor_row
  | CertifiedDescriptorRow4 : certified_descriptor_row
  | CertifiedDescriptorRow5 : certified_descriptor_row
  | CertifiedDescriptorRow6 : certified_descriptor_row
  | CertifiedDescriptorRow7 : certified_descriptor_row
  | CertifiedDescriptorRow8 : certified_descriptor_row
  | CertifiedDescriptorRow9 : certified_descriptor_row
  | CertifiedDescriptorRow10 : certified_descriptor_row
  | CertifiedDescriptorRow11 : certified_descriptor_row
  | CertifiedDescriptorRow12 : certified_descriptor_row
  | CertifiedDescriptorRow13 : certified_descriptor_row.

Definition certified_descriptor_count : nat := 14%nat.
Definition certified_descriptor_table_sha256 : string :=
  "0367b1d64f20b5804db57700440f4022416a838e9870764f3ceebc540b31046b".

Definition certified_descriptor_row_index
    (row : certified_descriptor_row) : nat :=
  match row with
  | CertifiedDescriptorRow0 => 0%nat
  | CertifiedDescriptorRow1 => 1%nat
  | CertifiedDescriptorRow2 => 2%nat
  | CertifiedDescriptorRow3 => 3%nat
  | CertifiedDescriptorRow4 => 4%nat
  | CertifiedDescriptorRow5 => 5%nat
  | CertifiedDescriptorRow6 => 6%nat
  | CertifiedDescriptorRow7 => 7%nat
  | CertifiedDescriptorRow8 => 8%nat
  | CertifiedDescriptorRow9 => 9%nat
  | CertifiedDescriptorRow10 => 10%nat
  | CertifiedDescriptorRow11 => 11%nat
  | CertifiedDescriptorRow12 => 12%nat
  | CertifiedDescriptorRow13 => 13%nat
  end.

Definition certified_descriptor_row_semantic_sha256
    (row : certified_descriptor_row) : string :=
  match row with
  | CertifiedDescriptorRow0 => "19836c695ca20de25945d1788a1a96da0256c47ea07542c6e113cced65678007"
  | CertifiedDescriptorRow1 => "d3dc111b36f99db565d651a13ff863035ca527356e7fafc8a727c416d75897fd"
  | CertifiedDescriptorRow2 => "9555c3a25f715633d8411495e3281e547f3212be349850e63d573bcdbe926c5f"
  | CertifiedDescriptorRow3 => "047863deffb15b260e553c3258c0003afd99b143358c2be2c50c53ad3f13fc41"
  | CertifiedDescriptorRow4 => "5293b8dab9632344da240fb85deb2d9b40b75fb40d4d4ee84bd31f038088f170"
  | CertifiedDescriptorRow5 => "3433db9be7afab2f3ad4aa2bfe3ce61f985282d571bfd08e90559076017abe88"
  | CertifiedDescriptorRow6 => "5e2bd44a7da1f92e352e033a0a7ad380af12c036ecff85fcbdb261a035ede874"
  | CertifiedDescriptorRow7 => "6f9e1f11ff4b55466ffdd04617c2c0830c7a4520b2816608032127ba01fc6333"
  | CertifiedDescriptorRow8 => "eb9029883dbc76f4ae7fc6e1e0b0f20accfbef3f2786d353e637230729691580"
  | CertifiedDescriptorRow9 => "bfc365d2609d81b1b65e6f377e73558482b868f701ada03aa97ece324b41c236"
  | CertifiedDescriptorRow10 => "ad0f5e9e84f2a6f2198b1cbbc1cd525e2c0325ce6a275802834b4c23b1fb6334"
  | CertifiedDescriptorRow11 => "9c98e2666678e93ed7d0e9a83492cc2bf3ec84a184e0115101c353fa4606bec8"
  | CertifiedDescriptorRow12 => "05bfe8c3591245d83649dba2729e40b4e2ce06cb1c8c591234ad98ab88157806"
  | CertifiedDescriptorRow13 => "e82a6d3c166c431231a4cd2e5885e911fb365009318075ac5918e153eeb73a28"
  end.

Record extracted_action_input : Type := {
  eai_environment : Clight.env;
  eai_temporary_environment : Clight.temp_env;
  eai_memory : Memory.Mem.mem;
}.

Record extracted_action_observation : Type := {
  eao_trace : Events.trace;
  eao_temporary_environment : Clight.temp_env;
  eao_memory : Memory.Mem.mem;
  eao_outcome : ClightBigstep.outcome;
}.

Definition descriptor_row_fast_execution
    (row : certified_descriptor_row)
    (input : extracted_action_input)
    (observation : extracted_action_observation) : Prop :=
  match row with
  | CertifiedDescriptorRow0 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow0compactlongs_orClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow0compactlongs_orClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow1 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow1compactlongs_andClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow1compactlongs_andClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow2 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow2compactlongs_xorClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow2compactlongs_xorClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow3 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow3compactlongs_orClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow3compactlongs_orClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow4 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow4compactlongs_andClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow4compactlongs_andClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow5 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow5compactlongs_xorClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow5compactlongs_xorClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow6 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow6float_compactlong_addClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow6float_compactlong_addClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow7 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow7float_compactlong_subtractClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow7float_compactlong_subtractClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow8 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow8float_compactlong_true_divClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow8float_compactlong_true_divClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow9 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow9float_compactlong_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow9float_compactlong_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow10 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow10compactlong_float_addClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow10compactlong_float_addClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow11 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow11compactlong_float_subtractClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow11compactlong_float_subtractClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow12 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow12compactlong_float_true_divClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow12compactlong_float_true_divClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow13 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow13compactlong_float_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow13compactlong_float_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  end.

Definition descriptor_row_generic_execution
    (row : certified_descriptor_row)
    (input : extracted_action_input)
    (observation : extracted_action_observation) : Prop :=
  match row with
  | CertifiedDescriptorRow0 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow0compactlongs_orClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow0compactlongs_orClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow1 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow1compactlongs_andClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow1compactlongs_andClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow2 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow2compactlongs_xorClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow2compactlongs_xorClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow3 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow3compactlongs_orClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow3compactlongs_orClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow4 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow4compactlongs_andClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow4compactlongs_andClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow5 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow5compactlongs_xorClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow5compactlongs_xorClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow6 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow6float_compactlong_addClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow6float_compactlong_addClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow7 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow7float_compactlong_subtractClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow7float_compactlong_subtractClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow8 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow8float_compactlong_true_divClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow8float_compactlong_true_divClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow9 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow9float_compactlong_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow9float_compactlong_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow10 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow10compactlong_float_addClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow10compactlong_float_addClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow11 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow11compactlong_float_subtractClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow11compactlong_float_subtractClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow12 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow12compactlong_float_true_divClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow12compactlong_float_true_divClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow13 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow13compactlong_float_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow13compactlong_float_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  end.

Theorem all_descriptor_rows_execution_agreement :
  forall row input observation,
    descriptor_row_fast_execution row input observation <->
    descriptor_row_generic_execution row input observation.
Proof.
  intros row input observation.
  destruct row; cbn.
  - apply BinaryExtendRow0compactlongs_orClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow1compactlongs_andClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow2compactlongs_xorClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow3compactlongs_orClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow4compactlongs_andClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow5compactlongs_xorClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow6float_compactlong_addClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow7float_compactlong_subtractClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow8float_compactlong_true_divClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow9float_compactlong_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow10compactlong_float_addClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow11compactlong_float_subtractClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow12compactlong_float_true_divClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow13compactlong_float_multiplyClightCertificate.extracted_action_execution_agreement.
Qed.

Definition projected_execution {Observation : Type}
    (execute : extracted_action_input -> extracted_action_observation -> Prop)
    (project : extracted_action_observation -> Observation)
    (input : extracted_action_input) (observed : Observation) : Prop :=
  exists raw_observation,
    and (execute input raw_observation)
      (project raw_observation = observed).

Theorem all_descriptor_rows_projected_observation_agreement :
  forall (Observation : Type)
    (project : extracted_action_observation -> Observation)
    row input observed,
    projected_execution (descriptor_row_fast_execution row)
      project input observed <->
    projected_execution (descriptor_row_generic_execution row)
      project input observed.
Proof.
  intros Observation project row input observed.
  split; intros [raw_observation [Hexecute Hproject]].
  - exists raw_observation. split.
    + apply (proj1 (all_descriptor_rows_execution_agreement
        row input raw_observation)). exact Hexecute.
    + exact Hproject.
  - exists raw_observation. split.
    + apply (proj2 (all_descriptor_rows_execution_agreement
        row input raw_observation)). exact Hexecute.
    + exact Hproject.
Qed.

Theorem all_descriptor_rows_covered :
  forall row,
    certified_descriptor_row_index row < certified_descriptor_count.
Proof.
  intros row. destruct row;
    unfold certified_descriptor_row_index, certified_descriptor_count;
    lia.
Qed.

Print Assumptions all_descriptor_rows_execution_agreement.
Print Assumptions all_descriptor_rows_projected_observation_agreement.
