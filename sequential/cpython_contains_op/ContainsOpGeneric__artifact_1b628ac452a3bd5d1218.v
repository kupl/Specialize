From CRIS.common Require Import CRIS.
From CRIS.cpython_contains_op Require Import ContainsOp ContainsOpHeader__artifact_1b628ac452a3bd5d1218.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted__artifact_1b628ac452a3bd5d1218.

Module ContainsOpGeneric__artifact_1b628ac452a3bd5d1218. Section ContainsOpGeneric__artifact_1b628ac452a3bd5d1218.
  Import CPythonContainsOp ContainsOpConstructionExtracted__artifact_1b628ac452a3bd5d1218.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_dict
      (input : InstalledInput ContainsDict) : itree crisE Outcome :=
    Ret (generic_contains (installed_state ContainsDict input)).
  Definition run_set
      (input : InstalledInput ContainsSet) : itree crisE Outcome :=
    Ret (generic_contains (installed_state ContainsSet input)).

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
End ContainsOpGeneric__artifact_1b628ac452a3bd5d1218. End ContainsOpGeneric__artifact_1b628ac452a3bd5d1218.
