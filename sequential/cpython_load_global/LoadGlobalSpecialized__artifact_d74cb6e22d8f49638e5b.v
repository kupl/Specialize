From CRIS.common Require Import CRIS.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_global Require Import LoadGlobal LoadGlobalHeader__artifact_d74cb6e22d8f49638e5b.
From CRIS.cpython_load_global.generated Require Import
  LoadGlobalConstructionExtracted__artifact_d74cb6e22d8f49638e5b LoadGlobalModuleExtracted__artifact_d74cb6e22d8f49638e5b
  LoadGlobalBuiltinExtracted__artifact_d74cb6e22d8f49638e5b.

Module LoadGlobalSpecialized__artifact_d74cb6e22d8f49638e5b. Section LoadGlobalSpecialized__artifact_d74cb6e22d8f49638e5b.
  Import CPythonLoadGlobal LoadGlobalConstructionExtracted__artifact_d74cb6e22d8f49638e5b.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_module
      (input : InstalledInput LoadModule) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      LoadGlobalModuleExtracted__artifact_d74cb6e22d8f49638e5b.extracted_semantics input).
  Definition run_builtin
      (input : InstalledInput LoadBuiltin) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      LoadGlobalBuiltinExtracted__artifact_d74cb6e22d8f49638e5b.extracted_semantics input).

  Lemma run_module_result_matches_generic
      (input : InstalledInput LoadModule) :
    CPythonSpecialization.dispatch
        LoadGlobalModuleExtracted__artifact_d74cb6e22d8f49638e5b.extracted_semantics input =
      generic_load_global (installed_state LoadModule input).
  Proof.
    apply LoadGlobalModuleExtracted__artifact_d74cb6e22d8f49638e5b.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_builtin_result_matches_generic
      (input : InstalledInput LoadBuiltin) :
    CPythonSpecialization.dispatch
        LoadGlobalBuiltinExtracted__artifact_d74cb6e22d8f49638e5b.extracted_semantics input =
      generic_load_global (installed_state LoadBuiltin input).
  Proof.
    apply LoadGlobalBuiltinExtracted__artifact_d74cb6e22d8f49638e5b.extracted_dispatch_matches_generic.
  Qed.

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
End LoadGlobalSpecialized__artifact_d74cb6e22d8f49638e5b. End LoadGlobalSpecialized__artifact_d74cb6e22d8f49638e5b.
