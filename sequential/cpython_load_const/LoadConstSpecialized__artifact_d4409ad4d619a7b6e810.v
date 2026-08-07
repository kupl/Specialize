From CRIS.common Require Import CRIS.
From CRIS.cpython_load_const Require Import LoadConst LoadConstHeader.
From CRIS.cpython_load_const.generated Require Import
  LoadConstImmortalExtracted__artifact_d4409ad4d619a7b6e810 LoadConstMortalExtracted.

Module LoadConstSpecialized__artifact_d4409ad4d619a7b6e810. Section LoadConstSpecialized__artifact_d4409ad4d619a7b6e810.
  Import CPythonLoadConst.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].
  Definition run_immortal (s : State) : itree crisE Outcome :=
    Ret (LoadConstImmortalExtracted__artifact_d4409ad4d619a7b6e810.extracted_dispatch s).
  Definition run_mortal (s : State) : itree crisE Outcome :=
    Ret (LoadConstMortalExtracted.extracted_dispatch s).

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
End LoadConstSpecialized__artifact_d4409ad4d619a7b6e810. End LoadConstSpecialized__artifact_d4409ad4d619a7b6e810.
