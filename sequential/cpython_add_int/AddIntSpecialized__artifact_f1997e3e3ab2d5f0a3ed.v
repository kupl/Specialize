From CRIS.common Require Import CRIS.
From CRIS.cpython_add_int Require Import BinaryOpAddInt AddIntHeader.
From CRIS.cpython_add_int.generated Require Import BinaryOpAddIntExtracted__artifact_f1997e3e3ab2d5f0a3ed.

Module AddIntSpecialized__artifact_f1997e3e3ab2d5f0a3ed. Section AddIntSpecialized__artifact_f1997e3e3ab2d5f0a3ed.
  Import CPythonAddInt BinaryOpAddIntExtracted__artifact_f1997e3e3ab2d5f0a3ed.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run (s : State) : itree crisE Outcome :=
    Ret (extracted_dispatch s).

  Definition fnsems : fnsemmap :=
    {[fid AddIntHdr.run #
        (msk_scp scopes msk_true, (None, cfunU AddIntHdr.run run))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End AddIntSpecialized__artifact_f1997e3e3ab2d5f0a3ed. End AddIntSpecialized__artifact_f1997e3e3ab2d5f0a3ed.
