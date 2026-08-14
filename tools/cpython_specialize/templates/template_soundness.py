"""Fail-closed inventory for reusable specialization soundness theorems.

The structural matcher decides *which* template applies.  This module records
the independently checked theorem that justifies turning a generated
``ProofObligations`` certificate into a refinement result.  A template match
without an inventory entry, or generated Rocq that does not instantiate the
recorded certificate/theorem, is never eligible for ``proved``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import re
from typing import Mapping

from .manifest import canonical_json, sha256_file, sha256_text
from .registry import registered_templates
from .schema import ProofClaimKind


TEMPLATE_SOUNDNESS_SCHEMA_VERSION = 2


class TemplateSoundnessError(ValueError):
    pass


class SoundnessKind(str, Enum):
    GENERIC_OBLIGATION_LIFTING = "generic-obligation-lifting"
    STRUCTURAL_PARAMETERIZED = "structural-parameterized"
    GENERATED_REFUTATION = "generated-refutation"


@dataclass(frozen=True)
class TheoremVariant:
    theorem_source: str
    theorem_name: str
    generated_markers: tuple[str, ...]
    dependency_kernel_artifact: str

    def source_sha256(self, project_root: Path) -> str | None:
        path = project_root / self.theorem_source
        return sha256_file(path) if path.is_file() else None


@dataclass(frozen=True)
class TemplateSoundness:
    schema_version: int
    template_id: str
    claim_kind: ProofClaimKind
    soundness_kind: SoundnessKind
    theorem_source: str | None
    theorem_name: str | None
    certificate_kind: str
    generated_markers: tuple[str, ...]
    dependency_kernel_artifact: str | None
    theorem_variants: tuple[TheoremVariant, ...] = ()

    def source_sha256(self, project_root: Path) -> str | None:
        if self.theorem_source is None:
            return None
        path = project_root / self.theorem_source
        return sha256_file(path) if path.is_file() else None


_GENERIC_SOURCE = "sequential/cpython_common/Specialization.v"
_GENERIC_THEOREM = "CPythonSpecialization.conditional_contextual_refinement"
_GENERIC_KERNEL = "sequential/cpython_common/Specialization.vo"


def _entry_for(template_id: str, claim_kind: ProofClaimKind) -> TemplateSoundness:
    if claim_kind is ProofClaimKind.REFINEMENT_REFUTATION:
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.GENERATED_REFUTATION,
            theorem_source=None,
            theorem_name=None,
            certificate_kind="FailureWitnessBinding",
            generated_markers=("Theorem extracted_failure_region",),
            dependency_kernel_artifact=None,
        )
    if template_id == "pure.exact-compact-int-binary.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_common/PureBinaryTemplate.v",
            theorem_name=(
                "CompactIntBinaryTemplate.conditional_contextual_refinement"
            ),
            certificate_kind="CompactIntBinaryTemplate.Instance",
            generated_markers=(
                "CompactIntBinaryTemplate.Instance",
                "CompactIntBinaryTemplate.guarded_refinement",
                "CompactIntBinaryTemplate.proof_obligations",
                "CompactIntBinaryTemplate.conditional_contextual_refinement",
                "CompactIntBinaryTemplate.dispatch_matches_generic",
            ),
            dependency_kernel_artifact=(
                "sequential/cpython_common/PureBinaryTemplate.vo"
            ),
        )
    if template_id == "pure.exact-int-consuming-binary.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_common/PureBinaryTemplate.v",
            theorem_name=(
                "ExactIntBinaryTemplate.conditional_contextual_refinement"
            ),
            certificate_kind="ExactIntBinaryTemplate.Instance",
            generated_markers=(
                "ExactIntBinaryTemplate.Instance",
                "ExactIntBinaryTemplate.guarded_refinement",
                "ExactIntBinaryTemplate.proof_obligations",
                "ExactIntBinaryTemplate.conditional_contextual_refinement",
                "ExactIntBinaryTemplate.dispatch_matches_generic",
            ),
            dependency_kernel_artifact=(
                "sequential/cpython_common/PureBinaryTemplate.vo"
            ),
        )
    if template_id in {
        "pure.exact-float-binary.v1",
        "pure.exact-float-consuming-binary.v1",
    }:
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_common/FloatBinaryTemplate.v",
            theorem_name=(
                "ExactFloatBinaryTemplate.conditional_contextual_refinement"
            ),
            certificate_kind="ExactFloatBinaryTemplate.Instance",
            generated_markers=(
                "ExactFloatBinaryTemplate.Instance",
                "ExactFloatBinaryTemplate.guarded_refinement",
                "ExactFloatBinaryTemplate.proof_obligations",
                "ExactFloatBinaryTemplate.conditional_contextual_refinement",
                "ExactFloatBinaryTemplate.dispatch_matches_generic",
            ),
            dependency_kernel_artifact=(
                "sequential/cpython_common/FloatBinaryTemplate.vo"
            ),
        )
    if template_id in {
        "comparison.exact-value.v1",
        "comparison.exact-value-consuming.v1",
    }:
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_compare_op/CompareOp.v",
            theorem_name="CPythonCompareOp.dispatch_matches_generic",
            certificate_kind="CPythonCompareOp.CertifiedInput",
            generated_markers=(
                "compare_guard_sufficient",
                "compare_refinement",
                "compare_deopt_preservation",
                "dispatch_matches_generic",
            ),
            dependency_kernel_artifact="sequential/cpython_compare_op/CompareOp.vo",
        )
    if template_id == "truthiness.exact-value.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_to_bool/ToBool.v",
            theorem_name="CPythonToBool.dispatch_with_stack_matches_generic",
            certificate_kind=(
                "CPythonToBool.truth_kind+truth_stack_protocol"
            ),
            generated_markers=(
                "Definition extracted_kind : truth_kind",
                "Definition extracted_stack_protocol : truth_stack_protocol",
                "Theorem extracted_stack_protocol_sound",
                "Definition extracted_dispatch (s : State) : Outcome :=\n"
                "    dispatch_with_stack extracted_stack_protocol extracted_kind s",
                "Proof. apply dispatch_with_stack_matches_generic. Qed.",
            ),
            dependency_kernel_artifact="sequential/cpython_to_bool/ToBool.vo",
        )
    if template_id == "subscript.direct.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_subscr/Subscript.v",
            theorem_name="CPythonSubscript.dispatch_matches_generic",
            certificate_kind="CPythonSubscript.subscript_kind",
            generated_markers=(
                "Definition extracted_kind : subscript_kind",
                "Definition extracted_dispatch (s : State) : Outcome :=\n"
                "    dispatch extracted_kind s",
                "exact (dispatch_matches_generic extracted_kind s)",
            ),
            dependency_kernel_artifact="sequential/cpython_subscr/Subscript.vo",
        )
    if template_id == "load-super-attr.compiler-certified-context.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_load_super_attr/LoadSuperAttr.v",
            theorem_name="CPythonLoadSuperAttr.dispatch_matches_generic",
            certificate_kind=(
                "LoadSuperAttrConstructionExtracted.InstalledInput"
            ),
            generated_markers=(
                "Definition extracted_kind : SuperAttrKind",
                "dispatch extracted_kind (extracted_state input)",
                "apply dispatch_matches_generic",
                "apply source_installation_sound",
            ),
            dependency_kernel_artifact=(
                "sequential/cpython_load_super_attr/LoadSuperAttr.vo"
            ),
        )
    if template_id == "iterator.get-iter-ordered-marker.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_get_iter/GetIter.v",
            theorem_name=(
                "CPythonGetIter.dispatch_get_iter_matches_generic"
            ),
            certificate_kind="GetIterConstructionExtracted.InstalledInput",
            generated_markers=(
                "Definition extracted_kind : GetIterKind",
                "dispatch_get_iter extracted_kind (extracted_state input)",
                "apply dispatch_get_iter_matches_generic",
                "apply source_installation_sound",
            ),
            dependency_kernel_artifact="sequential/cpython_get_iter/GetIter.vo",
        )
    family_dispatch = {
        "iterator.for-iter-tagged-dispatch.v1": (
            "sequential/cpython_for_iter/ForIter.v",
            "CPythonForIter.dispatch_for_iter_matches_generic",
            "ForIterConstructionExtracted.InstalledInput",
            "dispatch_for_iter extracted_kind (extracted_state input)",
            "apply dispatch_for_iter_matches_generic",
            "apply source_installation_sound",
            "sequential/cpython_for_iter/ForIter.vo",
        ),
        "send.ordered-dispatch.v1": (
            "sequential/cpython_send/Send.v",
            "CPythonSend.dispatch_send_matches_generic",
            "SendConstructionExtracted.InstalledInput",
            "dispatch_send extracted_kind (extracted_state input)",
            "apply dispatch_send_matches_generic",
            "apply source_installation_sound",
            "sequential/cpython_send/Send.vo",
        ),
        "mutation.store-subscr-direct.v1": (
            "sequential/cpython_store_subscr/StoreSubscr.v",
            "CPythonStoreSubscr.dispatch_store_subscr_matches_generic",
            "StoreSubscrConstructionExtracted.InstalledInput",
            "dispatch_store_subscr extracted_kind (extracted_state input)",
            "apply dispatch_store_subscr_matches_generic",
            "apply source_installation_sound",
            "sequential/cpython_store_subscr/StoreSubscr.vo",
        ),
        "membership.exact-container-direct.v1": (
            "sequential/cpython_contains_op/ContainsOp.v",
            "CPythonContainsOp.dispatch_contains_matches_generic",
            "ContainsOpConstructionExtracted.InstalledInput",
            "dispatch_contains extracted_kind (extracted_state input)",
            "Definition extracted_kind : ContainsKind",
            "apply dispatch_contains_matches_generic",
            "sequential/cpython_contains_op/ContainsOp.vo",
        ),
        "binary.unicode-add-exact.v1": (
            "sequential/cpython_unicode_add/UnicodeAdd.v",
            "CPythonUnicodeAdd.dispatch_unicode_add_matches_generic",
            "UnicodeAddConstructionExtracted.InstalledInput",
            "dispatch_unicode_add extracted_kind (extracted_state input)",
            "apply dispatch_unicode_add_matches_generic",
            "exact (installed_precondition extracted_kind input)",
            "sequential/cpython_unicode_add/UnicodeAdd.vo",
        ),
        "load-global.ordered-cache-lookup.v1": (
            "sequential/cpython_load_global/LoadGlobal.v",
            "CPythonLoadGlobal.dispatch_load_global_matches_generic",
            "LoadGlobalConstructionExtracted.InstalledInput",
            "dispatch_load_global extracted_kind",
            "apply dispatch_load_global_matches_generic",
            "apply source_installation_sound",
            "sequential/cpython_load_global/LoadGlobal.vo",
        ),
    }
    if template_id in family_dispatch:
        (
            theorem_source,
            theorem_name,
            certificate_kind,
            dispatch_marker,
            theorem_marker,
            certificate_marker,
            kernel_artifact,
        ) = family_dispatch[template_id]
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=theorem_source,
            theorem_name=theorem_name,
            certificate_kind=certificate_kind,
            generated_markers=(
                dispatch_marker,
                theorem_marker,
                certificate_marker,
            ),
            dependency_kernel_artifact=kernel_artifact,
        )
    if template_id in {
        "control-flow.backward-transfer.v1",
        "control-flow.resume-maintenance.v1",
    }:
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_control_flow/ControlFlow.v",
            theorem_name="CPythonControlFlow.dispatch_control_matches_generic",
            certificate_kind="ControlFlowConstructionExtracted.InstalledInput",
            generated_markers=(
                "dispatch_control ",
                "(extracted_jit input) (extracted_state input)",
                "apply dispatch_control_matches_generic",
                "apply source_installation_sound",
            ),
            dependency_kernel_artifact=(
                "sequential/cpython_control_flow/ControlFlow.vo"
            ),
        )
    single_family_dispatch = {
        "load-attr.method-descriptor-cache.v1": (
            "sequential/cpython_load_attr/LoadAttrMethod.v",
            "CPythonLoadAttrMethod.dispatch_matches_generic",
            "LoadAttrMethodConstructionExtracted.InstalledInput",
            ("dispatch (extracted_cache input) (extracted_state input)",
             "apply dispatch_matches_generic", "apply installed_cache_sound"),
            "sequential/cpython_load_attr/LoadAttrMethod.vo",
        ),
        "load-attr.class-descriptor-cache.v1": (
            "sequential/cpython_load_attr/LoadAttrClass.v",
            "CPythonLoadAttrClass.dispatch_matches_generic",
            "LoadAttrClassConstructionExtracted.InstalledInput",
            ("dispatch (extracted_cache input) (extracted_state input)",
             "apply dispatch_matches_generic", "apply installed_cache_sound"),
            "sequential/cpython_load_attr/LoadAttrClass.vo",
        ),
        "load-attr.callable-frame-entry.v1": (
            "sequential/cpython_load_attr_callable/LoadAttrCallable.v",
            "CPythonLoadAttrCallable.dispatch_matches_generic",
            "LoadAttrCallableConstructionExtracted.CallableConstruction",
            ("change (dispatch extracted_kind", "apply dispatch_matches_generic",
             "apply source_installed_cache_sound"),
            "sequential/cpython_load_attr_callable/LoadAttrCallable.vo",
        ),
        "subscript.python-getitem-frame.v1": (
            "sequential/cpython_subscr/SubscriptGetitem.v",
            "CPythonSubscriptGetitem.dispatch_getitem_matches_generic",
            "SubscriptGetitemConstructionExtracted.InstalledInput",
            ("dispatch_getitem (extracted_state input)",
             "apply dispatch_getitem_matches_generic",
             "apply source_runtime_cache_sound"),
            "sequential/cpython_subscr/SubscriptGetitem.vo",
        ),
        "truthiness.type-version-always-true.v1": (
            "sequential/cpython_to_bool/ToBool.v",
            "CPythonToBool.dispatch_always_true_matches_generic",
            "ToBoolAlwaysTrueConstructionExtracted.InstalledInput",
            ("dispatch_always_true (extracted_cache input)",
             "apply dispatch_always_true_matches_generic",
             "apply extracted_cache_sound"),
            "sequential/cpython_to_bool/ToBool.vo",
        ),
        "call.exact-builtin-class-one-arg.v1": (
            "sequential/cpython_call/CallOneArg.v",
            "CPythonCallOneArg.dispatch_one_arg_matches_generic",
            "CallOneArgBuiltinClassConstructionExtracted.OneArgInstalledInput",
            ("dispatch_one_arg extracted_kind (extracted_state input)",
             "apply dispatch_one_arg_matches_generic",
             "apply source_one_arg_runtime_sound"),
            "sequential/cpython_call/CallOneArg.vo",
        ),
        "call.exact-cfunction-fastcall.v1": (
            "sequential/cpython_call/CallBuiltinFast.v",
            "CPythonCallBuiltinFast.dispatch_builtin_matches_generic",
            "CallBuiltinFastConstructionExtracted.BuiltinInstalledInput",
            ("dispatch_builtin extracted_kind (extracted_state input)",
             "apply dispatch_builtin_matches_generic",
             "apply source_builtin_runtime_sound"),
            "sequential/cpython_call/CallBuiltinFast.vo",
        ),
        "call.exact-method-descriptor.v1": (
            "sequential/cpython_call/CallMethodDescriptor.v",
            "CPythonCallMethodDescriptor.dispatch_method_descriptor_matches_generic",
            "CallMethodDescriptorConstructionExtracted.MethodDescriptorInstalledInput",
            ("dispatch_method_descriptor extracted_kind",
             "apply dispatch_method_descriptor_matches_generic",
             "apply source_method_descriptor_runtime_sound"),
            "sequential/cpython_call/CallMethodDescriptor.vo",
        ),
        "call.fixed-purpose-native-one-arg.v1": (
            "sequential/cpython_call/CallFixedPurpose.v",
            "CPythonCallFixedPurpose.dispatch_fixed_matches_generic",
            "CallFixedPurposeOneArgConstructionExtracted.FixedPurposeInstalledInput",
            ("dispatch_fixed extracted_kind (extracted_state input)",
             "apply dispatch_fixed_matches_generic",
             "apply source_fixed_runtime_sound"),
            "sequential/cpython_call/CallFixedPurpose.vo",
        ),
        "call.fixed-purpose-observable-completion.v1": (
            "sequential/cpython_call/CallPurpose.v",
            "CPythonCallPurpose.dispatch_purpose_matches_generic",
            "CallPurposeConstructionExtracted.InstalledInput",
            ("dispatch_purpose ", "apply dispatch_purpose_matches_generic",
             "apply source_contract_explicit"),
            "sequential/cpython_call/CallPurpose.vo",
        ),
        "call.non-python-general-vectorcall.v1": (
            "sequential/cpython_call/CallNonPyGeneral.v",
            "CPythonCallNonPyGeneral.dispatch_call_non_py_general_matches_generic",
            "CallNonPythonGeneralConstructionExtracted.NonPyInstalledInput",
            ("dispatch_call_non_py_general (extracted_state input)",
             "apply dispatch_call_non_py_general_matches_generic",
             "apply source_non_py_runtime_sound"),
            "sequential/cpython_call/CallNonPyGeneral.vo",
        ),
        "call.extended-non-python-direct.v1": (
            "sequential/cpython_call/CallEx.v",
            "CPythonCallEx.dispatch_call_ex_non_py_matches_generic",
            "CallExConstructionExtracted.NonPyInstalledInput",
            ("dispatch_call_ex_non_py (extracted_state input)",
             "apply dispatch_call_ex_non_py_matches_generic",
             "apply non_py_installed_external_contract"),
            "sequential/cpython_call/CallEx.vo",
        ),
        "call.extended-python-frame-entry.v1": (
            "sequential/cpython_call/CallEx.v",
            "CPythonCallEx.dispatch_call_ex_py_guarded_matches_generic",
            "CallExConstructionExtracted.PyInstalledInput",
            ("dispatch_call_ex_py_guarded (extracted_state input)",
             "apply dispatch_call_ex_py_guarded_matches_generic",
             "apply py_installed_frame_contract"),
            "sequential/cpython_call/CallEx.vo",
        ),
        "call.keyword-non-python-vectorcall.v1": (
            "sequential/cpython_call/CallKw.v",
            "CPythonCallKw.dispatch_call_kw_non_py_matches_generic",
            "CallKwNonPythonConstructionExtracted.NonPyInstalledInput",
            ("dispatch_call_kw_non_py (extracted_state input)",
             "apply dispatch_call_kw_non_py_matches_generic",
             "apply non_py_installed_vectorcall_contract"),
            "sequential/cpython_call/CallKw.vo",
        ),
        "sequence.unpack-exact-tuple.v1": (
            "sequential/cpython_unpack_tuple/UnpackSequenceTuple.v",
            "CPythonUnpackTuple.dispatch_unpack_tuple_matches_generic",
            "CPythonUnpackTuple.State",
            ("dispatch_unpack_tuple oparg s",
             "apply dispatch_unpack_tuple_matches_generic"),
            "sequential/cpython_unpack_tuple/UnpackSequenceTuple.vo",
        ),
        "sequence.unpack-exact-list.v1": (
            "sequential/cpython_unpack_tuple/UnpackSequenceTuple.v",
            "CPythonUnpackTuple.dispatch_unpack_list_matches_generic",
            "UnpackInstallationExtracted.ListInstalledInput",
            ("dispatch_unpack_list oparg s",
             "apply dispatch_unpack_list_matches_generic"),
            "sequential/cpython_unpack_tuple/UnpackSequenceTuple.vo",
        ),
        "sequence.unpack-exact-two-tuple.v1": (
            "sequential/cpython_unpack_tuple/UnpackSequenceTuple.v",
            "CPythonUnpackTuple.dispatch_unpack_two_tuple_matches_generic",
            "UnpackInstallationExtracted.TwoTupleInstalledInput",
            ("dispatch_unpack_two_tuple s",
             "apply dispatch_unpack_two_tuple_matches_generic"),
            "sequential/cpython_unpack_tuple/UnpackSequenceTuple.vo",
        ),
        "binary.descriptor-table-dispatch.v1": (
            "sequential/cpython_binary_extend/BinaryOpExtend.v",
            "CPythonBinaryOpExtend.dispatch_extend_matches_generic",
            "BinaryOpExtendConstructionExtracted.InstalledInput",
            ("dispatch_extend (extracted_state input)",
             "apply dispatch_extend_matches_generic",
             "apply installed_action_contract"),
            "sequential/cpython_binary_extend/BinaryOpExtend.vo",
        ),
    }
    if template_id in single_family_dispatch:
        source, theorem, certificate, markers, kernel = (
            single_family_dispatch[template_id]
        )
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=source,
            theorem_name=theorem,
            certificate_kind=certificate,
            generated_markers=markers,
            dependency_kernel_artifact=kernel,
        )
    variant_dispatches: dict[str, tuple[str, tuple[TheoremVariant, ...]]] = {
        "call.cached-init-frame-entry.v1": (
            "CallAllocInitConstructionExtracted.InstalledInput",
            (
                TheoremVariant(
                    "sequential/cpython_call/CallAllocInit.v",
                    "CPythonCallAllocInit.dispatch_alloc_init_matches_generic",
                    ("dispatch_alloc_init (extracted_state input)",
                     "apply dispatch_alloc_init_matches_generic",
                     "apply installed_init_cache_contract"),
                    "sequential/cpython_call/CallAllocInit.vo",
                ),
                TheoremVariant(
                    "sequential/cpython_call/CallAllocInit.v",
                    (
                        "CPythonCallAllocInit."
                        "dispatch_alloc_init_consuming_matches_generic"
                    ),
                    ("dispatch_alloc_init_consuming (extracted_state input)",
                     "apply dispatch_alloc_init_consuming_matches_generic",
                     "apply installed_init_cache_contract"),
                    "sequential/cpython_call/CallAllocInit.vo",
                ),
            ),
        ),
        "call.python-function-frame-entry.v1": (
            "CallPythonFrameConstructionExtracted.InstalledInput",
            tuple(
                TheoremVariant(
                    theorem_source="sequential/cpython_call/CallPyExactArgs.v",
                    theorem_name=f"CPythonCallPyExactArgs.{theorem}",
                    generated_markers=(
                        f"{dispatch} (extracted_state input)",
                        f"apply {theorem}",
                        "apply source_runtime_call_sound",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_call/CallPyExactArgs.vo"
                    ),
                )
                for dispatch, theorem in (
                    (
                        "dispatch_call_py_exact_args",
                        "dispatch_call_py_exact_args_matches_generic",
                    ),
                    (
                        "dispatch_call_bound_method_exact_args",
                        "dispatch_call_bound_method_exact_args_matches_generic",
                    ),
                    (
                        "dispatch_call_py_general",
                        "dispatch_call_py_general_matches_generic",
                    ),
                    (
                        "dispatch_call_bound_method_general",
                        "dispatch_call_bound_method_general_matches_generic",
                    ),
                )
            ),
        ),
        "call.keyword-python-frame-entry.v1": (
            "source-certified CALL_KW Python-frame installed input",
            (
                TheoremVariant(
                    "sequential/cpython_call/CallKw.v",
                    "CPythonCallKw.dispatch_call_kw_py_matches_generic",
                    ("dispatch_call_kw_py (extracted_state input)",
                     "apply dispatch_call_kw_py_matches_generic",
                     "apply py_installed_cache_sound"),
                    "sequential/cpython_call/CallKw.vo",
                ),
                TheoremVariant(
                    "sequential/cpython_call/CallKw.v",
                    (
                        "CPythonCallKw."
                        "dispatch_call_kw_bound_method_guarded_matches_generic"
                    ),
                    ("dispatch_call_kw_bound_method_guarded "
                     "(extracted_state input)",
                     "apply dispatch_call_kw_bound_method_guarded_matches_generic",
                     "apply bound_py_installed_cache_sound"),
                    "sequential/cpython_call/CallKw.vo",
                ),
            ),
        ),
        "load-attr.versioned-direct-cache.v1": (
            "source-certified family cache input",
            (
                TheoremVariant(
                    "sequential/cpython_load_attr/LoadAttrInstanceValue.v",
                    "CPythonLoadAttr.dispatch_matches_generic",
                    ("Definition extracted_dispatch (cache : Cache)",
                     "change (dispatch cache s", "apply dispatch_matches_generic"),
                    "sequential/cpython_load_attr/LoadAttrInstanceValue.vo",
                ),
                TheoremVariant(
                    "sequential/cpython_load_attr/LoadAttrSlot.v",
                    "CPythonLoadAttrSlot.dispatch_matches_generic",
                    ("Definition extracted_dispatch (input : InstalledInput)",
                     "dispatch (extracted_cache input)",
                     "apply installed_cache_sound"),
                    "sequential/cpython_load_attr/LoadAttrSlot.vo",
                ),
                TheoremVariant(
                    "sequential/cpython_load_attr/LoadAttrWithHint.v",
                    "CPythonLoadAttrWithHint.dispatch_matches_generic",
                    ("Definition extracted_dispatch (input : HintInstalledInput)",
                     "dispatch (extracted_cache input)",
                     "apply hint_installed_cache_sound"),
                    "sequential/cpython_load_attr/LoadAttrWithHint.vo",
                ),
                TheoremVariant(
                    "sequential/cpython_load_attr/LoadAttrModule.v",
                    "CPythonLoadAttrModule.dispatch_matches_generic",
                    ("Definition extracted_dispatch (input : ModuleInstalledInput)",
                     "dispatch (extracted_cache input)",
                     "apply module_installed_cache_sound"),
                    "sequential/cpython_load_attr/LoadAttrModule.vo",
                ),
            ),
        ),
        "store-attr.versioned-mutation.v1": (
            "StoreAttrConstructionExtracted family installed input",
            (
                TheoremVariant(
                    "sequential/cpython_store_attr/StoreAttr.v",
                    "CPythonStoreAttr.dispatch_instance_value_matches_generic",
                    ("dispatch_instance_value (extracted_cache input)",
                     "apply dispatch_instance_value_matches_generic",
                     "apply instance_value_installed_cache_sound"),
                    "sequential/cpython_store_attr/StoreAttr.vo",
                ),
                TheoremVariant(
                    "sequential/cpython_store_attr/StoreAttr.v",
                    "CPythonStoreAttr.dispatch_matches_generic",
                    ("Definition extracted_dispatch (input : InstalledInput)",
                     "dispatch (extracted_cache input)",
                     "apply installed_cache_sound"),
                    "sequential/cpython_store_attr/StoreAttr.vo",
                ),
                TheoremVariant(
                    "sequential/cpython_store_attr/StoreAttr.v",
                    "CPythonStoreAttr.dispatch_with_hint_matches_generic",
                    ("dispatch_with_hint (extracted_cache input)",
                     "apply dispatch_with_hint_matches_generic",
                     "apply with_hint_installed_cache_sound"),
                    "sequential/cpython_store_attr/StoreAttr.vo",
                ),
            ),
        ),
    }
    if template_id in variant_dispatches:
        certificate, variants = variant_dispatches[template_id]
        primary = variants[0]
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=primary.theorem_source,
            theorem_name=primary.theorem_name,
            certificate_kind=certificate,
            generated_markers=("Definition extracted_dispatch",),
            dependency_kernel_artifact=primary.dependency_kernel_artifact,
            theorem_variants=variants,
        )
    return TemplateSoundness(
        schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
        template_id=template_id,
        claim_kind=claim_kind,
        soundness_kind=SoundnessKind.GENERIC_OBLIGATION_LIFTING,
        theorem_source=_GENERIC_SOURCE,
        theorem_name=_GENERIC_THEOREM,
        certificate_kind="CPythonSpecialization.ProofObligations",
        generated_markers=(
            "CPythonSpecialization.ProofObligations",
            "CPythonSpecialization.conditional_contextual_refinement",
        ),
        dependency_kernel_artifact=_GENERIC_KERNEL,
    )


def template_soundness_inventory() -> tuple[TemplateSoundness, ...]:
    return tuple(
        _entry_for(template.template_id, template.claim_kind)
        for template in registered_templates()
    )


def _report_entry(
    entry: TemplateSoundness, project_root: Path
) -> dict[str, object]:
    try:
        validate_template_soundness_entry(entry.template_id, project_root)
    except TemplateSoundnessError as error:
        validation_status = "invalid"
        validation_error: str | None = str(error)
    else:
        validation_status = "valid"
        validation_error = None
    return {
        "schema_version": entry.schema_version,
        "template_id": entry.template_id,
        "claim_kind": entry.claim_kind.value,
        "soundness_kind": entry.soundness_kind.value,
        "theorem_source": entry.theorem_source,
        "theorem_source_sha256": entry.source_sha256(project_root),
        "theorem_name": entry.theorem_name,
        "certificate_kind": entry.certificate_kind,
        "generated_markers": list(entry.generated_markers),
        "dependency_kernel_artifact": entry.dependency_kernel_artifact,
        "theorem_variants": [
            {
                "theorem_source": variant.theorem_source,
                "theorem_source_sha256": variant.source_sha256(project_root),
                "theorem_name": variant.theorem_name,
                "generated_markers": list(variant.generated_markers),
                "dependency_kernel_artifact": (
                    variant.dependency_kernel_artifact
                ),
            }
            for variant in entry.theorem_variants
        ],
        "validation_status": validation_status,
        "validation_error": validation_error,
    }


def template_soundness_report(project_root: Path) -> dict[str, object]:
    """Build the canonical reusable-theorem inventory for a proof run."""

    project_root = project_root.resolve()
    _validate_inventory_shape()
    payload: dict[str, object] = {
        "schema_version": TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
        "entries": [
            _report_entry(entry, project_root)
            for entry in template_soundness_inventory()
        ],
    }
    return {
        **payload,
        "report_id": sha256_text(canonical_json(payload)),
    }


def validate_template_soundness_report(
    report: Mapping[str, object], project_root: Path
) -> None:
    """Fail closed if a recorded theorem inventory differs from the TCB."""

    expected = template_soundness_report(project_root)
    if dict(report) != expected:
        raise TemplateSoundnessError(
            "template soundness report differs from the registered theorems"
        )


def soundness_for(template_id: str) -> TemplateSoundness:
    matches = tuple(
        entry
        for entry in template_soundness_inventory()
        if entry.template_id == template_id
    )
    if len(matches) != 1:
        raise TemplateSoundnessError(
            f"template soundness theorem is not uniquely registered: {template_id}"
        )
    return matches[0]


def _theorem_declared(source: str, qualified_name: str) -> bool:
    theorem = qualified_name.rpartition(".")[-1]
    return re.search(
        rf"\b(?:Theorem|Lemma)\s+{re.escape(theorem)}\s*:", source
    ) is not None


def _validate_inventory_shape() -> None:
    templates = registered_templates()
    entries = template_soundness_inventory()
    template_ids = tuple(template.template_id for template in templates)
    entry_ids = tuple(entry.template_id for entry in entries)
    if len(template_ids) != len(set(template_ids)):
        raise TemplateSoundnessError("template registry contains duplicate ids")
    if len(entry_ids) != len(set(entry_ids)):
        raise TemplateSoundnessError("soundness inventory contains duplicate ids")
    if set(entry_ids) != set(template_ids):
        missing = sorted(set(template_ids) - set(entry_ids))
        extra = sorted(set(entry_ids) - set(template_ids))
        raise TemplateSoundnessError(
            f"soundness inventory mismatch; missing={missing}, extra={extra}"
        )
    for template, entry in zip(templates, entries, strict=True):
        if entry.schema_version != TEMPLATE_SOUNDNESS_SCHEMA_VERSION:
            raise TemplateSoundnessError(
                f"{entry.template_id}: unsupported soundness schema"
            )
        if entry.claim_kind is not template.claim_kind:
            raise TemplateSoundnessError(
                f"{entry.template_id}: claim kind differs from template"
            )


def validate_template_soundness_entry(
    template_id: str, project_root: Path
) -> TemplateSoundness:
    """Validate only the theorem consumed by one selected template."""

    _validate_inventory_shape()
    entry = soundness_for(template_id)
    project_root = project_root.resolve()
    if entry.schema_version != TEMPLATE_SOUNDNESS_SCHEMA_VERSION:
        raise TemplateSoundnessError(
            f"{entry.template_id}: unsupported soundness schema"
        )
    template = next(
        template
        for template in registered_templates()
        if template.template_id == template_id
    )
    if entry.claim_kind is not template.claim_kind:
        raise TemplateSoundnessError(
            f"{entry.template_id}: claim kind differs from template"
        )
    if entry.theorem_source is None:
        if entry.theorem_name is not None or entry.dependency_kernel_artifact is not None:
            raise TemplateSoundnessError(
                f"{entry.template_id}: partial theorem dependency"
            )
        return entry
    if entry.theorem_name is None or entry.dependency_kernel_artifact is None:
        raise TemplateSoundnessError(
            f"{entry.template_id}: theorem source lacks theorem/kernel identity"
        )
    path = project_root / entry.theorem_source
    if not path.is_file():
        raise TemplateSoundnessError(
            f"{entry.template_id}: theorem source is missing: {entry.theorem_source}"
        )
    source = path.read_text()
    if not _theorem_declared(source, entry.theorem_name):
        raise TemplateSoundnessError(
            f"{entry.template_id}: theorem is not declared: {entry.theorem_name}"
        )
    digest = entry.source_sha256(project_root)
    if digest is None or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise TemplateSoundnessError(
            f"{entry.template_id}: theorem source hash is invalid"
        )
    for variant in entry.theorem_variants:
        variant_path = project_root / variant.theorem_source
        if not variant_path.is_file():
            raise TemplateSoundnessError(
                f"{entry.template_id}: variant theorem source is missing: "
                f"{variant.theorem_source}"
            )
        variant_source = variant_path.read_text()
        if not _theorem_declared(variant_source, variant.theorem_name):
            raise TemplateSoundnessError(
                f"{entry.template_id}: variant theorem is not declared: "
                f"{variant.theorem_name}"
            )
        variant_digest = variant.source_sha256(project_root)
        if variant_digest is None or not re.fullmatch(
            r"[0-9a-f]{64}", variant_digest
        ):
            raise TemplateSoundnessError(
                f"{entry.template_id}: variant theorem source hash is invalid"
            )
    return entry


def validate_template_soundness_inventory(project_root: Path) -> None:
    _validate_inventory_shape()
    for entry in template_soundness_inventory():
        validate_template_soundness_entry(entry.template_id, project_root)


def validate_generated_template_instantiation(
    template_id: str,
    generated_source: str,
    *,
    project_root: Path,
) -> TemplateSoundness:
    entry = validate_template_soundness_entry(template_id, project_root)
    variant = selected_theorem_variant(entry, generated_source)
    if variant is not None:
        required_markers = entry.generated_markers + variant.generated_markers
    else:
        required_markers = entry.generated_markers
    missing = tuple(
        marker for marker in required_markers if marker not in generated_source
    )
    if missing:
        raise TemplateSoundnessError(
            f"{template_id}: generated proof omits soundness dependency: "
            + ", ".join(missing)
        )
    return entry


def selected_theorem_variant(
    entry: TemplateSoundness, generated_source: str
) -> TheoremVariant | None:
    """Return the unique reusable theorem selected by generated Rocq text."""

    if not entry.theorem_variants:
        return None
    matches = tuple(
        variant
        for variant in entry.theorem_variants
        if all(marker in generated_source for marker in variant.generated_markers)
    )
    if len(matches) != 1:
        raise TemplateSoundnessError(
            f"{entry.template_id}: generated proof selects {len(matches)} "
            "soundness theorem variants"
        )
    return matches[0]
