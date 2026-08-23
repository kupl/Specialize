From CRIS.common Require Import CRIS.
From CRIS.cpython_add_int Require Import BinaryOpAddInt AddIntHeader.
From CRIS.cpython_add_int.generated Require Import BinaryOpAddIntExtracted__artifact_e2d3da5a9a7bf2b7e58c.

Module AddIntSpecialized__artifact_e2d3da5a9a7bf2b7e58c. Section AddIntSpecialized__artifact_e2d3da5a9a7bf2b7e58c.
  Import CPythonAddInt BinaryOpAddIntExtracted__artifact_e2d3da5a9a7bf2b7e58c.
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
End AddIntSpecialized__artifact_e2d3da5a9a7bf2b7e58c. End AddIntSpecialized__artifact_e2d3da5a9a7bf2b7e58c.
