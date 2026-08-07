From CRIS.common Require Import CRIS.
From CRIS.cpython_unpack_tuple Require Import
  UnpackSequenceTuple UnpackHeader.
From CRIS.cpython_unpack_tuple.generated Require Import
  UnpackSequenceTupleExtracted__artifact_5a0fd04c4fb642b48dca UnpackSequenceListExtracted
  UnpackSequenceTwoTupleExtracted.
From CRIS.cpython_common Require Import Specialization.

Module UnpackSpecialized__artifact_5a0fd04c4fb642b48dca. Section UnpackSpecialized__artifact_5a0fd04c4fb642b48dca.
  Import CPythonUnpackTuple.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_tuple (arg : nat * State) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      (UnpackSequenceTupleExtracted__artifact_5a0fd04c4fb642b48dca.extracted_semantics arg.1) arg.2).
  Definition run_list (arg : nat * State) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      (UnpackSequenceListExtracted.extracted_semantics arg.1) arg.2).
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
End UnpackSpecialized__artifact_5a0fd04c4fb642b48dca. End UnpackSpecialized__artifact_5a0fd04c4fb642b48dca.
