From CRIS.common Require Import CRIS.
From CRIS.cpython_load_super_attr Require Import
  LoadSuperAttrHeader__artifact_618f83b66179e82c44fd LoadSuperAttrGeneric__artifact_618f83b66179e82c44fd LoadSuperAttrSpecialized__artifact_618f83b66179e82c44fd.

Module LoadSuperAttrCRISProof__artifact_618f83b66179e82c44fd. Section LoadSuperAttrCRISProof__artifact_618f83b66179e82c44fd.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := LoadSuperAttrGeneric__artifact_618f83b66179e82c44fd.t.
  Local Notation Specialized := LoadSuperAttrSpecialized__artifact_618f83b66179e82c44fd.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_attr :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadSuperAttrHdr.attr).
  Proof.
    cStartFunSim.
    unfold LoadSuperAttrGeneric__artifact_618f83b66179e82c44fd.run_attr,
      LoadSuperAttrSpecialized__artifact_618f83b66179e82c44fd.run_attr.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadSuperAttrSpecialized__artifact_618f83b66179e82c44fd.run_attr_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_method :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid LoadSuperAttrHdr.method).
  Proof.
    cStartFunSim.
    unfold LoadSuperAttrGeneric__artifact_618f83b66179e82c44fd.run_method,
      LoadSuperAttrSpecialized__artifact_618f83b66179e82c44fd.run_method.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite LoadSuperAttrSpecialized__artifact_618f83b66179e82c44fd.run_method_result_matches_generic.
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
End LoadSuperAttrCRISProof__artifact_618f83b66179e82c44fd. End LoadSuperAttrCRISProof__artifact_618f83b66179e82c44fd.

Print Assumptions
  LoadSuperAttrCRISProof__artifact_618f83b66179e82c44fd.load_super_attr_ctx_refines.
