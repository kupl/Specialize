From CRIS.common Require Import CRIS.
From CRIS.cpython_load_attr_callable Require Import
  LoadAttrCallableHeader LoadAttrCallableGeneric LoadAttrCallableSpecialized__artifact_35aa54dad2f20d13f972.

Module LoadAttrCallableCRISProof__artifact_35aa54dad2f20d13f972. Section LoadAttrCallableCRISProof__artifact_35aa54dad2f20d13f972.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := LoadAttrCallableGeneric.t.
  Local Notation Specialized := LoadAttrCallableSpecialized__artifact_35aa54dad2f20d13f972.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_property :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadAttrCallableHdr.property).
  Proof.
    cStartFunSim.
    unfold LoadAttrCallableGeneric.run_property,
      LoadAttrCallableSpecialized__artifact_35aa54dad2f20d13f972.run_property.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadAttrCallableSpecialized__artifact_35aa54dad2f20d13f972.run_property_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_getattribute :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadAttrCallableHdr.getattribute).
  Proof.
    cStartFunSim.
    unfold LoadAttrCallableGeneric.run_getattribute,
      LoadAttrCallableSpecialized__artifact_35aa54dad2f20d13f972.run_getattribute.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadAttrCallableSpecialized__artifact_35aa54dad2f20d13f972.run_getattribute_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_property.
    - iApply simF_getattribute.
  Qed.

  (** The trusted boundary is limited to descriptor analysis and version
      invalidation.  Cache writes, cache reads, guards, dispatch, and the
      contextual-refinement lifting are tied to extracted CPython artifacts. *)
  Theorem load_attr_callable_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End LoadAttrCallableCRISProof__artifact_35aa54dad2f20d13f972. End LoadAttrCallableCRISProof__artifact_35aa54dad2f20d13f972.

Print Assumptions
  LoadAttrCallableCRISProof__artifact_35aa54dad2f20d13f972.load_attr_callable_ctx_refines.
