From CRIS.common Require Import CRIS.
From CRIS.cpython_subscr Require Import
  Subscript SubscriptGetitem SubscriptHeader__artifact_76ed60bf10f5ec83d886.
From CRIS.cpython_subscr.generated Require Import
  BinaryOpSubscrGetitemExtracted__artifact_76ed60bf10f5ec83d886
  BinaryOpSubscrDictExtracted
  BinaryOpSubscrListIntExtracted
  BinaryOpSubscrListSliceExtracted
  BinaryOpSubscrStrIntExtracted
  BinaryOpSubscrTupleIntExtracted
  BinaryOpSubscrUstrIntExtracted
  SubscriptGetitemConstructionExtracted__artifact_76ed60bf10f5ec83d886.

Module SubscriptSpecialized__artifact_76ed60bf10f5ec83d886. Section SubscriptSpecialized__artifact_76ed60bf10f5ec83d886.
  Import CPythonSubscript.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_list_int (s : State) : itree crisE Outcome :=
    Ret (BinaryOpSubscrListIntExtracted.extracted_dispatch s).
  Definition run_tuple_int (s : State) : itree crisE Outcome :=
    Ret (BinaryOpSubscrTupleIntExtracted.extracted_dispatch s).
  Definition run_str_int (s : State) : itree crisE Outcome :=
    Ret (BinaryOpSubscrStrIntExtracted.extracted_dispatch s).
  Definition run_ustr_int (s : State) : itree crisE Outcome :=
    Ret (BinaryOpSubscrUstrIntExtracted.extracted_dispatch s).
  Definition run_dict (s : State) : itree crisE Outcome :=
    Ret (BinaryOpSubscrDictExtracted.extracted_dispatch s).
  Definition run_list_slice (s : State) : itree crisE Outcome :=
    Ret (BinaryOpSubscrListSliceExtracted.extracted_dispatch s).

  Definition run_getitem
      (input : SubscriptGetitemConstructionExtracted__artifact_76ed60bf10f5ec83d886.InstalledInput)
      : itree crisE CPythonSubscriptGetitem.Outcome :=
    Ret (BinaryOpSubscrGetitemExtracted__artifact_76ed60bf10f5ec83d886.extracted_dispatch input).

  Lemma run_getitem_result_matches_generic
      (input : SubscriptGetitemConstructionExtracted__artifact_76ed60bf10f5ec83d886.InstalledInput) :
    BinaryOpSubscrGetitemExtracted__artifact_76ed60bf10f5ec83d886.extracted_dispatch input =
    CPythonSubscriptGetitem.generic_binary_subscr_getitem
      (SubscriptGetitemConstructionExtracted__artifact_76ed60bf10f5ec83d886.installed_state input).
  Proof.
    apply BinaryOpSubscrGetitemExtracted__artifact_76ed60bf10f5ec83d886.extracted_dispatch_matches_generic.
  Qed.

  Definition fnsems : fnsemmap :=
    {[fid SubscriptHdr.list_int #
        (msk_scp scopes msk_true,
          (None, cfunU SubscriptHdr.list_int run_list_int));
      fid SubscriptHdr.tuple_int #
        (msk_scp scopes msk_true,
          (None, cfunU SubscriptHdr.tuple_int run_tuple_int));
      fid SubscriptHdr.str_int #
        (msk_scp scopes msk_true,
          (None, cfunU SubscriptHdr.str_int run_str_int));
      fid SubscriptHdr.ustr_int #
        (msk_scp scopes msk_true,
          (None, cfunU SubscriptHdr.ustr_int run_ustr_int));
      fid SubscriptHdr.dict #
        (msk_scp scopes msk_true,
          (None, cfunU SubscriptHdr.dict run_dict));
      fid SubscriptHdr.list_slice #
        (msk_scp scopes msk_true,
          (None, cfunU SubscriptHdr.list_slice run_list_slice));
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
End SubscriptSpecialized__artifact_76ed60bf10f5ec83d886. End SubscriptSpecialized__artifact_76ed60bf10f5ec83d886.
