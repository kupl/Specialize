From CRIS.common Require Import CRIS.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend BinaryExtendHeader.
From CRIS.cpython_binary_extend.generated Require Import BinaryOpExtendConstructionExtracted BinaryOpExtendExtracted.
Module BinaryExtendSpecialized. Section S.
  Import CPythonBinaryOpExtend BinaryOpExtendConstructionExtracted.
  Context `{!crisG Γ Σ α β τ _S _I}.
  Definition scopes : list string := [].
  Definition run (input : InstalledInput) : itree crisE Outcome := Ret (BinaryOpExtendExtracted.extracted_dispatch input).
  Lemma run_matches input : BinaryOpExtendExtracted.extracted_dispatch input = generic_binary_op (installed_state input).
  Proof.
    unfold BinaryOpExtendExtracted.extracted_dispatch.
    apply dispatch_extend_matches_generic.
    apply installed_action_contract.
  Qed.
  Definition fnsems : fnsemmap := {[fid BinaryExtendHdr.run # (msk_scp scopes msk_true, (None, cfunU BinaryExtendHdr.run run))]}.
  Program Definition smod : SMod.t := {| SMod.scopes := scopes; SMod.fnsems := fnsems; SMod.initial_st := ∅ |}.
  Solve All Obligations with mod_tac.
  Definition t : Mod.t := SMod.to_mod ∅ smod.
End S. End BinaryExtendSpecialized.
