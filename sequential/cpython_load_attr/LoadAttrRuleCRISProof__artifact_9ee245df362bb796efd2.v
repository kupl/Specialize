From CRIS.common Require Import CRIS.
From CRIS.cpython_load_attr Require Import LoadAttrMethod.
From CRIS.cpython_load_attr.generated Require Import LoadAttrNondescriptorWithValuesExtracted__artifact_9ee245df362bb796efd2.
From CRIS.cpython_common Require Import Specialization.

Module LoadAttrRuleCRISProof__artifact_9ee245df362bb796efd2. Section RuleCertificate.
  Import CPythonLoadAttrMethod.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].
  Definition generic_run (arg : LoadAttrNondescriptorWithValuesExtracted__artifact_9ee245df362bb796efd2.Input) : itree crisE Outcome :=
    Ret (LoadAttrNondescriptorWithValuesExtracted__artifact_9ee245df362bb796efd2.extracted_generic arg).
  Definition specialized_run (arg : LoadAttrNondescriptorWithValuesExtracted__artifact_9ee245df362bb796efd2.Input) : itree crisE Outcome :=
    Ret (LoadAttrNondescriptorWithValuesExtracted__artifact_9ee245df362bb796efd2.extracted_dispatch arg).
  Definition rule_signature :=
    fnsig "CPython.LOAD_ATTR.method.rule-local.dispatch" (fntyp LoadAttrNondescriptorWithValuesExtracted__artifact_9ee245df362bb796efd2.Input Outcome).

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
    rewrite LoadAttrNondescriptorWithValuesExtracted__artifact_9ee245df362bb796efd2.extracted_dispatch_matches_generic.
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
End RuleCertificate. End LoadAttrRuleCRISProof__artifact_9ee245df362bb796efd2.

Print Assumptions LoadAttrRuleCRISProof__artifact_9ee245df362bb796efd2.rule_ctx_refines.
