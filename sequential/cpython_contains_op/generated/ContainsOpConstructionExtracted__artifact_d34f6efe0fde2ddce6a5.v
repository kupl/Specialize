(** Generated from name-independent typed SourceEffectIR
    membership action, protocol-slot, installer, and dataflow evidence.
    Concrete provider names are diagnostic provenance only.
    CPython 3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module ContainsOpConstructionExtracted__artifact_d34f6efe0fde2ddce6a5.
  Import CPythonContainsOp.

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition bytecode_source_file : string :=
    "Python/bytecodes.c".
  Definition target_names : list string :=
    ["CONTAINS_OP_DICT"; "CONTAINS_OP_SET"].
  Definition installation_lines : list nat := [2923; 2927].
  Definition action_lines : list nat := [3405; 3386].
  Definition protocol_provider_lines : list nat :=
    [5276; 2577].
  Definition source_effect_semantic_hashes : list string :=
    ["b34ef679be7b636953f0533f4970e3a398ff37e19a4d7ad4edb49cc63e4589a0"; "71e6bd979b638ff936d3bb9d94462bcbc8a2140c645d713372e1a43f8aa1da9e"; "9ed60d298390fbf26d06ab6f43abb862c3a306822d18541a7c44aa8812407c7e"; "766cb878e1e74c60cfbcdc17028dba2db48da82e2d7ce2647149a7b48a14c8b6"; "8a96210e7ae75c16079cd1dba3fb279d4a9748e0ebc22dd7cd220b4071ef126f"; "db3dd839d9d7dd8354fbe09133668dc5c8089aa6a22c494e3c4b27c66cab80cd"; "3b61ab5d7631f506d0ba92f654112e19d8a43ba6a59295df719484957bcba4a7"].
  Definition atomic_contract_hashes : list string :=
    ["9fdb1b8eed6411e0486ab2edadf092e7858d07dfdb92cbc8691e4ed13b24556c"; "37aac6783cca5f8245f09a1363e95e3c73da50ae3f7b70e7442e592f56b207c6"; "d75e31daec380837e281e40cca89ec547ed9d9955052423ffbc2b3ba015af1c8"; "cc8cd550e2e617b36fa02d04004aa291bcf8984dd4cf9926fcbbf549833bb9b4"; "5b1693bb7d4fed4f31ee91394b6090cdcf15e5081ad510410915ab8e478fde9c"; "789e0c80fdc5970a82dba27c45be06f5fe25a7d85306df8fd3d072fd336afc38"; "baa81a91220504fd5f3be51a2279386ae54c09740e2c4559044831e3124db715"].
  Definition source_content_hashes : list string :=
    ["506c96c233dc4957b9bfa395c1b779aff6c121b4c2942a55a6eae3a1f3fe8c03"; "a99557de968217e7ee630d7e89268b9e610e75066ae25a1fa33e59da0b9a21f0"; "9b5fb10dbce79146d8049f7515ed317bf09796cf1e040cc9cd3e25df3e1f3a7f"; "2f0f92ac6761f05526d8d38915267d73e2a6af2e1fa3550e2843da93552f9b23"; "a90dc40761334632b48598d89ceb69143c3eb8d892ffdf8e43af9331187fe8b0"; "b1050da88b1909bd68e80866f7b95465808345d321b72d2c77157e40ef795dd1"; "0af3109d16e1341051bda1b06ec383530c28fd4bcd5108796c2134e1e8c9dae5"].
  Definition interprocedural_binding_hashes : list string :=
    ["3f720fb18eed71805025f7d7ab2182892df2b28232c8f7adc4409fb6f5b30435"; "1b60cf2dc4cd7ed3257ddc0518a9f98c20ea1af538e55fd6569042649a820150"; "74587a1160fb8665cea9ca4a456599d6b3d55bc4edc61878e9606b9571b71120"; "4cf3f9e93feb572c662807c569ca5cacdd78518d67787b287e3d3fdfa5a24dd8"; "2ae19dbebc6147812db482a63824a5eef358b0f51549768f241546ce27c30154"; "1811892fb88483d1a5bfa4f025b8ce34c05a651335f874f239c310c1e609d4b6"; "cca0f6a2c440846a7e9bf26c86f7d3a9240ee8f5cd4406388cc4c5fa4c89fbdb"].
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
End ContainsOpConstructionExtracted__artifact_d34f6efe0fde2ddce6a5.

Print Assumptions
  ContainsOpConstructionExtracted__artifact_d34f6efe0fde2ddce6a5.source_generic_step_sound.
