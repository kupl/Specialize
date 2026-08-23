From CRIS.common Require Import CRIS.
From CRIS.cpython_compare_op Require Import CompareOp CompareOpHeader__artifact_259d6ff13f4eb4e2a46f.
From CRIS.cpython_compare_op.generated Require Import
  CompareOpInstallationExtracted__artifact_259d6ff13f4eb4e2a46f CompareOpIntExtracted__artifact_259d6ff13f4eb4e2a46f
  CompareOpFloatExtracted__artifact_259d6ff13f4eb4e2a46f CompareOpStrExtracted__artifact_259d6ff13f4eb4e2a46f.

Module CompareOpSpecialized__artifact_259d6ff13f4eb4e2a46f. Section CompareOpSpecialized__artifact_259d6ff13f4eb4e2a46f.
  Import CPythonCompareOp.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_int (s : State) : itree crisE Outcome :=
    Ret (CompareOpIntExtracted__artifact_259d6ff13f4eb4e2a46f.extracted_installed_dispatch s).
  Definition run_float (s : State) : itree crisE Outcome :=
    Ret (CompareOpFloatExtracted__artifact_259d6ff13f4eb4e2a46f.extracted_installed_dispatch s).
  Definition run_string
      (input : CompareOpInstallationExtracted__artifact_259d6ff13f4eb4e2a46f.InstalledStringInput)
      : itree crisE Outcome :=
    Ret (CompareOpStrExtracted__artifact_259d6ff13f4eb4e2a46f.extracted_installed_dispatch input).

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
End CompareOpSpecialized__artifact_259d6ff13f4eb4e2a46f. End CompareOpSpecialized__artifact_259d6ff13f4eb4e2a46f.
