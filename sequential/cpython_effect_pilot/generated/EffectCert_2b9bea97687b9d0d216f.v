From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "d944a32a8ff0710a3ea29d56b900e7fe7465e5afe5a0bb8e927cc79b4c5c5f5a".
Definition query_sha256 : string := "2b9bea97687b9d0d216f9b7194e40d8cced58cbabfd9ef3e0563883e46d72217".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (53547527954049)%Z.
Definition cached_value : Z := (217410502566825)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
