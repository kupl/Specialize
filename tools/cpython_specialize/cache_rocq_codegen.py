from __future__ import annotations

from .cache_construction import (
    CacheConstructionReport,
    JoinedCacheConstruction,
    callable_construction_source_protocol,
)


class CacheConstructionCodegenError(RuntimeError):
    pass


EXPECTED_BINDINGS_BY_CASE = {
    "PROPERTY": (
        (1, 2, "type_version", "tp_version", "type_version"),
        (3, 2, "keys_version", "func_version", "func_version"),
        (5, 4, "descr", "fget", "fget"),
    ),
    "GETATTRIBUTE_IS_PYTHON_FUNCTION": (
        (1, 2, "type_version", "tp_version", "type_version"),
        (3, 2, "keys_version", "version", "func_version"),
        (5, 4, "descr", "descr", "getattribute"),
    ),
}

EXPECTED_BINDINGS_BY_PROTOCOL = {
    "property-function-version-macro": EXPECTED_BINDINGS_BY_CASE["PROPERTY"],
    "property-live-code-shape-tier1": (
        (1, 2, "type_version", "tp_version", "type_version"),
        (5, 4, "descr", "fget", "fget"),
    ),
    "getattribute-function-version-macro": (
        EXPECTED_BINDINGS_BY_CASE["GETATTRIBUTE_IS_PYTHON_FUNCTION"]
    ),
    "getattribute-function-version-monolithic-tier1": (
        EXPECTED_BINDINGS_BY_CASE["GETATTRIBUTE_IS_PYTHON_FUNCTION"]
    ),
}


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _nat_list(values: list[int]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def _validate_construction(construction: JoinedCacheConstruction) -> str:
    if construction.family != "LOAD_ATTR":
        raise CacheConstructionCodegenError(
            f"{construction.target_opcode} changed family"
        )
    if construction.construction_function != "do_specialize_instance_load_attr":
        raise CacheConstructionCodegenError(
            f"{construction.target_opcode} changed construction function"
        )
    if construction.cache_type != "_PyLoadMethodCache" or construction.cache_size != 9:
        raise CacheConstructionCodegenError(
            f"{construction.target_opcode} changed cache layout"
        )
    actual_bindings = tuple(
        (
            binding.offset,
            binding.size,
            binding.layout_field,
            binding.written_value,
            binding.execution_name,
        )
        for binding in construction.cache_bindings
    )
    try:
        protocol = callable_construction_source_protocol(construction)
        expected_bindings = EXPECTED_BINDINGS_BY_PROTOCOL[protocol]
    except (KeyError, RuntimeError) as error:
        raise CacheConstructionCodegenError(str(error)) from error
    if actual_bindings != expected_bindings:
        raise CacheConstructionCodegenError(
            f"{construction.target_opcode} changed cache write/read bindings"
        )
    conditions = [check.condition for check in construction.failure_checks]
    required_fragments = {
        "property-function-version-macro": (
            "fget == NULL",
            "Py_IS_TYPE ( fget",
            "function_check_args ( fget , 1",
            "oparg & 1",
            "_PyInterpreterState_IsSpecializationEnabled",
            "func_version == 0",
        ),
        "property-live-code-shape-tier1": (
            "fget == NULL",
            "Py_IS_TYPE ( fget",
            "function_check_args ( fget , 1",
            "oparg & 1",
            "_PyInterpreterState_GET ( ) -> eval_frame",
        ),
        "getattribute-function-version-macro": (
            "function_check_args ( descr , 2",
            "oparg & 1",
            "version == 0",
            "_PyInterpreterState_IsSpecializationEnabled",
        ),
        "getattribute-function-version-monolithic-tier1": (
            "function_check_args ( descr , 2",
            "oparg & 1",
            "version == 0",
            "_PyInterpreterState_GET ( ) -> eval_frame",
        ),
    }
    for fragment in required_fragments[protocol]:
        if not any(fragment in condition for condition in conditions):
            raise CacheConstructionCodegenError(
                f"{construction.target_opcode} lost construction check {fragment}"
            )
    deferred = [
        check
        for check in construction.failure_checks
        if "_PyObject_HasDeferredRefcount" in check.condition
    ]
    if len(deferred) != 1 or deferred[0].feature_condition != (
        "defined(Py_GIL_DISABLED)",
    ):
        raise CacheConstructionCodegenError(
            f"{construction.target_opcode} changed its free-threaded boundary"
        )
    execution_guards = construction.execution_guards
    execution_fragments = {
        "property-function-version-macro": (
            "tp_version_tag", "IS_PEP523_HOOKED",
            "func_version != func_version", "_PyThreadState_HasStackSpace",
        ),
        "property-live-code-shape-tier1": (
            "tstate -> interp -> eval_frame", "tp_version_tag", "co_flags",
            "co_kwonlyargcount", "co_argcount != 1",
            "_PyThreadState_HasStackSpace",
        ),
        "getattribute-function-version-macro": (
            "tp_version_tag", "IS_PEP523_HOOKED",
            "func_version != func_version", "_PyThreadState_HasStackSpace",
        ),
        "getattribute-function-version-monolithic-tier1": (
            "tstate -> interp -> eval_frame", "tp_version_tag",
            "func_version != func_version", "_PyThreadState_HasStackSpace",
        ),
    }[protocol]
    for fragment in execution_fragments:
        if not any(fragment in guard for guard in execution_guards):
            raise CacheConstructionCodegenError(
                f"{construction.target_opcode} lost execution guard {fragment}"
            )
    return protocol


def generate_cache_construction_rocq(report: CacheConstructionReport) -> str:
    constructions = {
        construction.descriptor_case: construction
        for construction in report.constructions
    }
    if set(constructions) != set(EXPECTED_BINDINGS_BY_CASE):
        raise CacheConstructionCodegenError(
            "LOAD_ATTR callable construction target set changed"
        )
    protocols = {
        descriptor_case: _validate_construction(construction)
        for descriptor_case, construction in constructions.items()
    }

    property_construction = constructions["PROPERTY"]
    getattribute = constructions["GETATTRIBUTE_IS_PYTHON_FUNCTION"]

    def metadata(prefix: str, construction: JoinedCacheConstruction) -> str:
        protocol = callable_construction_source_protocol(construction)
        return f'''  Definition {prefix}_descriptor_case : string :=
    {_rocq_string(construction.descriptor_case)}.
  Definition {prefix}_construction_line : nat :=
    {construction.construction_source_line}.
  Definition {prefix}_install_line : nat :=
    {construction.install_source_line}.
  Definition {prefix}_failure_checks : list string :=
    {_string_list([check.condition for check in construction.failure_checks])}.
  Definition {prefix}_cache_offsets : list nat :=
    {_nat_list([binding.offset for binding in construction.cache_bindings])}.
  Definition {prefix}_cache_sizes : list nat :=
    {_nat_list([binding.size for binding in construction.cache_bindings])}.
  Definition {prefix}_layout_fields : list string :=
    {_string_list([binding.layout_field for binding in construction.cache_bindings])}.
  Definition {prefix}_written_values : list string :=
    {_string_list([binding.written_value for binding in construction.cache_bindings])}.
  Definition {prefix}_execution_names : list string :=
    {_string_list([binding.execution_name for binding in construction.cache_bindings])}.
  Definition {prefix}_source_protocol : string :=
    {_rocq_string(protocol)}.
'''

    if protocols["PROPERTY"] == "property-live-code-shape-tier1":
        if protocols["GETATTRIBUTE_IS_PYTHON_FUNCTION"] != (
            "getattribute-function-version-monolithic-tier1"
        ):
            raise CacheConstructionCodegenError(
                "unsupported mixed callable LOAD_ATTR source protocols"
            )
        return f'''(** Generated from CPython cache construction and execution IR.
    The property and overridden-getattribute routes use distinct source
    protocols and are deliberately not collapsed into one cache model.
    {report.cpython_version} ({report.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.
From CRIS.cpython_load_attr_callable.generated Require Import
  LoadAttrVersionInvalidationExtracted.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrCallableConstructionExtracted.
  Import CPythonLoadAttrCallable LoadAttrVersionInvalidationExtracted.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition construction_source : string :=
    {_rocq_string(report.construction_source_file)}.
  Definition layout_source : string := {_rocq_string(report.layout_source_file)}.
  Definition cache_type : string := "_PyLoadMethodCache".
  Definition cache_size : nat := 9.

{metadata('property', property_construction)}
{metadata('getattribute', getattribute)}
  (** CPython 3.14's property route has no physical function-version cache
      entry.  Its source certificate therefore consumes the separate live
      code-shape construction and invalidation contract. *)
  Definition PropertyInput : Type := PropertyCodeShapeInstalledInput.
  Definition property_source_state (input : PropertyInput) : State :=
    property_installed_state input.
  Definition property_source_cache (input : PropertyInput)
      : PropertyCodeShapeCache :=
    property_installed_cache input.

  Theorem property_source_installed_cache_sound :
    forall input,
      property_code_shape_cache_sound
        (property_source_cache input) (property_source_state input).
  Proof. apply property_input_cache_sound. Qed.

  (** The overridden-[__getattribute__] sibling still installs and checks a
      function version.  Its types are specialized to [KGetAttribute], so
      this theorem cannot be used as a property certificate. *)
  Definition GetAttributeConstruction : Type :=
    CallableConstruction KGetAttribute.

  Definition getattribute_source_descriptor_analysis
      (construction : GetAttributeConstruction)
      : DescriptorAnalysis KGetAttribute construction :=
    canonical_descriptor_analysis KGetAttribute construction.

  Definition getattribute_source_invalidation_contract
      (construction : GetAttributeConstruction) : Prop :=
    remaining_invalidation_contract KGetAttribute construction.

  Record GetAttributeInput : Type := {{
    getattribute_input_construction : GetAttributeConstruction;
    getattribute_input_state : State;
    getattribute_input_invalidation :
      getattribute_source_invalidation_contract
        getattribute_input_construction;
  }}.

  Definition getattribute_source_cache (input : GetAttributeInput) : Cache :=
    install_callable_cache (getattribute_input_construction input).

  Theorem getattribute_source_descriptor_case_sound :
    forall construction : GetAttributeConstruction,
      analyzed_behavior KGetAttribute construction
        (getattribute_source_descriptor_analysis construction) =
      behavior_for KGetAttribute
        (captured_function KGetAttribute construction).
  Proof. reflexivity. Qed.

  Theorem getattribute_source_installed_cache_sound :
    forall construction : GetAttributeConstruction,
      getattribute_source_invalidation_contract construction ->
      forall s,
        callable_cache_sound KGetAttribute
          (install_callable_cache construction) s.
  Proof.
    intros construction Hinvalidation.
    apply (installed_callable_cache_sound KGetAttribute construction
      (getattribute_source_descriptor_analysis construction)).
    apply remaining_boundary_is_explicit.
    exact Hinvalidation.
  Qed.

  Theorem getattribute_input_cache_sound :
    forall input,
      callable_cache_sound KGetAttribute
        (getattribute_source_cache input) (getattribute_input_state input).
  Proof.
    intros input. apply getattribute_source_installed_cache_sound.
    exact (getattribute_input_invalidation input).
  Qed.
End LoadAttrCallableConstructionExtracted.

Print Assumptions
  LoadAttrCallableConstructionExtracted.property_source_installed_cache_sound.
Print Assumptions
  LoadAttrCallableConstructionExtracted.getattribute_source_descriptor_case_sound.
Print Assumptions
  LoadAttrCallableConstructionExtracted.getattribute_source_installed_cache_sound.
Print Assumptions
  LoadAttrCallableConstructionExtracted.getattribute_input_cache_sound.
'''

    if protocols != {
        "PROPERTY": "property-function-version-macro",
        "GETATTRIBUTE_IS_PYTHON_FUNCTION": (
            "getattribute-function-version-macro"
        ),
    }:
        raise CacheConstructionCodegenError(
            "unsupported callable LOAD_ATTR source protocol combination"
        )

    return f'''(** Generated from CPython cache construction and execution IR.
    {report.cpython_version} ({report.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.
From CRIS.cpython_load_attr_callable.generated Require Import
  LoadAttrVersionInvalidationExtracted.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrCallableConstructionExtracted.
  Import CPythonLoadAttrCallable LoadAttrVersionInvalidationExtracted.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition construction_source : string :=
    {_rocq_string(report.construction_source_file)}.
  Definition layout_source : string := {_rocq_string(report.layout_source_file)}.
  Definition cache_type : string := "_PyLoadMethodCache".
  Definition cache_size : nat := 9.

{metadata('property', property_construction)}
{metadata('getattribute', getattribute)}
  (** The extractor has checked the descriptor switch case and that the C
      producer writes exactly the three physical fields consumed by the
      bytecode guards.  The canonical analysis therefore encodes descriptor
      classification; only type-version invalidation remains a premise. *)
  Definition source_descriptor_analysis kind
      (construction : CallableConstruction kind)
      : DescriptorAnalysis kind construction :=
    canonical_descriptor_analysis kind construction.

  Definition source_invalidation_contract kind
      (construction : CallableConstruction kind) : Prop :=
    remaining_invalidation_contract kind construction.

  Record InstalledInput (kind : call_kind) : Type := {{
    installed_construction : CallableConstruction kind;
    installed_state : State;
    installed_invalidation_contract :
      source_invalidation_contract kind installed_construction;
  }}.

  Arguments installed_construction {{kind}} _.
  Arguments installed_state {{kind}} _.
  Arguments installed_invalidation_contract {{kind}} _.

  Definition installed_cache {{kind}} (input : InstalledInput kind) : Cache :=
    install_callable_cache (installed_construction input).

  Theorem source_descriptor_case_sound :
    forall kind (construction : CallableConstruction kind),
      analyzed_behavior kind construction
        (source_descriptor_analysis kind construction) =
      behavior_for kind (captured_function kind construction).
  Proof. reflexivity. Qed.

  Theorem source_installed_cache_sound :
    forall kind (construction : CallableConstruction kind),
      source_invalidation_contract kind construction ->
      forall s,
        callable_cache_sound kind (install_callable_cache construction) s.
  Proof.
    intros kind construction Hinvalidation.
    apply (installed_callable_cache_sound kind construction
      (source_descriptor_analysis kind construction)).
    apply remaining_boundary_is_explicit.
    exact Hinvalidation.
  Qed.
End LoadAttrCallableConstructionExtracted.

Print Assumptions
  LoadAttrCallableConstructionExtracted.source_descriptor_case_sound.
Print Assumptions
  LoadAttrCallableConstructionExtracted.source_installed_cache_sound.
'''


def generate_cache_construction_capability_rocq(
    report: CacheConstructionReport,
) -> str:
    """Render one callable LOAD_ATTR producer without sibling metadata."""

    if len(report.constructions) != 1:
        raise CacheConstructionCodegenError(
            "callable LOAD_ATTR capability report must contain one route"
        )
    construction = report.constructions[0]
    protocol = _validate_construction(construction)
    modules = {
        "PROPERTY": "LoadAttrPropertyConstructionExtracted",
        "GETATTRIBUTE_IS_PYTHON_FUNCTION": (
            "LoadAttrGetAttributeConstructionExtracted"
        ),
    }
    prefixes = {
        "PROPERTY": "property",
        "GETATTRIBUTE_IS_PYTHON_FUNCTION": "getattribute",
    }
    try:
        module = modules[construction.descriptor_case]
        prefix = prefixes[construction.descriptor_case]
    except KeyError as error:  # pragma: no cover - validator rejects first.
        raise CacheConstructionCodegenError(
            "unsupported callable LOAD_ATTR capability"
        ) from error
    metadata = f'''  Definition {prefix}_descriptor_case : string :=
    {_rocq_string(construction.descriptor_case)}.
  Definition {prefix}_construction_line : nat :=
    {construction.construction_source_line}.
  Definition {prefix}_install_line : nat :=
    {construction.install_source_line}.
  Definition {prefix}_failure_checks : list string :=
    {_string_list([check.condition for check in construction.failure_checks])}.
  Definition {prefix}_cache_offsets : list nat :=
    {_nat_list([binding.offset for binding in construction.cache_bindings])}.
  Definition {prefix}_cache_sizes : list nat :=
    {_nat_list([binding.size for binding in construction.cache_bindings])}.
  Definition {prefix}_layout_fields : list string :=
    {_string_list([binding.layout_field for binding in construction.cache_bindings])}.
  Definition {prefix}_written_values : list string :=
    {_string_list([binding.written_value for binding in construction.cache_bindings])}.
  Definition {prefix}_execution_names : list string :=
    {_string_list([binding.execution_name for binding in construction.cache_bindings])}.
  Definition {prefix}_source_protocol : string := {_rocq_string(protocol)}.
'''
    if protocol == "property-live-code-shape-tier1":
        return f'''(** Generated from CPython's source-isolated property route.
    This protocol caches no function version and rechecks live code shape.
    {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrCallable.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition construction_source : string :=
    {_rocq_string(report.construction_source_file)}.
  Definition layout_source : string := {_rocq_string(report.layout_source_file)}.
  Definition cache_type : string := "_PyLoadMethodCache".
  Definition cache_size : nat := 9.

{metadata}
  Definition Input : Type := PropertyCodeShapeInstalledInput.
  Definition installed_state (input : Input) : State :=
    property_installed_state input.
  Definition installed_cache (input : Input) : PropertyCodeShapeCache :=
    property_installed_cache input.

  Theorem input_installed_cache_sound :
    forall input,
      property_code_shape_cache_sound
        (installed_cache input) (installed_state input).
  Proof. apply property_input_cache_sound. Qed.
End {module}.

Print Assumptions {module}.input_installed_cache_sound.
'''
    return f'''(** Generated from one source-isolated callable LOAD_ATTR route.
    {report.cpython_version} ({report.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.
From CRIS.cpython_load_attr_callable.generated Require Import
  LoadAttrVersionInvalidationExtracted.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrCallable LoadAttrVersionInvalidationExtracted.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition construction_source : string :=
    {_rocq_string(report.construction_source_file)}.
  Definition layout_source : string := {_rocq_string(report.layout_source_file)}.
  Definition cache_type : string := "_PyLoadMethodCache".
  Definition cache_size : nat := 9.

{metadata}
  Definition source_descriptor_analysis kind
      (construction : CallableConstruction kind)
      : DescriptorAnalysis kind construction :=
    canonical_descriptor_analysis kind construction.

  Definition source_invalidation_contract kind
      (construction : CallableConstruction kind) : Prop :=
    remaining_invalidation_contract kind construction.

  Record InstalledInput (kind : call_kind) : Type := {{
    installed_construction : CallableConstruction kind;
    installed_state : State;
    installed_invalidation_contract :
      source_invalidation_contract kind installed_construction;
  }}.

  Arguments installed_construction {{kind}} _.
  Arguments installed_state {{kind}} _.
  Arguments installed_invalidation_contract {{kind}} _.

  Definition installed_cache {{kind}} (input : InstalledInput kind) : Cache :=
    install_callable_cache (installed_construction input).

  Theorem source_descriptor_case_sound :
    forall kind (construction : CallableConstruction kind),
      analyzed_behavior kind construction
        (source_descriptor_analysis kind construction) =
      behavior_for kind (captured_function kind construction).
  Proof. reflexivity. Qed.

  Theorem source_installed_cache_sound :
    forall kind (construction : CallableConstruction kind),
      source_invalidation_contract kind construction ->
      forall s,
        callable_cache_sound kind (install_callable_cache construction) s.
  Proof.
    intros kind construction Hinvalidation.
    apply (installed_callable_cache_sound kind construction
      (source_descriptor_analysis kind construction)).
    apply remaining_boundary_is_explicit.
    exact Hinvalidation.
  Qed.

  Theorem input_installed_cache_sound :
    forall kind (input : InstalledInput kind),
      callable_cache_sound kind (installed_cache input)
        (installed_state input).
  Proof.
    intros kind input.
    apply source_installed_cache_sound.
    exact (installed_invalidation_contract input).
  Qed.
End {module}.

Print Assumptions {module}.source_descriptor_case_sound.
Print Assumptions {module}.source_installed_cache_sound.
Print Assumptions {module}.input_installed_cache_sound.
'''
