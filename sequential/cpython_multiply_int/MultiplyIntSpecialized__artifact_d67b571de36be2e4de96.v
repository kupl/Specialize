From CRIS.common Require Import CRIS.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.
From CRIS.cpython_multiply_int Require Import MultiplyIntHeader.
From CRIS.cpython_multiply_int.generated Require Import
  BinaryOpMultiplyIntExtracted__artifact_d67b571de36be2e4de96.

Module MultiplyIntSpecialized__artifact_d67b571de36be2e4de96. Section MultiplyIntSpecialized__artifact_d67b571de36be2e4de96.
  Import CPythonAddInt BinaryOpMultiplyIntExtracted__artifact_d67b571de36be2e4de96.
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
End MultiplyIntSpecialized__artifact_d67b571de36be2e4de96. End MultiplyIntSpecialized__artifact_d67b571de36be2e4de96.
