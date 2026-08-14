From CRIS.common Require Import CRIS.
From CRIS.cpython_compare_op Require Import CompareOp CompareOpHeader__artifact_eb2ebfbc08b4ca77e0e2.
From CRIS.cpython_compare_op.generated Require Import
  CompareOpInstallationExtracted__artifact_eb2ebfbc08b4ca77e0e2 CompareOpIntExtracted__artifact_eb2ebfbc08b4ca77e0e2
  CompareOpFloatExtracted__artifact_eb2ebfbc08b4ca77e0e2 CompareOpStrExtracted__artifact_eb2ebfbc08b4ca77e0e2.

Module CompareOpSpecialized__artifact_eb2ebfbc08b4ca77e0e2. Section CompareOpSpecialized__artifact_eb2ebfbc08b4ca77e0e2.
  Import CPythonCompareOp.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_int (s : State) : itree crisE Outcome :=
    Ret (CompareOpIntExtracted__artifact_eb2ebfbc08b4ca77e0e2.extracted_installed_dispatch s).
  Definition run_float (s : State) : itree crisE Outcome :=
    Ret (CompareOpFloatExtracted__artifact_eb2ebfbc08b4ca77e0e2.extracted_installed_dispatch s).
  Definition run_string
      (input : CompareOpInstallationExtracted__artifact_eb2ebfbc08b4ca77e0e2.InstalledStringInput)
      : itree crisE Outcome :=
    Ret (CompareOpStrExtracted__artifact_eb2ebfbc08b4ca77e0e2.extracted_installed_dispatch input).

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
End CompareOpSpecialized__artifact_eb2ebfbc08b4ca77e0e2. End CompareOpSpecialized__artifact_eb2ebfbc08b4ca77e0e2.
