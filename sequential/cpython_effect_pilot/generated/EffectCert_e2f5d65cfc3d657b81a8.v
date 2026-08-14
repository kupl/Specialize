From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "1ffdca608cbef8418ff8e5e82ca6461092b6ce54303316d00c33cc252d85e166".
Definition query_sha256 : string := "e2f5d65cfc3d657b81a8ccdbcd53c0607e8bce61e3ce733917869c20f9e181d6".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (111472878095393)%Z.
Definition cached_value : Z := (95876276599064)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
