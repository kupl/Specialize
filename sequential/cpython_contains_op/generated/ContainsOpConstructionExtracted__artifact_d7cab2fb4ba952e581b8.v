(** Generated from name-independent typed SourceEffectIR
    membership action, protocol-slot, installer, and dataflow evidence.
    Concrete provider names are diagnostic provenance only.
    CPython 3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module ContainsOpConstructionExtracted__artifact_d7cab2fb4ba952e581b8.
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
    ["aae946d48ec215d387d8dc3c9d905285cf1315ac2cad9cfebd533f48909d3a33"; "c361b2069886b90114013288e0fdc370e1b39ba476c952d6e96114c00ef8a327"; "d2c8e01703fd5365f7ea1733a7967ee8b24291fb4d073db11c34f24c7e17651b"; "1370f40f227f01d88c7754afa7727ea722bf38e904ef9320231fc0f593c6427f"; "2356622250a182555f54e5699db5cad1f1bba1921c0e61383b28d120d7f07749"; "cc3f329e5240eddab9866c1d97b7bfedb9b60c90e050f20df591065a1f306a86"; "83df2fb2a462152a3a5a3d9843f4a869db4746f7e5625d1a8260cd6a27adecce"].
  Definition atomic_contract_hashes : list string :=
    ["9fdb1b8eed6411e0486ab2edadf092e7858d07dfdb92cbc8691e4ed13b24556c"; "37aac6783cca5f8245f09a1363e95e3c73da50ae3f7b70e7442e592f56b207c6"; "d75e31daec380837e281e40cca89ec547ed9d9955052423ffbc2b3ba015af1c8"; "cc8cd550e2e617b36fa02d04004aa291bcf8984dd4cf9926fcbbf549833bb9b4"; "5b1693bb7d4fed4f31ee91394b6090cdcf15e5081ad510410915ab8e478fde9c"; "789e0c80fdc5970a82dba27c45be06f5fe25a7d85306df8fd3d072fd336afc38"; "baa81a91220504fd5f3be51a2279386ae54c09740e2c4559044831e3124db715"].
  Definition source_content_hashes : list string :=
    ["506c96c233dc4957b9bfa395c1b779aff6c121b4c2942a55a6eae3a1f3fe8c03"; "a99557de968217e7ee630d7e89268b9e610e75066ae25a1fa33e59da0b9a21f0"; "9b5fb10dbce79146d8049f7515ed317bf09796cf1e040cc9cd3e25df3e1f3a7f"; "2f0f92ac6761f05526d8d38915267d73e2a6af2e1fa3550e2843da93552f9b23"; "a90dc40761334632b48598d89ceb69143c3eb8d892ffdf8e43af9331187fe8b0"; "b1050da88b1909bd68e80866f7b95465808345d321b72d2c77157e40ef795dd1"; "0af3109d16e1341051bda1b06ec383530c28fd4bcd5108796c2134e1e8c9dae5"].
  Definition interprocedural_binding_hashes : list string :=
    ["d851a1970fd52bb555c0c1ba84529549ba7e4fcaa6cf70e77020e2e52e059a1b"; "41d41c21b788f9986b22ae5a6296829d99de3839d9197dd1f7e0855576ee6686"; "6f547206d723f84f5444a7d30508715bd595ff01d0566111bd79d23cddab7b16"; "3fe2f0ab161dc2b1690936f55a4ecd8fd72a56c26513b8540d086db6c43c350b"; "80932cbcc881309c01830152c39c5382112d0ff06ffefc59ee591b9eb35362b7"; "13d0b2b070bf44d9fd8322f69c0c035acbb480e4195d1b7723dd693259e97dba"; "f701695350be8195ccb666ed4870c984c972f999a374df98dc80b2111330eef8"].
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
End ContainsOpConstructionExtracted__artifact_d7cab2fb4ba952e581b8.

Print Assumptions
  ContainsOpConstructionExtracted__artifact_d7cab2fb4ba952e581b8.source_generic_step_sound.
