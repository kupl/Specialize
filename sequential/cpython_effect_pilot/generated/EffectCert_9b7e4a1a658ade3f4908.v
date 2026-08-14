From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "6afa0cf5d45360667bc2a4bb35c46e305357925369453a117606db4b2b41fd95".
Definition query_sha256 : string := "9b7e4a1a658ade3f4908159539d6648c4f3e0d683835b63f76ff2212df1ffdb3".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (242215040198830)%Z.
Definition cached_value : Z := (85500980378533)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
