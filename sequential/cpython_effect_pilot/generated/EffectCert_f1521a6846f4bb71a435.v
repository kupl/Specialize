From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "1ffdca608cbef8418ff8e5e82ca6461092b6ce54303316d00c33cc252d85e166".
Definition query_sha256 : string := "f1521a6846f4bb71a4353b61decb2af248f8a3f1abbe82bcb878564ba6f66360".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (262650536284338)%Z.
Definition cached_value : Z := (64241075885736)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
