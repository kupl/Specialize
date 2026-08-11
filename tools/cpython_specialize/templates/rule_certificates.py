from __future__ import annotations

from pathlib import Path

from .schema import ProofPlan


class RuleCertificateError(ValueError):
    pass


def _bindings(plan: ProofPlan) -> dict[str, str]:
    return dict(plan.template_bindings)


def _subscript_fid(plan: ProofPlan) -> str:
    kind = _bindings(plan).get("subscript_kind")
    by_kind = {
        "KDict": "dict",
        "KExactDict": "dict",
        "KListInt": "list_int",
        "KListNonnegativeInt": "list_int",
        "KListSlice": "list_slice",
        "KStrInt": "str_int",
        "KUnicodeInt": "str_int",
        "KTupleInt": "tuple_int",
        "KUstrInt": "ustr_int",
    }
    try:
        return by_kind[kind]
    except KeyError as error:
        raise RuleCertificateError(
            f"unsupported direct-subscript structural kind: {kind}"
        ) from error


def _truth_fid(plan: ProofPlan) -> str:
    kind = _bindings(plan).get("truth_kind")
    by_kind = {
        "KBool": "bool",
        "KInt": "int",
        "KIntExact": "int",
        "KList": "list",
        "KNone": "none",
        "KString": "string",
    }
    try:
        return by_kind[kind]
    except KeyError as error:
        raise RuleCertificateError(
            f"unsupported exact-truth structural kind: {kind}"
        ) from error


def _subscript_function_name(plan: ProofPlan) -> str:
    suffix = {
        "dict": "DICT",
        "list_int": "LIST_INT",
        "list_slice": "LIST_SLICE",
        "str_int": "STR_INT",
        "tuple_int": "TUPLE_INT",
        "ustr_int": "USTR_INT",
    }[_subscript_fid(plan)]
    return f"CPython.BINARY_OP_SUBSCR_{suffix}.dispatch"


def _truth_function_name(plan: ProofPlan) -> str:
    suffix = {
        "bool": "BOOL",
        "int": "INT",
        "list": "LIST",
        "none": "NONE",
        "string": "STR",
    }[_truth_fid(plan)]
    return f"CPython.TO_BOOL_{suffix}.dispatch"


def _unpack_shape(plan: ProofPlan) -> tuple[str, str]:
    bindings = _bindings(plan)
    container = bindings.get("sequence_container")
    arity_mode = bindings.get("sequence_arity_mode")
    fixed_arity = bindings.get("sequence_fixed_arity")
    if container == "exact-tuple" and arity_mode == "fixed" and fixed_arity == "2":
        return "TWO_TUPLE", "fixed"
    if container == "exact-tuple" and arity_mode == "dynamic":
        return "TUPLE", "dynamic"
    if container == "exact-list" and arity_mode == "dynamic":
        return "LIST", "dynamic"
    raise RuleCertificateError(
        "unsupported exact-sequence structural shape: "
        f"container={container}, arity_mode={arity_mode}, "
        f"fixed_arity={fixed_arity}"
    )


def _validate_call_core_shape(plan: ProofPlan) -> None:
    """Reject CALL plans outside the six independently routed core shapes."""

    bindings = _bindings(plan)
    allowed: dict[str, tuple[str, frozenset[str]]] = {
        "call.python-function-frame-entry.v1": (
            "call_frame_kind",
            frozenset(
                {
                    "DirectExact",
                    "BoundExact",
                    "DirectGeneral",
                    "BoundGeneral",
                }
            ),
        ),
        "call.non-python-general-vectorcall.v1": (
            "call_non_python_kind",
            frozenset({"GeneralVectorcall"}),
        ),
        "call.exact-cfunction-fastcall.v1": (
            "call_builtin_kind",
            frozenset({"BuiltinFast", "BuiltinFastWithKeywords"}),
        ),
        "call.exact-method-descriptor.v1": (
            "call_method_descriptor_kind",
            frozenset(
                {
                    "MethodDescriptorFast",
                    "MethodDescriptorFastWithKeywords",
                    "MethodDescriptorNoArgs",
                    "MethodDescriptorO",
                }
            ),
        ),
        "call.exact-builtin-class-one-arg.v1": (
            "call_fixed_purpose_kind",
            frozenset({"CallTypeOne", "CallStrOne", "CallTupleOne"}),
        ),
        "call.fixed-purpose-native-one-arg.v1": (
            "call_fixed_purpose_kind",
            frozenset({"CallBuiltinO", "CallLen"}),
        ),
    }
    try:
        binding_name, values = allowed[plan.template_id]
    except KeyError as error:
        raise RuleCertificateError(
            f"unsupported CALL core template: {plan.template_id}"
        ) from error
    value = bindings.get(binding_name)
    if value not in values:
        raise RuleCertificateError(
            "unsupported CALL core structural kind: "
            f"template={plan.template_id}, {binding_name}={value}"
        )


def _validate_call_kw_shape(plan: ProofPlan) -> None:
    expected = {
        "call.keyword-python-frame-entry.v1": {
            "KeywordDirectPython",
            "KeywordBoundPython",
        },
        "call.keyword-non-python-vectorcall.v1": {"KeywordNonPython"},
    }
    kind = _bindings(plan).get("call_extended_kind")
    if kind not in expected.get(plan.template_id, set()):
        raise RuleCertificateError(
            "unsupported CALL_KW structural kind: "
            f"template={plan.template_id}, call_extended_kind={kind}"
        )


def _direct_rule_source(
    *,
    module_name: str,
    extracted_module: str,
    logical_family: str,
    semantic_module: str,
    semantic_import: str,
    function_name: str,
    input_type: str,
    generic_expression: str,
    specialized_expression: str,
    refinement_theorem: str,
    output_type: str = "Outcome",
) -> str:
    return f'''From CRIS.common Require Import CRIS.
From {logical_family} Require Import {semantic_import}.
From {logical_family}.generated Require Import {extracted_module}.
From CRIS.cpython_common Require Import Specialization.

Module {module_name}. Section RuleCertificate.
  Import {semantic_module}.
  Context `{{!crisG Γ Σ α β τ _S _I}}.

  Definition scopes : list string := [].
  Definition generic_run (arg : {input_type}) : itree crisE {output_type} :=
    Ret ({generic_expression}).
  Definition specialized_run (arg : {input_type}) : itree crisE {output_type} :=
    Ret ({specialized_expression}).
  Definition rule_signature :=
    fnsig "{function_name}" (fntyp {input_type} {output_type}).

  Definition generic_fnsems : fnsemmap :=
    {{[fid rule_signature #
        (msk_scp scopes msk_true,
          (None, cfunU rule_signature generic_run))]}}.
  Definition specialized_fnsems : fnsemmap :=
    {{[fid rule_signature #
        (msk_scp scopes msk_true,
          (None, cfunU rule_signature specialized_run))]}}.

  Program Definition generic_smod : SMod.t := {{|
    SMod.scopes := scopes;
    SMod.fnsems := generic_fnsems;
    SMod.initial_st := ∅;
  |}}.
  Solve All Obligations with mod_tac.
  Program Definition specialized_smod : SMod.t := {{|
    SMod.scopes := scopes;
    SMod.fnsems := specialized_fnsems;
    SMod.initial_st := ∅;
  |}}.
  Solve All Obligations with mod_tac.

  Definition Generic : Mod.t := SMod.to_mod ∅ generic_smod.
  Definition Specialized : Mod.t := SMod.to_mod ∅ specialized_smod.
  Local Definition IstFull :=
    IstProd (IstSB Generic.(Mod.scopes) IstTrue) IstEq.

  Lemma simF :
    ⊢ ISim.sim_fun open Generic Specialized IstFull
        (fid rule_signature).
  Proof.
    cStartFunSim.
    unfold generic_run, specialized_run.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite {extracted_module}.{refinement_theorem}.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open Generic Specialized IstFull.
  Proof.
    cStartModSim.
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF.
  Qed.

  Theorem rule_ctx_refines : ⊢ ctx_refines Specialized Generic.
  Proof.
    iApply main_adequacy.
    iApply sim.
  Qed.
End RuleCertificate. End {module_name}.

Print Assumptions {module_name}.rule_ctx_refines.
'''


def render_rule_certificate(
    *,
    plan: ProofPlan,
    generated_rocq: str,
) -> tuple[str, str] | None:
    """Return a rule-local CRIS proof target for structurally supported slices.

    The returned target imports only the current extracted theorem plus stable
    handwritten semantics.  It therefore cannot acquire a different CPython
    revision through mutable family-wide generated sibling modules.
    """

    identity = plan.artifact_identity
    if identity is None or not identity.startswith("artifact-v1-"):
        raise RuleCertificateError(
            "rule certificate requires a validated artifact identity"
        )
    token = identity.removeprefix("artifact-v1-")
    extracted_module = Path(generated_rocq).stem

    if plan.template_id in {
        "load-attr.versioned-direct-cache.v1",
        "load-attr.versioned-direct-cache-tier1-owner-close.v1",
    }:
        kind = _bindings(plan).get("load_attr_kind")
        shapes = {
            "InlineValues": (
                "CPythonLoadAttr",
                "LoadAttrInstanceValue",
                "extracted_input_generic",
                "extracted_input_dispatch",
                "extracted_input_dispatch_matches_generic",
            ),
            "ObjectSlot": (
                "CPythonLoadAttrSlot",
                "LoadAttrSlot",
                "extracted_generic",
                "extracted_dispatch",
                "extracted_dispatch_matches_generic",
            ),
            "MaterializedDictHint": (
                "CPythonLoadAttrWithHint",
                "LoadAttrWithHint",
                "extracted_generic",
                "extracted_dispatch",
                "extracted_dispatch_matches_generic",
            ),
            "ModuleDict": (
                "CPythonLoadAttrModule",
                "LoadAttrModule",
                "extracted_generic",
                "extracted_dispatch",
                "extracted_dispatch_matches_generic",
            ),
        }
        try:
            semantic_module, semantic_import, generic, specialized, theorem = (
                shapes[kind]
            )
        except KeyError as error:
            raise RuleCertificateError(
                f"unsupported direct LOAD_ATTR structural kind: {kind}"
            ) from error
        module_name = f"LoadAttrRuleCRISProof__artifact_{token}"
        path = f"sequential/cpython_load_attr/{module_name}.v"
        return path, _direct_rule_source(
            module_name=module_name,
            extracted_module=extracted_module,
            logical_family="CRIS.cpython_load_attr",
            semantic_module=semantic_module,
            semantic_import=semantic_import,
            function_name="CPython.LOAD_ATTR.direct.rule-local.dispatch",
            input_type=f"{extracted_module}.Input",
            generic_expression=f"{extracted_module}.{generic} arg",
            specialized_expression=f"{extracted_module}.{specialized} arg",
            refinement_theorem=theorem,
        )

    if plan.template_id in {
        "load-attr.callable-frame-entry.v1",
        "load-attr.callable-frame-entry-tier1.v1",
    }:
        kind = _bindings(plan).get("load_attr_callable_kind")
        if kind not in {"KProperty", "KPropertyCodeShape", "KGetAttribute"}:
            raise RuleCertificateError(
                f"unsupported callable LOAD_ATTR structural kind: {kind}"
            )
        module_name = f"LoadAttrCallableRuleCRISProof__artifact_{token}"
        path = f"sequential/cpython_load_attr_callable/{module_name}.v"
        return path, _direct_rule_source(
            module_name=module_name,
            extracted_module=extracted_module,
            logical_family="CRIS.cpython_load_attr_callable",
            semantic_module="CPythonLoadAttrCallable",
            semantic_import="LoadAttrCallable",
            function_name="CPython.LOAD_ATTR.callable.rule-local.dispatch",
            input_type=f"{extracted_module}.Input",
            generic_expression=(
                f"{extracted_module}.extracted_input_generic arg"
            ),
            specialized_expression=(
                f"{extracted_module}.extracted_input_dispatch arg"
            ),
            refinement_theorem="extracted_input_dispatch_matches_generic",
        )

    if plan.template_id == "load-attr.method-descriptor-cache.v1":
        kind = _bindings(plan).get("load_attr_method_kind")
        if kind not in {
            "MethodWithValues",
            "MethodWithValuesTypeVersionOnly",
            "NondescriptorWithValues",
            "NondescriptorWithValuesTypeVersionOnly",
            "MethodNoDict",
            "NondescriptorNoDict",
            "MethodLazyDict",
        }:
            raise RuleCertificateError(
                f"unsupported method LOAD_ATTR structural kind: {kind}"
            )
        module_name = f"LoadAttrRuleCRISProof__artifact_{token}"
        path = f"sequential/cpython_load_attr/{module_name}.v"
        return path, _direct_rule_source(
            module_name=module_name,
            extracted_module=extracted_module,
            logical_family="CRIS.cpython_load_attr",
            semantic_module="CPythonLoadAttrMethod",
            semantic_import="LoadAttrMethod",
            function_name="CPython.LOAD_ATTR.method.rule-local.dispatch",
            input_type=f"{extracted_module}.Input",
            generic_expression=f"{extracted_module}.extracted_generic arg",
            specialized_expression=f"{extracted_module}.extracted_dispatch arg",
            refinement_theorem="extracted_dispatch_matches_generic",
        )

    if plan.template_id in {
        "load-attr.class-descriptor-cache.v1",
        "load-attr.class-descriptor-cache-tier1-no-record.v1",
        "load-attr.class-descriptor-cache-tier1-class-first.v1",
    }:
        kind = _bindings(plan).get("load_attr_class_kind")
        if kind not in {
            "ClassImmutableMetaclass",
            "ClassWithMetaclassCheck",
        }:
            raise RuleCertificateError(
                f"unsupported class LOAD_ATTR structural kind: {kind}"
            )
        module_name = f"LoadAttrRuleCRISProof__artifact_{token}"
        path = f"sequential/cpython_load_attr/{module_name}.v"
        return path, _direct_rule_source(
            module_name=module_name,
            extracted_module=extracted_module,
            logical_family="CRIS.cpython_load_attr",
            semantic_module="CPythonLoadAttrClass",
            semantic_import="LoadAttrClass",
            function_name="CPython.LOAD_ATTR.class.rule-local.dispatch",
            input_type=f"{extracted_module}.Input",
            generic_expression=f"{extracted_module}.extracted_generic arg",
            specialized_expression=f"{extracted_module}.extracted_dispatch arg",
            refinement_theorem="extracted_dispatch_matches_generic",
        )

    if plan.template_id == "subscript.direct.v1":
        module_name = f"SubscriptRuleCRISProof__artifact_{token}"
        path = f"sequential/cpython_subscr/{module_name}.v"
        return path, _direct_rule_source(
            module_name=module_name,
            extracted_module=extracted_module,
            logical_family="CRIS.cpython_subscr",
            semantic_module="CPythonSubscript",
            semantic_import="Subscript",
            function_name=_subscript_function_name(plan),
            input_type="State",
            generic_expression="generic_binary_subscr arg",
            specialized_expression=(
                f"{extracted_module}.extracted_dispatch arg"
            ),
            refinement_theorem="extracted_dispatch_matches_generic",
        )

    if plan.template_id == "truthiness.exact-value.v1":
        module_name = f"ToBoolRuleCRISProof__artifact_{token}"
        path = f"sequential/cpython_to_bool/{module_name}.v"
        return path, _direct_rule_source(
            module_name=module_name,
            extracted_module=extracted_module,
            logical_family="CRIS.cpython_to_bool",
            semantic_module="CPythonToBool",
            semantic_import="ToBool",
            function_name=_truth_function_name(plan),
            input_type="State",
            generic_expression="generic_to_bool arg",
            specialized_expression=(
                f"{extracted_module}.extracted_dispatch arg"
            ),
            refinement_theorem="extracted_dispatch_matches_generic",
        )

    if plan.template_id.startswith("sequence.unpack-"):
        suffix, arity_mode = _unpack_shape(plan)
        module_name = f"UnpackRuleCRISProof__artifact_{token}"
        path = f"sequential/cpython_unpack_tuple/{module_name}.v"
        if arity_mode == "fixed":
            input_type = "State"
            generic_expression = "generic_unpack 2 arg"
            specialized_expression = "dispatch_unpack_two_tuple arg"
        else:
            input_type = "(nat * State)"
            generic_expression = "generic_unpack arg.1 arg.2"
            specialized_expression = (
                f"{extracted_module}.extracted_dispatch arg.1 arg.2"
                if suffix == "TUPLE"
                else "dispatch_unpack_list arg.1 arg.2"
            )
        return path, _direct_rule_source(
            module_name=module_name,
            extracted_module=extracted_module,
            logical_family="CRIS.cpython_unpack_tuple",
            semantic_module="CPythonUnpackTuple",
            semantic_import="UnpackSequenceTuple",
            function_name=f"CPython.UNPACK_SEQUENCE_{suffix}.dispatch",
            input_type=input_type,
            generic_expression=generic_expression,
            specialized_expression=specialized_expression,
            refinement_theorem=(
                "extracted_dispatch_matches_generic"
                if suffix == "TUPLE" and arity_mode != "fixed"
                else "extracted_framework_dispatch_matches_generic"
            ),
        )

    if plan.template_id in {
        "call.python-function-frame-entry.v1",
        "call.non-python-general-vectorcall.v1",
        "call.exact-cfunction-fastcall.v1",
        "call.exact-method-descriptor.v1",
        "call.exact-builtin-class-one-arg.v1",
        "call.fixed-purpose-native-one-arg.v1",
    }:
        _validate_call_core_shape(plan)
        module_name = f"CallRuleCRISProof__artifact_{token}"
        path = f"sequential/cpython_call/{module_name}.v"
        return path, _direct_rule_source(
            module_name=module_name,
            extracted_module=extracted_module,
            logical_family="CRIS.cpython_call",
            semantic_module="CPythonCallPyExactArgs",
            semantic_import="CallPyExactArgs",
            function_name="CPython.CALL.rule-local.dispatch",
            input_type=(
                "(CPythonSpecialization.State "
                f"{extracted_module}.extracted_semantics)"
            ),
            output_type=(
                "(CPythonSpecialization.Outcome "
                f"{extracted_module}.extracted_semantics)"
            ),
            generic_expression=f"{extracted_module}.extracted_generic arg",
            specialized_expression=(
                f"{extracted_module}.extracted_dispatch arg"
            ),
            refinement_theorem="extracted_dispatch_matches_generic",
        )

    if plan.template_id in {
        "call.keyword-python-frame-entry.v1",
        "call.keyword-non-python-vectorcall.v1",
    }:
        _validate_call_kw_shape(plan)
        module_name = f"CallKwRuleCRISProof__artifact_{token}"
        path = f"sequential/cpython_call/{module_name}.v"
        return path, _direct_rule_source(
            module_name=module_name,
            extracted_module=extracted_module,
            logical_family="CRIS.cpython_call",
            semantic_module="CPythonCallKw",
            semantic_import="CallKw",
            function_name="CPython.CALL_KW.rule-local.dispatch",
            input_type=f"{extracted_module}.Input",
            output_type="KwOutcome",
            generic_expression=f"{extracted_module}.extracted_generic arg",
            specialized_expression=f"{extracted_module}.extracted_dispatch arg",
            refinement_theorem="extracted_dispatch_matches_generic",
        )

    return None
