From CRIS.common Require Import CRIS.
From CRIS.cpython_send Require Import Send SendHeader__artifact_624fa4270e228b755a2a.
From CRIS.cpython_send.generated Require Import
  SendConstructionExtracted__artifact_624fa4270e228b755a2a SendGenExtracted__artifact_624fa4270e228b755a2a SendVirtualExtracted__artifact_624fa4270e228b755a2a
  SendAsyncGenExtracted__artifact_624fa4270e228b755a2a.
From CRIS.cpython_common Require Import Specialization.

Module SendSpecialized__artifact_624fa4270e228b755a2a. Section SendSpecialized__artifact_624fa4270e228b755a2a.
  Import CPythonSend SendConstructionExtracted__artifact_624fa4270e228b755a2a.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_gen (input : InstalledInput SendGen) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      SendGenExtracted__artifact_624fa4270e228b755a2a.extracted_semantics input).
  Definition run_virtual
      (input : InstalledInput SendVirtual) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      SendVirtualExtracted__artifact_624fa4270e228b755a2a.extracted_semantics input).
  Definition run_async_gen
      (input : InstalledInput SendAsyncGen) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      SendAsyncGenExtracted__artifact_624fa4270e228b755a2a.extracted_semantics input).

  Lemma run_gen_result_matches_generic (input : InstalledInput SendGen) :
    CPythonSpecialization.dispatch
        SendGenExtracted__artifact_624fa4270e228b755a2a.extracted_semantics input =
      generic_send (installed_state SendGen input).
  Proof. apply SendGenExtracted__artifact_624fa4270e228b755a2a.extracted_dispatch_matches_generic. Qed.

  Lemma run_virtual_result_matches_generic
      (input : InstalledInput SendVirtual) :
    CPythonSpecialization.dispatch
        SendVirtualExtracted__artifact_624fa4270e228b755a2a.extracted_semantics input =
      generic_send (installed_state SendVirtual input).
  Proof. apply SendVirtualExtracted__artifact_624fa4270e228b755a2a.extracted_dispatch_matches_generic. Qed.

  Lemma run_async_gen_result_matches_generic
      (input : InstalledInput SendAsyncGen) :
    CPythonSpecialization.dispatch
        SendAsyncGenExtracted__artifact_624fa4270e228b755a2a.extracted_semantics input =
      generic_send (installed_state SendAsyncGen input).
  Proof. apply SendAsyncGenExtracted__artifact_624fa4270e228b755a2a.extracted_dispatch_matches_generic. Qed.

  Definition fnsems : fnsemmap :=
    {[fid SendHdr.gen #
        (msk_scp scopes msk_true, (None, cfunU SendHdr.gen run_gen));
      fid SendHdr.virtual #
        (msk_scp scopes msk_true,
          (None, cfunU SendHdr.virtual run_virtual));
      fid SendHdr.async_gen #
        (msk_scp scopes msk_true,
          (None, cfunU SendHdr.async_gen run_async_gen))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End SendSpecialized__artifact_624fa4270e228b755a2a. End SendSpecialized__artifact_624fa4270e228b755a2a.
