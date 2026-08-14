From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "6afa0cf5d45360667bc2a4bb35c46e305357925369453a117606db4b2b41fd95".
Definition query_sha256 : string := "58234c520db600a3800a61766fae50fdb147bc68f6a13fbd756830b329e2ecbc".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (155458523501)%Z.
Definition cached_value : Z := (28194582551766)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
