From CRIS.common Require Import CRIS.
From CRIS.cpython_store_subscr Require Import StoreSubscr StoreSubscrHeader__artifact_16ebed7357bf46e42e72.
From CRIS.cpython_store_subscr.generated Require Import
  StoreSubscrConstructionExtracted__artifact_16ebed7357bf46e42e72 StoreSubscrListIntExtracted__artifact_16ebed7357bf46e42e72
  StoreSubscrDictExtracted__artifact_16ebed7357bf46e42e72.
From CRIS.cpython_common Require Import Specialization.

Module StoreSubscrSpecialized__artifact_16ebed7357bf46e42e72. Section StoreSubscrSpecialized__artifact_16ebed7357bf46e42e72.
  Import CPythonStoreSubscr StoreSubscrConstructionExtracted__artifact_16ebed7357bf46e42e72.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_list_int
      (input : InstalledInput StoreListInt) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      StoreSubscrListIntExtracted__artifact_16ebed7357bf46e42e72.extracted_semantics input).
  Definition run_dict
      (input : InstalledInput StoreDict) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      StoreSubscrDictExtracted__artifact_16ebed7357bf46e42e72.extracted_semantics input).

  Lemma run_list_int_result_matches_generic
      (input : InstalledInput StoreListInt) :
    CPythonSpecialization.dispatch
        StoreSubscrListIntExtracted__artifact_16ebed7357bf46e42e72.extracted_semantics input =
      generic_store_subscr (installed_state StoreListInt input).
  Proof.
    apply StoreSubscrListIntExtracted__artifact_16ebed7357bf46e42e72.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_dict_result_matches_generic
      (input : InstalledInput StoreDict) :
    CPythonSpecialization.dispatch
        StoreSubscrDictExtracted__artifact_16ebed7357bf46e42e72.extracted_semantics input =
      generic_store_subscr (installed_state StoreDict input).
  Proof.
    apply StoreSubscrDictExtracted__artifact_16ebed7357bf46e42e72.extracted_dispatch_matches_generic.
  Qed.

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
End StoreSubscrSpecialized__artifact_16ebed7357bf46e42e72. End StoreSubscrSpecialized__artifact_16ebed7357bf46e42e72.
