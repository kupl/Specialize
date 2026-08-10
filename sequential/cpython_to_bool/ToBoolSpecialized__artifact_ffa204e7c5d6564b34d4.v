From CRIS.common Require Import CRIS.
From CRIS.cpython_to_bool Require Import ToBool ToBoolHeader__artifact_ffa204e7c5d6564b34d4.
From CRIS.cpython_to_bool.generated Require Import
  ToBoolAlwaysTrueConstructionExtracted__artifact_ffa204e7c5d6564b34d4 ToBoolAlwaysTrueExtracted__artifact_ffa204e7c5d6564b34d4
  ToBoolBoolExtracted ToBoolIntExtracted ToBoolListExtracted
  ToBoolNoneExtracted ToBoolStrExtracted.

Module ToBoolSpecialized__artifact_ffa204e7c5d6564b34d4. Section ToBoolSpecialized__artifact_ffa204e7c5d6564b34d4.
  Import CPythonToBool.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_always_true
      (input : ToBoolAlwaysTrueConstructionExtracted__artifact_ffa204e7c5d6564b34d4.InstalledInput)
      : itree crisE Outcome :=
    Ret (ToBoolAlwaysTrueExtracted__artifact_ffa204e7c5d6564b34d4.extracted_dispatch input).

  Definition run_bool (s : State) : itree crisE Outcome :=
    Ret (ToBoolBoolExtracted.extracted_dispatch s).
  Definition run_int (s : State) : itree crisE Outcome :=
    Ret (ToBoolIntExtracted.extracted_dispatch s).
  Definition run_list (s : State) : itree crisE Outcome :=
    Ret (ToBoolListExtracted.extracted_dispatch s).
  Definition run_none (s : State) : itree crisE Outcome :=
    Ret (ToBoolNoneExtracted.extracted_dispatch s).
  Definition run_string (s : State) : itree crisE Outcome :=
    Ret (ToBoolStrExtracted.extracted_dispatch s).

  Definition fnsems : fnsemmap :=
    {[fid ToBoolHdr.always_true #
        (msk_scp scopes msk_true,
          (None, cfunU ToBoolHdr.always_true run_always_true));
      fid ToBoolHdr.bool #
        (msk_scp scopes msk_true,
          (None, cfunU ToBoolHdr.bool run_bool));
      fid ToBoolHdr.int #
        (msk_scp scopes msk_true,
          (None, cfunU ToBoolHdr.int run_int));
      fid ToBoolHdr.list #
        (msk_scp scopes msk_true,
          (None, cfunU ToBoolHdr.list run_list));
      fid ToBoolHdr.none #
        (msk_scp scopes msk_true,
          (None, cfunU ToBoolHdr.none run_none));
      fid ToBoolHdr.string #
        (msk_scp scopes msk_true,
          (None, cfunU ToBoolHdr.string run_string))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End ToBoolSpecialized__artifact_ffa204e7c5d6564b34d4. End ToBoolSpecialized__artifact_ffa204e7c5d6564b34d4.
