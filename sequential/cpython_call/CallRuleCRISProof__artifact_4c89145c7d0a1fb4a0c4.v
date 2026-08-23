From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallPyExactArgs.
From CRIS.cpython_call.generated Require Import CallBuiltinFastWithKeywordsExtracted__artifact_4c89145c7d0a1fb4a0c4.
From CRIS.cpython_common Require Import Specialization.

Module CallRuleCRISProof__artifact_4c89145c7d0a1fb4a0c4. Section RuleCertificate.
  Import CPythonCallPyExactArgs.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].
  Definition generic_run (arg : (CPythonSpecialization.State CallBuiltinFastWithKeywordsExtracted__artifact_4c89145c7d0a1fb4a0c4.extracted_semantics)) : itree crisE (CPythonSpecialization.Outcome CallBuiltinFastWithKeywordsExtracted__artifact_4c89145c7d0a1fb4a0c4.extracted_semantics) :=
    Ret (CallBuiltinFastWithKeywordsExtracted__artifact_4c89145c7d0a1fb4a0c4.extracted_generic arg).
  Definition specialized_run (arg : (CPythonSpecialization.State CallBuiltinFastWithKeywordsExtracted__artifact_4c89145c7d0a1fb4a0c4.extracted_semantics)) : itree crisE (CPythonSpecialization.Outcome CallBuiltinFastWithKeywordsExtracted__artifact_4c89145c7d0a1fb4a0c4.extracted_semantics) :=
    Ret (CallBuiltinFastWithKeywordsExtracted__artifact_4c89145c7d0a1fb4a0c4.extracted_dispatch arg).
  Definition rule_signature :=
    fnsig "CPython.CALL.rule-local.dispatch" (fntyp (CPythonSpecialization.State CallBuiltinFastWithKeywordsExtracted__artifact_4c89145c7d0a1fb4a0c4.extracted_semantics) (CPythonSpecialization.Outcome CallBuiltinFastWithKeywordsExtracted__artifact_4c89145c7d0a1fb4a0c4.extracted_semantics)).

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
    rewrite CallBuiltinFastWithKeywordsExtracted__artifact_4c89145c7d0a1fb4a0c4.extracted_conditional_contextual_refinement.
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
End RuleCertificate. End CallRuleCRISProof__artifact_4c89145c7d0a1fb4a0c4.

Print Assumptions CallRuleCRISProof__artifact_4c89145c7d0a1fb4a0c4.rule_ctx_refines.
