From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import
  CallPurposeHeader__artifact_2b3ab0e42a3249192fbc CallPurposeGeneric__artifact_2b3ab0e42a3249192fbc CallPurposeSpecialized__artifact_2b3ab0e42a3249192fbc.

Module CallPurposeCRISProof__artifact_2b3ab0e42a3249192fbc. Section CallPurposeCRISProof__artifact_2b3ab0e42a3249192fbc.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := CallPurposeGeneric__artifact_2b3ab0e42a3249192fbc.t.
  Local Notation Specialized := CallPurposeSpecialized__artifact_2b3ab0e42a3249192fbc.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_builtin_class :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid CallPurposeHdr.builtin_class).
  Proof.
    cStartFunSim.
    unfold CallPurposeGeneric__artifact_2b3ab0e42a3249192fbc.run_builtin_class,
      CallPurposeSpecialized__artifact_2b3ab0e42a3249192fbc.run_builtin_class.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallPurposeSpecialized__artifact_2b3ab0e42a3249192fbc.run_builtin_class_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_isinstance :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid CallPurposeHdr.isinstance).
  Proof.
    cStartFunSim.
    unfold CallPurposeGeneric__artifact_2b3ab0e42a3249192fbc.run_isinstance,
      CallPurposeSpecialized__artifact_2b3ab0e42a3249192fbc.run_isinstance.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallPurposeSpecialized__artifact_2b3ab0e42a3249192fbc.run_isinstance_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_list_append :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid CallPurposeHdr.list_append).
  Proof.
    cStartFunSim.
    unfold CallPurposeGeneric__artifact_2b3ab0e42a3249192fbc.run_list_append,
      CallPurposeSpecialized__artifact_2b3ab0e42a3249192fbc.run_list_append.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallPurposeSpecialized__artifact_2b3ab0e42a3249192fbc.run_list_append_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_builtin_class.
    - iApply simF_isinstance.
    - iApply simF_list_append.
  Qed.

  Theorem call_purpose_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End CallPurposeCRISProof__artifact_2b3ab0e42a3249192fbc. End CallPurposeCRISProof__artifact_2b3ab0e42a3249192fbc.

Print Assumptions CallPurposeCRISProof__artifact_2b3ab0e42a3249192fbc.call_purpose_ctx_refines.
