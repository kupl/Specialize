From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_5b50dd9348c1b3d5dcf7.
  Definition mutation_identity : string := "5b50dd9348c1b3d5dcf78fde689b8a1f41c1e9a9f29dee31e61ea3722410400b".
  Definition source_contract_id : string :=
    "cpython.guard-domain.PyCFunction_Type.METH_FASTCALL.632721a7.v1".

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
End GuardMutation_5b50dd9348c1b3d5dcf7.

Print Assumptions GuardMutation_5b50dd9348c1b3d5dcf7.guard_equivalent.
