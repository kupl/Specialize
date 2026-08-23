From CRIS.common Require Import CRIS.
From CRIS.cpython_for_iter Require Import ForIter ForIterHeader__artifact_248568b1b6ffb32aa103.
From CRIS.cpython_for_iter.generated Require Import
  ForIterConstructionExtracted__artifact_248568b1b6ffb32aa103 ForIterListExtracted__artifact_248568b1b6ffb32aa103
  ForIterTupleExtracted__artifact_248568b1b6ffb32aa103 ForIterRangeExtracted__artifact_248568b1b6ffb32aa103 ForIterGenExtracted__artifact_248568b1b6ffb32aa103
  ForIterVirtualExtracted__artifact_248568b1b6ffb32aa103.
From CRIS.cpython_common Require Import Specialization.

Module ForIterSpecialized__artifact_248568b1b6ffb32aa103. Section ForIterSpecialized__artifact_248568b1b6ffb32aa103.
  Import CPythonForIter ForIterConstructionExtracted__artifact_248568b1b6ffb32aa103.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_list (input : InstalledInput IterList) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      ForIterListExtracted__artifact_248568b1b6ffb32aa103.extracted_semantics input).
  Definition run_tuple
      (input : InstalledInput IterTuple) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      ForIterTupleExtracted__artifact_248568b1b6ffb32aa103.extracted_semantics input).
  Definition run_range
      (input : InstalledInput IterRange) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      ForIterRangeExtracted__artifact_248568b1b6ffb32aa103.extracted_semantics input).
  Definition run_gen (input : InstalledInput IterGen) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      ForIterGenExtracted__artifact_248568b1b6ffb32aa103.extracted_semantics input).
  Definition run_virtual
      (input : InstalledInput IterVirtual) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      ForIterVirtualExtracted__artifact_248568b1b6ffb32aa103.extracted_semantics input).

  Lemma run_list_result_matches_generic (input : InstalledInput IterList) :
    CPythonSpecialization.dispatch
        ForIterListExtracted__artifact_248568b1b6ffb32aa103.extracted_semantics input =
      generic_for_iter (installed_state IterList input).
  Proof. apply ForIterListExtracted__artifact_248568b1b6ffb32aa103.extracted_dispatch_matches_generic. Qed.

  Lemma run_tuple_result_matches_generic (input : InstalledInput IterTuple) :
    CPythonSpecialization.dispatch
        ForIterTupleExtracted__artifact_248568b1b6ffb32aa103.extracted_semantics input =
      generic_for_iter (installed_state IterTuple input).
  Proof. apply ForIterTupleExtracted__artifact_248568b1b6ffb32aa103.extracted_dispatch_matches_generic. Qed.

  Lemma run_range_result_matches_generic (input : InstalledInput IterRange) :
    CPythonSpecialization.dispatch
        ForIterRangeExtracted__artifact_248568b1b6ffb32aa103.extracted_semantics input =
      generic_for_iter (installed_state IterRange input).
  Proof. apply ForIterRangeExtracted__artifact_248568b1b6ffb32aa103.extracted_dispatch_matches_generic. Qed.

  Lemma run_gen_result_matches_generic (input : InstalledInput IterGen) :
    CPythonSpecialization.dispatch
        ForIterGenExtracted__artifact_248568b1b6ffb32aa103.extracted_semantics input =
      generic_for_iter (installed_state IterGen input).
  Proof. apply ForIterGenExtracted__artifact_248568b1b6ffb32aa103.extracted_dispatch_matches_generic. Qed.

  Lemma run_virtual_result_matches_generic
      (input : InstalledInput IterVirtual) :
    CPythonSpecialization.dispatch
        ForIterVirtualExtracted__artifact_248568b1b6ffb32aa103.extracted_semantics input =
      generic_for_iter (installed_state IterVirtual input).
  Proof. apply ForIterVirtualExtracted__artifact_248568b1b6ffb32aa103.extracted_dispatch_matches_generic. Qed.

  Definition fnsems : fnsemmap :=
    {[fid ForIterHdr.list #
        (msk_scp scopes msk_true, (None, cfunU ForIterHdr.list run_list));
      fid ForIterHdr.tuple #
        (msk_scp scopes msk_true, (None, cfunU ForIterHdr.tuple run_tuple));
      fid ForIterHdr.range #
        (msk_scp scopes msk_true, (None, cfunU ForIterHdr.range run_range));
      fid ForIterHdr.gen #
        (msk_scp scopes msk_true, (None, cfunU ForIterHdr.gen run_gen));
      fid ForIterHdr.virtual #
        (msk_scp scopes msk_true,
          (None, cfunU ForIterHdr.virtual run_virtual))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End ForIterSpecialized__artifact_248568b1b6ffb32aa103. End ForIterSpecialized__artifact_248568b1b6ffb32aa103.
