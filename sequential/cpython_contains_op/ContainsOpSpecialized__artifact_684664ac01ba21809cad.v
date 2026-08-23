From CRIS.common Require Import CRIS.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_contains_op Require Import ContainsOp ContainsOpHeader__artifact_684664ac01ba21809cad.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted__artifact_684664ac01ba21809cad ContainsOpDictExtracted__artifact_684664ac01ba21809cad
  ContainsOpSetExtracted__artifact_684664ac01ba21809cad.

Module ContainsOpSpecialized__artifact_684664ac01ba21809cad. Section ContainsOpSpecialized__artifact_684664ac01ba21809cad.
  Import CPythonContainsOp ContainsOpConstructionExtracted__artifact_684664ac01ba21809cad.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_dict
      (input : InstalledInput ContainsDict) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      ContainsOpDictExtracted__artifact_684664ac01ba21809cad.extracted_semantics input).
  Definition run_set
      (input : InstalledInput ContainsSet) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      ContainsOpSetExtracted__artifact_684664ac01ba21809cad.extracted_semantics input).

  Lemma run_dict_result_matches_generic
      (input : InstalledInput ContainsDict) :
    CPythonSpecialization.dispatch
        ContainsOpDictExtracted__artifact_684664ac01ba21809cad.extracted_semantics input =
      generic_contains (installed_state ContainsDict input).
  Proof.
    apply ContainsOpDictExtracted__artifact_684664ac01ba21809cad.extracted_dispatch_matches_generic.
  Qed.

  Lemma run_set_result_matches_generic
      (input : InstalledInput ContainsSet) :
    CPythonSpecialization.dispatch
        ContainsOpSetExtracted__artifact_684664ac01ba21809cad.extracted_semantics input =
      generic_contains (installed_state ContainsSet input).
  Proof.
    apply ContainsOpSetExtracted__artifact_684664ac01ba21809cad.extracted_dispatch_matches_generic.
  Qed.

  Definition fnsems : fnsemmap :=
    {[fid ContainsOpHdr.dict #
        (msk_scp scopes msk_true,
          (None, cfunU ContainsOpHdr.dict run_dict));
      fid ContainsOpHdr.set #
        (msk_scp scopes msk_true,
          (None, cfunU ContainsOpHdr.set run_set))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End ContainsOpSpecialized__artifact_684664ac01ba21809cad. End ContainsOpSpecialized__artifact_684664ac01ba21809cad.
