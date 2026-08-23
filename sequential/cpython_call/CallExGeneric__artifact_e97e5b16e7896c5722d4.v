From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallEx CallExHeader__artifact_e97e5b16e7896c5722d4.
From CRIS.cpython_call.generated Require Import CallExConstructionExtracted__artifact_e97e5b16e7896c5722d4.

Module CallExGeneric__artifact_e97e5b16e7896c5722d4. Section CallExGeneric__artifact_e97e5b16e7896c5722d4.
  Import CPythonCallEx CallExConstructionExtracted__artifact_e97e5b16e7896c5722d4.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_non_py_general
      (input : NonPyInstalledInput) : itree crisE ExOutcome :=
    Ret (generic_call_ex (non_py_installed_state input)).

  Definition fnsems : fnsemmap :=
    {[fid CallExHdr.non_py_general #
        (msk_scp scopes msk_true,
          (None, cfunU CallExHdr.non_py_general run_non_py_general))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End CallExGeneric__artifact_e97e5b16e7896c5722d4. End CallExGeneric__artifact_e97e5b16e7896c5722d4.
