From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_1a44e3179bcd4fcbe0ad.
  Definition mutation_identity : string := "1a44e3179bcd4fcbe0ada422c6386fb2aeb3b3b7775f90cb27b1588905fba2b6".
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
End GuardMutation_1a44e3179bcd4fcbe0ad.

Print Assumptions GuardMutation_1a44e3179bcd4fcbe0ad.guard_equivalent.
