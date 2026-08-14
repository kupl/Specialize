From CRIS.common Require Import CRIS.
From CRIS.cpython_add_int Require Import BinaryOpAddInt AddIntHeader.
From CRIS.cpython_add_int.generated Require Import BinaryOpAddIntExtracted__artifact_fa82bb86f5fa3c44e47f.

Module AddIntSpecialized__artifact_fa82bb86f5fa3c44e47f. Section AddIntSpecialized__artifact_fa82bb86f5fa3c44e47f.
  Import CPythonAddInt BinaryOpAddIntExtracted__artifact_fa82bb86f5fa3c44e47f.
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
End AddIntSpecialized__artifact_fa82bb86f5fa3c44e47f. End AddIntSpecialized__artifact_fa82bb86f5fa3c44e47f.
