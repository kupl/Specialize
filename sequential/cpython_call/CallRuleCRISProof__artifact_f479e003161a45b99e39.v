From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallPyExactArgs.
From CRIS.cpython_call.generated Require Import CallBoundMethodExactArgsExtracted__artifact_f479e003161a45b99e39.
From CRIS.cpython_common Require Import Specialization.

Module CallRuleCRISProof__artifact_f479e003161a45b99e39. Section RuleCertificate.
  Import CPythonCallPyExactArgs.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].
  Definition generic_run (arg : (CPythonSpecialization.State CallBoundMethodExactArgsExtracted__artifact_f479e003161a45b99e39.extracted_semantics)) : itree crisE (CPythonSpecialization.Outcome CallBoundMethodExactArgsExtracted__artifact_f479e003161a45b99e39.extracted_semantics) :=
    Ret (CallBoundMethodExactArgsExtracted__artifact_f479e003161a45b99e39.extracted_generic arg).
  Definition specialized_run (arg : (CPythonSpecialization.State CallBoundMethodExactArgsExtracted__artifact_f479e003161a45b99e39.extracted_semantics)) : itree crisE (CPythonSpecialization.Outcome CallBoundMethodExactArgsExtracted__artifact_f479e003161a45b99e39.extracted_semantics) :=
    Ret (CallBoundMethodExactArgsExtracted__artifact_f479e003161a45b99e39.extracted_dispatch arg).
  Definition rule_signature :=
    fnsig "CPython.CALL.rule-local.dispatch" (fntyp (CPythonSpecialization.State CallBoundMethodExactArgsExtracted__artifact_f479e003161a45b99e39.extracted_semantics) (CPythonSpecialization.Outcome CallBoundMethodExactArgsExtracted__artifact_f479e003161a45b99e39.extracted_semantics)).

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
    rewrite CallBoundMethodExactArgsExtracted__artifact_f479e003161a45b99e39.extracted_conditional_contextual_refinement.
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
End RuleCertificate. End CallRuleCRISProof__artifact_f479e003161a45b99e39.

Print Assumptions CallRuleCRISProof__artifact_f479e003161a45b99e39.rule_ctx_refines.
