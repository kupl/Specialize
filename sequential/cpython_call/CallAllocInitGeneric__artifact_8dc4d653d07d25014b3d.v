From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallAllocInit CallAllocInitHeader__artifact_8dc4d653d07d25014b3d.
From CRIS.cpython_call.generated Require Import CallAllocInitConstructionExtracted__artifact_8dc4d653d07d25014b3d.
Module CallAllocInitGeneric__artifact_8dc4d653d07d25014b3d. Section S.
  Import CPythonCallAllocInit CallAllocInitConstructionExtracted__artifact_8dc4d653d07d25014b3d.
  Context `{!crisG Γ Σ α β τ _S _I}.
  Definition scopes : list string := [].
  Definition run (input : InstalledInput) : itree crisE Outcome := Ret (generic_call (installed_state input)).
  Definition fnsems : fnsemmap := {[fid CallAllocInitHdr.run # (msk_scp scopes msk_true, (None, cfunU CallAllocInitHdr.run run))]}.
  Program Definition smod : SMod.t := {| SMod.scopes := scopes; SMod.fnsems := fnsems; SMod.initial_st := ∅ |}.
  Solve All Obligations with mod_tac.
  Definition t : Mod.t := SMod.to_mod ∅ smod.
End S. End CallAllocInitGeneric__artifact_8dc4d653d07d25014b3d.
