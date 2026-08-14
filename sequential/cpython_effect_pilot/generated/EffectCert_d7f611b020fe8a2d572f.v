From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "ca1a0d1539f31d0a76fbbbf6de7d75209ba423a885e9534fb490dca25a645a44".
Definition query_sha256 : string := "d7f611b020fe8a2d572fe8bdd1f1e362b67da812721036f9b1c73fc29919e0bd".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_integer_unsat :
  forall state : Z, state <= (0)%Z -> state > (1)%Z -> False.
Proof. intros; lia. Qed.
