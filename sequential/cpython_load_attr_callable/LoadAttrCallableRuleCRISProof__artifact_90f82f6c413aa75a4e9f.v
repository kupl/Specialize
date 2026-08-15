From CRIS.common Require Import CRIS.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.
From CRIS.cpython_load_attr_callable.generated Require Import LoadAttrGetAttributeOverriddenExtracted__artifact_90f82f6c413aa75a4e9f.
From CRIS.cpython_common Require Import Specialization.

Module LoadAttrCallableRuleCRISProof__artifact_90f82f6c413aa75a4e9f. Section RuleCertificate.
  Import CPythonLoadAttrCallable.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].
  Definition generic_run (arg : LoadAttrGetAttributeOverriddenExtracted__artifact_90f82f6c413aa75a4e9f.Input) : itree crisE Outcome :=
    Ret (LoadAttrGetAttributeOverriddenExtracted__artifact_90f82f6c413aa75a4e9f.extracted_input_generic arg).
  Definition specialized_run (arg : LoadAttrGetAttributeOverriddenExtracted__artifact_90f82f6c413aa75a4e9f.Input) : itree crisE Outcome :=
    Ret (LoadAttrGetAttributeOverriddenExtracted__artifact_90f82f6c413aa75a4e9f.extracted_input_dispatch arg).
  Definition rule_signature :=
    fnsig "CPython.LOAD_ATTR.callable.rule-local.dispatch" (fntyp LoadAttrGetAttributeOverriddenExtracted__artifact_90f82f6c413aa75a4e9f.Input Outcome).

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
    rewrite LoadAttrGetAttributeOverriddenExtracted__artifact_90f82f6c413aa75a4e9f.extracted_input_dispatch_matches_generic.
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
End RuleCertificate. End LoadAttrCallableRuleCRISProof__artifact_90f82f6c413aa75a4e9f.

Print Assumptions LoadAttrCallableRuleCRISProof__artifact_90f82f6c413aa75a4e9f.rule_ctx_refines.
