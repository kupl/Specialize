From CRIS.common Require Import CRIS.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.
From CRIS.cpython_subtract_int Require Import SubtractIntHeader.
From CRIS.cpython_subtract_int.generated Require Import
  BinaryOpSubtractIntExtracted__artifact_9a6f9cf604c488a8d0ec.

Module SubtractIntSpecialized__artifact_9a6f9cf604c488a8d0ec. Section SubtractIntSpecialized__artifact_9a6f9cf604c488a8d0ec.
  Import CPythonAddInt BinaryOpSubtractIntExtracted__artifact_9a6f9cf604c488a8d0ec.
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
End SubtractIntSpecialized__artifact_9a6f9cf604c488a8d0ec. End SubtractIntSpecialized__artifact_9a6f9cf604c488a8d0ec.
