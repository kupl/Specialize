From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_bdae083ab2f6a0f7b36c.
  Definition mutation_identity : string := "bdae083ab2f6a0f7b36c4e8921585d262506bc1cc2abda6a726551b2ef8ef35e".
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
End GuardMutation_bdae083ab2f6a0f7b36c.

Print Assumptions GuardMutation_bdae083ab2f6a0f7b36c.guard_equivalent.
