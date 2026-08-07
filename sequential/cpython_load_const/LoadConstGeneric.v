From CRIS.common Require Import CRIS.
From CRIS.cpython_load_const Require Import LoadConst LoadConstHeader.

Module LoadConstGeneric. Section LoadConstGeneric.
  Import CPythonLoadConst.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].
  Definition run (s : State) : itree crisE Outcome :=
    Ret (generic_load_const s).

  Definition fnsems : fnsemmap :=
    {[fid LoadConstHdr.run_immortal #
        (msk_scp scopes msk_true, (None, cfunU LoadConstHdr.run_immortal run));
      fid LoadConstHdr.run_mortal #
        (msk_scp scopes msk_true, (None, cfunU LoadConstHdr.run_mortal run))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End LoadConstGeneric. End LoadConstGeneric.
