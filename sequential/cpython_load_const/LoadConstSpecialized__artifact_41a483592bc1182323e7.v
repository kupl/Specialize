From CRIS.common Require Import CRIS.
From CRIS.cpython_load_const Require Import LoadConst LoadConstHeader.
From CRIS.cpython_load_const.generated Require Import
  LoadConstImmortalExtracted LoadConstMortalExtracted__artifact_41a483592bc1182323e7.

Module LoadConstSpecialized__artifact_41a483592bc1182323e7. Section LoadConstSpecialized__artifact_41a483592bc1182323e7.
  Import CPythonLoadConst.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].
  Definition run_immortal (s : State) : itree crisE Outcome :=
    Ret (LoadConstImmortalExtracted.extracted_dispatch s).
  Definition run_mortal (s : State) : itree crisE Outcome :=
    Ret (LoadConstMortalExtracted__artifact_41a483592bc1182323e7.extracted_dispatch s).

  Definition fnsems : fnsemmap :=
    {[fid LoadConstHdr.run_immortal #
        (msk_scp scopes msk_true,
          (None, cfunU LoadConstHdr.run_immortal run_immortal));
      fid LoadConstHdr.run_mortal #
        (msk_scp scopes msk_true,
          (None, cfunU LoadConstHdr.run_mortal run_mortal))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End LoadConstSpecialized__artifact_41a483592bc1182323e7. End LoadConstSpecialized__artifact_41a483592bc1182323e7.
