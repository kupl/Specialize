From CRIS.common Require Import CRIS.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.
From CRIS.cpython_float_binary Require Import FloatBinaryHeader.

Module FloatBinaryGeneric. Section FloatBinaryGeneric.
  Import CPythonAddInt.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_add (s : State) : itree crisE Outcome :=
    Ret (generic_binary_add s).
  Definition run_multiply (s : State) : itree crisE Outcome :=
    Ret (generic_binary_multiply s).
  Definition run_subtract (s : State) : itree crisE Outcome :=
    Ret (generic_binary_subtract s).

  Definition fnsems : fnsemmap :=
    {[fid FloatBinaryHdr.add #
        (msk_scp scopes msk_true,
          (None, cfunU FloatBinaryHdr.add run_add));
      fid FloatBinaryHdr.multiply #
        (msk_scp scopes msk_true,
          (None, cfunU FloatBinaryHdr.multiply run_multiply));
      fid FloatBinaryHdr.subtract #
        (msk_scp scopes msk_true,
          (None, cfunU FloatBinaryHdr.subtract run_subtract))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End FloatBinaryGeneric. End FloatBinaryGeneric.
