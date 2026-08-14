From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "60e601bc75dd97e78a63776d86ea5fba336d845caf7ae2b88f7ecb204451504d".
Definition query_sha256 : string := "59809655683587f85ee9a50bb8eb65cc6ff2467b945e9e08aaa11f5ed9b37bef".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (247772245939146)%Z.
Definition cached_value : Z := (184716677678359)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
