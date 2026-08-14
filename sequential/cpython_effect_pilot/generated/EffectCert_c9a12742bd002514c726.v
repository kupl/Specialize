From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "4327609eacb6172196977b2eb6490effeb105a1c13ac258136784b6f1d440efd".
Definition query_sha256 : string := "c9a12742bd002514c726eb4c8cd47910e9fdd7c35de1b31b27c1a3b6991de7ed".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (269024732442223)%Z.
Definition cached_value : Z := (35756335831)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
