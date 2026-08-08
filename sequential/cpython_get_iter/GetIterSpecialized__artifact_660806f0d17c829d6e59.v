From CRIS.common Require Import CRIS.
From CRIS.cpython_get_iter Require Import GetIter GetIterHeader.
From CRIS.cpython_get_iter.generated Require Import
  GetIterConstructionExtracted GetIterSelfExtracted__artifact_660806f0d17c829d6e59
  GetIterVirtualExtracted.
From CRIS.cpython_common Require Import Specialization.

Module GetIterSpecialized__artifact_660806f0d17c829d6e59. Section GetIterSpecialized__artifact_660806f0d17c829d6e59.
  Import CPythonGetIter GetIterConstructionExtracted.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_self (input : InstalledInput IterSelf) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      GetIterSelfExtracted__artifact_660806f0d17c829d6e59.extracted_semantics input).
  Definition run_virtual
      (input : InstalledInput IterVirtual) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      GetIterVirtualExtracted.extracted_semantics input).

  Lemma run_self_result_matches_generic
      (input : InstalledInput IterSelf) :
    CPythonSpecialization.dispatch
        GetIterSelfExtracted__artifact_660806f0d17c829d6e59.extracted_semantics input =
      generic_get_iter (installed_state IterSelf input).
  Proof.
    apply GetIterSelfExtracted__artifact_660806f0d17c829d6e59.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_virtual_result_matches_generic
      (input : InstalledInput IterVirtual) :
    CPythonSpecialization.dispatch
        GetIterVirtualExtracted.extracted_semantics input =
      generic_get_iter (installed_state IterVirtual input).
  Proof.
    apply GetIterVirtualExtracted.extracted_dispatch_matches_generic.
  Qed.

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
End GetIterSpecialized__artifact_660806f0d17c829d6e59. End GetIterSpecialized__artifact_660806f0d17c829d6e59.
