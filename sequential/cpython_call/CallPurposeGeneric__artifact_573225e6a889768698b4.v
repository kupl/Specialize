From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallPurpose CallPurposeHeader__artifact_573225e6a889768698b4.
From CRIS.cpython_call.generated Require Import
  CallPurposeConstructionExtracted__artifact_573225e6a889768698b4.

Module CallPurposeGeneric__artifact_573225e6a889768698b4. Section CallPurposeGeneric__artifact_573225e6a889768698b4.
  Import CPythonCallPurpose CallPurposeConstructionExtracted__artifact_573225e6a889768698b4.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_builtin_class
      (input : InstalledInput CallBuiltinClass)
      : itree crisE PurposeOutcome :=
    Ret (generic_purpose_call CallBuiltinClass
      (installed_state CallBuiltinClass input)).
  Definition run_isinstance
      (input : InstalledInput CallIsInstance)
      : itree crisE PurposeOutcome :=
    Ret (generic_purpose_call CallIsInstance
      (installed_state CallIsInstance input)).
  Definition run_list_append
      (input : InstalledInput CallListAppend)
      : itree crisE PurposeOutcome :=
    Ret (generic_purpose_call CallListAppend
      (installed_state CallListAppend input)).

  Definition fnsems : fnsemmap :=
    {[fid CallPurposeHdr.builtin_class #
        (msk_scp scopes msk_true,
          (None, cfunU CallPurposeHdr.builtin_class run_builtin_class));
      fid CallPurposeHdr.isinstance #
        (msk_scp scopes msk_true,
          (None, cfunU CallPurposeHdr.isinstance run_isinstance));
      fid CallPurposeHdr.list_append #
        (msk_scp scopes msk_true,
          (None, cfunU CallPurposeHdr.list_append run_list_append))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End CallPurposeGeneric__artifact_573225e6a889768698b4. End CallPurposeGeneric__artifact_573225e6a889768698b4.
