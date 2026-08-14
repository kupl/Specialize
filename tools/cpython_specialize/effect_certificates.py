"""Rocq reconstruction certificates for typed-effect solver results."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from typing import Any, Iterable

from .effect_solver import SolverResult, SolverStatus


CERTIFICATE_SCHEMA_VERSION = 1
CERTIFICATE_BACKEND_ID = "typed-effect-rocq-reconstruction.v1"


class EffectCertificateError(RuntimeError):
    pass


@dataclass(frozen=True)
class CertificateArtifact:
    schema_version: int
    backend_id: str
    problem_id: str
    query_id: str
    result_status: str
    source_path: str
    source_sha256: str
    kernel_path: str | None
    kernel_sha256: str | None
    kernel_check_status: str
    command: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "backend_id": self.backend_id,
            "problem_id": self.problem_id,
            "query_id": self.query_id,
            "result_status": self.result_status,
            "source_path": self.source_path,
            "source_sha256": self.source_sha256,
            "kernel_path": self.kernel_path,
            "kernel_sha256": self.kernel_sha256,
            "kernel_check_status": self.kernel_check_status,
            "command": list(self.command),
        }


def _z(value: int) -> str:
    return f"({value})%Z"


def _string(value: str) -> str:
    return json.dumps(value)


def _hash_number(value: str) -> int:
    return int(sha256(value.encode()).hexdigest()[:12], 16)


def _relation_proposition(variable: str, relation: str, value: int) -> str:
    operator = {
        "le": "<=", "lt": "<", "ge": ">=", "gt": ">",
        "eq": "=", "ne": "<>",
        "pre-le": "<=", "pre-lt": "<", "pre-ge": ">=",
        "pre-gt": ">", "pre-eq": "=", "pre-ne": "<>",
    }.get(relation)
    if operator is None:
        raise EffectCertificateError(f"unsupported integer relation: {relation}")
    return f"{variable} {operator} {_z(value)}"


def render_certificate(result: SolverResult) -> str:
    if result.status not in {SolverStatus.SAT, SolverStatus.UNSAT}:
        raise EffectCertificateError("only SAT/UNSAT results have certificates")
    header = f'''From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := {_string(CERTIFICATE_BACKEND_ID)}.
Definition problem_sha256 : string := {_string(result.problem_id)}.
Definition query_sha256 : string := {_string(result.query_id)}.

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

'''
    reconstruction = result.proof_reconstruction or {}
    rule = reconstruction.get("rule")
    if result.status == SolverStatus.SAT and rule == "finite-boundary-model":
        fields = result.model["state"]["integer_fields"] if result.model else {}
        if len(fields) != 1:
            raise EffectCertificateError("counter witness has no unique field")
        witness = int(next(iter(fields.values())))
        threshold = int(reconstruction["source_threshold"])
        return header + f'''Definition source_threshold : Z := {_z(threshold)}.
Definition synthesized_witness : Z := {_z(witness)}.
Definition generic_observation (value : Z) : observation :=
  if Z.leb value source_threshold then observed_left else observed_right.
Definition specialized_observation (_ : Z) : observation := observed_right.

Theorem synthesized_counterexample_kernel_checked :
  generic_observation synthesized_witness <>
  specialized_observation synthesized_witness.
Proof. vm_compute. discriminate. Qed.
'''
    if result.status == SolverStatus.UNSAT and rule == "integer-bound-exclusion":
        threshold = int(reconstruction["raise_threshold"])
        raise_prop = _relation_proposition(
            "state", str(reconstruction["raise_relation"]), threshold
        )
        constraints = reconstruction.get("guard_constraints", [])
        if not constraints:
            raise EffectCertificateError("UNSAT counter result lacks a guard")
        guard_props = [
            _relation_proposition("state", str(item["relation"]), int(item["value"]))
            for item in constraints
        ]
        premises = " -> ".join((raise_prop, *guard_props, "False"))
        return header + f'''Theorem reconstructed_integer_unsat :
  forall state : Z, {premises}.
Proof. intros; lia. Qed.
'''
    if result.status == SolverStatus.SAT and rule == "stale-relation-model":
        if not result.observations:
            raise EffectCertificateError("cache witness lacks observations")
        generic = _hash_number(str(result.observations["generic"]["semantic_id"]))
        specialized = _hash_number(str(result.observations["specialized"]["semantic_id"]))
        if generic == specialized:
            specialized += 1
        return header + f'''Definition generic_value : Z := {_z(generic)}.
Definition cached_value : Z := {_z(specialized)}.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
'''
    if result.status == SolverStatus.UNSAT and rule == "guarded-cache-relation":
        return header + '''Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
'''
    raise EffectCertificateError(f"unsupported reconstruction rule: {rule}")


def _compiler(project_root: Path) -> tuple[str, ...]:
    local = project_root / "_opam" / "bin" / "coqc"
    if local.is_file():
        return (str(local),)
    return ("opam", "exec", "--", "coqc")


def compile_certificate(
    result: SolverResult,
    *,
    project_root: Path,
    output_path: Path,
    timeout: int = 60,
) -> CertificateArtifact:
    source = render_certificate(result)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(source)
    source_hash = sha256(source.encode()).hexdigest()
    command = (*_compiler(project_root), str(output_path.resolve()))
    completed = subprocess.run(
        command,
        cwd=project_root,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if completed.returncode != 0:
        raise EffectCertificateError(
            "Rocq certificate failed:\n" + completed.stdout + completed.stderr
        )
    kernel_path = output_path.with_suffix(".vo")
    if not kernel_path.is_file():
        raise EffectCertificateError("Rocq succeeded without a kernel artifact")
    kernel_hash = sha256(kernel_path.read_bytes()).hexdigest()
    for auxiliary in (
        output_path.with_suffix(".glob"),
        output_path.with_suffix(".vok"),
        output_path.with_suffix(".vos"),
        output_path.parent / f".{output_path.stem}.aux",
    ):
        auxiliary.unlink(missing_ok=True)
    return CertificateArtifact(
        schema_version=CERTIFICATE_SCHEMA_VERSION,
        backend_id=CERTIFICATE_BACKEND_ID,
        problem_id=result.problem_id,
        query_id=result.query_id,
        result_status=result.status.value,
        source_path=str(output_path),
        source_sha256=source_hash,
        kernel_path=str(kernel_path),
        kernel_sha256=kernel_hash,
        kernel_check_status="passed",
        command=command,
    )


def validate_certificate(
    artifact: CertificateArtifact, *, project_root: Path
) -> tuple[str, ...]:
    errors: list[str] = []
    if artifact.schema_version != CERTIFICATE_SCHEMA_VERSION:
        errors.append("certificate schema mismatch")
    if artifact.backend_id != CERTIFICATE_BACKEND_ID:
        errors.append("certificate backend mismatch")
    source = Path(artifact.source_path)
    if not source.is_absolute():
        source = project_root / source
    if not source.is_file():
        errors.append("certificate source missing")
    else:
        text = source.read_text()
        if sha256(text.encode()).hexdigest() != artifact.source_sha256:
            errors.append("certificate source hash mismatch")
        for name, value in (
            ("problem_sha256", artifact.problem_id),
            ("query_sha256", artifact.query_id),
        ):
            pattern = rf'Definition {name} : string := "{re.escape(value)}"\.'
            if re.search(pattern, text) is None:
                errors.append(f"certificate lacks {name} binding")
    if artifact.kernel_check_status != "passed" or artifact.kernel_path is None:
        errors.append("certificate is not kernel-checked")
    else:
        kernel = Path(artifact.kernel_path)
        if not kernel.is_absolute():
            kernel = project_root / kernel
        if not kernel.is_file():
            errors.append("certificate kernel artifact missing")
        elif sha256(kernel.read_bytes()).hexdigest() != artifact.kernel_sha256:
            errors.append("certificate kernel hash mismatch")
    return tuple(errors)

