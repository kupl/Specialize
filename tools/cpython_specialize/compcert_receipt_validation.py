"""Validate that a top specialization theorem consumes its C receipts.

Compiling a Clight certificate and a specialization theorem in the same
directory does not make the latter depend on the former.  This module checks
the stronger, rule-local property: every semantic receipt required by the
selected CompCert capability must occur on a declaration path starting at the
public dispatch-refinement theorem.

The policy is capability-shaped, not opcode-shaped.  In particular, generic
code outside the guard-selected branch contributes no required receipt.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Mapping


COMPCERT_RECEIPT_DEPENDENCY_SCHEMA_VERSION = 1


class CompCertReceiptDependencyError(ValueError):
    pass


@dataclass(frozen=True)
class RequiredCompCertReceipt:
    module: str
    theorem: str


@dataclass(frozen=True)
class CompCertReceiptDependencyAudit:
    schema_version: int
    capability: str
    root_theorem: str
    receipt_paths: tuple[tuple[str, str, tuple[str, ...]], ...]
    dependency_sha256: str

    def identity_payload(self) -> dict[str, object]:
        payload = asdict(self)
        del payload["dependency_sha256"]
        return payload

    def expected_dependency_sha256(self) -> str:
        return _digest(self.identity_payload())

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def write_compcert_receipt_dependency_sidecar(
    *,
    output_dir: Path,
    rule_name: str,
    audit: CompCertReceiptDependencyAudit,
    generated_source_path: Path,
    generated_kernel_path: Path,
) -> Path:
    """Content-bind one dependency audit to its checked top artifact."""

    def file_sha256(path: Path) -> str:
        return sha256(path.read_bytes()).hexdigest()

    payload = audit.to_dict()
    payload.update(
        {
            "status": "source-dependency-validated-and-top-kernel-checked",
            "rule": rule_name,
            "generated_source_sha256": file_sha256(
                generated_source_path
            ),
            "generated_kernel_sha256": file_sha256(
                generated_kernel_path
            ),
        }
    )
    path = output_dir / "CompCertReceiptDependency.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return path


def _canonical_json(value: object) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )


def _digest(value: object) -> str:
    return sha256(_canonical_json(value).encode()).hexdigest()


def _field(payload: Mapping[str, object], path: str) -> object | None:
    value: object = payload
    for component in path.split("."):
        if not isinstance(value, Mapping):
            return None
        value = value.get(component)
    return value


def _required(
    payload: Mapping[str, object],
    module_path: str,
    theorem_path: str,
) -> RequiredCompCertReceipt:
    module = _field(payload, module_path)
    theorem = _field(payload, theorem_path)
    if not isinstance(module, str) or not module:
        raise CompCertReceiptDependencyError(
            "CompCert receipt policy lacks certificate module field "
            + module_path
        )
    if not isinstance(theorem, str) or not theorem:
        raise CompCertReceiptDependencyError(
            "CompCert receipt policy lacks theorem field " + theorem_path
        )
    return RequiredCompCertReceipt(module=module, theorem=theorem)


def required_compcert_receipts(
    capability: str,
    evidence_payload: Mapping[str, object],
) -> tuple[RequiredCompCertReceipt, ...]:
    """Return the semantic terminals that the top theorem must consume."""

    main_relation = lambda: _required(
        evidence_payload,
        "rocq_certificate_module",
        "rocq_relational_theorem",
    )

    if capability == "guard-selected-binary-extend-relational-observation":
        receipts = (
            _required(
                evidence_payload,
                "rocq_aggregate_module",
                "rocq_projected_aggregate_theorem",
            ),
        )
    elif capability in {
        "guard-selected-iterator-observation",
        "guard-selected-non-python-call-observation",
        "guard-selected-frame-transfer-observation",
        "guard-selected-call-version-cache-observation",
    }:
        receipts = (
            _required(
                evidence_payload,
                "rocq_certificate_module",
                "rocq_projection_theorem",
            ),
        )
        if capability == "guard-selected-frame-transfer-observation":
            receipts += (
                _required(
                    evidence_payload,
                    "rocq_certificate_module",
                    "rocq_recursion_normalization_theorem",
                ),
            )
        if capability == "guard-selected-call-version-cache-observation":
            receipts += (
                _required(
                    evidence_payload,
                    "rocq_certificate_module",
                    "rocq_reachable_guard_heap_theorem",
                ),
                _required(
                    evidence_payload,
                    "rocq_certificate_module",
                    "rocq_reachable_lifecycle_theorem",
                ),
            )
    elif capability in {
        "guard-selected-call-exact-frame-observation",
        "guard-selected-call-general-frame-observation",
    }:
        receipts = (
            _required(
                evidence_payload,
                "frame_rocq_certificate_module",
                "frame_rocq_projection_theorem",
            ),
            _required(
                evidence_payload,
                "rocq_certificate_module",
                "rocq_reachable_guard_heap_theorem",
            ),
            _required(
                evidence_payload,
                "rocq_certificate_module",
                "rocq_reachable_lifecycle_theorem",
            ),
        )
    elif capability == "guard-selected-call-payload-periodic-observation":
        receipts = (
            main_relation(),
            _required(
                evidence_payload,
                "native_payload_rocq_certificate_module",
                "native_payload_rocq_relational_theorem",
            ),
            _required(
                evidence_payload,
                "native_payload_rocq_certificate_module",
                "native_payload_rocq_residual_relational_theorem",
            ),
        )
    elif capability in {
        "guard-selected-len-call-observation",
        "guard-selected-one-arg-call-observation",
    }:
        receipts = (
            main_relation(),
            _required(
                evidence_payload,
                "rocq_certificate_module",
                "rocq_residual_relational_theorem",
            ),
        )
    elif capability == "guarded-unary-observation":
        receipts = (main_relation(),)
        cleanup_path = (
            "cleanup_normalization_profile.specialized_cleanup_frontier."
            "guard_selected_cleanup_clight_evidence"
        )
        if _field(evidence_payload, cleanup_path) is not None:
            receipts += (
                _required(
                    evidence_payload,
                    cleanup_path + ".rocq_certificate_module",
                    cleanup_path
                    + ".rocq_cleanup_execution_agreement_theorem",
                ),
            )
    elif capability in {
        "binary-arithmetic-observation",
        "guard-selected-opaque-binary-call-observation",
        "guard-selected-indexed-sequence-observation",
        "guard-selected-load-global-observation",
        "guard-selected-load-attr-observation",
        "guard-selected-control-transfer-observation",
        "guard-selected-store-attr-observation",
        "guard-selected-store-subscr-observation",
        "guard-selected-sequence-unpack-observation",
        "guard-selected-normalized-binary-observation",
        "unicode-identical-action",
        "unicode-inplace-observation",
    }:
        receipts = (main_relation(),)
    else:
        raise CompCertReceiptDependencyError(
            "CompCert capability has no top-receipt policy: " + capability
        )

    if len(set(receipts)) != len(receipts):
        raise CompCertReceiptDependencyError(
            "CompCert receipt policy contains duplicate terminals: "
            + capability
        )
    return receipts


def _strip_comments_and_strings(source: str) -> str:
    """Blank Rocq comments and strings while preserving source positions."""

    result = list(source)
    index = 0
    comment_depth = 0
    in_string = False
    while index < len(source):
        if comment_depth:
            if source.startswith("(*", index):
                result[index:index + 2] = "  "
                comment_depth += 1
                index += 2
            elif source.startswith("*)", index):
                result[index:index + 2] = "  "
                comment_depth -= 1
                index += 2
            else:
                if source[index] != "\n":
                    result[index] = " "
                index += 1
            continue
        if in_string:
            if source.startswith('""', index):
                result[index:index + 2] = "  "
                index += 2
            elif source[index] == '"':
                result[index] = " "
                in_string = False
                index += 1
            else:
                if source[index] != "\n":
                    result[index] = " "
                index += 1
            continue
        if source.startswith("(*", index):
            result[index:index + 2] = "  "
            comment_depth = 1
            index += 2
        elif source[index] == '"':
            result[index] = " "
            in_string = True
            index += 1
        else:
            index += 1
    if comment_depth:
        raise CompCertReceiptDependencyError(
            "generated Rocq source contains an unterminated comment"
        )
    if in_string:
        raise CompCertReceiptDependencyError(
            "generated Rocq source contains an unterminated string"
        )
    return "".join(result)


_DECLARATION = re.compile(
    r"(?m)^\s*(?:Local\s+)?(?:Program\s+)?"
    r"(?:Definition|Fixpoint|CoFixpoint|Theorem|Lemma|Corollary|"
    r"Proposition|Fact|Remark)\s+([A-Za-z_][A-Za-z0-9_']*)\b"
)


def _word(name: str) -> re.Pattern[str]:
    return re.compile(
        r"(?<![A-Za-z0-9_'])" + re.escape(name) + r"(?![A-Za-z0-9_'])"
    )


def _main_declarations(source: str) -> tuple[str, dict[str, str]]:
    stripped = _strip_comments_and_strings(source)
    module_match = re.search(r"\bModule\s+(\w*Extracted)\s*\.", stripped)
    if module_match is None:
        raise CompCertReceiptDependencyError(
            "generated CompCert proof lacks a main Extracted module"
        )
    module_name = module_match.group(1)
    module_end = stripped.find(
        "End " + module_name + ".", module_match.end()
    )
    if module_end < 0:
        raise CompCertReceiptDependencyError(
            "generated CompCert proof does not close module " + module_name
        )
    body = stripped[module_match.end():module_end]
    matches = list(_DECLARATION.finditer(body))
    declarations: dict[str, str] = {}
    for index, match in enumerate(matches):
        name = match.group(1)
        if name in declarations:
            raise CompCertReceiptDependencyError(
                "ambiguous duplicate declaration on receipt path: " + name
            )
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        declarations[name] = body[match.start():end]
    return module_name, declarations


def _clight_generated_imports(source: str) -> frozenset[str]:
    stripped = _strip_comments_and_strings(source)
    imports: set[str] = set()
    for match in re.finditer(
        r"From\s+ClightGenerated\s+Require\s+(?:Import|Export)\s+"
        r"(.*?)\.",
        stripped,
        re.DOTALL,
    ):
        imports.update(
            re.findall(r"[A-Za-z_][A-Za-z0-9_']*", match.group(1))
        )
    return frozenset(imports)


def validate_compcert_receipt_dependencies(
    *,
    capability: str,
    evidence_payload: Mapping[str, object],
    generated_source: str,
) -> CompCertReceiptDependencyAudit:
    receipts = required_compcert_receipts(capability, evidence_payload)
    imported_modules = _clight_generated_imports(generated_source)
    _, declarations = _main_declarations(generated_source)
    root = (
        "extracted_dispatch_matches_generic"
        if "extracted_dispatch_matches_generic" in declarations
        else "extracted_conditional_contextual_refinement"
    )
    if root not in declarations:
        raise CompCertReceiptDependencyError(
            "generated CompCert proof lacks a public dispatch refinement"
        )

    dependencies: dict[str, tuple[str, ...]] = {}
    for name, body in declarations.items():
        dependencies[name] = tuple(
            candidate
            for candidate in declarations
            if candidate != name and _word(candidate).search(body)
        )

    paths: dict[str, tuple[str, ...]] = {root: (root,)}
    queue = [root]
    while queue:
        current = queue.pop(0)
        for dependency in dependencies[current]:
            if dependency not in paths:
                paths[dependency] = paths[current] + (dependency,)
                queue.append(dependency)

    receipt_paths: list[tuple[str, str, tuple[str, ...]]] = []
    for receipt in receipts:
        module = receipt.module.rpartition(".")[-1]
        if module not in imported_modules:
            raise CompCertReceiptDependencyError(
                "required CompCert certificate module is not imported: "
                + module
            )
        if receipt.theorem in declarations:
            raise CompCertReceiptDependencyError(
                "required external receipt is shadowed by a local declaration: "
                + receipt.theorem
            )
        terminal = _word(receipt.theorem)
        qualified = re.compile(
            _word(module).pattern + r"\s*\.\s*" + terminal.pattern
        )
        unqualified = re.compile(
            r"(?<![A-Za-z0-9_'.])"
            + re.escape(receipt.theorem)
            + r"(?![A-Za-z0-9_'])"
        )
        reached = next(
            (
                name
                for name in paths
                if qualified.search(declarations[name])
                or unqualified.search(declarations[name])
            ),
            None,
        )
        if reached is None:
            raise CompCertReceiptDependencyError(
                "top specialization theorem does not consume required "
                f"CompCert receipt {module}.{receipt.theorem}"
            )
        receipt_paths.append((module, receipt.theorem, paths[reached]))

    identity = {
        "schema_version": COMPCERT_RECEIPT_DEPENDENCY_SCHEMA_VERSION,
        "capability": capability,
        "root_theorem": root,
        "receipt_paths": receipt_paths,
    }
    audit = CompCertReceiptDependencyAudit(
        schema_version=COMPCERT_RECEIPT_DEPENDENCY_SCHEMA_VERSION,
        capability=capability,
        root_theorem=root,
        receipt_paths=tuple(receipt_paths),
        dependency_sha256=_digest(identity),
    )
    if audit.dependency_sha256 != audit.expected_dependency_sha256():
        raise AssertionError("CompCert receipt dependency digest mismatch")
    return audit
