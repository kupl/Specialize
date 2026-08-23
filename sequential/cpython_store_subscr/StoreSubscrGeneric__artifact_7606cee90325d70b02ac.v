From CRIS.common Require Import CRIS.
From CRIS.cpython_store_subscr Require Import StoreSubscr StoreSubscrHeader__artifact_7606cee90325d70b02ac.
From CRIS.cpython_store_subscr.generated Require Import
  StoreSubscrConstructionExtracted__artifact_7606cee90325d70b02ac.

Module StoreSubscrGeneric__artifact_7606cee90325d70b02ac. Section StoreSubscrGeneric__artifact_7606cee90325d70b02ac.
  Import CPythonStoreSubscr StoreSubscrConstructionExtracted__artifact_7606cee90325d70b02ac.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_list_int
      (input : InstalledInput StoreListInt) : itree crisE Outcome :=
    Ret (generic_store_subscr (installed_state StoreListInt input)).
  Definition run_dict
      (input : InstalledInput StoreDict) : itree crisE Outcome :=
    Ret (generic_store_subscr (installed_state StoreDict input)).

  Definition fnsems : fnsemmap :=
    {[fid StoreSubscrHdr.list_int #
        (msk_scp scopes msk_true,
          (None, cfunU StoreSubscrHdr.list_int run_list_int));
      fid StoreSubscrHdr.dict #
        (msk_scp scopes msk_true,
          (None, cfunU StoreSubscrHdr.dict run_dict))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End StoreSubscrGeneric__artifact_7606cee90325d70b02ac. End StoreSubscrGeneric__artifact_7606cee90325d70b02ac.
