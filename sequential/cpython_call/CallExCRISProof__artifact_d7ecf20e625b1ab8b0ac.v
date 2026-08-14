From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import
  CallExHeader__artifact_d7ecf20e625b1ab8b0ac CallExGeneric__artifact_d7ecf20e625b1ab8b0ac CallExSpecialized__artifact_d7ecf20e625b1ab8b0ac.

Module CallExCRISProof__artifact_d7ecf20e625b1ab8b0ac. Section CallExCRISProof__artifact_d7ecf20e625b1ab8b0ac.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Local Notation Generic := CallExGeneric__artifact_d7ecf20e625b1ab8b0ac.t.
  Local Notation Specialized := CallExSpecialized__artifact_d7ecf20e625b1ab8b0ac.t.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF_non_py_general :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
      (fid CallExHdr.non_py_general).
  Proof.
    cStartFunSim.
    unfold CallExGeneric__artifact_d7ecf20e625b1ab8b0ac.run_non_py_general,
      CallExSpecialized__artifact_d7ecf20e625b1ab8b0ac.run_non_py_general.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite CallExSpecialized__artifact_d7ecf20e625b1ab8b0ac.run_non_py_general_result_matches_generic.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF_non_py_general.
  Qed.

  (** End-to-end CRIS theorem for the proved CALL_FUNCTION_EX family member.
      [CALL_EX_PY] is intentionally absent: its compiled source-linked theorem
      records a zero-recursion-budget verification-failure region. *)
  Theorem call_ex_validated_ctx_refines :
    ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End CallExCRISProof__artifact_d7ecf20e625b1ab8b0ac. End CallExCRISProof__artifact_d7ecf20e625b1ab8b0ac.

Print Assumptions CallExCRISProof__artifact_d7ecf20e625b1ab8b0ac.call_ex_validated_ctx_refines.
