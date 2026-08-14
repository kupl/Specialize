From CRIS.common Require Import CRIS.
From CRIS.cpython_for_iter Require Import ForIter ForIterHeader__artifact_5f19e07f85b111337b49.
From CRIS.cpython_for_iter.generated Require Import
  ForIterConstructionExtracted__artifact_5f19e07f85b111337b49.

Module ForIterGeneric__artifact_5f19e07f85b111337b49. Section ForIterGeneric__artifact_5f19e07f85b111337b49.
  Import CPythonForIter ForIterConstructionExtracted__artifact_5f19e07f85b111337b49.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_list (input : InstalledInput IterList) : itree crisE Outcome :=
    Ret (generic_for_iter (installed_state IterList input)).
  Definition run_tuple
      (input : InstalledInput IterTuple) : itree crisE Outcome :=
    Ret (generic_for_iter (installed_state IterTuple input)).
  Definition run_range
      (input : InstalledInput IterRange) : itree crisE Outcome :=
    Ret (generic_for_iter (installed_state IterRange input)).
  Definition run_gen (input : InstalledInput IterGen) : itree crisE Outcome :=
    Ret (generic_for_iter (installed_state IterGen input)).
  Definition run_virtual
      (input : InstalledInput IterVirtual) : itree crisE Outcome :=
    Ret (generic_for_iter (installed_state IterVirtual input)).

  Definition fnsems : fnsemmap :=
    {[fid ForIterHdr.list #
        (msk_scp scopes msk_true, (None, cfunU ForIterHdr.list run_list));
      fid ForIterHdr.tuple #
        (msk_scp scopes msk_true, (None, cfunU ForIterHdr.tuple run_tuple));
      fid ForIterHdr.range #
        (msk_scp scopes msk_true, (None, cfunU ForIterHdr.range run_range));
      fid ForIterHdr.gen #
        (msk_scp scopes msk_true, (None, cfunU ForIterHdr.gen run_gen));
      fid ForIterHdr.virtual #
        (msk_scp scopes msk_true,
          (None, cfunU ForIterHdr.virtual run_virtual))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End ForIterGeneric__artifact_5f19e07f85b111337b49. End ForIterGeneric__artifact_5f19e07f85b111337b49.
