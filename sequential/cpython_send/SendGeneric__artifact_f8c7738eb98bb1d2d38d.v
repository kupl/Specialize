From CRIS.common Require Import CRIS.
From CRIS.cpython_send Require Import Send SendHeader__artifact_f8c7738eb98bb1d2d38d.
From CRIS.cpython_send.generated Require Import SendConstructionExtracted__artifact_f8c7738eb98bb1d2d38d.

Module SendGeneric__artifact_f8c7738eb98bb1d2d38d. Section SendGeneric__artifact_f8c7738eb98bb1d2d38d.
  Import CPythonSend SendConstructionExtracted__artifact_f8c7738eb98bb1d2d38d.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_gen (input : InstalledInput SendGen) : itree crisE Outcome :=
    Ret (generic_send (installed_state SendGen input)).
  Definition run_virtual
      (input : InstalledInput SendVirtual) : itree crisE Outcome :=
    Ret (generic_send (installed_state SendVirtual input)).
  Definition run_async_gen
      (input : InstalledInput SendAsyncGen) : itree crisE Outcome :=
    Ret (generic_send (installed_state SendAsyncGen input)).

  Definition fnsems : fnsemmap :=
    {[fid SendHdr.gen #
        (msk_scp scopes msk_true, (None, cfunU SendHdr.gen run_gen));
      fid SendHdr.virtual #
        (msk_scp scopes msk_true,
          (None, cfunU SendHdr.virtual run_virtual));
      fid SendHdr.async_gen #
        (msk_scp scopes msk_true,
          (None, cfunU SendHdr.async_gen run_async_gen))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End SendGeneric__artifact_f8c7738eb98bb1d2d38d. End SendGeneric__artifact_f8c7738eb98bb1d2d38d.
