From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "8e830e0116dd2ed658746b1347de31dc0b57abee0c1c5721d0a97e968bd74762".
Definition query_sha256 : string := "805db949091b79f8def5d49fc4d5b9c23ba9c123dad48c18f2c356358de4e2fe".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (279395579705448)%Z.
Definition cached_value : Z := (90429801363755)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
