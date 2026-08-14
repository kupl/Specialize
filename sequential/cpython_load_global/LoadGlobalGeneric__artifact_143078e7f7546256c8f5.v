From CRIS.common Require Import CRIS.
From CRIS.cpython_load_global Require Import LoadGlobal LoadGlobalHeader__artifact_143078e7f7546256c8f5.
From CRIS.cpython_load_global.generated Require Import
  LoadGlobalConstructionExtracted__artifact_143078e7f7546256c8f5.

Module LoadGlobalGeneric__artifact_143078e7f7546256c8f5. Section LoadGlobalGeneric__artifact_143078e7f7546256c8f5.
  Import CPythonLoadGlobal LoadGlobalConstructionExtracted__artifact_143078e7f7546256c8f5.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_module
      (input : InstalledInput LoadModule) : itree crisE Outcome :=
    Ret (generic_load_global (installed_state LoadModule input)).
  Definition run_builtin
      (input : InstalledInput LoadBuiltin) : itree crisE Outcome :=
    Ret (generic_load_global (installed_state LoadBuiltin input)).

  Definition fnsems : fnsemmap :=
    {[fid LoadGlobalHdr.module #
        (msk_scp scopes msk_true,
          (None, cfunU LoadGlobalHdr.module run_module));
      fid LoadGlobalHdr.builtin #
        (msk_scp scopes msk_true,
          (None, cfunU LoadGlobalHdr.builtin run_builtin))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End LoadGlobalGeneric__artifact_143078e7f7546256c8f5. End LoadGlobalGeneric__artifact_143078e7f7546256c8f5.
