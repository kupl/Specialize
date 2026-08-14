From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "d944a32a8ff0710a3ea29d56b900e7fe7465e5afe5a0bb8e927cc79b4c5c5f5a".
Definition query_sha256 : string := "f0730e59c03c5585678d64b34ec26f04ff23f9feb2af335a3671b3a7d3517308".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (133561055732455)%Z.
Definition cached_value : Z := (57910847983362)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
