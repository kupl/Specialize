From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "b5e529c7cfd453d03a1b3844a29e191ea52f064484c4d913c7b68475fbf39073".
Definition query_sha256 : string := "9f541d66672ac488a0ad996eb863fbeebe00b9324bc93724b76e2c85b3d4bceb".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (272191231336540)%Z.
Definition cached_value : Z := (138467296980033)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
