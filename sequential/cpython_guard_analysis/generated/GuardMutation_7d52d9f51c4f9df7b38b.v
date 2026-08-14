From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_7d52d9f51c4f9df7b38b.
  Definition mutation_identity : string := "7d52d9f51c4f9df7b38b57e1c1547dbcc92400a6f1792db8ad60b86b8c921099".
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
End GuardMutation_7d52d9f51c4f9df7b38b.

Print Assumptions GuardMutation_7d52d9f51c4f9df7b38b.guard_equivalent.
