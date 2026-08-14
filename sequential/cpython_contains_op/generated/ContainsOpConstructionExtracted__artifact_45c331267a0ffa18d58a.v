(** Generated from name-independent typed SourceEffectIR
    membership action, protocol-slot, installer, and dataflow evidence.
    Concrete provider names are diagnostic provenance only.
    CPython 3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module ContainsOpConstructionExtracted__artifact_45c331267a0ffa18d58a.
  Import CPythonContainsOp.

  Definition source_version : string :=
    "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition bytecode_source_file : string :=
    "Python/bytecodes.c".
  Definition target_names : list string :=
    ["CONTAINS_OP_DICT"; "CONTAINS_OP_SET"].
  Definition installation_lines : list nat := [3116; 3120].
  Definition action_lines : list nat := [2809; 2794].
  Definition protocol_provider_lines : list nat :=
    [4837; 2263].
  Definition source_effect_semantic_hashes : list string :=
    ["77e7aa26ca667083f3c474873d5936cb9e29844a095e7b53dd8deede0af42aa9"; "5b402f6d92830acf731f65c903a610ecf584dcf1a57bc39a853c2939990c87af"; "47de69c0883a35ff8d23b072fbc3862cb8bbdd5439ee3fccaa74a05e87b1dd16"; "dc344be0a84ef929b066108fe7f4620c6c2c8f5c2a12e2ea0f6b19477baecdbf"; "6e6625476a2792f7968607ca66d3da2a278992adcac44924469082e0dc89d838"; "4a8644d668c2a3d66fa1a14f679175f40eab159706cbfd65ed2306416677aa7b"; "30aad7dc4846326af23831e003e9719c21420b5273c7504d995310f07d39ae76"].
  Definition atomic_contract_hashes : list string :=
    ["f85dcd0d50521547376e648ef806d55347b511f6ff6b1de07bc2e62b8f6b358d"; "37aac6783cca5f8245f09a1363e95e3c73da50ae3f7b70e7442e592f56b207c6"; "d75e31daec380837e281e40cca89ec547ed9d9955052423ffbc2b3ba015af1c8"; "8631bf1a9300deb5fd22a61f160785529c7de0a690e7020e0e69ed441f9445b2"; "b236b30c84618f47d20933f162b7db82a452429ba5bbc152b23d77aeb6be3d72"; "fcfe147ef9bcfd9e76c32ddb9adf6eb5583e4310b3f78c183a2d45a166e63b73"; "3e2983c7cb1a29ae1a3d0f459ce35075abca4cea260b804395705b061909311b"].
  Definition source_content_hashes : list string :=
    ["f51b55c456da0b3d7bc799ad575625539a0dff560d532b5ff21cb0f684e5b9c9"; "2316a8087b8d42e52463cf7f0d0d9184d4e3a846cb9594e43e4a3620316fe87b"; "05d8f69c2d53c96d2ad35c4bb39c9b26a6dfe6a3878ca42f0f3175a4b7fcb919"; "1fdfa3026fed8eb1927980ef3f76b6fbbe22c22bfd15e2ac591008494aa5c910"; "69537ad10a623bed81c324f20b10b4fb583a1bf83e67d63329e63cebccc2770a"; "e9c22caf64a38005deb99f13cee78fe36de0698b598de4ed3033c4389fb38855"; "cf1f23e9ae7b1e148a77c9031ece266459d96efd241631b07078ac1063838269"].
  Definition interprocedural_binding_hashes : list string :=
    ["573a45ee8319d9156dbffaf6b25353222d51a6c0b497c0b2ca42f1e8ce2001bf"; "4e4d3caaa946bda9007bc8dfc11f9c5f4760b4123c06c44c21b303736e1d5752"; "cc3e377176ba935d6b9b9f1bcf4da1d4d5594d1ed2ba484813d1f8be61633866"; "b9b260ac85f15f95c5887992966abe0cb137bfb7bdbaa103f03643cdeaea9037"; "dcf3199b28251942f20ab9a6d0eac783380a31c19083d4798301ae3c59ca356a"; "0cf8f1e4c61877a1d29741321f21128a86afb7e68cffb240752c9bf1cfc9ee8b"; "8621c09fe316eb6a794ff6be6fc43814a7c5e0d507e8ef4b992ec9af80a0f4de"].
  Definition remaining_trusted_contracts : list string :=
    ["the reviewed exact-container predicates select the source-extracted type objects that consume the certified sequence table"; "the reviewed dict/set membership helper contracts include their hash, equality, and unhashable-set callback behavior"; "reference ownership, allocation failure, free-threaded interference, tracing, profiling, Tier 2/JIT, and signals are outside the current profile"].

  Inductive SuccessfulSourcePath : ContainsKind -> Prop :=
  | source_dict_path : SuccessfulSourcePath ContainsDict
  | source_set_path : SuccessfulSourcePath ContainsSet.

  Record InstalledInput (kind : ContainsKind) : Type := {
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
  }.

  (** Emitted only after checking the typed generic membership action,
      exact-container guard/installer agreement, direct helper contract,
      static sq_contains binding, type-table consumers, cleanup, exception,
      result normalization, and all four SourceEffectIR hashes. *)
  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      guard_contains kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_contains kind (installed_state kind input))
        (generic_contains (installed_state kind input)).
  Proof.
    intros kind input Hguard. apply contains_refinement. exact Hguard.
  Qed.
End ContainsOpConstructionExtracted__artifact_45c331267a0ffa18d58a.

Print Assumptions
  ContainsOpConstructionExtracted__artifact_45c331267a0ffa18d58a.source_generic_step_sound.
