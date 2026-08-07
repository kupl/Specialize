From CRIS.common Require Import CRIS.
From CRIS.cpython_unpack_tuple Require Import
  UnpackHeader UnpackGeneric UnpackSpecialized__artifact_19469e00411ffdb12ec1.
From CRIS.cpython_unpack_tuple.generated Require Import
  UnpackSequenceTupleExtracted UnpackSequenceListExtracted
  UnpackSequenceTwoTupleExtracted__artifact_19469e00411ffdb12ec1.

Module UnpackCRISProof__artifact_19469e00411ffdb12ec1. Section UnpackCRISProof__artifact_19469e00411ffdb12ec1.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := UnpackGeneric.t.
  Local Notation Specialized := UnpackSpecialized__artifact_19469e00411ffdb12ec1.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_tuple :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid UnpackHdr.tuple).
  Proof.
    cStartFunSim.
    unfold UnpackGeneric.run, UnpackSpecialized__artifact_19469e00411ffdb12ec1.run_tuple.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite UnpackSequenceTupleExtracted.extracted_framework_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_list :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid UnpackHdr.list).
  Proof.
    cStartFunSim.
    unfold UnpackGeneric.run, UnpackSpecialized__artifact_19469e00411ffdb12ec1.run_list.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite UnpackSequenceListExtracted.extracted_framework_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_two_tuple :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid UnpackHdr.two_tuple).
  Proof.
    cStartFunSim.
    unfold UnpackGeneric.run_two_tuple, UnpackSpecialized__artifact_19469e00411ffdb12ec1.run_two_tuple.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite UnpackSequenceTwoTupleExtracted__artifact_19469e00411ffdb12ec1.extracted_framework_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    try (unfold Generic, UnpackGeneric.t, SMod.to_mod,
        UnpackGeneric.smod, UnpackGeneric.fnsems; mod_tac).
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_tuple.
    - iApply simF_list.
    - iApply simF_two_tuple.
  Qed.

  Theorem unpack_sequence_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End UnpackCRISProof__artifact_19469e00411ffdb12ec1. End UnpackCRISProof__artifact_19469e00411ffdb12ec1.

Print Assumptions UnpackCRISProof__artifact_19469e00411ffdb12ec1.unpack_sequence_ctx_refines.
