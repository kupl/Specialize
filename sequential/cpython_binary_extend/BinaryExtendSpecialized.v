From CRIS.common Require Import CRIS.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend BinaryExtendHeader.
From CRIS.cpython_binary_extend.generated Require Import BinaryOpExtendConstructionExtracted BinaryOpExtendExtracted.
From Stdlib Require Import Logic.FunctionalExtensionality
  Logic.PropExtensionality.
Module BinaryExtendSpecialized. Section S.
  Import CPythonBinaryOpExtend BinaryOpExtendConstructionExtracted.
  Context `{!crisG Γ Σ α β τ _S _I}.
  Definition scopes : list string := [].
  Definition run (input : CertifiedInstalledInput) :
      itree crisE outcome_relation :=
    Ret (BinaryOpExtendExtracted.extracted_dispatch input).
  Lemma run_matches input :
    BinaryOpExtendExtracted.extracted_dispatch input =
    BinaryOpExtendExtracted.extracted_generic input.
  Proof.
    apply functional_extensionality. intros outcome.
    apply propositional_extensionality.
    apply BinaryOpExtendExtracted.extracted_dispatch_matches_generic.
  Qed.
  Definition fnsems : fnsemmap := {[fid BinaryExtendHdr.run # (msk_scp scopes msk_true, (None, cfunU BinaryExtendHdr.run run))]}.
  Program Definition smod : SMod.t := {| SMod.scopes := scopes; SMod.fnsems := fnsems; SMod.initial_st := ∅ |}.
  Solve All Obligations with mod_tac.
  Definition t : Mod.t := SMod.to_mod ∅ smod.
End S. End BinaryExtendSpecialized.
