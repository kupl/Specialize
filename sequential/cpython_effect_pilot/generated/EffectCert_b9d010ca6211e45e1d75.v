From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "8dc9694321ef8ca43e7b058bb68bba2df6e72c47a02eec1eba51b8e9c6d27984".
Definition query_sha256 : string := "b9d010ca6211e45e1d755a98f2efd81d827bc8e71ceebe3d6afed4ec5baff69c".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (110540740997432)%Z.
Definition cached_value : Z := (15943338253984)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
