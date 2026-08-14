From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "2325bf6c9c25f9bc5fdd37ca21729519630ba1343a7cf4bf786b0100ba1d9857".
Definition query_sha256 : string := "a24bba7119a36dfddc312d848dc1a1eea011783b86739a549b5e10575ca9b059".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (236393225059255)%Z.
Definition cached_value : Z := (165527589769429)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
