From CRIS.common Require Import CRIS.
From CRIS.cpython_unpack_tuple Require Import
  UnpackSequenceTuple UnpackHeader.
From CRIS.cpython_unpack_tuple.generated Require Import
  UnpackSequenceTupleExtracted UnpackSequenceListExtracted__artifact_5ea14496d368a8a0d5bb
  UnpackSequenceTwoTupleExtracted.
From CRIS.cpython_common Require Import Specialization.

Module UnpackSpecialized__artifact_5ea14496d368a8a0d5bb. Section UnpackSpecialized__artifact_5ea14496d368a8a0d5bb.
  Import CPythonUnpackTuple.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_tuple (arg : nat * State) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      (UnpackSequenceTupleExtracted.extracted_semantics arg.1) arg.2).
  Definition run_list (arg : nat * State) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      (UnpackSequenceListExtracted__artifact_5ea14496d368a8a0d5bb.extracted_semantics arg.1) arg.2).
  Definition run_two_tuple (s : State) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      UnpackSequenceTwoTupleExtracted.extracted_semantics s).

  Definition fnsems : fnsemmap :=
    {[fid UnpackHdr.tuple #
        (msk_scp scopes msk_true,
          (None, cfunU UnpackHdr.tuple run_tuple));
      fid UnpackHdr.list #
        (msk_scp scopes msk_true,
          (None, cfunU UnpackHdr.list run_list));
      fid UnpackHdr.two_tuple #
        (msk_scp scopes msk_true,
          (None, cfunU UnpackHdr.two_tuple run_two_tuple))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End UnpackSpecialized__artifact_5ea14496d368a8a0d5bb. End UnpackSpecialized__artifact_5ea14496d368a8a0d5bb.
