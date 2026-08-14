From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "fbaba955aed2aec0a419f532d037009234bcffc74d428b2311c0aa1079055c28".
Definition query_sha256 : string := "f9c3972855e005931714f21d17330e6c7420c7b4fe60c044d0a890dfdeb05daf".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_integer_unsat :
  forall state : Z, state <= (0)%Z -> state > (1)%Z -> False.
Proof. intros; lia. Qed.
