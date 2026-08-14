From CRIS.common Require Import CRIS.
From CRIS.cpython_compare_op Require Import CompareOp CompareOpHeader__artifact_14d545d96d99df47df25.
From CRIS.cpython_compare_op.generated Require Import
  CompareOpInstallationExtracted__artifact_14d545d96d99df47df25.

Module CompareOpGeneric__artifact_14d545d96d99df47df25. Section CompareOpGeneric__artifact_14d545d96d99df47df25.
  Import CPythonCompareOp.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_int (s : State) : itree crisE Outcome :=
    Ret (generic_compare s).
  Definition run_float (s : State) : itree crisE Outcome :=
    Ret (generic_compare s).
  Definition run_string
      (input : CompareOpInstallationExtracted__artifact_14d545d96d99df47df25.InstalledStringInput)
      : itree crisE Outcome :=
    Ret (generic_compare
      (CompareOpInstallationExtracted__artifact_14d545d96d99df47df25.installed_string_state input)).

  Definition fnsems : fnsemmap :=
    {[fid CompareOpHdr.int #
        (msk_scp scopes msk_true,
          (None, cfunU CompareOpHdr.int run_int));
      fid CompareOpHdr.float #
        (msk_scp scopes msk_true,
          (None, cfunU CompareOpHdr.float run_float));
      fid CompareOpHdr.string #
        (msk_scp scopes msk_true,
          (None, cfunU CompareOpHdr.string run_string))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End CompareOpGeneric__artifact_14d545d96d99df47df25. End CompareOpGeneric__artifact_14d545d96d99df47df25.
