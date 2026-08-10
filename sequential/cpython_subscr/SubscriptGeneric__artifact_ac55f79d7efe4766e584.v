From CRIS.common Require Import CRIS.
From CRIS.cpython_subscr Require Import
  Subscript SubscriptGetitem SubscriptHeader__artifact_ac55f79d7efe4766e584.
From CRIS.cpython_subscr.generated Require Import
  SubscriptGetitemConstructionExtracted__artifact_ac55f79d7efe4766e584.

Module SubscriptGeneric__artifact_ac55f79d7efe4766e584. Section SubscriptGeneric__artifact_ac55f79d7efe4766e584.
  Import CPythonSubscript.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run (s : State) : itree crisE Outcome :=
    Ret (generic_binary_subscr s).

  Definition run_getitem
      (input : SubscriptGetitemConstructionExtracted__artifact_ac55f79d7efe4766e584.InstalledInput)
      : itree crisE CPythonSubscriptGetitem.Outcome :=
    Ret (CPythonSubscriptGetitem.generic_binary_subscr_getitem
      (SubscriptGetitemConstructionExtracted__artifact_ac55f79d7efe4766e584.installed_state input)).

  Definition fnsems : fnsemmap :=
    {[fid SubscriptHdr.list_int #
        (msk_scp scopes msk_true,
          (None, cfunU SubscriptHdr.list_int run));
      fid SubscriptHdr.tuple_int #
        (msk_scp scopes msk_true,
          (None, cfunU SubscriptHdr.tuple_int run));
      fid SubscriptHdr.str_int #
        (msk_scp scopes msk_true,
          (None, cfunU SubscriptHdr.str_int run));
      fid SubscriptHdr.ustr_int #
        (msk_scp scopes msk_true,
          (None, cfunU SubscriptHdr.ustr_int run));
      fid SubscriptHdr.dict #
        (msk_scp scopes msk_true,
          (None, cfunU SubscriptHdr.dict run));
      fid SubscriptHdr.list_slice #
        (msk_scp scopes msk_true,
          (None, cfunU SubscriptHdr.list_slice run));
      fid SubscriptHdr.getitem #
        (msk_scp scopes msk_true,
          (None, cfunU SubscriptHdr.getitem run_getitem))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End SubscriptGeneric__artifact_ac55f79d7efe4766e584. End SubscriptGeneric__artifact_ac55f79d7efe4766e584.
