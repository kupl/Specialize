from __future__ import annotations

from dataclasses import dataclass

from .schema import ProofPlan


@dataclass(frozen=True)
class ArtifactTarget:
    generated_rocq: str
    kernel_artifact: str


def _capitalized_operation(bindings: dict[str, str]) -> str | None:
    operation = bindings.get("operation")
    if operation not in {"add", "multiply", "subtract"}:
        return None
    return operation.capitalize()


def artifact_for_plan(plan: ProofPlan) -> ArtifactTarget | None:
    """Derive artifact routing solely from a matched template and bindings.

    Opcode spellings are intentionally not consulted.  Unknown template
    parameters fail closed instead of falling back to a similarly named file.
    """

    if plan.template_id is None:
        return None
    bindings = dict(plan.template_bindings)

    if plan.template_id in {
        "pure.exact-compact-int-binary.v1",
        "pure.exact-int-consuming-binary.v1",
    }:
        operation = bindings.get("operation")
        capitalized = _capitalized_operation(bindings)
        if operation is None or capitalized is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                f"sequential/cpython_{operation}_int/generated/"
                f"BinaryOp{capitalized}IntExtracted.v"
            ),
            kernel_artifact=(
                f"sequential/cpython_{operation}_int/"
                f"{capitalized}IntCRISProof.vo"
            ),
        )

    if plan.template_id in {
        "pure.exact-float-binary.v1",
        "pure.exact-float-consuming-binary.v1",
    }:
        capitalized = _capitalized_operation(bindings)
        if capitalized is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_float_binary/generated/"
                f"BinaryOp{capitalized}FloatExtracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_float_binary/FloatBinaryCRISProof.vo"
            ),
        )

    if plan.template_id.startswith("sequence.unpack-"):
        container = bindings.get("sequence_container")
        arity_mode = bindings.get("sequence_arity_mode")
        fixed_arity = bindings.get("sequence_fixed_arity")
        if container == "exact-tuple" and arity_mode == "dynamic":
            suffix = "Tuple"
        elif container == "exact-list" and arity_mode == "dynamic":
            suffix = "List"
        elif (
            container == "exact-tuple"
            and arity_mode == "fixed"
            and fixed_arity == "2"
        ):
            suffix = "TwoTuple"
        else:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_unpack_tuple/generated/"
                f"UnpackSequence{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_unpack_tuple/UnpackCRISProof.vo"
            ),
        )

    if plan.template_id == "truthiness.exact-value.v1":
        kind = bindings.get("truth_kind")
        if kind not in {
            "KBool",
            "KInt",
            "KIntExact",
            "KList",
            "KNone",
            "KString",
        }:
            return None
        suffix = {
            "KBool": "Bool",
            "KInt": "Int",
            "KIntExact": "Int",
            "KList": "List",
            "KNone": "None",
            "KString": "Str",
        }[kind]
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_to_bool/generated/"
                f"ToBool{suffix}Extracted.v"
            ),
            kernel_artifact="sequential/cpython_to_bool/ToBoolCRISProof.vo",
        )

    if plan.template_id == "truthiness.type-version-always-true.v1":
        if bindings.get("always_true_variant") not in {
            "validated-heap-type-always-true",
            "validated-heap-type-always-true-compact-consuming",
        }:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_to_bool/generated/"
                "ToBoolAlwaysTrueExtracted.v"
            ),
            kernel_artifact="sequential/cpython_to_bool/ToBoolCRISProof.vo",
        )

    if plan.template_id == "load-const.producer-selected-stackref.v1":
        kind = bindings.get("load_const_kind")
        suffixes = {
            "LoadConstImmortal": "LoadConstImmortalExtracted",
            "LoadConstMortal": "LoadConstMortalExtracted",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_load_const/generated/"
                f"{suffix}.v"
            ),
            kernel_artifact=(
                "sequential/cpython_load_const/LoadConstCRISProof.vo"
            ),
        )

    if plan.template_id == "load-super-attr.compiler-certified-context.v1":
        variant = bindings.get("load_super_attr_variant")
        suffixes = {
            "plain-non-dunder-super-lookup": "Attr",
            "method-following-call-super-lookup": "Method",
        }
        suffix = suffixes.get(variant or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_load_super_attr/generated/"
                f"LoadSuperAttr{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_load_super_attr/LoadSuperAttrCRISProof.vo"
            ),
        )

    if plan.template_id in {
        "comparison.exact-value.v1",
        "comparison.exact-value-consuming.v1",
    }:
        kind = bindings.get("comparison_kind")
        if kind not in {"CInt", "CFloat", "CString"}:
            return None
        suffix = {
            "CInt": "Int",
            "CFloat": "Float",
            "CString": "Str",
        }[kind]
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_compare_op/generated/"
                f"CompareOp{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_compare_op/CompareOpCRISProof.vo"
            ),
        )

    if plan.template_id == "subscript.direct.v1":
        kind = bindings.get("subscript_kind")
        if kind not in {
            "KListInt",
            "KListNonnegativeInt",
            "KTupleInt",
            "KStrInt",
            "KUstrInt",
            "KUnicodeInt",
            "KDict",
            "KExactDict",
            "KListSlice",
        }:
            return None
        suffix = {
            "KListNonnegativeInt": "ListInt",
            "KUnicodeInt": "StrInt",
            "KExactDict": "Dict",
        }.get(kind, kind.removeprefix("K"))
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_subscr/generated/"
                f"BinaryOpSubscr{suffix}Extracted.v"
            ),
            kernel_artifact="sequential/cpython_subscr/SubscriptCRISProof.vo",
        )

    if plan.template_id == "subscript.python-getitem-frame.v1":
        if bindings.get("getitem_variant") not in {
            "python-getitem-frame",
            "python-getitem-frame-all-deopt",
        }:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_subscr/generated/"
                "BinaryOpSubscrGetitemExtracted.v"
            ),
            kernel_artifact="sequential/cpython_subscr/SubscriptCRISProof.vo",
        )

    if plan.template_id == "load-global.ordered-cache-lookup.v1":
        kind = bindings.get("load_global_kind")
        if kind not in {"LoadModule", "LoadBuiltin"}:
            return None
        suffix = kind.removeprefix("Load")
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_load_global/generated/"
                f"LoadGlobal{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_load_global/LoadGlobalCRISProof.vo"
            ),
        )

    if plan.template_id in {
        "load-attr.versioned-direct-cache.v1",
        "load-attr.versioned-direct-cache-tier1-owner-close.v1",
    }:
        kind = bindings.get("load_attr_kind")
        suffixes = {
            "InlineValues": "InstanceValue",
            "ObjectSlot": "Slot",
            "MaterializedDictHint": "WithHint",
            "ModuleDict": "Module",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_load_attr/generated/"
                f"LoadAttr{suffix}Extracted.v"
            ),
            kernel_artifact="sequential/cpython_load_attr/LoadAttrCRISProof.vo",
        )

    if plan.template_id in {
        "load-attr.callable-frame-entry.v1",
        "load-attr.callable-frame-entry-tier1.v1",
    }:
        kind = bindings.get("load_attr_callable_kind")
        suffixes = {
            "KProperty": "Property",
            "KPropertyCodeShape": "Property",
            "KGetAttribute": "GetAttributeOverridden",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_load_attr_callable/generated/"
                f"LoadAttr{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_load_attr_callable/"
                "LoadAttrCallableCRISProof.vo"
            ),
        )

    if plan.template_id == "load-attr.method-descriptor-cache.v1":
        kind = bindings.get("load_attr_method_kind")
        suffixes = {
            "MethodWithValues": "MethodWithValues",
            "MethodWithValuesTypeVersionOnly": "MethodWithValues",
            "NondescriptorWithValues": "NondescriptorWithValues",
            "NondescriptorWithValuesTypeVersionOnly": (
                "NondescriptorWithValues"
            ),
            "MethodNoDict": "MethodNoDict",
            "NondescriptorNoDict": "NondescriptorNoDict",
            "MethodLazyDict": "MethodLazyDict",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_load_attr/generated/"
                f"LoadAttr{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_load_attr/LoadAttrCRISProof.vo"
            ),
        )

    if plan.template_id in {
        "load-attr.class-descriptor-cache.v1",
        "load-attr.class-descriptor-cache-tier1-no-record.v1",
        "load-attr.class-descriptor-cache-tier1-class-first.v1",
    }:
        kind = bindings.get("load_attr_class_kind")
        suffixes = {
            "ClassImmutableMetaclass": "Class",
            "ClassWithMetaclassCheck": "ClassWithMetaclassCheck",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_load_attr/generated/"
                f"LoadAttr{suffix}Extracted.v"
            ),
            kernel_artifact="sequential/cpython_load_attr/LoadAttrCRISProof.vo",
        )

    if plan.template_id == "store-attr.versioned-mutation.v1":
        kind = bindings.get("store_attr_kind")
        suffixes = {
            "ObjectSlot": "Slot",
            "ManagedInline": "InstanceValue",
            "MaterializedDictHint": "WithHint",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_store_attr/generated/"
                f"StoreAttr{suffix}Extracted.v"
            ),
            kernel_artifact="sequential/cpython_store_attr/StoreAttrCRISProof.vo",
        )

    if plan.template_id == "call.python-function-frame-entry.v1":
        kind = bindings.get("call_frame_kind")
        suffixes = {
            "DirectExact": "CallPyExactArgs",
            "BoundExact": "CallBoundMethodExactArgs",
            "DirectGeneral": "CallPyGeneral",
            "BoundGeneral": "CallBoundMethodGeneral",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_call/generated/"
                f"{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_call/generated/"
                f"{suffix}Extracted.vo"
            ),
        )

    if plan.template_id == "call.keyword-python-frame-entry.v1":
        generated_by_kind = {
            "KeywordDirectPython": "CallKwPyExtracted",
            "KeywordBoundPython": "CallKwBoundMethodExtracted",
        }
        stem = generated_by_kind.get(bindings.get("call_extended_kind", ""))
        if stem is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                f"sequential/cpython_call/generated/{stem}.v"
            ),
            kernel_artifact="sequential/cpython_call/CallKwCRISProof.vo",
        )

    if plan.template_id == "call.frame-entry-missing-recursion-guard.v1":
        kind = bindings.get("call_extended_kind")
        paths = {
            "KeywordBoundMissingRecursion": "CallKwBoundMethodFailureExtracted",
            "ExtendedPythonMissingRecursion": "CallExPyFailureExtracted",
        }
        stem = paths.get(kind or "")
        if stem is None:
            return None
        return ArtifactTarget(
            generated_rocq=f"sequential/cpython_call/generated/{stem}.v",
            kernel_artifact=f"sequential/cpython_call/generated/{stem}.vo",
        )

    if plan.template_id == "call.keyword-non-python-vectorcall.v1":
        if bindings.get("call_extended_kind") != "KeywordNonPython":
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_call/generated/CallKwNonPyExtracted.v"
            ),
            kernel_artifact="sequential/cpython_call/CallKwCRISProof.vo",
        )

    if plan.template_id == "call.extended-non-python-direct.v1":
        if bindings.get("call_extended_kind") != "ExtendedNonPython":
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_call/generated/"
                "CallExNonPyGeneralExtracted.v"
            ),
            kernel_artifact="sequential/cpython_call/CallExCRISProof.vo",
        )

    if plan.template_id == "call.extended-python-frame-entry.v1":
        if bindings.get("call_extended_kind") != "ExtendedPythonGuarded":
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_call/generated/CallExPyExtracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_call/generated/CallExPyExtracted.vo"
            ),
        )

    if plan.template_id == "call.non-python-general-vectorcall.v1":
        if bindings.get("call_non_python_kind") != "GeneralVectorcall":
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_call/generated/"
                "CallNonPyGeneralExtracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_call/generated/"
                "CallNonPyGeneralExtracted.vo"
            ),
        )

    if plan.template_id == "call.exact-cfunction-fastcall.v1":
        kind = bindings.get("call_builtin_kind")
        suffixes = {
            "BuiltinFast": "CallBuiltinFast",
            "BuiltinFastWithKeywords": "CallBuiltinFastWithKeywords",
            "BuiltinO": "CallBuiltinO",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_call/generated/"
                f"{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_call/generated/"
                f"{suffix}Extracted.vo"
            ),
        )

    if plan.template_id == "call.exact-method-descriptor.v1":
        kind = bindings.get("call_method_descriptor_kind")
        suffixes = {
            "MethodDescriptorFast": "CallMethodDescriptorFast",
            "MethodDescriptorFastWithKeywords": (
                "CallMethodDescriptorFastWithKeywords"
            ),
            "MethodDescriptorNoArgs": "CallMethodDescriptorNoArgs",
            "MethodDescriptorO": "CallMethodDescriptorO",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_call/generated/"
                f"{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_call/generated/"
                f"{suffix}Extracted.vo"
            ),
        )

    if plan.template_id in {
        "call.exact-builtin-class-one-arg.v1",
        "call.fixed-purpose-native-one-arg.v1",
    }:
        kind = bindings.get("call_fixed_purpose_kind")
        suffixes = {
            "CallTypeOne": "CallTypeOne",
            "CallStrOne": "CallStrOne",
            "CallTupleOne": "CallTupleOne",
            "CallBuiltinO": "CallBuiltinO",
            "CallLen": "CallLen",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_call/generated/"
                f"{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_call/generated/"
                f"{suffix}Extracted.vo"
            ),
        )

    if plan.template_id == "call.fixed-purpose-observable-completion.v1":
        kind = bindings.get("call_fixed_purpose_kind")
        suffixes = {
            "CallBuiltinClass": "CallBuiltinClass",
            "CallIsInstance": "CallIsInstance",
            "CallListAppend": "CallListAppend",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_call/generated/"
                f"{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_call/CallPurposeCRISProof.vo"
            ),
        )

    if plan.template_id == "call.cached-init-frame-entry.v1":
        if bindings.get("call_alloc_init_kind") not in {
            "CallAllocAndEnterInit",
            "CallAllocAndEnterInitConsuming",
        }:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_call/generated/"
                "CallAllocAndEnterInitExtracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_call/CallAllocInitCRISProof.vo"
            ),
        )

    if plan.template_id in {
        "control-flow.backward-transfer.v1",
        "control-flow.resume-maintenance.v1",
    }:
        kind = bindings.get("control_transfer_kind")
        suffixes = {
            "JumpBackwardNoJit": "JumpBackwardNoJit",
            "JumpBackwardJit": "JumpBackwardJit",
            "ResumeCheck": "ResumeCheck",
            "ResumeCheckJit": "ResumeCheckJit",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_control_flow/generated/"
                f"{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_control_flow/ControlFlowCRISProof.vo"
            ),
        )

    if plan.template_id == "send.ordered-dispatch.v1":
        kind = bindings.get("send_kind")
        suffixes = {
            "SendGen": "SendGen",
            "SendVirtual": "SendVirtual",
            "SendAsyncGen": "SendAsyncGen",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_send/generated/"
                f"{suffix}Extracted.v"
            ),
            kernel_artifact="sequential/cpython_send/SendCRISProof.vo",
        )

    if plan.template_id == "iterator.get-iter-ordered-marker.v1":
        kind = bindings.get("iterator_kind")
        suffixes = {
            "IterSelf": "GetIterSelf",
            "IterVirtual": "GetIterVirtual",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_get_iter/generated/"
                f"{suffix}Extracted.v"
            ),
            kernel_artifact="sequential/cpython_get_iter/GetIterCRISProof.vo",
        )

    if plan.template_id == "iterator.for-iter-tagged-dispatch.v1":
        kind = bindings.get("iterator_kind")
        suffixes = {
            "IterList": "ForIterList",
            "IterTuple": "ForIterTuple",
            "IterRange": "ForIterRange",
            "IterGen": "ForIterGen",
            "IterVirtual": "ForIterVirtual",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_for_iter/generated/"
                f"{suffix}Extracted.v"
            ),
            kernel_artifact="sequential/cpython_for_iter/ForIterCRISProof.vo",
        )

    if plan.template_id == "mutation.store-subscr-direct.v1":
        kind = bindings.get("store_subscr_kind")
        suffixes = {
            "StoreListInt": "StoreSubscrListInt",
            "StoreDict": "StoreSubscrDict",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_store_subscr/generated/"
                f"{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_store_subscr/StoreSubscrCRISProof.vo"
            ),
        )

    if plan.template_id == "membership.exact-container-direct.v1":
        kind = bindings.get("contains_op_kind")
        suffixes = {
            "ContainsDict": "ContainsOpDict",
            "ContainsSet": "ContainsOpSet",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_contains_op/generated/"
                f"{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_contains_op/ContainsOpCRISProof.vo"
            ),
        )

    if plan.template_id == "binary.unicode-add-exact.v1":
        kind = bindings.get("unicode_add_kind")
        suffixes = {
            "UnicodeAddPlain": "BinaryOpAddUnicode",
            "UnicodeAddInplace": "BinaryOpInplaceAddUnicode",
        }
        suffix = suffixes.get(kind or "")
        if suffix is None:
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_unicode_add/generated/"
                f"{suffix}Extracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_unicode_add/UnicodeAddCRISProof.vo"
            ),
        )

    if plan.template_id == "binary.descriptor-table-dispatch.v1":
        if bindings.get("binary_extend_kind") != "BinaryDescriptorDispatch":
            return None
        return ArtifactTarget(
            generated_rocq=(
                "sequential/cpython_binary_extend/generated/"
                "BinaryOpExtendExtracted.v"
            ),
            kernel_artifact=(
                "sequential/cpython_binary_extend/"
                "BinaryExtendCRISProof.vo"
            ),
        )

    return None
