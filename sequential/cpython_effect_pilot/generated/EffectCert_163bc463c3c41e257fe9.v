From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "bab997f0665ae691c15b7481c2581be523cfb433bc4dce8db34f30d29f77321c".
Definition query_sha256 : string := "163bc463c3c41e257fe9794f91e51b8fb5740d26b2089d438ebf685bf25c567c".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (270313475034025)%Z.
Definition cached_value : Z := (36861792294075)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
