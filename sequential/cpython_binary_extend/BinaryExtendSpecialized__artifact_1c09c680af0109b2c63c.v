From CRIS.common Require Import CRIS.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend BinaryExtendHeader__artifact_1c09c680af0109b2c63c.
From CRIS.cpython_binary_extend.generated Require Import BinaryOpExtendConstructionExtracted__artifact_1c09c680af0109b2c63c BinaryOpExtendExtracted__artifact_1c09c680af0109b2c63c.
Module BinaryExtendSpecialized__artifact_1c09c680af0109b2c63c. Section S.
  Import CPythonBinaryOpExtend BinaryOpExtendConstructionExtracted__artifact_1c09c680af0109b2c63c.
  Context `{!crisG Γ Σ α β τ _S _I}.
  Definition scopes : list string := [].
  Definition run (input : InstalledInput) : itree crisE Outcome := Ret (BinaryOpExtendExtracted__artifact_1c09c680af0109b2c63c.extracted_dispatch input).
  Lemma run_matches input : BinaryOpExtendExtracted__artifact_1c09c680af0109b2c63c.extracted_dispatch input = generic_binary_op (installed_state input).
  Proof. apply BinaryOpExtendExtracted__artifact_1c09c680af0109b2c63c.extracted_dispatch_matches_generic. Qed.
  Definition fnsems : fnsemmap := {[fid BinaryExtendHdr.run # (msk_scp scopes msk_true, (None, cfunU BinaryExtendHdr.run run))]}.
  Program Definition smod : SMod.t := {| SMod.scopes := scopes; SMod.fnsems := fnsems; SMod.initial_st := ∅ |}.
  Solve All Obligations with mod_tac.
  Definition t : Mod.t := SMod.to_mod ∅ smod.
End S. End BinaryExtendSpecialized__artifact_1c09c680af0109b2c63c.
