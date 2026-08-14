From CRIS.common Require Import CRIS.
From CRIS.cpython_to_bool Require Import ToBool ToBoolHeader__artifact_8f6cd0713b3b11b42518.
From CRIS.cpython_to_bool.generated Require Import
  ToBoolAlwaysTrueConstructionExtracted__artifact_8f6cd0713b3b11b42518.

Module ToBoolGeneric__artifact_8f6cd0713b3b11b42518. Section ToBoolGeneric__artifact_8f6cd0713b3b11b42518.
  Import CPythonToBool.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].
  Definition run (s : State) : itree crisE Outcome := Ret (generic_to_bool s).
  Definition run_always_true
      (input : ToBoolAlwaysTrueConstructionExtracted__artifact_8f6cd0713b3b11b42518.InstalledInput)
      : itree crisE Outcome :=
    Ret (generic_to_bool
      (ToBoolAlwaysTrueConstructionExtracted__artifact_8f6cd0713b3b11b42518.installed_input_state input)).

  Definition fnsems : fnsemmap :=
    {[fid ToBoolHdr.always_true #
        (msk_scp scopes msk_true,
          (None, cfunU ToBoolHdr.always_true run_always_true));
      fid ToBoolHdr.bool #
        (msk_scp scopes msk_true, (None, cfunU ToBoolHdr.bool run));
      fid ToBoolHdr.int #
        (msk_scp scopes msk_true, (None, cfunU ToBoolHdr.int run));
      fid ToBoolHdr.list #
        (msk_scp scopes msk_true, (None, cfunU ToBoolHdr.list run));
      fid ToBoolHdr.none #
        (msk_scp scopes msk_true, (None, cfunU ToBoolHdr.none run));
      fid ToBoolHdr.string #
        (msk_scp scopes msk_true, (None, cfunU ToBoolHdr.string run))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End ToBoolGeneric__artifact_8f6cd0713b3b11b42518. End ToBoolGeneric__artifact_8f6cd0713b3b11b42518.
