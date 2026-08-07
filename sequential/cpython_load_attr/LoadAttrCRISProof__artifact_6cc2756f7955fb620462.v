From CRIS.common Require Import CRIS.
From CRIS.cpython_load_attr Require Import
  LoadAttrHeader LoadAttrGeneric LoadAttrSpecialized__artifact_6cc2756f7955fb620462.
From CRIS.cpython_load_attr.generated Require Import LoadAttrSlotExtracted.
From CRIS.cpython_load_attr.generated Require Import LoadAttrWithHintExtracted__artifact_6cc2756f7955fb620462.
From CRIS.cpython_load_attr.generated Require Import LoadAttrModuleExtracted.
From CRIS.cpython_load_attr.generated Require Import
  LoadAttrMethodWithValuesExtracted LoadAttrMethodNoDictExtracted
  LoadAttrMethodLazyDictExtracted LoadAttrNondescriptorWithValuesExtracted
  LoadAttrNondescriptorNoDictExtracted LoadAttrClassExtracted
  LoadAttrClassWithMetaclassCheckExtracted.

Module LoadAttrCRISProof__artifact_6cc2756f7955fb620462. Section LoadAttrCRISProof__artifact_6cc2756f7955fb620462.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := LoadAttrGeneric.t.
  Local Notation Specialized := LoadAttrSpecialized__artifact_6cc2756f7955fb620462.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_run :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid LoadAttrHdr.run).
  Proof.
    cStartFunSim.
    unfold LoadAttrGeneric.run, LoadAttrSpecialized__artifact_6cc2756f7955fb620462.run.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadAttrSpecialized__artifact_6cc2756f7955fb620462.run_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_slot :
    ⊢ ISim.sim_fun open Generic Specialized IstFull (fid LoadAttrHdr.slot).
  Proof.
    cStartFunSim.
    unfold LoadAttrGeneric.run_slot, LoadAttrSpecialized__artifact_6cc2756f7955fb620462.run_slot.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadAttrSlotExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_with_hint :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadAttrHdr.with_hint).
  Proof.
    cStartFunSim.
    unfold LoadAttrGeneric.run_with_hint, LoadAttrSpecialized__artifact_6cc2756f7955fb620462.run_with_hint.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadAttrWithHintExtracted__artifact_6cc2756f7955fb620462.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_module :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadAttrHdr.module_attr).
  Proof.
    cStartFunSim.
    unfold LoadAttrGeneric.run_module, LoadAttrSpecialized__artifact_6cc2756f7955fb620462.run_module.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadAttrModuleExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_method_with_values :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadAttrHdr.method_with_values).
  Proof.
    cStartFunSim.
    unfold LoadAttrGeneric.run_method,
      LoadAttrSpecialized__artifact_6cc2756f7955fb620462.run_method_with_values.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadAttrMethodWithValuesExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_method_no_dict :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadAttrHdr.method_no_dict).
  Proof.
    cStartFunSim.
    unfold LoadAttrGeneric.run_method,
      LoadAttrSpecialized__artifact_6cc2756f7955fb620462.run_method_no_dict.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadAttrMethodNoDictExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_method_lazy_dict :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadAttrHdr.method_lazy_dict).
  Proof.
    cStartFunSim.
    unfold LoadAttrGeneric.run_method,
      LoadAttrSpecialized__artifact_6cc2756f7955fb620462.run_method_lazy_dict.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadAttrMethodLazyDictExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_nondescriptor_with_values :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadAttrHdr.nondescriptor_with_values).
  Proof.
    cStartFunSim.
    unfold LoadAttrGeneric.run_method,
      LoadAttrSpecialized__artifact_6cc2756f7955fb620462.run_nondescriptor_with_values.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      LoadAttrNondescriptorWithValuesExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_nondescriptor_no_dict :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadAttrHdr.nondescriptor_no_dict).
  Proof.
    cStartFunSim.
    unfold LoadAttrGeneric.run_method,
      LoadAttrSpecialized__artifact_6cc2756f7955fb620462.run_nondescriptor_no_dict.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadAttrNondescriptorNoDictExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_class :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadAttrHdr.class_attr).
  Proof.
    cStartFunSim.
    unfold LoadAttrGeneric.run_class, LoadAttrSpecialized__artifact_6cc2756f7955fb620462.run_class.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadAttrClassExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_class_with_metaclass_check :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadAttrHdr.class_with_metaclass_check).
  Proof.
    cStartFunSim.
    unfold LoadAttrGeneric.run_class,
      LoadAttrSpecialized__artifact_6cc2756f7955fb620462.run_class_with_metaclass_check.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite
      LoadAttrClassWithMetaclassCheckExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - timeout 30 mod_tac.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_run.
    - iApply simF_slot.
    - iApply simF_with_hint.
    - iApply simF_module.
    - iApply simF_method_with_values.
    - iApply simF_method_no_dict.
    - iApply simF_method_lazy_dict.
    - iApply simF_nondescriptor_with_values.
    - iApply simF_nondescriptor_no_dict.
    - iApply simF_class.
    - iApply simF_class_with_metaclass_check.
  Qed.

  (** Contexts may exercise descriptor/user-code generic behavior on guard
      misses. On guard hits, the certified hybrid invariant rules those
      behaviors out and connects the cached slot to generic lookup. *)
  Theorem load_attr_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End LoadAttrCRISProof__artifact_6cc2756f7955fb620462. End LoadAttrCRISProof__artifact_6cc2756f7955fb620462.

Print Assumptions LoadAttrCRISProof__artifact_6cc2756f7955fb620462.load_attr_ctx_refines.
