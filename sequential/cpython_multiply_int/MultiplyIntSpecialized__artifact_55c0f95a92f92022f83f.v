From CRIS.common Require Import CRIS.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.
From CRIS.cpython_multiply_int Require Import MultiplyIntHeader.
From CRIS.cpython_multiply_int.generated Require Import
  BinaryOpMultiplyIntExtracted__artifact_55c0f95a92f92022f83f.

Module MultiplyIntSpecialized__artifact_55c0f95a92f92022f83f. Section MultiplyIntSpecialized__artifact_55c0f95a92f92022f83f.
  Import CPythonAddInt BinaryOpMultiplyIntExtracted__artifact_55c0f95a92f92022f83f.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run (s : State) : itree crisE Outcome :=
    Ret (extracted_dispatch s).

  Definition fnsems : fnsemmap :=
    {[fid MultiplyIntHdr.run #
        (msk_scp scopes msk_true, (None, cfunU MultiplyIntHdr.run run))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End MultiplyIntSpecialized__artifact_55c0f95a92f92022f83f. End MultiplyIntSpecialized__artifact_55c0f95a92f92022f83f.
