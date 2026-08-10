From CRIS.common Require Import CRIS.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_unicode_add Require Import UnicodeAdd UnicodeAddHeader__artifact_c5426e757ed644e4766f.
From CRIS.cpython_unicode_add.generated Require Import
  UnicodeAddConstructionExtracted__artifact_c5426e757ed644e4766f BinaryOpAddUnicodeExtracted__artifact_c5426e757ed644e4766f
  BinaryOpInplaceAddUnicodeExtracted__artifact_c5426e757ed644e4766f.

Module UnicodeAddSpecialized__artifact_c5426e757ed644e4766f. Section UnicodeAddSpecialized__artifact_c5426e757ed644e4766f.
  Import CPythonUnicodeAdd UnicodeAddConstructionExtracted__artifact_c5426e757ed644e4766f.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_plain
      (input : InstalledInput UnicodeAddPlain) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      BinaryOpAddUnicodeExtracted__artifact_c5426e757ed644e4766f.extracted_semantics input).
  Definition run_inplace
      (input : InstalledInput UnicodeAddInplace) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      BinaryOpInplaceAddUnicodeExtracted__artifact_c5426e757ed644e4766f.extracted_semantics input).

  Lemma run_plain_result_matches_generic
      (input : InstalledInput UnicodeAddPlain) :
    CPythonSpecialization.dispatch
        BinaryOpAddUnicodeExtracted__artifact_c5426e757ed644e4766f.extracted_semantics input =
      generic_binary_add UnicodeAddPlain
        (installed_state UnicodeAddPlain input).
  Proof.
    apply BinaryOpAddUnicodeExtracted__artifact_c5426e757ed644e4766f.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_inplace_result_matches_generic
      (input : InstalledInput UnicodeAddInplace) :
    CPythonSpecialization.dispatch
        BinaryOpInplaceAddUnicodeExtracted__artifact_c5426e757ed644e4766f.extracted_semantics input =
      generic_binary_add UnicodeAddInplace
        (installed_state UnicodeAddInplace input).
  Proof.
    apply BinaryOpInplaceAddUnicodeExtracted__artifact_c5426e757ed644e4766f.extracted_dispatch_matches_generic.
  Qed.

  Definition fnsems : fnsemmap :=
    {[fid UnicodeAddHdr.plain #
        (msk_scp scopes msk_true,
          (None, cfunU UnicodeAddHdr.plain run_plain));
      fid UnicodeAddHdr.inplace #
        (msk_scp scopes msk_true,
          (None, cfunU UnicodeAddHdr.inplace run_inplace))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End UnicodeAddSpecialized__artifact_c5426e757ed644e4766f. End UnicodeAddSpecialized__artifact_c5426e757ed644e4766f.
