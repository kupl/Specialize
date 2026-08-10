From CRIS.common Require Import CRIS.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend BinaryExtendHeader__artifact_0cb0b280ef7400ea4055.
From CRIS.cpython_binary_extend.generated Require Import BinaryOpExtendConstructionExtracted__artifact_0cb0b280ef7400ea4055.
Module BinaryExtendGeneric__artifact_0cb0b280ef7400ea4055. Section S.
  Import CPythonBinaryOpExtend BinaryOpExtendConstructionExtracted__artifact_0cb0b280ef7400ea4055.
  Context `{!crisG Γ Σ α β τ _S _I}.
  Definition scopes : list string := [].
  Definition run (input : InstalledInput) : itree crisE Outcome := Ret (generic_binary_op (installed_state input)).
  Definition fnsems : fnsemmap := {[fid BinaryExtendHdr.run # (msk_scp scopes msk_true, (None, cfunU BinaryExtendHdr.run run))]}.
  Program Definition smod : SMod.t := {| SMod.scopes := scopes; SMod.fnsems := fnsems; SMod.initial_st := ∅ |}.
  Solve All Obligations with mod_tac.
  Definition t : Mod.t := SMod.to_mod ∅ smod.
End S. End BinaryExtendGeneric__artifact_0cb0b280ef7400ea4055.
