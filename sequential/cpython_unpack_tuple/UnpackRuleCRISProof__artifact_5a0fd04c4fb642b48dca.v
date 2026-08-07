From CRIS.common Require Import CRIS.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.
From CRIS.cpython_unpack_tuple.generated Require Import UnpackSequenceTupleExtracted__artifact_5a0fd04c4fb642b48dca.
From CRIS.cpython_common Require Import Specialization.

Module UnpackRuleCRISProof__artifact_5a0fd04c4fb642b48dca. Section RuleCertificate.
  Import CPythonUnpackTuple.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].
  Definition generic_run (arg : (nat * State)) : itree crisE Outcome :=
    Ret (generic_unpack arg.1 arg.2).
  Definition specialized_run (arg : (nat * State)) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch (UnpackSequenceTupleExtracted__artifact_5a0fd04c4fb642b48dca.extracted_semantics arg.1) arg.2).
  Definition rule_signature :=
    fnsig "CPython.UNPACK_SEQUENCE_TUPLE.dispatch" (fntyp (nat * State) Outcome).

  Definition generic_fnsems : fnsemmap :=
    {[fid rule_signature #
        (msk_scp scopes msk_true,
          (None, cfunU rule_signature generic_run))]}.
  Definition specialized_fnsems : fnsemmap :=
    {[fid rule_signature #
        (msk_scp scopes msk_true,
          (None, cfunU rule_signature specialized_run))]}.

  Program Definition generic_smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := generic_fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.
  Program Definition specialized_smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := specialized_fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition Generic : Mod.t := SMod.to_mod ∅ generic_smod.
  Definition Specialized : Mod.t := SMod.to_mod ∅ specialized_smod.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid rule_signature).
  Proof.
    cStartFunSim.
    unfold generic_run, specialized_run.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite UnpackSequenceTupleExtracted__artifact_5a0fd04c4fb642b48dca.extracted_framework_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF.
  Qed.

  Theorem rule_ctx_refines : ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End RuleCertificate. End UnpackRuleCRISProof__artifact_5a0fd04c4fb642b48dca.

Print Assumptions UnpackRuleCRISProof__artifact_5a0fd04c4fb642b48dca.rule_ctx_refines.
