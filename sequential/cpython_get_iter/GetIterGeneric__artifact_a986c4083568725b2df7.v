From CRIS.common Require Import CRIS.
From CRIS.cpython_get_iter Require Import GetIter GetIterHeader__artifact_a986c4083568725b2df7.
From CRIS.cpython_get_iter.generated Require Import
  GetIterConstructionExtracted__artifact_a986c4083568725b2df7.

Module GetIterGeneric__artifact_a986c4083568725b2df7. Section GetIterGeneric__artifact_a986c4083568725b2df7.
  Import CPythonGetIter GetIterConstructionExtracted__artifact_a986c4083568725b2df7.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_self (input : InstalledInput IterSelf) : itree crisE Outcome :=
    Ret (generic_get_iter (installed_state IterSelf input)).
  Definition run_virtual
      (input : InstalledInput IterVirtual) : itree crisE Outcome :=
    Ret (generic_get_iter (installed_state IterVirtual input)).

  Definition fnsems : fnsemmap :=
    {[fid GetIterHdr.self #
        (msk_scp scopes msk_true,
          (None, cfunU GetIterHdr.self run_self));
      fid GetIterHdr.virtual #
        (msk_scp scopes msk_true,
          (None, cfunU GetIterHdr.virtual run_virtual))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End GetIterGeneric__artifact_a986c4083568725b2df7. End GetIterGeneric__artifact_a986c4083568725b2df7.
