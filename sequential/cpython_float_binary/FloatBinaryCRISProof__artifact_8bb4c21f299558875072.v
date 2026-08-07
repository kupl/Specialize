From CRIS.common Require Import CRIS.
From CRIS.cpython_float_binary Require Import
  FloatBinaryHeader FloatBinaryGeneric FloatBinarySpecialized__artifact_8bb4c21f299558875072.
From CRIS.cpython_float_binary.generated Require Import
  BinaryOpAddFloatExtracted
  BinaryOpMultiplyFloatExtracted
  BinaryOpSubtractFloatExtracted__artifact_8bb4c21f299558875072.

Module FloatBinaryCRISProof__artifact_8bb4c21f299558875072. Section FloatBinaryCRISProof__artifact_8bb4c21f299558875072.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := FloatBinaryGeneric.t.
  Local Notation Specialized := FloatBinarySpecialized__artifact_8bb4c21f299558875072.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_add :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid FloatBinaryHdr.add).
  Proof.
    cStartFunSim.
    unfold FloatBinaryGeneric.run_add, FloatBinarySpecialized__artifact_8bb4c21f299558875072.run_add.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite BinaryOpAddFloatExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_multiply :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid FloatBinaryHdr.multiply).
  Proof.
    cStartFunSim.
    unfold FloatBinaryGeneric.run_multiply,
      FloatBinarySpecialized__artifact_8bb4c21f299558875072.run_multiply.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite BinaryOpMultiplyFloatExtracted.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma simF_subtract :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid FloatBinaryHdr.subtract).
  Proof.
    cStartFunSim.
    unfold FloatBinaryGeneric.run_subtract,
      FloatBinarySpecialized__artifact_8bb4c21f299558875072.run_subtract.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite BinaryOpSubtractFloatExtracted__artifact_8bb4c21f299558875072.extracted_dispatch_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    try (unfold Generic, FloatBinaryGeneric.t, SMod.to_mod,
        FloatBinaryGeneric.smod, FloatBinaryGeneric.fnsems; mod_tac).
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_add.
    - iApply simF_multiply.
    - iApply simF_subtract.
  Qed.

  (** One CRIS refinement covers all members of the extracted exact-float
      proof pattern, rather than duplicating a module proof per opcode. *)
  Theorem float_binary_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End FloatBinaryCRISProof__artifact_8bb4c21f299558875072. End FloatBinaryCRISProof__artifact_8bb4c21f299558875072.

Print Assumptions FloatBinaryCRISProof__artifact_8bb4c21f299558875072.float_binary_ctx_refines.
