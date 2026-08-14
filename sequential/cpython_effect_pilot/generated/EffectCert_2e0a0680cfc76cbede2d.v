From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "60e601bc75dd97e78a63776d86ea5fba336d845caf7ae2b88f7ecb204451504d".
Definition query_sha256 : string := "2e0a0680cfc76cbede2d2d7a1684913b156c542d42cd4ba07858687d2222ae0f".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (20000561222294)%Z.
Definition cached_value : Z := (130062235319109)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
