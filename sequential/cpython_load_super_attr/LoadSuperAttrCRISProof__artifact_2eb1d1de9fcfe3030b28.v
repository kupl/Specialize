From CRIS.common Require Import CRIS.
From CRIS.cpython_load_super_attr Require Import
  LoadSuperAttrHeader__artifact_2eb1d1de9fcfe3030b28 LoadSuperAttrGeneric__artifact_2eb1d1de9fcfe3030b28 LoadSuperAttrSpecialized__artifact_2eb1d1de9fcfe3030b28.

Module LoadSuperAttrCRISProof__artifact_2eb1d1de9fcfe3030b28. Section LoadSuperAttrCRISProof__artifact_2eb1d1de9fcfe3030b28.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := LoadSuperAttrGeneric__artifact_2eb1d1de9fcfe3030b28.t.
  Local Notation Specialized := LoadSuperAttrSpecialized__artifact_2eb1d1de9fcfe3030b28.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_attr :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadSuperAttrHdr.attr).
  Proof.
    cStartFunSim.
    unfold LoadSuperAttrGeneric__artifact_2eb1d1de9fcfe3030b28.run_attr,
      LoadSuperAttrSpecialized__artifact_2eb1d1de9fcfe3030b28.run_attr.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadSuperAttrSpecialized__artifact_2eb1d1de9fcfe3030b28.run_attr_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_method :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadSuperAttrHdr.method).
  Proof.
    cStartFunSim.
    unfold LoadSuperAttrGeneric__artifact_2eb1d1de9fcfe3030b28.run_method,
      LoadSuperAttrSpecialized__artifact_2eb1d1de9fcfe3030b28.run_method.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadSuperAttrSpecialized__artifact_2eb1d1de9fcfe3030b28.run_method_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_attr.
    - iApply simF_method.
  Qed.

  (** ATTR refines at the opcode boundary.  METHOD refines at the statically
      certified following CALL/CALL_KW boundary, where bound+NULL and
      unbound+self call shapes are observationally identical. *)
  Theorem load_super_attr_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End LoadSuperAttrCRISProof__artifact_2eb1d1de9fcfe3030b28. End LoadSuperAttrCRISProof__artifact_2eb1d1de9fcfe3030b28.

Print Assumptions
  LoadSuperAttrCRISProof__artifact_2eb1d1de9fcfe3030b28.load_super_attr_ctx_refines.
