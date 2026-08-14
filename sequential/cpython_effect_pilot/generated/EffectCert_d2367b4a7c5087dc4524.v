From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "c002c9d2bd10b88ab0f288697cd1788c0ced5ad0eb27a541605efc9544e4a171".
Definition query_sha256 : string := "d2367b4a7c5087dc4524e52abf80cd40c7a55bbfbe38b5747d918ece8afefdff".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (222641845539780)%Z.
Definition cached_value : Z := (188130387444410)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
