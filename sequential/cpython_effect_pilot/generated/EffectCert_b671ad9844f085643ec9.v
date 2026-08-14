From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "2325bf6c9c25f9bc5fdd37ca21729519630ba1343a7cf4bf786b0100ba1d9857".
Definition query_sha256 : string := "b671ad9844f085643ec948563d78481c186a91ffc29aa4421abf117d4ef7f8ab".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
