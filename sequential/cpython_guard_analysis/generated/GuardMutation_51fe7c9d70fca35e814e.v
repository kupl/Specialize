From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_51fe7c9d70fca35e814e.
  Definition mutation_identity : string := "51fe7c9d70fca35e814e1feff51ef90001072cc8e400ddd99bc9a757f14738c4".
  Definition source_contract_id : string :=
    "cpython.guard-domain.PyCFunction_Type.METH_FASTCALL_KEYWORDS.632721a7.v1".

  Inductive CandidateCFunctionType : Type :=
  | ExactPyCFunction
  | PyCMethodSubtype.

  Inductive CandidateConvention : Type :=
  | RetainedConvention
  | MethMethodFastKeywords
  | OtherConvention.

  Definition source_admissible
      (candidate : CandidateCFunctionType)
      (convention : CandidateConvention) : Prop :=
    match candidate, convention with
    | ExactPyCFunction, _ => True
    | PyCMethodSubtype, MethMethodFastKeywords => True
    | PyCMethodSubtype, _ => False
    end.

  Definition exact_guard (candidate : CandidateCFunctionType) : bool :=
    match candidate with ExactPyCFunction => true | _ => false end.
  Definition compatible_guard (_ : CandidateCFunctionType) : bool := true.
  Definition convention_guard (convention : CandidateConvention) : bool :=
    match convention with RetainedConvention => true | _ => false end.
  Definition original_guard candidate convention :=
    exact_guard candidate && convention_guard convention.
  Definition relaxed_guard candidate convention :=
    compatible_guard candidate && convention_guard convention.

  Theorem guard_equivalent : forall candidate convention,
    source_admissible candidate convention ->
    original_guard candidate convention = relaxed_guard candidate convention.
  Proof. intros [] [] Hadmissible; try reflexivity; contradiction. Qed.
End GuardMutation_51fe7c9d70fca35e814e.

Print Assumptions GuardMutation_51fe7c9d70fca35e814e.guard_equivalent.
