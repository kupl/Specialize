From CRIS.common Require Import CRIS.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend BinaryExtendHeader__artifact_d260900cf36da074ff6f.
From CRIS.cpython_binary_extend.generated Require Import BinaryOpExtendConstructionExtracted__artifact_d260900cf36da074ff6f BinaryOpExtendExtracted__artifact_d260900cf36da074ff6f.
Module BinaryExtendSpecialized__artifact_d260900cf36da074ff6f. Section S.
  Import CPythonBinaryOpExtend BinaryOpExtendConstructionExtracted__artifact_d260900cf36da074ff6f.
  Context `{!crisG Γ Σ α β τ _S _I}.
  Definition scopes : list string := [].
  Definition run (input : InstalledInput) : itree crisE Outcome := Ret (BinaryOpExtendExtracted__artifact_d260900cf36da074ff6f.extracted_dispatch input).
  Lemma run_matches input : BinaryOpExtendExtracted__artifact_d260900cf36da074ff6f.extracted_dispatch input = generic_binary_op (installed_state input).
  Proof. apply BinaryOpExtendExtracted__artifact_d260900cf36da074ff6f.extracted_dispatch_matches_generic. Qed.
  Definition fnsems : fnsemmap := {[fid BinaryExtendHdr.run # (msk_scp scopes msk_true, (None, cfunU BinaryExtendHdr.run run))]}.
  Program Definition smod : SMod.t := {| SMod.scopes := scopes; SMod.fnsems := fnsems; SMod.initial_st := ∅ |}.
  Solve All Obligations with mod_tac.
  Definition t : Mod.t := SMod.to_mod ∅ smod.
End S. End BinaryExtendSpecialized__artifact_d260900cf36da074ff6f.
