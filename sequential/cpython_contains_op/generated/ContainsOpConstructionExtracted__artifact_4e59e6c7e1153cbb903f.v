(** Generated from name-independent typed SourceEffectIR
    membership action, protocol-slot, installer, and dataflow evidence.
    Concrete provider names are diagnostic provenance only.
    CPython 3.16.0a0 (cd98657f0a8767e44c1db40dadedb5e278f7bdac). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module ContainsOpConstructionExtracted__artifact_4e59e6c7e1153cbb903f.
  Import CPythonContainsOp.

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "cd98657f0a8767e44c1db40dadedb5e278f7bdac".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition bytecode_source_file : string :=
    "Python/bytecodes.c".
  Definition target_names : list string :=
    ["CONTAINS_OP_DICT"; "CONTAINS_OP_SET"].
  Definition installation_lines : list nat := [2923; 2927].
  Definition action_lines : list nat := [3410; 3391].
  Definition protocol_provider_lines : list nat :=
    [5276; 2577].
  Definition source_effect_semantic_hashes : list string :=
    ["d6810d761c12e486b696f07d417a69ebcf0cb0404b8935b12a22ebb5b7c1c059"; "64f7f9d7727fa3bf8f7841172dd77d25d4fc4fa8e5502ff90c5504aa1fe89b19"; "47de69c0883a35ff8d23b072fbc3862cb8bbdd5439ee3fccaa74a05e87b1dd16"; "96708f7792d67539a864dc501288a70cd51bf1219cbb505f2ee52141d4a71e71"; "3d921938c0bee5331ed8c6d4fb07435c18a7bdb469bc606a7488a58748605ba5"; "4d4a8dbfdb714820c40a4bc95e443d32104314f43f06e62d3c514e5640d3e614"; "a9bb59ff901e0f05d94f0bd15cb2ecc057ba94f01a5f2125c8cff85be081dff5"].
  Definition atomic_contract_hashes : list string :=
    ["9fdb1b8eed6411e0486ab2edadf092e7858d07dfdb92cbc8691e4ed13b24556c"; "37aac6783cca5f8245f09a1363e95e3c73da50ae3f7b70e7442e592f56b207c6"; "d75e31daec380837e281e40cca89ec547ed9d9955052423ffbc2b3ba015af1c8"; "cc8cd550e2e617b36fa02d04004aa291bcf8984dd4cf9926fcbbf549833bb9b4"; "5b1693bb7d4fed4f31ee91394b6090cdcf15e5081ad510410915ab8e478fde9c"; "789e0c80fdc5970a82dba27c45be06f5fe25a7d85306df8fd3d072fd336afc38"; "baa81a91220504fd5f3be51a2279386ae54c09740e2c4559044831e3124db715"].
  Definition source_content_hashes : list string :=
    ["b30c960e900dd45b047aa84f30da812a60ecf9ee0613c72d590fc8b859a9b7a7"; "a99557de968217e7ee630d7e89268b9e610e75066ae25a1fa33e59da0b9a21f0"; "9b5fb10dbce79146d8049f7515ed317bf09796cf1e040cc9cd3e25df3e1f3a7f"; "66e6d6f08384cd4c28d5dfc43334ff4440b2a2f2a17ae6b6c3729e1bc9afed76"; "f0c3a3087a54c5c6785e2edac168965c4b220bfbac425da097379f8e7d2aa3af"; "d65bad31609757145f68edfa88f8a613e54892caa6e1512006ef8d36995771be"; "25e852294e30018e92ba3a4fb8b66d24361c339c64d8b8c2a8f7ce370eb00438"].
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
End ContainsOpConstructionExtracted__artifact_4e59e6c7e1153cbb903f.

Print Assumptions
  ContainsOpConstructionExtracted__artifact_4e59e6c7e1153cbb903f.source_generic_step_sound.
