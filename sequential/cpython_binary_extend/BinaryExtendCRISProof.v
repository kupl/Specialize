From CRIS.common Require Import CRIS.
From CRIS.cpython_binary_extend Require Import BinaryExtendHeader BinaryExtendGeneric BinaryExtendSpecialized.
Module BinaryExtendCRISProof. Section S.
  Context `{!crisG Γ Σ α β τ _S _I}.
  Local Notation Generic := BinaryExtendGeneric.t.
  Local Notation Specialized := BinaryExtendSpecialized.t.
  Local Definition IstFull := IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.
  Lemma simF : ⊢ ISim.sim_fun open Generic Specialized IstFull (fid BinaryExtendHdr.run).
  Proof.
    cStartFunSim. unfold BinaryExtendGeneric.run, BinaryExtendSpecialized.run.
    destruct Any.downcast; cStepsS; des_ifs. cStepsS. cStepsT.
    rewrite BinaryExtendSpecialized.run_matches. cStep. iSplit; et.
  Qed.
  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof. cStartModSim. - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss. - iApply simF. Qed.
  Theorem binary_op_extend_ctx_refines : ⊢ ctx_refines Specialized Generic.
  Proof. iApply main_adequacy. iApply sim. Qed.
End S. End BinaryExtendCRISProof.
Print Assumptions BinaryExtendCRISProof.binary_op_extend_ctx_refines.
