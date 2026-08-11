From CRIS.common Require Import CRIS.
From CRIS.cpython_binary_extend Require Import BinaryExtendHeader__artifact_dc9b2c41b1fa9bca5fad BinaryExtendGeneric__artifact_dc9b2c41b1fa9bca5fad BinaryExtendSpecialized__artifact_dc9b2c41b1fa9bca5fad.
Module BinaryExtendCRISProof__artifact_dc9b2c41b1fa9bca5fad. Section S.
  Context `{!crisG Γ Σ α β τ _S _I}.
  Local Notation Generic := BinaryExtendGeneric__artifact_dc9b2c41b1fa9bca5fad.t.
  Local Notation Specialized := BinaryExtendSpecialized__artifact_dc9b2c41b1fa9bca5fad.t.
  Local Definition IstFull := IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.
  Lemma simF : ⊢ ISim.sim_fun open Generic Specialized IstFull (fid BinaryExtendHdr.run).
  Proof.
    cStartFunSim. unfold BinaryExtendGeneric__artifact_dc9b2c41b1fa9bca5fad.run, BinaryExtendSpecialized__artifact_dc9b2c41b1fa9bca5fad.run.
    destruct Any.downcast; cStepsS; des_ifs. cStepsS. cStepsT.
    rewrite BinaryExtendSpecialized__artifact_dc9b2c41b1fa9bca5fad.run_matches. cStep. iSplit; et.
  Qed.
  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof. cStartModSim. - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss. - iApply simF. Qed.
  Theorem binary_op_extend_ctx_refines : ⊢ ctx_refines Specialized Generic.
  Proof. iApply main_adequacy. iApply sim. Qed.
End S. End BinaryExtendCRISProof__artifact_dc9b2c41b1fa9bca5fad.
Print Assumptions BinaryExtendCRISProof__artifact_dc9b2c41b1fa9bca5fad.binary_op_extend_ctx_refines.
