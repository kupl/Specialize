From CRIS.common Require Import CRIS.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.
From CRIS.cpython_subtract_int Require Import SubtractIntHeader.
From CRIS.cpython_subtract_int.generated Require Import
  BinaryOpSubtractIntExtracted__artifact_fcf9ce510e6234f302fb.

Module SubtractIntSpecialized__artifact_fcf9ce510e6234f302fb. Section SubtractIntSpecialized__artifact_fcf9ce510e6234f302fb.
  Import CPythonAddInt BinaryOpSubtractIntExtracted__artifact_fcf9ce510e6234f302fb.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run (s : State) : itree crisE Outcome :=
    Ret (extracted_dispatch s).

  Definition fnsems : fnsemmap :=
    {[fid SubtractIntHdr.run #
        (msk_scp scopes msk_true, (None, cfunU SubtractIntHdr.run run))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End SubtractIntSpecialized__artifact_fcf9ce510e6234f302fb. End SubtractIntSpecialized__artifact_fcf9ce510e6234f302fb.
