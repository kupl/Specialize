From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "6afa0cf5d45360667bc2a4bb35c46e305357925369453a117606db4b2b41fd95".
Definition query_sha256 : string := "5079523c103b3db3add1cadb5f14eab29c2e7d3b4cbf595d54af1557afbc8044".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (26413149348309)%Z.
Definition cached_value : Z := (247837316355156)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
