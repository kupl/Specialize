From CRIS.common Require Import CRIS.
From CRIS.cpython_load_attr Require Import LoadAttrModule.
From CRIS.cpython_load_attr.generated Require Import LoadAttrModuleExtracted__artifact_294154edf1462e09d0af.
From CRIS.cpython_common Require Import Specialization.

Module LoadAttrRuleCRISProof__artifact_294154edf1462e09d0af. Section RuleCertificate.
  Import CPythonLoadAttrModule.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].
  Definition generic_run (arg : LoadAttrModuleExtracted__artifact_294154edf1462e09d0af.Input) : itree crisE Outcome :=
    Ret (LoadAttrModuleExtracted__artifact_294154edf1462e09d0af.extracted_generic arg).
  Definition specialized_run (arg : LoadAttrModuleExtracted__artifact_294154edf1462e09d0af.Input) : itree crisE Outcome :=
    Ret (LoadAttrModuleExtracted__artifact_294154edf1462e09d0af.extracted_dispatch arg).
  Definition rule_signature :=
    fnsig "CPython.LOAD_ATTR.direct.rule-local.dispatch" (fntyp LoadAttrModuleExtracted__artifact_294154edf1462e09d0af.Input Outcome).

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
    rewrite LoadAttrModuleExtracted__artifact_294154edf1462e09d0af.extracted_dispatch_matches_generic.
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
End RuleCertificate. End LoadAttrRuleCRISProof__artifact_294154edf1462e09d0af.

Print Assumptions LoadAttrRuleCRISProof__artifact_294154edf1462e09d0af.rule_ctx_refines.
