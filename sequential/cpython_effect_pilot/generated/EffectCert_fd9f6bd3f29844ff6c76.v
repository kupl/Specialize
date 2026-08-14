From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "c002c9d2bd10b88ab0f288697cd1788c0ced5ad0eb27a541605efc9544e4a171".
Definition query_sha256 : string := "fd9f6bd3f29844ff6c763bdba861cba8a0e3c450e99cbce76c3a8a36eb967c36".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (214448295085903)%Z.
Definition cached_value : Z := (159881863098086)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
