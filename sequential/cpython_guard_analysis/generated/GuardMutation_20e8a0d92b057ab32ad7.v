From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_20e8a0d92b057ab32ad7.
  Definition mutation_identity : string := "20e8a0d92b057ab32ad72fb603fa26d10b7952799e373e75271511b1681346d5".
  Definition source_contract_id : string :=
    "cpython.guard-domain.PyCFunction_Type.METH_O.632721a7.v1".

  Inductive CandidateCFunctionType : Type :=
  | ExactPyCFunction
  | PyCMethodSubtype.

  Inductive CallingConvention : Type :=
  | MethO
  | MethMethodFastKeywords.

  (** Logical image of the reviewed constructor/type-layout contract.  The
      sole source-reachable proper subtype uses [METH_METHOD | METH_FASTCALL |
      METH_KEYWORDS], so it cannot inhabit the retained [METH_O] region. *)
  Definition source_admissible
      (candidate : CandidateCFunctionType)
      (convention : CallingConvention) : Prop :=
    match candidate, convention with
    | ExactPyCFunction, _ => True
    | PyCMethodSubtype, MethMethodFastKeywords => True
    | PyCMethodSubtype, MethO => False
    end.

  Definition exact_guard (candidate : CandidateCFunctionType) : bool :=
    match candidate with
    | ExactPyCFunction => true
    | PyCMethodSubtype => false
    end.

  Definition compatible_guard (_ : CandidateCFunctionType) : bool := true.

  Definition meth_o_guard (convention : CallingConvention) : bool :=
    match convention with MethO => true | _ => false end.

  Definition original_guard candidate convention :=
    exact_guard candidate && meth_o_guard convention.

  Definition relaxed_guard candidate convention :=
    compatible_guard candidate && meth_o_guard convention.

  Theorem guard_equivalent : forall candidate convention,
    source_admissible candidate convention ->
    original_guard candidate convention = relaxed_guard candidate convention.
  Proof.
    intros [] [] Hadmissible; try reflexivity; contradiction.
  Qed.
End GuardMutation_20e8a0d92b057ab32ad7.

Print Assumptions GuardMutation_20e8a0d92b057ab32ad7.guard_equivalent.
