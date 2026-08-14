From CRIS.common Require Import CRIS.
From CRIS.cpython_binary_extend Require Import BinaryExtendHeader__artifact_f6b803511589ab1da6f7 BinaryExtendGeneric__artifact_f6b803511589ab1da6f7 BinaryExtendSpecialized__artifact_f6b803511589ab1da6f7.
Module BinaryExtendCRISProof__artifact_f6b803511589ab1da6f7. Section S.
  Context `{!crisG Γ Σ α β τ _S _I}.
  Local Notation Generic := BinaryExtendGeneric__artifact_f6b803511589ab1da6f7.t.
  Local Notation Specialized := BinaryExtendSpecialized__artifact_f6b803511589ab1da6f7.t.
  Local Definition IstFull := IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.
  Lemma simF : ⊢ ISim.sim_fun open Generic Specialized IstFull (fid BinaryExtendHdr.run).
  Proof.
    cStartFunSim. unfold BinaryExtendGeneric__artifact_f6b803511589ab1da6f7.run, BinaryExtendSpecialized__artifact_f6b803511589ab1da6f7.run.
    destruct Any.downcast; cStepsS; des_ifs. cStepsS. cStepsT.
    rewrite BinaryExtendSpecialized__artifact_f6b803511589ab1da6f7.run_matches. cStep. iSplit; et.
  Qed.
  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof. cStartModSim. - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss. - iApply simF. Qed.
  Theorem binary_op_extend_ctx_refines : ⊢ ctx_refines Specialized Generic.
  Proof. iApply main_adequacy. iApply sim. Qed.
End S. End BinaryExtendCRISProof__artifact_f6b803511589ab1da6f7.
Print Assumptions BinaryExtendCRISProof__artifact_f6b803511589ab1da6f7.binary_op_extend_ctx_refines.
