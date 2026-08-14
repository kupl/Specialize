(** Generated from name-independent typed SourceEffectIR
    membership action, protocol-slot, installer, and dataflow evidence.
    Concrete provider names are diagnostic provenance only.
    CPython 3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module ContainsOpConstructionExtracted__artifact_a9250b9758c7bd0f4337.
  Import CPythonContainsOp.

  Definition source_version : string :=
    "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition bytecode_source_file : string :=
    "Python/bytecodes.c".
  Definition target_names : list string :=
    ["CONTAINS_OP_DICT"; "CONTAINS_OP_SET"].
  Definition installation_lines : list nat := [2945; 2949].
  Definition action_lines : list nat := [3440; 3421].
  Definition protocol_provider_lines : list nat :=
    [5225; 2567].
  Definition source_effect_semantic_hashes : list string :=
    ["d6810d761c12e486b696f07d417a69ebcf0cb0404b8935b12a22ebb5b7c1c059"; "64f7f9d7727fa3bf8f7841172dd77d25d4fc4fa8e5502ff90c5504aa1fe89b19"; "47de69c0883a35ff8d23b072fbc3862cb8bbdd5439ee3fccaa74a05e87b1dd16"; "96708f7792d67539a864dc501288a70cd51bf1219cbb505f2ee52141d4a71e71"; "3d921938c0bee5331ed8c6d4fb07435c18a7bdb469bc606a7488a58748605ba5"; "4d4a8dbfdb714820c40a4bc95e443d32104314f43f06e62d3c514e5640d3e614"; "a9bb59ff901e0f05d94f0bd15cb2ecc057ba94f01a5f2125c8cff85be081dff5"].
  Definition atomic_contract_hashes : list string :=
    ["9fdb1b8eed6411e0486ab2edadf092e7858d07dfdb92cbc8691e4ed13b24556c"; "37aac6783cca5f8245f09a1363e95e3c73da50ae3f7b70e7442e592f56b207c6"; "d75e31daec380837e281e40cca89ec547ed9d9955052423ffbc2b3ba015af1c8"; "cc8cd550e2e617b36fa02d04004aa291bcf8984dd4cf9926fcbbf549833bb9b4"; "5b1693bb7d4fed4f31ee91394b6090cdcf15e5081ad510410915ab8e478fde9c"; "789e0c80fdc5970a82dba27c45be06f5fe25a7d85306df8fd3d072fd336afc38"; "baa81a91220504fd5f3be51a2279386ae54c09740e2c4559044831e3124db715"].
  Definition source_content_hashes : list string :=
    ["c420269a7df5898527e0e0ca5db3c41ab5c01ee315446ffe1af923bf6ad5cc83"; "189a2a7b118ad91cf27a98ac707245356fc7676f55f4e96774aed937c6732043"; "3cc006671465fc9720f74498d535fbfcc6d2376ef1d2bd601b0850235963a85f"; "76ffb2e420bc86ed2b924fac5f24e386d9306441ba8e4a0c54ed8ab11034c745"; "86d7b34e623d8661e5445ada9810012839d4f8d738e58dd19c8c654e26343ee8"; "a526d1eaada923ea805e76e5526a16f4369b8cc0e1a3a1305544afceb2267736"; "5a63be96690a5bccfff7cacf5d8c84159b24700ef30b8b517a5867fab24dd832"].
  Definition interprocedural_binding_hashes : list string :=
    ["38af27a18a453ea4e79a2043ba53bb74c3f7a4beecf7dc833775741257134c24"; "b2e96bf7f7aebffc4e33d2f46ae372ae6bdd701e4665e86bcb0457d72fd971c1"; "cc3e377176ba935d6b9b9f1bcf4da1d4d5594d1ed2ba484813d1f8be61633866"; "27b92b8a47b8207b2077ac133c4ec26bf756667cc0d96a88c86dd7ec04f0e4d9"; "4ebf59e1622845e9a27913caecdac3f5075d2526a01693d49ad58f57b702af50"; "8d71ce68a1c5134814fa36753c7f1b0e392600ac2ab4953d2894467e29b5054f"; "6ed395e34295b8a4715b2d0826da085efa78f609aa3844674162b8e5c87d638c"].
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
End ContainsOpConstructionExtracted__artifact_a9250b9758c7bd0f4337.

Print Assumptions
  ContainsOpConstructionExtracted__artifact_a9250b9758c7bd0f4337.source_generic_step_sound.
