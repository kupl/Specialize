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
From ClightGenerated Require Import BinaryExtendRow10float_compactlong_addClightCertificate.
From ClightGenerated Require Import BinaryExtendRow11float_compactlong_subtractClightCertificate.
From ClightGenerated Require Import BinaryExtendRow12float_compactlong_true_divClightCertificate.
From ClightGenerated Require Import BinaryExtendRow13float_compactlong_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow14compactlong_float_addClightCertificate.
From ClightGenerated Require Import BinaryExtendRow15compactlong_float_subtractClightCertificate.
From ClightGenerated Require Import BinaryExtendRow16compactlong_float_true_divClightCertificate.
From ClightGenerated Require Import BinaryExtendRow17compactlong_float_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow18compactlong_float_addClightCertificate.
From ClightGenerated Require Import BinaryExtendRow19compactlong_float_subtractClightCertificate.
From ClightGenerated Require Import BinaryExtendRow20compactlong_float_true_divClightCertificate.
From ClightGenerated Require Import BinaryExtendRow21compactlong_float_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow22PyList_ConcatClightCertificate.
From ClightGenerated Require Import BinaryExtendRow23PyTuple_ConcatClightCertificate.
From ClightGenerated Require Import BinaryExtendRow24str_int_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow25int_str_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow26str_int_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow27int_str_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow28PyBytes_ConcatClightCertificate.
From ClightGenerated Require Import BinaryExtendRow29PyBytes_ConcatClightCertificate.
From ClightGenerated Require Import BinaryExtendRow30bytes_int_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow31int_bytes_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow32bytes_int_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow33int_bytes_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow34tuple_int_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow35int_tuple_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow36tuple_int_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow37int_tuple_multiplyClightCertificate.
From ClightGenerated Require Import BinaryExtendRow38PyDict_OrClightCertificate.
From ClightGenerated Require Import BinaryExtendRow39PyDict_IOrClightCertificate.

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
  | CertifiedDescriptorRow13 : certified_descriptor_row
  | CertifiedDescriptorRow14 : certified_descriptor_row
  | CertifiedDescriptorRow15 : certified_descriptor_row
  | CertifiedDescriptorRow16 : certified_descriptor_row
  | CertifiedDescriptorRow17 : certified_descriptor_row
  | CertifiedDescriptorRow18 : certified_descriptor_row
  | CertifiedDescriptorRow19 : certified_descriptor_row
  | CertifiedDescriptorRow20 : certified_descriptor_row
  | CertifiedDescriptorRow21 : certified_descriptor_row
  | CertifiedDescriptorRow22 : certified_descriptor_row
  | CertifiedDescriptorRow23 : certified_descriptor_row
  | CertifiedDescriptorRow24 : certified_descriptor_row
  | CertifiedDescriptorRow25 : certified_descriptor_row
  | CertifiedDescriptorRow26 : certified_descriptor_row
  | CertifiedDescriptorRow27 : certified_descriptor_row
  | CertifiedDescriptorRow28 : certified_descriptor_row
  | CertifiedDescriptorRow29 : certified_descriptor_row
  | CertifiedDescriptorRow30 : certified_descriptor_row
  | CertifiedDescriptorRow31 : certified_descriptor_row
  | CertifiedDescriptorRow32 : certified_descriptor_row
  | CertifiedDescriptorRow33 : certified_descriptor_row
  | CertifiedDescriptorRow34 : certified_descriptor_row
  | CertifiedDescriptorRow35 : certified_descriptor_row
  | CertifiedDescriptorRow36 : certified_descriptor_row
  | CertifiedDescriptorRow37 : certified_descriptor_row
  | CertifiedDescriptorRow38 : certified_descriptor_row
  | CertifiedDescriptorRow39 : certified_descriptor_row.

Definition certified_descriptor_count : nat := 40%nat.
Definition certified_descriptor_table_sha256 : string :=
  "cde21001d93a24f1dad2293b4b22159a628aae3b39099337f1b388ea40e0c252".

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
  | CertifiedDescriptorRow14 => 14%nat
  | CertifiedDescriptorRow15 => 15%nat
  | CertifiedDescriptorRow16 => 16%nat
  | CertifiedDescriptorRow17 => 17%nat
  | CertifiedDescriptorRow18 => 18%nat
  | CertifiedDescriptorRow19 => 19%nat
  | CertifiedDescriptorRow20 => 20%nat
  | CertifiedDescriptorRow21 => 21%nat
  | CertifiedDescriptorRow22 => 22%nat
  | CertifiedDescriptorRow23 => 23%nat
  | CertifiedDescriptorRow24 => 24%nat
  | CertifiedDescriptorRow25 => 25%nat
  | CertifiedDescriptorRow26 => 26%nat
  | CertifiedDescriptorRow27 => 27%nat
  | CertifiedDescriptorRow28 => 28%nat
  | CertifiedDescriptorRow29 => 29%nat
  | CertifiedDescriptorRow30 => 30%nat
  | CertifiedDescriptorRow31 => 31%nat
  | CertifiedDescriptorRow32 => 32%nat
  | CertifiedDescriptorRow33 => 33%nat
  | CertifiedDescriptorRow34 => 34%nat
  | CertifiedDescriptorRow35 => 35%nat
  | CertifiedDescriptorRow36 => 36%nat
  | CertifiedDescriptorRow37 => 37%nat
  | CertifiedDescriptorRow38 => 38%nat
  | CertifiedDescriptorRow39 => 39%nat
  end.

Definition certified_descriptor_row_semantic_sha256
    (row : certified_descriptor_row) : string :=
  match row with
  | CertifiedDescriptorRow0 => "b02248946c00f6fb83099dcf2512e5f78231ae571164cba8edff7e10f2c94cf3"
  | CertifiedDescriptorRow1 => "d244ea22c67d5747537309f6fa2be47f9028fdca52362e86f20f087d5dc72d27"
  | CertifiedDescriptorRow2 => "8bffc4cd9231a81209474daf903b5b8e26816241f6ffa58364fab8972621bcd5"
  | CertifiedDescriptorRow3 => "712a91fd9e432dd67a284f99ffc4bf1cec728972ebd94e1b2685e7a7a3ceb5ab"
  | CertifiedDescriptorRow4 => "822a05b9ff421d0f9b21b3ccc8f4af51d3c1a660339bad46a4f004fff32e5ca3"
  | CertifiedDescriptorRow5 => "4fb8009ca0077e60f5fee8b17ff8aabad7dfee6da32962290d6f5a90af1e6238"
  | CertifiedDescriptorRow6 => "cb5895fa66e4dbdcadbf63593bc1747441449599955e789f2bc73e04f5540a17"
  | CertifiedDescriptorRow7 => "0152af9a2b4305a4dc87adf41190d0e38a4c748c3363290ee8442ed6c71e9868"
  | CertifiedDescriptorRow8 => "19eae1caa13e15a9cb3f8e7bc08ff4ff9f12aae25a32a782a8265e99ba7564a2"
  | CertifiedDescriptorRow9 => "9be351aee8bb9a8a513a5cc5384108d98dfa5ec05d01e32d930dbb816c8601a3"
  | CertifiedDescriptorRow10 => "08e81c8688df956b33a5d64a1241cc6156115bc15c3c3e83112218500b4992b1"
  | CertifiedDescriptorRow11 => "01c07eb223ef6e5e6bb299f65da7fd87ad6a6c200fb6376b2c508fc4cd6c44f2"
  | CertifiedDescriptorRow12 => "765ff9cce34a1338cb4ee89064afc297dbe6a1577661553ea5ad63f6c0d107d2"
  | CertifiedDescriptorRow13 => "de49480aaf6b549dd9a333c1ce78992c7c7d1c67a5dd70f8a61dab19f7190f2a"
  | CertifiedDescriptorRow14 => "4dd5ffe544f4b179d70f629b139ac4d909a7cbfe389a3c6c95409d8fe5dd63b3"
  | CertifiedDescriptorRow15 => "519765bdb82e90a582661233a22d269dd06ab0f33d8adddac1634a738a27f155"
  | CertifiedDescriptorRow16 => "825662c78f04088517c1f9ce7ca9239a32fbb7412b34092c11b4522d1fb88a6b"
  | CertifiedDescriptorRow17 => "d37a540a680d728c987e022c64225cca2c427cc8c6e9f9cf6823ad1986a9bba9"
  | CertifiedDescriptorRow18 => "10afebf6ba453a7a4fc8b4f7fdf95d16ef358a34fc99b7a4a850cb4bb3f83635"
  | CertifiedDescriptorRow19 => "f02d57f38bba45bb48d3ef87426cc4ace1112b793d4165f003625b27564e43a4"
  | CertifiedDescriptorRow20 => "dbb83b1b59d37a1667fae3612c860154e13a7d4a8a45b096185ba6a96bc382af"
  | CertifiedDescriptorRow21 => "071432d6e5fdb88da360d5e99f7631a22642071b521efa340ec52beecbe5cada"
  | CertifiedDescriptorRow22 => "ed188fa71b84799f263de718b322ad5edf351087ad7cbc7b447ff871b0d93849"
  | CertifiedDescriptorRow23 => "aadf6ad283ed51b27d6fa3aa7a41a8b67bf6168b2d92d28b16c0c6ddeb836e9d"
  | CertifiedDescriptorRow24 => "75ee1803a7bf8def64151435fae051c610c7bd471c116b9800a02cefaf6a4a83"
  | CertifiedDescriptorRow25 => "6c3b7764a4dd7c0f76318eeca8cad9a89a192ca829a74ee290c1cad9ed7444e6"
  | CertifiedDescriptorRow26 => "ea5d32fc8d7f51ab0205e690be48fd976f896318de4fd1af66edc201bd842a9e"
  | CertifiedDescriptorRow27 => "81a0da1c710764a13dc4bcf695204a992b3e16f1172e5ed7d28f3ee788c76598"
  | CertifiedDescriptorRow28 => "202f5afcbd35e7907d1c1ebdce7ea48025d5b068dcac6c25e3f577baf4f37b91"
  | CertifiedDescriptorRow29 => "a0a469cfdbfcfee2a81d0fc1f1d04f5dc99be4b6911d07f01d512709ecd5951c"
  | CertifiedDescriptorRow30 => "789417462cfe482c69252c908631315ed768fcb5e0cbbdb21cae96c610b63268"
  | CertifiedDescriptorRow31 => "9139500d8d61ee0b573e37952e213094d78a73f448e38d5e4d9d89bed8cce5f9"
  | CertifiedDescriptorRow32 => "704632974b3b25ca7bcf544c440720e3936dc01e3ce43e868e7f52b826ae105a"
  | CertifiedDescriptorRow33 => "7c13a906fd6a083972d1b8f052e84b41fb8260799459680e7ccfccd50be1a46d"
  | CertifiedDescriptorRow34 => "23e4c2c017a135802c54e575a3bc9a3b8d0b6ccb7b4d8446a92b124b79903734"
  | CertifiedDescriptorRow35 => "124aa967042d2fd5bd2a3a0401cd811c71c5c7048a912aee6f6ef9b6bbbe550f"
  | CertifiedDescriptorRow36 => "4a8ba5644b36b0dc5b56a3a20e8c7da88f74f96878ef258753aee4fe9627dcfc"
  | CertifiedDescriptorRow37 => "10fd35c27e6381dee218fd55ffc616bf6dc6f18b4a43dcc36b219dbf17786b36"
  | CertifiedDescriptorRow38 => "f648dfc42d1a2f4dd17469b8858c0f20676c6debae2c5faa6c0a99b50eef778e"
  | CertifiedDescriptorRow39 => "9c786a3ea8dd9fb70c298fa3c622b63d13fbad2f59afebcd0c669978ad1f16bb"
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
        BinaryExtendRow10float_compactlong_addClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow10float_compactlong_addClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow11 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow11float_compactlong_subtractClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow11float_compactlong_subtractClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow12 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow12float_compactlong_true_divClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow12float_compactlong_true_divClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow13 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow13float_compactlong_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow13float_compactlong_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow14 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow14compactlong_float_addClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow14compactlong_float_addClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow15 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow15compactlong_float_subtractClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow15compactlong_float_subtractClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow16 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow16compactlong_float_true_divClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow16compactlong_float_true_divClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow17 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow17compactlong_float_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow17compactlong_float_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow18 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow18compactlong_float_addClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow18compactlong_float_addClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow19 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow19compactlong_float_subtractClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow19compactlong_float_subtractClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow20 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow20compactlong_float_true_divClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow20compactlong_float_true_divClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow21 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow21compactlong_float_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow21compactlong_float_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow22 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow22PyList_ConcatClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow22PyList_ConcatClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow23 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow23PyTuple_ConcatClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow23PyTuple_ConcatClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow24 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow24str_int_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow24str_int_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow25 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow25int_str_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow25int_str_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow26 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow26str_int_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow26str_int_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow27 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow27int_str_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow27int_str_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow28 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow28PyBytes_ConcatClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow28PyBytes_ConcatClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow29 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow29PyBytes_ConcatClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow29PyBytes_ConcatClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow30 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow30bytes_int_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow30bytes_int_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow31 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow31int_bytes_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow31int_bytes_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow32 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow32bytes_int_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow32bytes_int_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow33 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow33int_bytes_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow33int_bytes_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow34 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow34tuple_int_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow34tuple_int_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow35 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow35int_tuple_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow35int_tuple_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow36 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow36tuple_int_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow36tuple_int_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow37 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow37int_tuple_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow37int_tuple_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow38 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow38PyDict_OrClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow38PyDict_OrClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow39 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow39PyDict_IOrClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_fast_function
          BinaryExtendRow39PyDict_IOrClightCertificate.extracted_checked_identical_action_pair))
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
        BinaryExtendRow10float_compactlong_addClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow10float_compactlong_addClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow11 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow11float_compactlong_subtractClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow11float_compactlong_subtractClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow12 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow12float_compactlong_true_divClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow12float_compactlong_true_divClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow13 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow13float_compactlong_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow13float_compactlong_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow14 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow14compactlong_float_addClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow14compactlong_float_addClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow15 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow15compactlong_float_subtractClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow15compactlong_float_subtractClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow16 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow16compactlong_float_true_divClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow16compactlong_float_true_divClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow17 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow17compactlong_float_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow17compactlong_float_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow18 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow18compactlong_float_addClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow18compactlong_float_addClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow19 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow19compactlong_float_subtractClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow19compactlong_float_subtractClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow20 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow20compactlong_float_true_divClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow20compactlong_float_true_divClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow21 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow21compactlong_float_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow21compactlong_float_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow22 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow22PyList_ConcatClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow22PyList_ConcatClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow23 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow23PyTuple_ConcatClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow23PyTuple_ConcatClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow24 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow24str_int_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow24str_int_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow25 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow25int_str_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow25int_str_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow26 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow26str_int_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow26str_int_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow27 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow27int_str_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow27int_str_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow28 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow28PyBytes_ConcatClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow28PyBytes_ConcatClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow29 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow29PyBytes_ConcatClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow29PyBytes_ConcatClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow30 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow30bytes_int_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow30bytes_int_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow31 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow31int_bytes_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow31int_bytes_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow32 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow32bytes_int_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow32bytes_int_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow33 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow33int_bytes_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow33int_bytes_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow34 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow34tuple_int_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow34tuple_int_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow35 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow35int_tuple_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow35int_tuple_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow36 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow36tuple_int_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow36tuple_int_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow37 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow37int_tuple_multiplyClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow37int_tuple_multiplyClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow38 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow38PyDict_OrClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow38PyDict_OrClightCertificate.extracted_checked_identical_action_pair))
        (eai_environment input)
        (eai_temporary_environment input)
        (eai_memory input)
        (eao_trace observation)
        (eao_temporary_environment observation)
        (eao_memory observation)
        (eao_outcome observation)
  | CertifiedDescriptorRow39 =>
      identical_action_execution Clight.function_entry2
        BinaryExtendRow39PyDict_IOrClightCertificate.extracted_action_globalenv
        (Clight.fn_body (ciap_generic_function
          BinaryExtendRow39PyDict_IOrClightCertificate.extracted_checked_identical_action_pair))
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
  - apply BinaryExtendRow10float_compactlong_addClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow11float_compactlong_subtractClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow12float_compactlong_true_divClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow13float_compactlong_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow14compactlong_float_addClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow15compactlong_float_subtractClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow16compactlong_float_true_divClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow17compactlong_float_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow18compactlong_float_addClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow19compactlong_float_subtractClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow20compactlong_float_true_divClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow21compactlong_float_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow22PyList_ConcatClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow23PyTuple_ConcatClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow24str_int_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow25int_str_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow26str_int_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow27int_str_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow28PyBytes_ConcatClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow29PyBytes_ConcatClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow30bytes_int_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow31int_bytes_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow32bytes_int_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow33int_bytes_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow34tuple_int_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow35int_tuple_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow36tuple_int_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow37int_tuple_multiplyClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow38PyDict_OrClightCertificate.extracted_action_execution_agreement.
  - apply BinaryExtendRow39PyDict_IOrClightCertificate.extracted_action_execution_agreement.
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
