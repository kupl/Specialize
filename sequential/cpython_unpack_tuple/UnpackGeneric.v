From CRIS.common Require Import CRIS.
From CRIS.cpython_unpack_tuple Require Import
  UnpackSequenceTuple UnpackHeader.
From CRIS.cpython_unpack_tuple.generated Require Import
  UnpackInstallationExtracted.

Module UnpackGeneric. Section UnpackGeneric.
  Import CPythonUnpackTuple.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run (arg : nat * State) : itree crisE Outcome :=
    Ret (generic_unpack arg.1 arg.2).
  Definition run_two_tuple (s : State) : itree crisE Outcome :=
    Ret (generic_unpack
      UnpackInstallationExtracted.two_tuple_installed_oparg s).

  Definition fnsems : fnsemmap :=
    {[fid UnpackHdr.tuple #
        (msk_scp scopes msk_true, (None, cfunU UnpackHdr.tuple run));
      fid UnpackHdr.list #
        (msk_scp scopes msk_true, (None, cfunU UnpackHdr.list run));
      fid UnpackHdr.two_tuple #
        (msk_scp scopes msk_true,
          (None, cfunU UnpackHdr.two_tuple run_two_tuple))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End UnpackGeneric. End UnpackGeneric.
