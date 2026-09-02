from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools.cpython_specialize import compcert_bridge
from tools.cpython_specialize.compcert_bridge import (
    CompCertBridgeError,
    CompCertToolchain,
    build_compact_binary_clight_evidence,
    build_consuming_float_binary_clight_evidence,
    build_float_binary_clight_evidence,
    build_guard_selected_call_periodic_clight_evidence,
    build_guard_selected_non_python_call_clight_evidence,
    build_guard_selected_iterator_clight_evidence,
    build_guarded_unary_clight_evidence,
    build_int_truth_clight_evidence,
    build_natural_measure_source_profile,
    build_singleton_truth_clight_evidence,
    build_shared_leaf_clight_evidence,
    build_unicode_add_clight_evidence,
    build_unicode_inplace_add_clight_evidence,
    derive_compcert_helper_semantic_contract,
    render_compact_helper_slice,
    render_compact_helper_certificate,
    render_guard_selected_for_iter_generator_slice,
    render_guard_selected_call_periodic_slice,
    render_guard_selected_non_python_call_slice,
    render_guard_selected_frame_transfer_certificate,
    render_guard_selected_iterator_certificate,
    render_guard_selected_send_generator_slice,
    render_guarded_generic_slice,
    validate_compact_binary_clight_evidence,
    validate_compact_binary_macro_binding,
    validate_compact_boxer_coupling_source_profile,
    validate_compact_stackref_observation_source_profile,
    validate_consuming_float_binary_clight_evidence,
    validate_consuming_float_binary_macro_binding,
    validate_float_binary_clight_evidence,
    validate_float_binary_macro_binding,
    validate_guard_selected_call_periodic_clight_evidence,
    validate_guard_selected_call_periodic_macro_binding,
    validate_guard_selected_non_python_call_clight_evidence,
    validate_guard_selected_non_python_call_macro_binding,
    validate_guard_selected_frame_transfer_clight_evidence,
    validate_guard_selected_frame_transfer_macro_binding,
    validate_guard_selected_iterator_clight_evidence,
    validate_guard_selected_iterator_macro_binding,
    validate_guarded_unary_clight_evidence,
    validate_guarded_unary_macro_binding,
    validate_int_truth_clight_evidence,
    validate_int_truth_macro_binding,
    validate_singleton_truth_clight_evidence,
    validate_singleton_truth_macro_binding,
    validate_shared_leaf_clight_evidence,
    validate_unicode_add_clight_evidence,
    validate_unicode_add_macro_binding,
    validate_unicode_inplace_add_clight_evidence,
    validate_unicode_inplace_add_macro_binding,
)
from tools.cpython_specialize.compcert_evidence_factory import (
    ALLOWED_FINAL_SPECIALIZATION_AXIOMS,
    CompCertEvidenceFactoryError,
    build_guard_selected_compcert_evidence,
    compile_compcert_specialization_artifact,
    compcert_capability,
)
from tools.cpython_specialize.call_builtin_payload_compcert import (
    render_guard_selected_call_payload_certificate,
    render_guard_selected_call_payload_slice,
)
from tools.cpython_specialize.extractor import (
    analyze_cpython,
    analyze_cpython_source_file,
    extract_from_session,
)
from tools.cpython_specialize.generic_path_ir import (
    ContentAddressedSourceSpan,
    GenericPathIR,
    GenericPathStep,
    SemanticFrontierItem,
    SpecializationContext,
)
from tools.cpython_specialize.guarded_observation_ir import (
    lower_guarded_unary_observation,
)
from tools.cpython_specialize.generated_tier1_ir import (
    GENERATED_CONSUMING_BINARY_POSTLUDE_KIND,
    GENERATED_GUARDED_UNARY_TRUTH_POSTLUDE_KIND,
    GENERATED_RETAINED_BINARY_POSTLUDE_KIND,
    GeneratedTier1IRError,
    extract_generated_tier1_binary_postlude,
    extract_generated_tier1_unary_postlude,
    validate_generated_tier1_binary_postlude,
    validate_generated_tier1_unary_postlude,
)
from tools.cpython_specialize.unicode_inplace_observation_ir import (
    UnicodeInplaceObservationIRError,
    canonical_unicode_copy_kernel,
    canonical_unicode_data_layout,
    canonical_unicode_length_projection,
    canonical_unicode_segment_projection,
    lower_append_length_projection,
    lower_append_segment_projection,
    lower_append_value_observation,
    lower_concat_length_projection,
    lower_concat_segment_projection,
    lower_concat_value_observation,
    lower_unicode_copy_kernel,
    lower_unicode_data_layout,
    lower_unicode_resize_allocator,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.get_iter_construction import (
    build_get_iter_construction_report,
)
from tools.cpython_specialize.for_iter_construction import (
    build_for_iter_construction_report,
)
from tools.cpython_specialize.send_construction import (
    build_send_construction_report,
)
from tools.cpython_specialize.call_capability_construction import (
    build_builtin_fast_call_construction_report,
    build_method_descriptor_call_construction_report,
)
from tools.cpython_specialize.call_non_python_component_construction import (
    build_non_python_general_call_construction_report,
)
from tools.cpython_specialize.guard_repair_materialization import (
    GuardRepairMaterializationError,
    certify_frame_transfer_compcert_repair,
    certify_inline_exit_guard_repair,
    preflight_frame_transfer_recursion_guard_insertion,
    preflight_inline_exit_guard_insertion,
    prove_frame_transfer_recursion_guard_repair,
    validate_frame_transfer_compcert_repair,
)
from tools.cpython_specialize.source_effect_ir import (
    SourceEffect,
    SourceEffectIndex,
)
from tools.cpython_specialize.templates import build_proof_plan, instantiate_rocq
from tools.cpython_specialize.templates.cli import main as template_cli_main
from tools.cpython_specialize.templates.schema import MatchStatus, TrustStatus
from tools.cpython_specialize.templates.contract_lint import (
    ContractLintSeverity,
    lint_selected_contracts,
)
from tools.cpython_specialize.templates.template_soundness import (
    TemplateSoundnessError,
    validate_generated_template_instantiation,
)
from tools.cpython_specialize.templates.evidence import (
    call_non_python_construction_evidence,
    generic_operation_evidence,
    send_construction_evidence,
)
from tools.cpython_specialize.generic_path_ir import (
    extract_always_true_guard_directed_generic_path,
    extract_construction_guard_directed_generic_path,
    extract_guard_directed_generic_path,
    extract_truthiness_guard_directed_generic_path,
)
from tools.cpython_specialize.unicode_add_construction import (
    build_unicode_add_construction_report,
)
from tools.cpython_specialize.templates.evidence import (
    always_true_construction_evidence,
    call_builtin_construction_evidence,
    call_method_descriptor_construction_evidence,
    for_iter_construction_evidence,
    get_iter_construction_evidence,
    truthiness_evidence,
    unicode_add_construction_evidence,
)
from tools.cpython_specialize.to_bool_construction import (
    build_to_bool_always_true_construction_report,
)


GENERIC_SUBTRACT = """static PyLongObject *
long_sub(PyLongObject *a, PyLongObject *b)
{
    if (_PyLong_BothAreCompact(a, b)) {
        return _PyLong_FromSTwoDigits(medium_value(a) - medium_value(b));
    }
    return x_sub(a, b);
}"""


def _generic_path(source: str, operation: str = "subtract") -> GenericPathIR:
    lines = source.splitlines()
    span = ContentAddressedSourceSpan(
        source_file="Objects/longobject.c",
        start_line=1,
        end_line=len(lines),
        content_sha256=sha256("\n".join(lines).encode()).hexdigest(),
    )
    step = GenericPathStep(
        kind="primitive-transition",
        transition=f"c-arithmetic:{operation}",
        branch_outcomes=("compact-pair:true",),
        input_roles=("decoded-left", "decoded-right"),
        output_roles=("boxed-exact-int",),
        source_symbol="long_sub",
        source_span=span,
        semantic_sha256="step",
    )
    frontier = tuple(
        SemanticFrontierItem(
            primitive_kind=kind,
            contract_id=contract,
            resolution="reviewed-primitive-contract",
            source_symbol=symbol,
            source_span=span,
            semantic_sha256=kind,
        )
        for kind, contract, symbol in (
            ("payload-decoding", "cpython.long.payload-codec.v1", "medium_value"),
            (
                "result-boxing",
                "cpython.long.result-boxing.v1",
                "_PyLong_FromSTwoDigits",
            ),
        )
    )
    return GenericPathIR(
        schema_version=1,
        extraction_kind="guard-directed-relevant-path",
        context=SpecializationContext((), 0, 0, "context"),
        semantic_operation=operation,
        value_domain="exact-compact-int",
        input_arity=2,
        output_arity=1,
        steps=(step,),
        semantic_frontier=frontier,
        source_effect_semantic_hash="effects",
        source_content_hash="content",
        semantic_sha256="path",
        binding_sha256="binding",
    )


class CompCertHelperCoverageTests(unittest.TestCase):
    def test_every_extracted_helper_action_has_a_typed_capability(self) -> None:
        project = Path(__file__).resolve().parents[3]
        roots = tuple(
            root
            for root in (
                project.parent / "cpython-fresh-3.14-8ece4da",
                project.parent / "cpython-3.15.0b4",
            )
            if root.is_dir()
        )
        if not roots:
            self.skipTest("audited CPython source trees are unavailable")

        helper_actions: list[tuple[str, str, str]] = []
        uncovered: list[tuple[str, str, str]] = []
        unselected_generic_paths: list[tuple[str, str, str]] = []
        for root in roots:
            session = analyze_cpython(root)
            installations = build_installation_report(root)
            for opcode in session.specialization_names():
                rule = extract_from_session(session, opcode)
                helper = rule.fast_action.helper
                if helper is None:
                    continue
                generic_evidence = (
                    generic_operation_evidence(rule, installations)
                    if rule.family == "BINARY_OP"
                    else None
                )
                truth_evidence = (
                    truthiness_evidence(rule, installations)
                    if rule.family == "TO_BOOL"
                    else None
                )
                generic_path = None
                if generic_evidence is not None:
                    generic_path = extract_guard_directed_generic_path(
                        rule,
                        root,
                        generic_evidence.switch_cases,
                    )
                elif truth_evidence is not None:
                    generic_path = (
                        extract_truthiness_guard_directed_generic_path(
                            rule,
                            root,
                            truth_evidence,
                            defer_action_agreement_to_c=True,
                        )
                    )
                capability = compcert_capability(
                    rule,
                    generic_evidence=generic_evidence,
                    truth_evidence=truth_evidence,
                )
                helper_actions.append((root.name, opcode, helper))
                if capability is None:
                    uncovered.append((root.name, opcode, helper))
                expected_path_kind = (
                    "guard-directed-relevant-path"
                    if rule.family == "BINARY_OP"
                    else "guard-directed-source-effect-slice"
                )
                if (
                    generic_path is None
                    or generic_path.extraction_kind != expected_path_kind
                    or not generic_path.steps
                ):
                    unselected_generic_paths.append(
                        (root.name, opcode, helper)
                    )

        self.assertTrue(helper_actions)
        self.assertEqual(uncovered, [])
        self.assertEqual(unselected_generic_paths, [])


class GuardSelectedTypeFeatureExtractionTests(unittest.TestCase):
    @property
    def cpython(self) -> Path:
        return Path(os.environ["CPYTHON_ROOT"]).resolve()

    def test_extracts_exact_type_feature_and_slot_without_known_names(
        self,
    ) -> None:
        exact_type = compcert_bridge._configured_guard_exact_type_symbol(
            self.cpython,
            """
            {
                return arbitrary_exact_guard(value) &&
                       runtime_type(value) == &ArbitraryExactType;
            }
            """,
            guard_source_symbol="arbitrary_exact_guard",
        )
        self.assertEqual(exact_type, "ArbitraryExactType")

        indirect = SourceEffect(
            kind="call",
            ordinal=0,
            source_line=7,
            subject="selected_type -> arbitrary_slot",
        )
        path = compcert_bridge._configured_short_circuit_slot_path(
            self.cpython,
            """
            {
                RuntimeType *selected_type = load_runtime_type(value);
                return tests_capability(selected_type, CAPABILITY_BIT) &&
                       (selected_type->arbitrary_slot == 0 ||
                        selected_type->arbitrary_slot(value));
            }
            """,
            source_symbol="arbitrary_cleanup_predicate",
            parameters=("value",),
            indirect_effect=indirect,
        )
        self.assertIsNotNone(path)
        self.assertEqual(path.type_loader_symbol, "load_runtime_type")
        self.assertEqual(path.feature_predicate_symbol, "tests_capability")
        self.assertEqual(path.feature_expression, "CAPABILITY_BIT")
        self.assertEqual(path.slot_field, "arbitrary_slot")

        field = compcert_bridge._configured_feature_flags_field(
            self.cpython,
            """
            {
                return (selected_type->capability_bits & bit) != 0;
            }
            """,
            source_symbol="tests_capability",
            parameters=("selected_type", "bit"),
        )
        self.assertEqual(field, "capability_bits")

    def test_rejects_non_short_circuit_slot_path(self) -> None:
        indirect = SourceEffect(
            kind="call",
            ordinal=0,
            source_line=7,
            subject="selected_type -> arbitrary_slot",
        )
        path = compcert_bridge._configured_short_circuit_slot_path(
            self.cpython,
            """
            {
                RuntimeType *selected_type = load_runtime_type(value);
                return tests_capability(selected_type, CAPABILITY_BIT) ||
                       selected_type->arbitrary_slot(value);
            }
            """,
            source_symbol="arbitrary_cleanup_predicate",
            parameters=("value",),
            indirect_effect=indirect,
        )
        self.assertIsNone(path)


class MutableCallbackBoundaryExtractionTests(unittest.TestCase):
    @property
    def lexer(self):
        cpython = Path(os.environ["CPYTHON_ROOT"]).resolve()
        return analyze_cpython_source_file(
            cpython, cpython / "Python/bytecodes.c"
        ).analyzer.lexer

    @staticmethod
    def _source(*, forwarding: str = "selector, candidate") -> str:
        return f"""
            #define _ActiveCallbacks (runtime_state.active_callbacks)

            static void replace_selected(
                int selector, CallbackTable *candidate)
            {{
                switch (selector) {{
                case ARBITRARY_CALLBACK_DOMAIN:
                    _ActiveCallbacks = *candidate;
                    break;
                }}
            }}

            void PublicReplace(int selector, CallbackTable *candidate)
            {{
                replace_selected({forwarding});
            }}

            void CleanupPayload(void *payload)
            {{
                _ActiveCallbacks.release(
                    _ActiveCallbacks.cookie, payload);
            }}
        """

    def _extract(self, root: Path, source: str):
        objects = root / "Objects"
        include = root / "Include"
        objects.mkdir(parents=True)
        include.mkdir(parents=True)
        (include / "callbacks.h").write_text(
            """
            typedef struct {
                void *cookie;
                void *(*allocate)(void *cookie, unsigned long size);
                void (*release)(void *cookie, void *payload);
            } CallbackTable;
            """
        )
        source_path = objects / "runtime.c"
        source_path.write_text(source)
        index = SourceEffectIndex.build(
            root, self.lexer, ("Objects/runtime.c",)
        )
        caller = next(
            region
            for region in index.regions
            if region.provenance_name == "CleanupPayload"
        )
        order, effect = next(
            (order, effect)
            for order, effect in enumerate(caller.effects)
            if effect.kind == "call" and "." in effect.subject
        )
        draft_atom = compcert_bridge.CleanupReentrancyFrontierAtom(
            schema_version=(
                compcert_bridge
                .CLEANUP_REENTRANCY_FRONTIER_ATOM_SCHEMA_VERSION
            ),
            resolution="indirect-runtime-call",
            caller_region_semantic_sha256=caller.semantic_hash,
            effect_ordinal=order,
            effect_kind=effect.kind,
            semantic_subject=effect.semantic_subject,
            atomic_contract_id=effect.atomic_contract_id,
            atomic_contract_sha256=effect.atomic_contract_sha256,
            atomic_contract_observable=effect.atomic_contract_observable,
            semantic_branch_conditions=effect.semantic_branch_conditions,
            branch_directions=effect.branch_directions,
            source_symbol=effect.subject,
            source_file=caller.span.source_file,
            source_line=effect.source_line,
            source_definition_binding=None,
            semantic_sha256="",
        )
        atom = replace(
            draft_atom,
            semantic_sha256=draft_atom.expected_semantic_sha256(),
        )
        functions, macros = compcert_bridge._source_definition_locations(root)
        return compcert_bridge._build_mutable_callback_boundary_evidence(
            cpython_root=root,
            raw_index=index,
            reachable_regions=(caller,),
            atom=atom,
            function_locations=functions,
            macro_locations=macros,
            lexer=self.lexer,
        )

    def test_extracts_mutable_callback_boundary_without_cpython_names(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            evidence = self._extract(
                Path(temporary), self._source()
            )
        self.assertIsNotNone(evidence)
        evidence.validate()
        self.assertEqual(evidence.callback_field, "release")
        self.assertEqual(evidence.context_field, "cookie")
        self.assertEqual(
            evidence.selector_case, "ARBITRARY_CALLBACK_DOMAIN"
        )
        self.assertEqual(evidence.callback_record_type, "CallbackTable")
        self.assertEqual(
            evidence.carrier_definition_expression,
            "(runtime_state.active_callbacks)",
        )
        self.assertTrue(evidence.obligation_id.startswith(
            "cleanup-mutable-callback-noninterference:"
        ))

    def test_rejects_wrapper_that_does_not_forward_parameters(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            evidence = self._extract(
                Path(temporary),
                self._source(forwarding="candidate, selector"),
            )
        self.assertIsNone(evidence)


class GuardedGenericSliceTests(unittest.TestCase):
    def test_configured_function_fragment_rejects_controlled_call(self) -> None:
        source = (
            "int wrapper(void *obj)\n"
            "{\n"
            "    if (!PyObject_IS_GC(obj)) {\n"
            "        return 0;\n"
            "    }\n"
            "    return 1;\n"
            "}\n"
            "int PyObject_IS_GC(void *obj)\n"
            "{\n"
            "    return obj != 0;\n"
            "}\n"
        )
        fragment, start, end = (
            compcert_bridge._configured_function_fragment(
                source, "PyObject_IS_GC"
            )
        )
        self.assertEqual(fragment, "{\n    return obj != 0;\n}")
        self.assertEqual((start, end), (9, 11))
        with self.assertRaisesRegex(
            CompCertBridgeError,
            "missing or ambiguous",
        ):
            compcert_bridge._configured_function_fragment(
                source[: source.index("int PyObject_IS_GC")],
                "PyObject_IS_GC",
            )

    def test_function_binding_ignores_call_shaped_comments(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "Objects/runtime.c"
            source.parent.mkdir(parents=True)
            source.write_text(
                "void target(void *value)\n"
                "{\n"
                "    release(value);\n"
                "}\n\n"
                "void later(void *value)\n"
                "{\n"
                "    /* target(NULL) has no effect */\n"
                "    if (value == 0) {\n"
                "        return;\n"
                "    }\n"
                "}\n"
            )
            binding = compcert_bridge._last_source_function_binding(
                root, "Objects/runtime.c", "target"
            )
            self.assertEqual(binding[2:4], (2, 4))
            self.assertEqual(
                compcert_bridge._binding_text(root, binding),
                "{\n    release(value);\n}",
            )

    def test_definition_index_masks_comment_only_call_spellings(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "Objects/runtime.c"
            source.parent.mkdir(parents=True)
            source.write_text(
                "/* Call phantom() to release a value before entering "
                "the following block. */\n"
                "void actual(void)\n"
                "{\n"
                "}\n"
                "#define WRAPPED(value) actual()\n"
                "#define CALL_WRAPPED(value) \\\n"
                "    wrapped_call(value)\n"
                "int after_macro(void *value)\n"
                "{\n"
                "    return value != 0;\n"
                "}\n"
            )
            functions, macros = (
                compcert_bridge._source_definition_locations(root)
            )
            self.assertNotIn("phantom", functions)
            self.assertEqual(functions["actual"], ("Objects/runtime.c",))
            self.assertEqual(
                functions["after_macro"], ("Objects/runtime.c",)
            )
            self.assertEqual(macros["WRAPPED"], ("Objects/runtime.c",))
            self.assertEqual(
                macros["CALL_WRAPPED"], ("Objects/runtime.c",)
            )

    def test_configured_macro_build_requires_release_define(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "Makefile").write_text("OPT= -g -O0\n")
            with self.assertRaisesRegex(
                CompCertBridgeError, "not a release build"
            ):
                compcert_bridge._configured_c_preprocessor_defines(root)
            (root / "Makefile").write_text(
                "OPT= -DNDEBUG -DPy_TRACE_REFS=0 -O3\n"
            )
            binding, defines = (
                compcert_bridge._configured_c_preprocessor_defines(root)
            )
            self.assertEqual(binding[:4], ("Makefile:OPT", "Makefile", 1, 1))
            self.assertEqual(defines, ("NDEBUG", "Py_TRACE_REFS=0"))

    def test_direct_generic_expression_is_preserved_without_false_branch(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "Objects/longobject.c"
            source.parent.mkdir(parents=True)
            source.write_text(GENERIC_SUBTRACT)
            branch = compcert_bridge._extract_guarded_generic_branch(
                root, _generic_path(GENERIC_SUBTRACT)
            )
            rendered, function, bindings, direct = render_guarded_generic_slice(
                branch=branch
            )
            self.assertEqual(function, "_CRISGuarded_long_sub")
            self.assertEqual(bindings, ("a", "b", "guarded_result"))
            self.assertTrue(direct)
            self.assertIn(
                "return _PyLong_FromSTwoDigits(medium_value(a) - medium_value(b));",
                rendered,
            )
            self.assertNotIn("x_sub", rendered)

    def test_fast_operation_comes_from_body_not_helper_name(self) -> None:
        body = """{
            assert(_PyLong_BothAreCompact(a, b));
            stwodigits value = medium_value(a) + medium_value(b);
            return medium_from_stwodigits(value);
        }"""
        rendered, bindings, operation = render_compact_helper_slice(
            helper="_PyCompactLong_NameCarriesNoMeaning",
            body=body,
        )
        self.assertEqual(operation, "add")
        self.assertEqual(bindings, ("a", "b", "value"))
        self.assertIn("_PyCompactLong_NameCarriesNoMeaning", rendered)

    def test_generic_operation_must_match_selected_branch_operator(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "Objects/longobject.c"
            source.parent.mkdir(parents=True)
            source.write_text(GENERIC_SUBTRACT)
            with self.assertRaisesRegex(
                CompCertBridgeError,
                "operation disagrees with its selected C branch",
            ):
                compcert_bridge._extract_guarded_generic_branch(
                    root, _generic_path(GENERIC_SUBTRACT, operation="add")
                )

    def test_changed_generic_source_fails_content_binding(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "Objects/longobject.c"
            source.parent.mkdir(parents=True)
            source.write_text(GENERIC_SUBTRACT.replace("x_sub", "x_add"))
            with self.assertRaisesRegex(
                CompCertBridgeError, "generic source span is stale"
            ):
                compcert_bridge._extract_guarded_generic_branch(
                    root, _generic_path(GENERIC_SUBTRACT)
                )

    def test_guard_scoped_receipt_ignores_unreachable_false_branch(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "Objects/longobject.c"
            source.parent.mkdir(parents=True)
            mutated = GENERIC_SUBTRACT.replace("x_sub", "x_add")
            source.write_text(mutated)
            base = _generic_path(GENERIC_SUBTRACT)
            guarded_lines = GENERIC_SUBTRACT.splitlines()[3:6]
            guarded_span = ContentAddressedSourceSpan(
                source_file="Objects/longobject.c",
                start_line=4,
                end_line=6,
                content_sha256=sha256(
                    "\n".join(guarded_lines).encode()
                ).hexdigest(),
            )
            guarded_step = replace(
                base.steps[0], source_span=guarded_span
            )
            branch = compcert_bridge._extract_guarded_generic_branch(
                root, replace(base, steps=(guarded_step,))
            )
            self.assertEqual(branch.operation, "subtract")
            self.assertNotIn("x_add", branch.branch_text)

    def test_certificate_contains_fast_generic_and_relational_theorems(self) -> None:
        certificate = render_compact_helper_certificate(
            generated_module="FastClight",
            generic_generated_module="GenericClight",
            decoder_generated_module="DecoderClight",
            helper="_PyCompactLong_Add",
            generic_function="_CRISGuarded_long_add",
            generic_leaf="long_add",
            generic_boxer="_PyLong_FromSTwoDigits",
            operation="add",
            bindings=("a", "b", "v"),
            generic_bindings=("a", "b", "z"),
            generic_direct_box_expression=False,
        )
        self.assertIn("PyCompactLong_Add_clight_shape_observation", certificate)
        self.assertIn("CRISGuarded_long_add_clight_shape_observation", certificate)
        self.assertIn(
            "PyCompactLong_Add_clight_shape_guarded_generic_agreement",
            certificate,
        )
        self.assertIn(
            "Definition extracted_checked_pair : checked_compact_binary_pair",
            certificate,
        )
        self.assertIn("apply CBCCNamed", certificate)
        self.assertIn("PyLongSTwoDigitsObserver_clight_shape", certificate)
        self.assertIn(
            "PyLongSTwoDigitsObserver_clight_shape_memory_purity", certificate
        )
        self.assertIn("f__CRIS_observe_stwodigits", certificate)
        self.assertNotIn("f__CRIS_medium_value", certificate)
        self.assertIn("Definition extracted_fast_globalenv", certificate)
        self.assertIn("Definition extracted_generic_globalenv", certificate)
        self.assertIn(
            "Definition extracted_fast_boxer_function", certificate
        )
        self.assertIn(
            "Definition extracted_generic_boxer_function", certificate
        )
        self.assertIn("Theorem extracted_fast_boxer_clight_shape", certificate)
        self.assertIn(
            "Theorem extracted_generic_medium_clight_shape", certificate
        )
        self.assertIn(
            "Theorem extracted_generic_boxer_clight_shape", certificate
        )
        self.assertIn(
            "Theorem extracted_fast_decoder_globalenv_binding", certificate
        )
        self.assertIn(
            "Theorem extracted_generic_decoder_globalenv_binding", certificate
        )


@unittest.skipUnless(
    os.environ.get("CPYTHON_ROOT")
    and os.environ.get("COMPCERT_CLIGHTGEN")
    and os.environ.get("COMPCERT_COQC"),
    "real CPython and CompCert toolchain paths are required",
)
class CompCertBridgeIntegrationTests(unittest.TestCase):
    def test_decoder_digit_configuration_drift_fails_closed(self) -> None:
        cpython = Path(os.environ["CPYTHON_ROOT"])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            representation = root / "Include/cpython/longintrepr.h"
            port_header = root / "Include/pyport.h"
            object_header = root / "Include/object.h"
            runtime = root / "Objects/longobject.c"
            representation.parent.mkdir(parents=True)
            runtime.parent.mkdir(parents=True)
            shutil.copyfile(
                cpython / "Include/cpython/longintrepr.h", representation
            )
            port_source = (cpython / "Include/pyport.h").read_text()
            changed = port_source.replace(
                "#define PYLONG_BITS_IN_DIGIT 30",
                "#define PYLONG_BITS_IN_DIGIT 31",
                1,
            )
            self.assertNotEqual(port_source, changed)
            port_header.write_text(changed)
            shutil.copyfile(cpython / "Include/object.h", object_header)
            shutil.copyfile(cpython / "pyconfig.h", root / "pyconfig.h")
            shutil.copyfile(cpython / "Objects/longobject.c", runtime)
            with self.assertRaisesRegex(
                CompCertBridgeError,
                "source binding is missing: PYLONG_BITS_IN_DIGIT-default",
            ):
                compcert_bridge._compact_decoder_source_profile(
                    root, runtime_source_file="Objects/longobject.c"
                )

    def test_decoder_source_drift_fails_closed(self) -> None:
        cpython = Path(os.environ["CPYTHON_ROOT"])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            representation = root / "Include/cpython/longintrepr.h"
            port_header = root / "Include/pyport.h"
            object_header = root / "Include/object.h"
            runtime = root / "Objects/longobject.c"
            representation.parent.mkdir(parents=True)
            object_header.parent.mkdir(parents=True, exist_ok=True)
            runtime.parent.mkdir(parents=True)
            source = (
                cpython / "Include/cpython/longintrepr.h"
            ).read_text()
            changed = source.replace(
                "return sign * (Py_ssize_t)op->long_value.ob_digit[0];",
                "return sign + (Py_ssize_t)op->long_value.ob_digit[0];",
                1,
            )
            self.assertNotEqual(source, changed)
            representation.write_text(changed)
            shutil.copyfile(cpython / "Include/pyport.h", port_header)
            shutil.copyfile(cpython / "Include/object.h", object_header)
            shutil.copyfile(cpython / "pyconfig.h", root / "pyconfig.h")
            shutil.copyfile(cpython / "Objects/longobject.c", runtime)
            with self.assertRaisesRegex(
                CompCertBridgeError, "read-only release core"
            ):
                compcert_bridge._compact_decoder_source_profile(
                    root, runtime_source_file="Objects/longobject.c"
                )

    def test_boxer_coupling_source_drift_fails_closed(self) -> None:
        cpython = Path(os.environ["CPYTHON_ROOT"])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runtime_target = root / "Objects/longobject.c"
            freelist_target = root / "Include/internal/pycore_freelist.h"
            runtime_target.parent.mkdir(parents=True)
            freelist_target.parent.mkdir(parents=True)
            runtime_text = (cpython / "Objects/longobject.c").read_text()
            medium_start = runtime_text.index("_PyLong_FromMedium")
            allocation_start = runtime_text.index(
                "PyObject_Malloc(sizeof(PyLongObject))", medium_start
            )
            changed = (
                runtime_text[:allocation_start]
                + "PyObject_Malloc(sizeof(PyVarObject))"
                + runtime_text[
                    allocation_start
                    + len("PyObject_Malloc(sizeof(PyLongObject))") :
                ]
            )
            runtime_target.write_text(changed)
            shutil.copyfile(
                cpython / "Include/internal/pycore_freelist.h",
                freelist_target,
            )
            shutil.copyfile(
                cpython
                / "Include/internal/pycore_runtime_init_generated.h",
                root
                / "Include/internal/pycore_runtime_init_generated.h",
            )
            shutil.copyfile(
                cpython / "Include/internal/pycore_long.h",
                root / "Include/internal/pycore_long.h",
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "boxer coupling source profile changed"
            ):
                compcert_bridge._compact_boxer_coupling_source_profile(
                    root, runtime_source_file="Objects/longobject.c"
                )

    def test_large_boxer_source_drift_fails_closed(self) -> None:
        cpython = Path(os.environ["CPYTHON_ROOT"])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runtime_target = root / "Objects/longobject.c"
            freelist_target = root / "Include/internal/pycore_freelist.h"
            runtime_target.parent.mkdir(parents=True)
            freelist_target.parent.mkdir(parents=True)
            runtime_text = (cpython / "Objects/longobject.c").read_text()
            large_start = runtime_text.index("_PyLong_FromLarge")
            shift_start = runtime_text.index(
                "t >>= PyLong_SHIFT;", large_start
            )
            changed = (
                runtime_text[:shift_start]
                + "t >>= (PyLong_SHIFT - 1);"
                + runtime_text[shift_start + len("t >>= PyLong_SHIFT;") :]
            )
            runtime_target.write_text(changed)
            shutil.copyfile(
                cpython / "Include/internal/pycore_freelist.h",
                freelist_target,
            )
            shutil.copyfile(
                cpython
                / "Include/internal/pycore_runtime_init_generated.h",
                root
                / "Include/internal/pycore_runtime_init_generated.h",
            )
            shutil.copyfile(
                cpython / "Include/internal/pycore_long.h",
                root / "Include/internal/pycore_long.h",
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "boxer coupling source profile changed"
            ):
                compcert_bridge._compact_boxer_coupling_source_profile(
                    root, runtime_source_file="Objects/longobject.c"
                )

    def test_small_provider_source_drift_fails_closed(self) -> None:
        cpython = Path(os.environ["CPYTHON_ROOT"])
        runtime_text = (cpython / "Objects/longobject.c").read_text()
        changed = runtime_text.replace(
            "_PY_NSMALLNEGINTS + ival",
            "_PY_NSMALLNEGINTS - ival",
            1,
        )
        self.assertNotEqual(runtime_text, changed)
        with self.assertRaisesRegex(
            CompCertBridgeError, "boxer coupling source profile changed"
        ):
            compcert_bridge._compact_boxer_coupling_source_profile(
                cpython,
                runtime_source_file="Objects/longobject.c",
                runtime_text=changed,
            )

    def test_mutable_allocator_dispatch_drift_fails_closed(self) -> None:
        cpython = Path(os.environ["CPYTHON_ROOT"])
        allocator = (cpython / "Objects/obmalloc.c").read_text()
        changed = allocator.replace(
            "return _PyObject.malloc(_PyObject.ctx, size);",
            "return NULL;",
            1,
        )
        self.assertNotEqual(allocator, changed)
        with self.assertRaisesRegex(
            CompCertBridgeError,
            "object allocator callback dispatch source profile changed",
        ):
            compcert_bridge._compact_boxer_coupling_source_profile(
                cpython,
                runtime_source_file="Objects/longobject.c",
                allocator_text=changed,
            )

    def test_range_boxing_null_error_control_drift_fails_closed(self) -> None:
        cpython = Path(os.environ["CPYTHON_ROOT"])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            required = (
                "Objects/longobject.c",
                "Objects/exceptions.c",
                "Python/errors.c",
                "Include/internal/pycore_pyerrors.h",
            )
            for source_file in required:
                target = root / source_file
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(cpython / source_file, target)
            errors = root / "Python/errors.c"
            source = errors.read_text()
            changed = source.replace(
                "tstate->current_exception = exc;",
                "tstate->current_exception = NULL;",
                1,
            )
            self.assertNotEqual(source, changed)
            errors.write_text(changed)
            with self.assertRaisesRegex(
                CompCertBridgeError,
                "range integer boxing NULL/error source control changed",
            ):
                compcert_bridge._range_boxing_null_error_source_receipt(
                    root
                )

    def test_stackref_observer_source_drift_fails_closed(self) -> None:
        cpython = Path(os.environ["CPYTHON_ROOT"])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            required = (
                "Include/internal/pycore_stackref.h",
                "Include/internal/pycore_structs.h",
                "Include/object.h",
                "Include/refcount.h",
                "pyconfig.h",
            )
            for source_file in required:
                source = cpython / source_file
                if not source.is_file():
                    continue
                target = root / source_file
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
            stackref = root / "Include/internal/pycore_stackref.h"
            source = stackref.read_text()
            before, separator, after = source.rpartition(
                "return BITS_TO_PTR_MASKED(ref);"
            )
            self.assertTrue(separator)
            stackref.write_text(
                before + "return BITS_TO_PTR(ref);" + after
            )
            with self.assertRaisesRegex(
                CompCertBridgeError,
                "configured _PyStackRef observation quotient changed",
            ):
                compcert_bridge._compact_stackref_observation_source_profile(
                    root
                )

    def test_stackref_carrier_width_drift_fails_closed(self) -> None:
        cpython = Path(os.environ["CPYTHON_ROOT"])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            required = (
                "Include/internal/pycore_stackref.h",
                "Include/internal/pycore_structs.h",
                "Include/object.h",
                "Include/refcount.h",
                "pyconfig.h",
            )
            for source_file in required:
                source = cpython / source_file
                if not source.is_file():
                    continue
                target = root / source_file
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
            structs = root / "Include/internal/pycore_structs.h"
            source = structs.read_text()
            changed = source.replace(
                "uintptr_t bits;", "uint32_t bits;", 1
            )
            self.assertNotEqual(source, changed)
            structs.write_text(changed)
            with self.assertRaisesRegex(
                CompCertBridgeError,
                "_PyStackRef configured carrier is not uintptr_t-backed",
            ):
                compcert_bridge._compact_stackref_observation_source_profile(
                    root
                )

    def test_frame_stack_pointer_source_drift_fails_closed(self) -> None:
        cpython = Path(os.environ["CPYTHON_ROOT"])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for source_file in (
                "Include/internal/pycore_interpframe.h",
                "pyconfig.h",
            ):
                source = cpython / source_file
                target = root / source_file
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
            header = root / "Include/internal/pycore_interpframe.h"
            source = header.read_text()
            changed = source.replace(
                "frame->stackpointer = stack_pointer;",
                "frame->stackpointer = NULL;",
                1,
            )
            self.assertNotEqual(source, changed)
            header.write_text(changed)
            with self.assertRaisesRegex(
                CompCertBridgeError,
                "frame stack-pointer validity protocol changed",
            ):
                compcert_bridge._frame_stack_pointer_source_profile(root)

    def test_frame_helper_contract_is_compiled_from_source_body(self) -> None:
        cpython = Path(os.environ["CPYTHON_ROOT"])
        project = Path(__file__).resolve().parents[3]
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        profile = compcert_bridge._frame_stack_pointer_source_profile(
            cpython
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            generated = output / "generated"
            common = output / "common"
            generated.mkdir()
            common.mkdir()
            common_source = (
                project
                / "tools/cpython_specialize/compcert/"
                "CompCertIdenticalActionObservation.v"
            )
            common_copy = common / common_source.name
            shutil.copyfile(common_source, common_copy)
            compcert_bridge._run(
                [
                    str(toolchain.coqc),
                    "-Q", str(common), "CRISCompCert",
                    common_copy.name,
                ],
                cwd=common,
            )
            evidence = (
                compcert_bridge.build_frame_stack_pointer_clight_evidence(
                    cpython_root=cpython,
                    profile=profile,
                    generated_dir=generated,
                    common_dir=common,
                    toolchain=toolchain,
                )
            )
            evidence.validate()
            self.assertEqual(
                evidence.status,
                "source-helper-clight-contract-kernel-checked",
            )
            self.assertEqual(
                evidence.source_function_bindings,
                tuple(
                    binding
                    for binding in profile.source_bindings
                    if binding[0] != "configured-pyconfig"
                ),
            )
            self.assertIn(
                "extracted_frame_set_stackpointer_contract",
                (
                    generated
                    / "FrameStackPointerHelperClightCertificate.v"
                ).read_text(),
            )
            self.assertIn(
                evidence.rocq_setter_call_contract_theorem,
                (
                    generated
                    / "FrameStackPointerHelperClightCertificate.v"
                ).read_text(),
            )
            self.assertLessEqual(
                set(evidence.rocq_axioms),
                compcert_bridge._ALLOWED_COMPCERT_AXIOMS,
            )

    def test_stackref_close_xclose_identity_is_compiled_from_source(
        self,
    ) -> None:
        cpython = Path(os.environ["CPYTHON_ROOT"])
        project = Path(__file__).resolve().parents[3]
        session = analyze_cpython(cpython)
        installations = build_installation_report(cpython)
        rule = extract_from_session(session, "TO_BOOL_LIST")
        truth = truthiness_evidence(rule, installations)
        path = extract_truthiness_guard_directed_generic_path(
            rule,
            cpython,
            truth,
            defer_action_agreement_to_c=True,
        )
        observation_ir = lower_guarded_unary_observation(
            rule, cpython, path
        )
        generated_postlude = extract_generated_tier1_unary_postlude(
            cpython_root=cpython,
            fast_target=rule.name,
            generic_target=rule.deopt.target,
            fast_action_marker=rule.fast_action.uop,
            generic_action_marker="_" + rule.deopt.target,
            canonical_profile=compcert_bridge.GUARDED_UNARY_POSTLUDE_PROFILE,
        )
        cleanup = (
            compcert_bridge
            .build_generated_unary_cleanup_normalization_profile(
                cpython,
                observation_ir,
                generated_postlude,
            )
        )
        self.assertEqual(
            cleanup.normalization_kind,
            "nonnull-xclose-to-close-event",
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            generated = output / "generated"
            common = output / "common"
            generated.mkdir()
            common.mkdir()
            common_source = (
                project
                / "tools/cpython_specialize/compcert/"
                "CompCertIdenticalActionObservation.v"
            )
            common_copy = common / common_source.name
            shutil.copyfile(common_source, common_copy)
            compcert_bridge._run(
                [
                    str(toolchain.coqc),
                    "-Q", str(common), "CRISCompCert",
                    common_copy.name,
                ],
                cwd=common,
            )
            evidence = (
                compcert_bridge.build_stackref_cleanup_clight_evidence(
                    cpython_root=cpython,
                    profile=cleanup,
                    generated_postlude_ir=generated_postlude,
                    generated_dir=generated,
                    common_dir=common,
                    toolchain=toolchain,
                )
            )
            evidence.validate()
            certificate = (
                generated
                / "StackRefCleanupHelperClightCertificate.v"
            ).read_text()
            self.assertIn(
                evidence.rocq_function_identity_theorem, certificate
            )
            self.assertIn(
                evidence.rocq_execution_agreement_theorem, certificate
            )
            self.assertIn(
                evidence.rocq_fast_call_body_binding_theorem, certificate
            )
            self.assertIn(
                evidence.rocq_generic_call_body_binding_theorem, certificate
            )
            self.assertIn(
                evidence.rocq_canonical_call_body_binding_theorem,
                certificate,
            )
            self.assertIn(
                evidence.rocq_generated_call_execution_agreement_theorem,
                certificate,
            )
            self.assertIn(
                evidence.rocq_fast_canonical_execution_agreement_theorem,
                certificate,
            )
            self.assertEqual(
                tuple(
                    (side, symbol, content_hash)
                    for side, symbol, _file, _start, _end, content_hash
                    in evidence.generated_call_source_bindings
                ),
                (
                    (
                        "fast",
                        "PyStackRef_XCLOSE",
                        generated_postlude.fast
                        .cleanup_call_source_bindings[0].content_sha256,
                    ),
                    (
                        "generic",
                        "PyStackRef_CLOSE",
                        generated_postlude.generic
                        .cleanup_call_source_bindings[0].content_sha256,
                    ),
                ),
            )
            source_slice = (
                generated / "StackRefCleanupHelperClight.c"
            ).read_text()
            self.assertIn("PyStackRef_XCLOSE(value);", source_slice)
            self.assertIn("PyStackRef_CLOSE(value);", source_slice)
            self.assertIn(
                "void _CRISStackRefClose(_PyStackRef value)", source_slice
            )
            self.assertLessEqual(
                set(evidence.rocq_axioms),
                compcert_bridge._ALLOWED_COMPCERT_AXIOMS,
            )

    def test_add_contract_is_derived_without_human_helper_catalog(self) -> None:
        cpython = Path(os.environ["CPYTHON_ROOT"])
        project = Path(__file__).resolve().parents[3]
        session = analyze_cpython(cpython)
        installations = build_installation_report(cpython)
        rule = extract_from_session(session, "BINARY_OP_ADD_INT")
        generic_evidence = generic_operation_evidence(rule, installations)
        generic_path = extract_guard_directed_generic_path(
            rule, cpython, generic_evidence.switch_cases
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            evidence = build_compact_binary_clight_evidence(
                cpython_root=cpython,
                project_root=project,
                rule=rule,
                generic_path=generic_path,
                output_dir=Path(temporary),
                toolchain=toolchain,
            )
            validate_compact_binary_clight_evidence(evidence)
            validate_compact_binary_macro_binding(rule, evidence)
            validate_compact_boxer_coupling_source_profile(
                evidence.boxer_coupling_source_profile
            )
            validate_compact_stackref_observation_source_profile(
                evidence.stackref_observation_source_profile
            )
            self.assertEqual(
                tuple(
                    item[0]
                    for item in evidence.boxer_coupling_source_profile.source_bindings
                ),
                (
                    "medium_from_stwodigits",
                    "_PyLong_FromSTwoDigits",
                    "_PyLong_FromMedium",
                    "_PyLong_FromLarge",
                    "is_medium_int",
                    "get_small_int",
                    "IS_SMALL_INT",
                    "_PY_IS_SMALL_INT",
                    "_PyLong_SMALL_INTS",
                    "_Py_small_ints_INIT",
                    "_PyLong_DIGIT_INIT",
                    "IMMORTALITY_BIT_MASK",
                    "_PY_NSMALLPOSINTS",
                    "_PY_NSMALLNEGINTS",
                    "_Py_FREELIST_POP",
                    "_PyFreeList_Pop",
                    "_PyLong_InitTag",
                    "TAG_FROM_SIGN_AND_SIZE",
                    "_PyLong_SetSignAndDigitCount",
                    "PyObject_Malloc",
                    "PyMem_SetAllocator",
                    "set_allocator_unlocked",
                ),
            )
            self.assertEqual(
                evidence.common_runtime_atoms,
                compcert_bridge.COMPACT_RUNTIME_ATOMS,
            )
            self.assertEqual(
                evidence.common_runtime_proof_obligations,
                (),
            )
            self.assertEqual(
                evidence.strict_runtime_proof_obligations,
                ("three-run-runtime-observation-coupling",),
            )
            self.assertEqual(
                evidence.resource_observation_policy,
                compcert_bridge.COMPACT_RESOURCE_OBSERVATION_POLICY_ID,
            )
            self.assertEqual(
                len(evidence.rocq_runtime_atom_binding_theorems), 8
            )
            self.assertEqual(
                evidence.rocq_small_provider_shape_theorems,
                (
                    "extracted_fast_small_provider_clight_shape",
                    "extracted_generic_small_provider_clight_shape",
                ),
            )
            self.assertEqual(
                evidence.rocq_small_provider_globalenv_binding_theorems,
                (
                    "extracted_fast_small_provider_globalenv_binding",
                    "extracted_generic_small_provider_globalenv_binding",
                ),
            )
            self.assertEqual(
                evidence.rocq_writer_shape_theorems,
                (
                    "extracted_fast_medium_writer_clight_shape",
                    "extracted_generic_medium_writer_clight_shape",
                    "extracted_generic_large_writer_clight_shape",
                ),
            )
            self.assertEqual(
                evidence.rocq_writer_globalenv_binding_theorems,
                (
                    "extracted_fast_medium_writer_globalenv_binding",
                    "extracted_generic_medium_writer_globalenv_binding",
                    "extracted_generic_large_writer_globalenv_binding",
                ),
            )
            self.assertEqual(
                evidence.rocq_writer_layout_receipt_theorems,
                (
                    "extracted_fast_medium_writer_layout_receipt",
                    "extracted_generic_medium_writer_layout_receipt",
                    "extracted_generic_large_writer_layout_receipt",
                ),
            )
            self.assertEqual(
                evidence.rocq_writer_identifier_wellformed_theorems,
                (
                    "extracted_fast_medium_writer_identifiers_well_formed",
                    "extracted_generic_medium_writer_identifiers_well_formed",
                    "extracted_generic_large_writer_identifiers_well_formed",
                    "extracted_generic_large_boxer_identifiers_well_formed",
                ),
            )
            self.assertEqual(
                evidence.rocq_writer_internal_memory_contracts,
                (
                    "extracted_fast_medium_writer_internal_memory_contract",
                    "extracted_generic_medium_writer_internal_memory_contract",
                    "extracted_generic_large_writer_internal_memory_contract",
                ),
            )
            self.assertEqual(
                evidence.rocq_boxer_shape_theorems,
                (
                    "extracted_fast_boxer_clight_shape",
                    "extracted_generic_medium_clight_shape",
                    "extracted_generic_large_boxer_clight_shape",
                    "extracted_generic_boxer_clight_shape",
                ),
            )
            self.assertEqual(
                evidence.rocq_boxer_globalenv_binding_theorems,
                (
                    "extracted_fast_boxer_globalenv_binding",
                    "extracted_generic_medium_boxer_globalenv_binding",
                    "extracted_generic_large_boxer_globalenv_binding",
                    "extracted_generic_boxer_globalenv_binding",
                ),
            )
            self.assertNotIn(
                "medium_from_stwodigits/"
                "result-boxing-or-non-raising-fallback",
                evidence.common_runtime_atoms,
            )
            self.assertEqual(
                evidence.boxer_coupling_source_profile.small_int_range,
                (-5, 1025),
            )
            self.assertEqual(
                evidence.boxer_coupling_source_profile.medium_int_parameters,
                (1073741823, 2147483647),
            )
            self.assertEqual(
                evidence.boxer_coupling_source_profile.strict_resource_observation_status,
                "requires-explicit-failure-stability-policy-or-C-fix",
            )
            self.assertEqual(
                evidence.boxer_coupling_source_profile.rocq_transient_failure_counterexample_theorem,
                "compact_transient_allocation_failure_counterexample",
            )
            self.assertEqual(
                evidence.stackref_observation_source_profile.constructors,
                (
                    (
                        "PyStackRef_FromPyObjectBorrow",
                        "object(pointer,true)",
                    ),
                    (
                        "PyStackRef_FromPyObjectStealMortal",
                        "object(pointer,false)",
                    ),
                    (
                        "PyStackRef_FromPyObjectSteal",
                        "object(pointer,object-ob-flags-bit-0)",
                    ),
                ),
            )
            self.assertEqual(
                tuple(
                    item[0]
                    for item in evidence.decoder_source_profile.source_bindings
                ),
                (
                    "_PyLong_CompactValue",
                    "_PyLong_SIGN_MASK",
                    "_PyLong_NON_SIZE_BITS",
                    "configured-PYLONG_BITS_IN_DIGIT",
                    "PYLONG_BITS_IN_DIGIT-default",
                    "digit-30-types-and-shift",
                    "_PyLongValue",
                    "_longobject",
                    "PyObject_HEAD",
                    "_object",
                    "configured-SIZEOF_VOID_P",
                    "configured-Py_GIL_DISABLED",
                    "medium_value",
                ),
            )
            self.assertEqual(
                evidence.rocq_decoder_purity_theorem,
                "PyLongSTwoDigitsObserver_clight_shape_memory_purity",
            )
            self.assertEqual(
                evidence.rocq_result_bound_theorem,
                "extracted_guard_scoped_result_fits_two_digits",
            )
            self.assertEqual(
                evidence.rocq_release_decoder_shape_theorems,
                (
                    "PyLongReleaseCompactValue_clight_shape",
                    "extracted_fast_release_decoder_clight_shape",
                    "extracted_generic_release_decoder_clight_shape",
                ),
            )
            self.assertEqual(
                evidence.rocq_output_observer_globalenv_binding_theorem,
                "extracted_output_observer_globalenv_binding",
            )
            self.assertEqual(
                evidence.decoder_source_profile.input_decoder_role,
                "release-_PyLong_CompactValue-one-digit",
            )
            self.assertEqual(
                evidence.decoder_source_profile.output_observer_role,
                "signed-stwodigits-two-digit",
            )
            fallback_index = next(
                index
                for index, item in enumerate(rule.exits)
                if item.uop == rule.fast_action.uop
            )
            changed_exits = list(rule.exits)
            changed_exits[fallback_index] = replace(
                changed_exits[fallback_index],
                classification="allocation_failure",
            )
            with self.assertRaisesRegex(
                CompCertBridgeError,
                "does not bind the current fallback macro",
            ):
                validate_compact_binary_macro_binding(
                    replace(rule, exits=tuple(changed_exits)),
                    evidence,
                )
            derived = derive_compcert_helper_semantic_contract(
                rule, generic_path, evidence
            )
            self.assertEqual(
                derived.semantic_boundary, "compcert-clight-observation"
            )
            self.assertTrue(
                derived.semantic_id.startswith("compcert.c-observation.")
            )
            self.assertNotIn("python.", derived.semantic_id)
            # Remove the extracter's historical helper-name -> operation
            # annotation.  The CompCert evidence must restore the operation
            # from the C expressions and still close the proof.
            rule_without_name_semantics = replace(
                rule,
                fast_action=replace(
                    rule.fast_action,
                    semantic_operation=None,
                ),
            )
            generated = instantiate_rocq(
                rule_without_name_semantics,
                generic_evidence=generic_evidence,
                installation_report=installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=generic_path,
            )
            self.assertNotIn("trusted_PyCompactLong_Add_contract", generated)
            self.assertNotIn("From CRIS.cpython_add_int", generated)
            self.assertNotIn("PureBinaryTemplate", generated)
            self.assertNotIn("Z.add", generated)
            self.assertNotIn("Z.sub", generated)
            self.assertNotIn("Z.mul", generated)
            self.assertNotIn("Axiom ", generated)
            self.assertNotIn("Parameter ", generated)
            self.assertIn(
                "extracted_selected_fast_generic_agreement",
                generated,
            )
            self.assertNotIn("\n    fast_action_contract :", generated)
            self.assertNotIn("\n    generic_action_contract :", generated)
            self.assertNotIn("generic_action_success :", generated)
            self.assertNotIn("boxing_success_coupling :", generated)
            self.assertNotIn("\n    boxing_runtime_coupling :", generated)
            self.assertNotIn(
                "\n    fallback_generic_action_contract :", generated
            )
            self.assertNotIn("fast_boxer_model_binding :", generated)
            self.assertIn("fast_clight_execution :", generated)
            self.assertNotIn("clight_function_entry :", generated)
            self.assertNotIn("\n    clight_ge :", generated)
            self.assertIn("Clight.function_entry2", generated)
            self.assertIn("Definition fast_clight_ge", generated)
            self.assertIn("Definition generic_clight_ge", generated)
            self.assertIn("extracted_fast_globalenv", generated)
            self.assertIn("extracted_generic_globalenv", generated)
            self.assertNotIn("clight_represents :", generated)
            self.assertIn(
                "Definition fast_input_c_value_relation", generated
            )
            self.assertIn(
                "Definition generic_input_c_value_relation", generated
            )
            self.assertIn("Definition output_c_value_relation", generated)
            self.assertIn(
                "Definition extracted_decoder_clight_memory_purity", generated
            )
            self.assertIn(
                "Definition extracted_fast_decoder_clight_memory_purity",
                generated,
            )
            self.assertIn(
                "Definition extracted_generic_decoder_clight_memory_purity",
                generated,
            )
            self.assertIn(
                "Definition extracted_fast_small_classifier_clight_shape",
                generated,
            )
            self.assertIn(
                "Definition extracted_generic_small_classifier_clight_shape",
                generated,
            )
            self.assertIn(
                "Definition extracted_fast_medium_classifier_clight_shape",
                generated,
            )
            self.assertIn(
                "Definition extracted_generic_medium_classifier_clight_shape",
                generated,
            )
            self.assertIn(
                "Definition extracted_fast_boxer_clight_shape", generated
            )
            self.assertIn(
                "Definition extracted_generic_medium_clight_shape", generated
            )
            self.assertIn(
                "Definition extracted_generic_boxer_clight_shape", generated
            )
            self.assertIn(
                "Definition extracted_fast_object_header_abi_size", generated
            )
            self.assertIn(
                "Definition extracted_generic_long_object_abi_size", generated
            )
            self.assertIn(
                "Definition extracted_fast_long_value_abi_offset", generated
            )
            self.assertIn(
                "Definition extracted_fast_boxer_globalenv_binding", generated
            )
            for theorem_name in evidence.rocq_runtime_atom_binding_theorems:
                self.assertIn(f"Definition {theorem_name}", generated)
            self.assertIn(
                evidence.decoder_source_profile.semantic_sha256, generated
            )
            self.assertIn(
                "compact_decoder_observation_relation_establishes_atom_spec",
                generated,
            )
            self.assertIn(
                "Definition extracted_guard_scoped_result_fits_two_digits",
                generated,
            )
            self.assertIn(
                "Definition extracted_release_decoder_clight_shape",
                generated,
            )
            self.assertIn("Definition output_observer_ge", generated)
            self.assertIn(
                "compact_output_observation_relation", generated
            )
            self.assertIn(
                "fallback_generic_clight_execution :", generated
            )
            self.assertIn("direct_generic_clight_execution :", generated)
            self.assertNotIn("fast_boxer_model_adequacy :", generated)
            self.assertNotIn(
                "fallback_generic_boxer_model_adequacy :", generated
            )
            self.assertNotIn(
                "direct_generic_boxer_model_adequacy :", generated
            )
            self.assertNotIn(
                "boxer_runtime_observation_adequacy :", generated
            )
            self.assertNotIn("compact_fast_runtime_adequacy", generated)
            self.assertNotIn("compact_generic_runtime_adequacy", generated)
            self.assertIn("fast_clight_result :", generated)
            self.assertIn("direct_generic_clight_result :", generated)
            self.assertIn("fallback_generic_clight_result :", generated)
            self.assertIn("fast_clight_result_binding :", generated)
            self.assertNotIn(
                "\n    fast_internal_boxer_result_contract :", generated
            )
            self.assertNotIn(
                "\n    fast_small_provider_atom_contract :", generated
            )
            self.assertIn(
                "Definition fast_small_provider_atom_contract :", generated
            )
            self.assertNotIn(
                "\n    fast_medium_writer_atom_contract :", generated
            )
            self.assertIn(
                "Definition fast_medium_writer_internal_output_contract :",
                generated,
            )
            self.assertIn(
                "Definition fast_medium_writer_atom_contract :", generated
            )
            self.assertNotIn(
                "fast_pointer_projection_atom_contract :", generated
            )
            self.assertIn(
                "Definition fast_internal_boxer_result_contract", generated
            )
            self.assertIn(
                "compact_fast_internal_boxer_result_spec_from_clight",
                generated,
            )
            self.assertNotIn(
                "\n    generic_internal_boxer_result_contract :", generated
            )
            self.assertNotIn(
                "\n    generic_small_provider_atom_contract :", generated
            )
            self.assertIn(
                "Definition generic_small_provider_atom_contract :", generated
            )
            self.assertNotIn(
                "\n    generic_medium_writer_atom_contract :", generated
            )
            self.assertIn(
                "Definition generic_medium_writer_internal_output_contract :",
                generated,
            )
            self.assertIn(
                "Definition generic_medium_writer_atom_contract :", generated
            )
            self.assertNotIn(
                "\n    generic_large_provider_atom_contract :", generated
            )
            self.assertIn(
                "Definition generic_large_provider_atom_contract :", generated
            )
            self.assertNotIn(
                "generic_pointer_projection_atom_contract :", generated
            )
            self.assertIn(
                "compact_pointer_projection_atom_spec_from_clight",
                generated,
            )
            self.assertIn(
                "Definition generic_internal_boxer_result_contract",
                generated,
            )
            self.assertIn(
                "Definition fast_boxer_observation_contract", generated
            )
            self.assertIn(
                "Definition generic_boxer_observation_contract", generated
            )
            self.assertIn(
                "compact_internal_boxer_result_spec_lifts_to_call", generated
            )
            self.assertIn(
                "compact_c_value_relation_union compact_medium_memory_relation",
                generated,
            )
            self.assertIn(
                "Lemma output_c_value_relation_nonnull", generated
            )
            self.assertIn(
                "extracted_fast_medium_writer_internal_memory_contract",
                generated,
            )
            self.assertIn(
                "extracted_generic_medium_writer_internal_memory_contract",
                generated,
            )
            expected_generic_lift = (
                "compact_internal_boxer_result_spec_lifts_to_direct_call"
                if evidence.generic_direct_box_expression
                else "compact_internal_boxer_result_spec_lifts_to_call"
            )
            self.assertIn(expected_generic_lift, generated)
            self.assertNotIn(
                "\n    fast_boxer_observation_contract :", generated
            )
            self.assertNotIn(
                "\n    generic_boxer_observation_contract :", generated
            )
            self.assertNotIn(
                "boxer_runtime_observation_coupling :", generated
            )
            self.assertIn(
                "compact_result_observation (fast_clight_result s)", generated
            )
            self.assertNotIn("boxer_is_small :", generated)
            self.assertNotIn("boxer_is_medium :", generated)
            self.assertNotIn("boxer_allocator_runtime", generated)
            self.assertIn(
                "compact_named_execution_builds_observed_contract",
                generated,
            )
            self.assertIn(
                "extracted_fast_clight_observed_contract", generated
            )
            self.assertNotIn(
                "abstract_compact_boxers_establish_runtime_coupling",
                generated,
            )
            self.assertIn(
                "compact_binary_resource_abstracted_dispatch_contract",
                generated,
            )
            self.assertIn(
                "forall guard_evidence : runtime_guard = true", generated
            )
            self.assertIn("compact_payload (left_payload s)", generated)
            self.assertIn(
                "| CBOFallback => CompactNullError", generated
            )
            self.assertIn(
                "Theorem extracted_concrete_generic_refines_selected_spec",
                generated,
            )
            self.assertIn('"non_raising_fallback"', generated)
            self.assertIn(
                evidence.boxer_coupling_source_profile.semantic_sha256,
                generated,
            )
            self.assertIn(
                evidence.stackref_observation_source_profile.semantic_sha256,
                generated,
            )
            self.assertIn(
                "Definition extracted_stackref_observation_normalization",
                generated,
            )
            self.assertIn(
                "Definition extracted_transient_allocation_failure_counterexample",
                generated,
            )
            self.assertIn(
                '"requires-explicit-failure-stability-policy-or-C-fix"',
                generated,
            )
            self.assertIn(
                "Theorem extracted_normalized_pointer_is_stackref_observation",
                generated,
            )
            self.assertIn(evidence.rocq_common_proof_sha256, generated)
            self.assertIn(
                "Definition boxer_normalized_internal_functions", generated
            )
            self.assertIn("Definition boxer_runtime_atom_mappings", generated)
            self.assertIn(
                "Definition boxer_remaining_runtime_atoms", generated
            )
            self.assertIn(
                "Definition boxer_remaining_runtime_proof_obligations",
                generated,
            )
            self.assertIn(
                '"_CRIS_object_malloc/allocation-transition"', generated
            )
            self.assertIn("extracted_checked_clight_pair", generated)
            self.assertIn(evidence.rocq_observation_theorem or "", generated)
            validate_generated_template_instantiation(
                "pure.exact-compact-int-binary.v1",
                generated,
                project_root=project,
            )
            with self.assertRaisesRegex(
                TemplateSoundnessError, "omits soundness dependency"
            ):
                validate_generated_template_instantiation(
                    "pure.exact-compact-int-binary.v1",
                    generated.replace(
                        "fast_clight_execution :",
                        "missing_clight_execution :",
                    ),
                    project_root=project,
                )
            with self.assertRaisesRegex(
                TemplateSoundnessError, "omits soundness dependency"
            ):
                validate_generated_template_instantiation(
                    "pure.exact-compact-int-binary.v1",
                    generated.replace(
                        "extracted_fast_globalenv",
                        "missing_fast_globalenv",
                    ),
                    project_root=project,
                )
            output = Path(temporary)
            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            generated_path = output / "generated/CompactRelationalTop.v"
            generated_path.write_text(generated)
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    "-Q", str(output / "common"), "CRISCompCert",
                    "-Q", str(output / "generated"), "ClightGenerated",
                    str(generated_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            plan = build_proof_plan(
                rule_without_name_semantics,
                generic_evidence=generic_evidence,
                source_root=cpython,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(plan.trust_status, TrustStatus.SOURCE_DERIVED)
            selected_contracts = tuple(
                requirement
                for requirement in plan.contracts
                if requirement.source_contract
                == "compcert-clight:" + evidence.evidence_id
            )
            self.assertEqual(len(selected_contracts), 1)
            selected_contract = selected_contracts[0]
            self.assertNotIn("allocation-failure", selected_contract.exclusions)
            self.assertIn(
                "compiled-allocator-visible-state-model-adequacy",
                selected_contract.exclusions,
            )
            self.assertFalse(
                any(
                    predicate.subject == "result-allocation"
                    and predicate.relation == "outcome"
                    and predicate.value == "success"
                    for predicate in selected_contract.preconditions
                )
            )
            self.assertTrue(
                any(
                    predicate.relation
                    == "functional-runtime-model-adequacy"
                    for predicate in selected_contract.preconditions
                )
            )

    def test_receipt_rejects_downgraded_readiness(self) -> None:
        # This mutation check is kept here because constructing a valid schema
        # v16 receipt without running its kernel commands would itself weaken
        # the test's trust boundary.
        cpython = Path(os.environ["CPYTHON_ROOT"])
        project = Path(__file__).resolve().parents[3]
        session = analyze_cpython(cpython)
        installations = build_installation_report(cpython)
        rule = extract_from_session(session, "BINARY_OP_ADD_INT")
        generic_evidence = generic_operation_evidence(rule, installations)
        generic_path = extract_guard_directed_generic_path(
            rule, cpython, generic_evidence.switch_cases
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            evidence = build_compact_binary_clight_evidence(
                cpython_root=cpython,
                project_root=project,
                rule=rule,
                generic_path=generic_path,
                output_dir=Path(temporary),
                toolchain=toolchain,
            )
            changed = replace(evidence, contract_derivation_ready=False)
            with self.assertRaisesRegex(CompCertBridgeError, "invalid or overstated"):
                validate_compact_binary_clight_evidence(changed)

    def test_other_compact_fallback_proofs_close_the_kernel(self) -> None:
        cpython = Path(os.environ["CPYTHON_ROOT"])
        project = Path(__file__).resolve().parents[3]
        session = analyze_cpython(cpython)
        installations = build_installation_report(cpython)
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            for name in (
                "BINARY_OP_SUBTRACT_INT",
                "BINARY_OP_MULTIPLY_INT",
            ):
                with self.subTest(name=name):
                    rule = extract_from_session(session, name)
                    generic_evidence = generic_operation_evidence(
                        rule, installations
                    )
                    generic_path = extract_guard_directed_generic_path(
                        rule,
                        cpython,
                        generic_evidence.switch_cases,
                    )
                    rule_output = output / name
                    evidence = build_compact_binary_clight_evidence(
                        cpython_root=cpython,
                        project_root=project,
                        rule=rule,
                        generic_path=generic_path,
                        output_dir=rule_output,
                        toolchain=toolchain,
                    )
                    generated = instantiate_rocq(
                        rule,
                        generic_evidence=generic_evidence,
                        installation_report=installations,
                        compcert_evidence=evidence,
                        helper_contracts=(),
                        generic_path_ir=generic_path,
                    )
                    self.assertIn(
                        "compact_binary_resource_abstracted_dispatch_contract",
                        generated,
                    )
                    if name == "BINARY_OP_SUBTRACT_INT":
                        self.assertTrue(
                            evidence.generic_direct_box_expression
                        )
                        self.assertIn(
                            "@compact_binary_direct_execution", generated
                        )
                        self.assertIn(
                            "@compact_direct_execution_builds_observed_contract",
                            generated,
                        )
                    else:
                        self.assertFalse(
                            evidence.generic_direct_box_expression
                        )
                        self.assertIn(
                            "@compact_binary_named_execution", generated
                        )
                    generated_path = (
                        rule_output / "generated/CompactRelationalTop.v"
                    )
                    generated_path.write_text(generated)
                    subprocess.run(
                        [
                            str(toolchain.coqc),
                            "-Q", str(cris_root), "CRIS",
                            "-Q", str(rule_output / "common"),
                            "CRISCompCert",
                            "-Q", str(rule_output / "generated"),
                            "ClightGenerated",
                            str(generated_path),
                        ],
                        check=True,
                        capture_output=True,
                        text=True,
                    )
class FloatClightIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        project = Path(__file__).resolve().parents[3]
        cls.project = project
        cls.cpython = project.parent / "cpython-3.15.0b4"
        if not cls.cpython.is_dir():
            raise unittest.SkipTest("clean CPython 3.16 checkout is unavailable")
        cls.session = analyze_cpython(cls.cpython)
        cls.installations = build_installation_report(cls.cpython)

    def _rule_path(self, name: str):
        rule = extract_from_session(self.session, name)
        generic_evidence = generic_operation_evidence(
            rule, self.installations
        )
        path = extract_guard_directed_generic_path(
            rule, self.cpython, generic_evidence.switch_cases
        )
        return rule, generic_evidence, path

    def test_exact_float_generic_scope_ends_at_guarded_method(self) -> None:
        rule, _generic_evidence, path = self._rule_path(
            "BINARY_OP_ADD_FLOAT"
        )
        self.assertIsNone(rule.fast_action.helper)
        self.assertEqual(path.value_domain, "exact-float")
        self.assertEqual(
            tuple((step.kind, step.source_symbol) for step in path.steps[-2:]),
            (
                ("number-method-binding", "float_as_number"),
                ("primitive-transition", "float_add"),
            ),
        )
        self.assertEqual(
            tuple(item.source_symbol for item in path.semantic_frontier),
            ("CONVERT_TO_DOUBLE", "PyFloat_FromDouble"),
        )

    def test_314_consuming_float_does_not_reuse_direct_identity_proof(
        self,
    ) -> None:
        cpython_314 = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not cpython_314.is_dir():
            self.skipTest("clean CPython 3.14 checkout is unavailable")
        session = analyze_cpython(cpython_314)
        installations = build_installation_report(cpython_314)
        rule = extract_from_session(session, "BINARY_OP_ADD_FLOAT")
        generic_evidence = generic_operation_evidence(rule, installations)
        path = extract_guard_directed_generic_path(
            rule, cpython_314, generic_evidence.switch_cases
        )
        self.assertEqual(
            rule.fast_action.helper,
            "_PyFloat_FromDouble_ConsumeInputs",
        )
        with self.assertRaisesRegex(
            CompCertBridgeError, "3.16-style guarded binary action"
        ):
            compcert_bridge._extract_float_binary_path(
                cpython_root=cpython_314,
                rule=rule,
                generic_path=path,
            )

    def test_generated_float_targets_select_revision_cleanup(self) -> None:
        cpython_314 = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not cpython_314.is_dir():
            self.skipTest("clean CPython 3.14 checkout is unavailable")
        for name in (
            "BINARY_OP_ADD_FLOAT",
            "BINARY_OP_SUBTRACT_FLOAT",
            "BINARY_OP_MULTIPLY_FLOAT",
        ):
            with self.subTest(name=name, revision="retained"):
                retained = extract_generated_tier1_binary_postlude(
                    cpython_root=self.cpython,
                    fast_target=name,
                    generic_target="BINARY_OP",
                    fast_action_marker="_" + name,
                    generic_action_marker="_BINARY_OP",
                    canonical_kind=GENERATED_RETAINED_BINARY_POSTLUDE_KIND,
                    canonical_profile=(
                        compcert_bridge.DIRECT_FLOAT_BINARY_POSTLUDE_PROFILE
                    ),
                )
                self.assertEqual(
                    retained.fast.cleanup_realization,
                    "post-action-consumes-two",
                )
            with self.subTest(name=name, revision="consuming-helper"):
                consuming = extract_generated_tier1_binary_postlude(
                    cpython_root=cpython_314,
                    fast_target=name,
                    generic_target="BINARY_OP",
                    fast_action_marker="_" + name,
                    generic_action_marker="_BINARY_OP",
                    canonical_kind=GENERATED_CONSUMING_BINARY_POSTLUDE_KIND,
                    canonical_profile=(
                        compcert_bridge.CONSUMING_FLOAT_BINARY_POSTLUDE_PROFILE
                    ),
                    fast_consuming_helper=(
                        "_PyFloat_FromDouble_ConsumeInputs"
                    ),
                )
                self.assertEqual(
                    consuming.fast.cleanup_realization,
                    "action-helper-consumes-two",
                )
                self.assertEqual(consuming.fast.cleanup_call_count, 0)

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_no_manual_float_meanings_close_all_consuming_kernel_proofs(
        self,
    ) -> None:
        cpython_314 = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not cpython_314.is_dir():
            self.skipTest("clean CPython 3.14 checkout is unavailable")
        session = analyze_cpython(cpython_314)
        installations = build_installation_report(cpython_314)
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                self.project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            for name, operation in (
                ("BINARY_OP_ADD_FLOAT", "add"),
                ("BINARY_OP_SUBTRACT_FLOAT", "subtract"),
                ("BINARY_OP_MULTIPLY_FLOAT", "multiply"),
            ):
                with self.subTest(name=name):
                    rule = extract_from_session(session, name)
                    generic_evidence = generic_operation_evidence(
                        rule, installations
                    )
                    path = extract_guard_directed_generic_path(
                        rule, cpython_314, generic_evidence.switch_cases
                    )
                    rule_output = output / name
                    evidence = build_consuming_float_binary_clight_evidence(
                        cpython_root=cpython_314,
                        project_root=self.project,
                        rule=rule,
                        generic_evidence=generic_evidence,
                        generic_path=path,
                        output_dir=rule_output,
                        toolchain=toolchain,
                    )
                    validate_consuming_float_binary_clight_evidence(evidence)
                    validate_consuming_float_binary_macro_binding(
                        rule, evidence
                    )
                    self.assertEqual(evidence.operation, operation)
                    self.assertEqual(
                        evidence.helper,
                        "_PyFloat_FromDouble_ConsumeInputs",
                    )
                    self.assertEqual(
                        evidence.resource_observation_policy,
                        (
                            "python-float-value-or-memory-error-with-"
                            "unwound-error-stack.v1"
                        ),
                    )
                    self.assertEqual(
                        evidence.generated_postlude_ir.canonical_kind,
                        GENERATED_CONSUMING_BINARY_POSTLUDE_KIND,
                    )
                    self.assertEqual(
                        evidence.generated_postlude_ir.fast.target, name
                    )
                    self.assertEqual(
                        evidence.generated_postlude_ir.fast.cleanup_realization,
                        "action-helper-consumes-two",
                    )
                    generated = instantiate_rocq(
                        rule,
                        generic_evidence=generic_evidence,
                        installation_report=installations,
                        compcert_evidence=evidence,
                        helper_contracts=(),
                        generic_path_ir=path,
                    )
                    self.assertNotIn("FloatBinaryTemplate", generated)
                    self.assertNotIn("trusted_PyFloat", generated)
                    self.assertNotIn("Axiom ", generated)
                    self.assertNotIn("Parameter ", generated)
                    self.assertIn(
                        'Definition deopt_target : string := "BINARY_OP".',
                        generated,
                    )
                    self.assertIn(
                        "generated_resource_abstracted_float_boxing_postlude",
                        generated,
                    )
                    self.assertIn(
                        evidence.generated_postlude_ir.source_witness_sha256,
                        generated,
                    )
                    self.assertIn(
                        "else opaque_generic_outside_guard s", generated
                    )
                    plan = build_proof_plan(
                        rule,
                        generic_evidence=generic_evidence,
                        source_root=cpython_314,
                        compcert_evidence=evidence,
                        installation_report=installations,
                        helper_contracts=(),
                    )
                    self.assertIs(plan.match_status, MatchStatus.UNIQUE)
                    self.assertTrue(any(
                        requirement.semantic_boundary
                        == (
                            "compcert-resource-abstracted-float-"
                            "payload-observation"
                        )
                        for requirement in plan.contracts
                    ))
                    generated_path = rule_output / "generated/FloatTop.v"
                    generated_path.write_text(generated)
                    subprocess.run(
                        [
                            str(toolchain.coqc),
                            "-Q", str(cris_root), "CRIS",
                            "-Q", str(rule_output / "common"),
                            "CRISCompCert",
                            "-Q", str(rule_output / "generated"),
                            "ClightGenerated",
                            str(generated_path),
                        ],
                        check=True,
                        capture_output=True,
                        text=True,
                    )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_no_manual_float_meanings_close_all_direct_kernel_proofs(
        self,
    ) -> None:
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                self.project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            for name, operation in (
                ("BINARY_OP_ADD_FLOAT", "add"),
                ("BINARY_OP_SUBTRACT_FLOAT", "subtract"),
                ("BINARY_OP_MULTIPLY_FLOAT", "multiply"),
            ):
                with self.subTest(name=name):
                    rule, generic_evidence, path = self._rule_path(name)
                    rule_output = output / name
                    evidence = build_float_binary_clight_evidence(
                        cpython_root=self.cpython,
                        project_root=self.project,
                        rule=rule,
                        generic_evidence=generic_evidence,
                        generic_path=path,
                        output_dir=rule_output,
                        toolchain=toolchain,
                    )
                    validate_float_binary_clight_evidence(evidence)
                    validate_float_binary_macro_binding(rule, evidence)
                    self.assertEqual(evidence.operation, operation)
                    self.assertIsNone(evidence.helper)
                    self.assertEqual(
                        len(evidence.generic_route_source_bindings), 7
                    )
                    self.assertEqual(
                        tuple(
                            item[1]
                            for item in evidence.runtime_guard_source_bindings
                        ),
                        (0, 1),
                    )
                    self.assertIn(
                        "PyFloatObject/layout-ob_fval-after-PyObject_HEAD",
                        tuple(
                            item[0]
                            for item in evidence.source_normalization_bindings
                        ),
                    )
                    if operation == "add":
                        changed_body = rule.fast_action.body.replace(
                            " + ", " - ", 1
                        )
                        self.assertNotEqual(
                            changed_body, rule.fast_action.body
                        )
                        with self.assertRaisesRegex(
                            CompCertBridgeError,
                            "does not bind the current RuleIR",
                        ):
                            validate_float_binary_macro_binding(
                                replace(
                                    rule,
                                    fast_action=replace(
                                        rule.fast_action, body=changed_body
                                    ),
                                ),
                                evidence,
                            )
                    generated = instantiate_rocq(
                        rule,
                        generic_evidence=generic_evidence,
                        installation_report=self.installations,
                        compcert_evidence=evidence,
                        helper_contracts=(),
                        generic_path_ir=path,
                    )
                    self.assertNotIn("FloatBinaryTemplate", generated)
                    self.assertNotIn("Z.add", generated)
                    self.assertNotIn("Z.sub", generated)
                    self.assertNotIn("Z.mul", generated)
                    self.assertNotIn("trusted_PyFloat", generated)
                    self.assertNotIn("Axiom ", generated)
                    self.assertNotIn("Parameter ", generated)
                    self.assertIn(
                        evidence.rocq_relational_theorem, generated
                    )
                    self.assertIn(
                        'Definition deopt_target : string := "BINARY_OP".',
                        generated,
                    )
                    self.assertIn(
                        "Definition source_normalization_profile", generated
                    )
                    self.assertEqual(
                        evidence.generated_postlude_ir.canonical_kind,
                        GENERATED_RETAINED_BINARY_POSTLUDE_KIND,
                    )
                    self.assertEqual(
                        evidence.generated_postlude_ir.fast.target, name
                    )
                    self.assertIn(
                        "else opaque_generic_outside_guard s", generated
                    )
                    self.assertIn(
                        "generated_retained_binary_postlude",
                        generated,
                    )
                    self.assertIn(
                        evidence.generated_postlude_ir.source_witness_sha256,
                        generated,
                    )
                    rule_without_operation = replace(
                        rule,
                        fast_action=replace(
                            rule.fast_action, semantic_operation=None
                        ),
                    )
                    generated_without_name_meaning = instantiate_rocq(
                        rule_without_operation,
                        generic_evidence=generic_evidence,
                        installation_report=self.installations,
                        compcert_evidence=evidence,
                        helper_contracts=(),
                        generic_path_ir=path,
                    )
                    self.assertEqual(
                        generated_without_name_meaning, generated
                    )
                    plan = build_proof_plan(
                        rule,
                        generic_evidence=generic_evidence,
                        source_root=self.cpython,
                        compcert_evidence=evidence,
                        installation_report=self.installations,
                        helper_contracts=(),
                    )
                    self.assertIs(plan.match_status, MatchStatus.UNIQUE)
                    self.assertTrue(any(
                        requirement.source_contract
                        == "compcert-identical-clight:" + evidence.evidence_id
                        for requirement in plan.contracts
                    ))
                    generated_path = rule_output / "generated/FloatTop.v"
                    generated_path.write_text(generated)
                    subprocess.run(
                        [
                            str(toolchain.coqc),
                            "-Q", str(cris_root), "CRIS",
                            "-Q", str(rule_output / "common"),
                            "CRISCompCert",
                            "-Q", str(rule_output / "generated"),
                            "ClightGenerated",
                            str(generated_path),
                        ],
                        check=True,
                        capture_output=True,
                        text=True,
                    )


class UnicodeAddClightIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        project = Path(__file__).resolve().parents[3]
        cls.project = project
        cls.cpython = project.parent / "cpython-3.15.0b4"
        if not cls.cpython.is_dir():
            raise unittest.SkipTest("clean CPython 3.16 checkout is unavailable")
        cls.session = analyze_cpython(cls.cpython)
        cls.installations = build_installation_report(cls.cpython)

    def _rule_path(self):
        rule = extract_from_session(self.session, "BINARY_OP_ADD_UNICODE")
        generic_evidence = generic_operation_evidence(
            rule, self.installations
        )
        report = build_unicode_add_construction_report(self.cpython)
        construction = unicode_add_construction_evidence(rule, report)
        path = extract_construction_guard_directed_generic_path(
            rule, self.cpython, construction
        )
        return rule, generic_evidence, construction, path

    def _inplace_rule_path(self):
        rule = extract_from_session(
            self.session, "BINARY_OP_INPLACE_ADD_UNICODE"
        )
        generic_evidence = generic_operation_evidence(
            rule, self.installations
        )
        report = build_unicode_add_construction_report(self.cpython)
        construction = unicode_add_construction_evidence(rule, report)
        path = extract_construction_guard_directed_generic_path(
            rule, self.cpython, construction
        )
        return rule, generic_evidence, construction, path

    def test_inplace_copy_kernel_ir_tracks_configured_macro_lanes(self) -> None:
        source = (self.cpython / "Objects/unicodeobject.c").read_text()
        fast_copy = compcert_bridge._top_level_function_body(
            source, "_PyUnicode_FastCopyCharacters"
        )[0]
        copy_characters = compcert_bridge._top_level_function_body(
            source, "_copy_characters"
        )[0]
        macro = compcert_bridge._continued_macro_fragment(
            (
                self.cpython / "Include/internal/pycore_unicodeobject.h"
            ).read_text(),
            "_PyUnicode_CONVERT_BYTES",
        )[0]
        extracted = lower_unicode_copy_kernel(
            fast_copy_body=fast_copy,
            copy_characters_body=copy_characters,
            convert_bytes_macro=macro,
        )
        self.assertEqual(extracted, canonical_unicode_copy_kernel())

        changed = macro.replace(
            "_to[1] = (to_type) _iter[1];",
            "_to[1] = (to_type) _iter[2];",
            1,
        )
        self.assertNotEqual(changed, macro)
        changed_ir = lower_unicode_copy_kernel(
            fast_copy_body=fast_copy,
            copy_characters_body=copy_characters,
            convert_bytes_macro=changed,
        )
        self.assertEqual(changed_ir.lane_map[1], (1, 2))
        self.assertNotEqual(changed_ir, canonical_unicode_copy_kernel())

    def test_unicode_data_layout_is_extracted_from_headers(self) -> None:
        object_header = (self.cpython / "Include/object.h").read_text()
        unicode_header = (
            self.cpython / "Include/cpython/unicodeobject.h"
        ).read_text()
        pyconfig = (self.cpython / "pyconfig.h").read_text()
        extracted = lower_unicode_data_layout(
            object_header=object_header,
            unicode_header=unicode_header,
            pyconfig=pyconfig,
        )
        self.assertEqual(extracted, canonical_unicode_data_layout())
        self.assertEqual(
            dict(extracted.struct_sizes),
            {
                "PyObject": 16,
                "PyUnicodeState": 4,
                "PyASCIIObject": 40,
                "PyCompactUnicodeObject": 56,
                "PyUnicodeData": 8,
                "PyUnicodeObject": 64,
            },
        )
        self.assertIn(
            ("PyUnicodeObject", "data", 56), extracted.field_offsets
        )
        self.assertEqual(
            extracted.state_bit_layout,
            (
                ("interned", 0, 2),
                ("kind", 2, 3),
                ("compact", 5, 1),
                ("ascii", 6, 1),
                ("statically_allocated", 7, 1),
            ),
        )
        rendered_probe = compcert_bridge.render_unicode_host_abi_probe(
            extracted
        )
        self.assertIn(
            "_Static_assert(sizeof(PyUnicodeObject) == 64u",
            rendered_probe,
        )
        self.assertIn("object.state.kind = 7u;", rendered_probe)
        self.assertIn("raw != UINT32_C(28)", rendered_probe)

        changed_bitfield = unicode_header.replace(
            "unsigned int compact:1;", "unsigned int compact:2;", 1
        )
        self.assertNotEqual(changed_bitfield, unicode_header)
        with self.assertRaisesRegex(
            UnicodeInplaceObservationIRError,
            "PyUnicode_DATA layout",
        ):
            lower_unicode_data_layout(
                object_header=object_header,
                unicode_header=changed_bitfield,
                pyconfig=pyconfig,
            )

        changed_noncompact = unicode_header.replace(
            "_PyUnicodeObject_CAST(op)->data.any",
            "_PyUnicodeObject_CAST(op)->data.ucs2",
            1,
        )
        self.assertNotEqual(changed_noncompact, unicode_header)
        with self.assertRaisesRegex(
            UnicodeInplaceObservationIRError,
            "PyUnicode_DATA layout",
        ):
            lower_unicode_data_layout(
                object_header=object_header,
                unicode_header=changed_noncompact,
                pyconfig=pyconfig,
            )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_inplace_post_store_observation_needs_no_manual_contract(
        self,
    ) -> None:
        rule, generic_evidence, construction, path = (
            self._inplace_rule_path()
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        self.assertEqual(
            compcert_capability(
                rule,
                generic_evidence=generic_evidence,
                construction_evidence=construction,
            ),
            "unicode-inplace-observation",
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            built = build_guard_selected_compcert_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                installation_report=self.installations,
                output_dir=output,
                toolchain=toolchain,
                generic_evidence=generic_evidence,
                construction_evidence=construction,
            )
            self.assertEqual(built.capability, "unicode-inplace-observation")
            self.assertEqual(built.generic_path, path)
            evidence = built.evidence
            validate_unicode_inplace_add_clight_evidence(evidence)
            validate_unicode_inplace_add_macro_binding(rule, evidence)
            self.assertIsNone(evidence.helper)
            self.assertEqual(evidence.frontier_contracts, ())
            self.assertEqual(
                evidence.discharged_frontier_contracts,
                construction.remaining_contracts,
            )
            self.assertEqual(
                evidence.fast_observation_ir,
                evidence.generic_observation_ir,
            )
            self.assertEqual(
                evidence.fast_length_projection_ir.result_operator, "+"
            )
            self.assertEqual(
                evidence.generic_length_projection_ir.result_operator, "+"
            )
            self.assertEqual(
                evidence.canonical_length_projection_ir,
                canonical_unicode_length_projection(),
            )
            self.assertEqual(
                evidence.canonical_segment_projection_ir,
                canonical_unicode_segment_projection(),
            )
            self.assertEqual(
                evidence.copy_kernel_ir,
                canonical_unicode_copy_kernel(),
            )
            self.assertEqual(
                evidence.canonical_copy_kernel_ir,
                canonical_unicode_copy_kernel(),
            )
            self.assertEqual(
                evidence.unicode_data_layout_ir,
                canonical_unicode_data_layout(),
            )
            self.assertEqual(
                evidence.canonical_unicode_data_layout_ir,
                canonical_unicode_data_layout(),
            )
            abi_receipt = evidence.unicode_host_abi_receipt
            self.assertEqual(abi_receipt.status, "compiled-and-executed")
            self.assertEqual(
                abi_receipt.layout_semantic_sha256,
                evidence.unicode_data_layout_ir.semantic_sha256(),
            )
            self.assertEqual(
                abi_receipt.struct_sizes,
                evidence.unicode_data_layout_ir.struct_sizes,
            )
            self.assertEqual(
                abi_receipt.field_offsets,
                evidence.unicode_data_layout_ir.field_offsets,
            )
            self.assertEqual(
                abi_receipt.state_bit_layout,
                evidence.unicode_data_layout_ir.state_bit_layout,
            )
            self.assertRegex(
                abi_receipt.compiler_executable_sha256, r"^[0-9a-f]{64}$"
            )
            self.assertTrue(abi_receipt.compiler_target)
            self.assertIn("-DPy_BUILD_CORE", abi_receipt.configured_c_flags)
            self.assertEqual(
                abi_receipt.normalized_compile_command[0],
                "<configured-CC>",
            )
            self.assertTrue(
                (
                    output
                    / "generated/CPythonUnicodeObjectABILayoutProbe.c"
                ).is_file()
            )
            self.assertTrue(
                (
                    output
                    / "generated/CPythonUnicodeObjectABILayoutProbe"
                ).is_file()
            )
            self.assertEqual(
                evidence.copy_cell_pairs,
                ((1, 1), (2, 2), (4, 4), (1, 2), (1, 4), (2, 4)),
            )
            self.assertEqual(
                evidence.copy_four_pairs,
                ((1, 2), (1, 4), (2, 4)),
            )
            self.assertEqual(
                evidence.copy_four_pointer_profile,
                "cpython.unicode-convert.four-lane."
                "two-base-pointers+derived-compcert-oadd.v1",
            )
            self.assertEqual(
                evidence.copy_four_object_profile,
                "cpython.unicode-convert.four-lane."
                "pyunicode-data-three-layouts+inline-object-field-loads.v1",
            )
            self.assertEqual(
                evidence.copy_loop_profile,
                "cpython.unicode-convert.complete-unrolled-while+"
                "residual-tail+object-data-layout+"
                "per-iteration-memory-trace.v2",
            )
            self.assertEqual(
                evidence.copy_same_kind_profile,
                "cpython.unicode-copy.same-kind-memcpy+"
                "object-data-layout+"
                "compcert-external-call-memory-execution.v2",
            )
            self.assertEqual(
                evidence.resize_allocator_ir.resource_outcome_status,
                "source-control-closed-to-success-or-memory-error",
            )
            self.assertEqual(
                evidence.resize_allocator_ir.raw_realloc_observation_status,
                "source-routed-runtime-leaf-opaque-to-refinement",
            )
            self.assertEqual(
                evidence.resize_allocator_semantic_sha256,
                evidence.resize_allocator_ir.semantic_sha256(),
            )
            self.assertEqual(
                tuple(
                    name
                    for name, _source, _start, _end, _digest
                    in evidence.resize_allocator_source_bindings
                ),
                (
                    "PyObject_Realloc",
                    "PyMem_SetAllocator",
                    "set_allocator_unlocked",
                    "_PyObject_Realloc",
                    "pymalloc_realloc",
                    "PyMem_RawRealloc",
                    "_PyMem_RawRealloc",
                    "configured-WITH_PYMALLOC",
                ),
            )
            self.assertEqual(
                tuple(
                    (source, role)
                    for source, role, _start, _end, _digest
                    in evidence.unicode_data_layout_source_bindings
                ),
                (
                    ("Include/object.h", "PyObject-layout"),
                    (
                        "Include/cpython/unicodeobject.h",
                        "PyUnicode_DATA-layout",
                    ),
                    ("pyconfig.h", "object-layout-config"),
                ),
            )
            self.assertIn(
                "_PyUnicode_CONVERT_BYTES",
                tuple(
                    atom
                    for atom, _source, _start, _end, _digest
                    in evidence.source_normalization_bindings
                ),
            )
            self.assertEqual(
                evidence.fast_segment_projection_ir
                .strategy_layout.right_destination,
                "left_length",
            )
            self.assertEqual(
                evidence.generic_segment_projection_ir
                .fallback_layout.right_destination,
                "left_length",
            )
            self.assertEqual(
                evidence.rocq_fast_generic_bodies_distinct_theorem,
                "extracted_fast_generic_clight_bodies_distinct",
            )
            self.assertEqual(
                evidence.rocq_relational_theorem,
                "extracted_action_execution_agreement",
            )
            self.assertEqual(
                evidence.rocq_resize_allocator_classifier_function,
                "extracted_resize_allocator_classifier_function",
            )
            self.assertEqual(
                evidence.rocq_resize_allocator_memory_error_execution_theorem,
                "extracted_resize_allocator_classifier_executes_memory_error",
            )
            self.assertEqual(
                evidence.rocq_resize_allocator_success_execution_theorem,
                "extracted_resize_allocator_classifier_executes_success",
            )
            rendered_slice = (
                output
                / "generated/UnicodeInplacePostStoreObservationClight.c"
            ).read_text()
            fast_body, generic_and_layout = rendered_slice.split(
                "long long _CRISGeneric", 1
            )
            generic_body = generic_and_layout.split(
                "long long _CRISCanonical", 1
            )[0]
            self.assertIn("if (append_strategy)", fast_body)
            self.assertNotIn("if (append_strategy)", generic_body)
            self.assertNotEqual(fast_body, generic_body)
            self.assertIn("long long _CRISFastLayout", rendered_slice)
            self.assertIn("long long _CRISGenericLayout", rendered_slice)
            self.assertIn("long long _CRISCanonicalLayout", rendered_slice)
            self.assertIn(
                "unsigned long long _CRISCopyKernel", rendered_slice
            )
            self.assertIn(
                "unsigned long long _CRISCanonicalCopyKernel",
                rendered_slice,
            )
            for source_kind, destination_kind in evidence.copy_cell_pairs:
                self.assertIn(
                    f"void _CRISCopyCell{source_kind}To{destination_kind}",
                    rendered_slice,
                )
                self.assertIn(
                    "void _CRISCanonicalCopyCell"
                    f"{source_kind}To{destination_kind}",
                    rendered_slice,
                )
            for source_kind, destination_kind in evidence.copy_four_pairs:
                self.assertIn(
                    f"void _CRISCopyFour{source_kind}To{destination_kind}",
                    rendered_slice,
                )
                self.assertIn(
                    "void _CRISCanonicalCopyFour"
                    f"{source_kind}To{destination_kind}",
                    rendered_slice,
                )
                self.assertIn(
                    "void _CRISCopyFourObject"
                    f"{source_kind}To{destination_kind}",
                    rendered_slice,
                )
                self.assertIn(
                    "void _CRISCanonicalCopyFourObject"
                    f"{source_kind}To{destination_kind}",
                    rendered_slice,
                )
                self.assertIn(
                    "void _CRISCopyLoopObject"
                    f"{source_kind}To{destination_kind}",
                    rendered_slice,
                )
                self.assertIn(
                    "void _CRISCanonicalCopyLoopObject"
                    f"{source_kind}To{destination_kind}",
                    rendered_slice,
                )
            self.assertIn("struct CRISUnicodeState", rendered_slice)
            self.assertIn("struct CRISPyObject", rendered_slice)
            self.assertIn("struct CRISPyASCIIObject", rendered_slice)
            self.assertIn(
                "union CRISPyUnicodeData", rendered_slice
            )
            self.assertIn("CRISPyASCIIObject _base;", rendered_slice)
            self.assertIn("to_ascii->state.compact", rendered_slice)
            self.assertIn("from_ascii->state.ascii", rendered_slice)
            self.assertIn("->data.any", rendered_slice)
            self.assertIn("while (iter < unrolled_end)", rendered_slice)
            self.assertIn("while (iter < end)", rendered_slice)
            self.assertIn("how_many % 4ULL", rendered_slice)
            self.assertIn(
                "void _CRISCopySameKindObject(", rendered_slice
            )
            self.assertIn(
                "void _CRISCanonicalCopySameKindObject(", rendered_slice
            )
            self.assertIn("if (from_kind == to_kind)", rendered_slice)
            self.assertIn(
                "extern void *_CRISObjectReallocCallback(", rendered_slice
            )
            self.assertIn(
                "int _CRISResizeAllocatorClassify(", rendered_slice
            )
            self.assertIn(
                "if (result == (void *)0)", rendered_slice
            )
            self.assertIn(
                "memcpy((unsigned char *)to_data + to_kind * to_start,",
                rendered_slice,
            )
            self.assertIn(
                "(const unsigned char *)from_data + "
                "from_kind * from_start,",
                rendered_slice,
            )
            self.assertIn("to_kind * how_many);", rendered_slice)
            self.assertIn("to[0] = from[0];", rendered_slice)
            self.assertIn("to[3] = from[3];", rendered_slice)
            self.assertIn(
                "void _CRISCopyFour1To2(unsigned short *to, "
                "const unsigned char *from)",
                rendered_slice,
            )
            self.assertNotIn("unsigned short *to0", rendered_slice)
            rendered_certificate = (
                output
                / "generated/"
                "UnicodeInplacePostStoreObservationClightCertificate.v"
            ).read_text()
            self.assertIn(
                "Theorem extracted_copy_cell_executes_load_cast_store",
                rendered_certificate,
            )
            self.assertIn(
                "unicode_copy_cell_executes_load_cast_store",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_copy_four_executes_load_cast_store",
                rendered_certificate,
            )
            self.assertIn(
                "unicode_copy_four_indexed_executes_from_cells",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_resize_allocator_classifier_body",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem "
                "extracted_resize_allocator_classifier_executes_memory_error",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_resize_allocator_classifier_executes_success",
                rendered_certificate,
            )
            self.assertIn(
                "unicode_indexed_offset ge",
                rendered_certificate,
            )
            self.assertNotIn(
                "Cop.sem_binary_operation ge Cop.Oadd",
                rendered_certificate,
            )
            self.assertNotIn(
                "UnicodeInplacePostStoreObservationClight._from0",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_copy_four_object_execution_agreement",
                rendered_certificate,
            )
            self.assertIn(
                "Definition extracted_unicode_object_route_memory_precondition",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_unicode_compact_eval_from_load",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_unicode_data_pointer_eval_from_load",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_copy_four_object_executes_from_memory",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_copy_loop_object_execution_agreement",
                rendered_certificate,
            )
            self.assertIn(
                "Definition extracted_copy_loop_object_execution_precondition",
                rendered_certificate,
            )
            self.assertIn(
                "Inductive extracted_copy_loop_unrolled_memory_trace",
                rendered_certificate,
            )
            self.assertIn(
                "Inductive extracted_copy_loop_tail_memory_trace",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_copy_loop_object_executes_from_memory",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_copy_same_kind_object_execution_agreement",
                rendered_certificate,
            )
            self.assertIn(
                "Definition extracted_copy_same_kind_object_execution_precondition",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_copy_same_kind_object_executes_from_memory",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_memcpy_globalenv_binding",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_unicode_abi_sizes",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_unicode_abi_offsets",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_unicode_state_bit_layout",
                rendered_certificate,
            )
            self.assertIn(
                "Theorem extracted_unicode_abi_layout_adequate",
                rendered_certificate,
            )
            generated_clight = (
                output
                / "generated/UnicodeInplacePostStoreObservationClight.v"
            ).read_text()
            self.assertIn('EF_external "memcpy"', generated_clight)
            self.assertIn(
                'EF_external "_CRISObjectReallocCallback"',
                generated_clight,
            )
            self.assertIn(
                "Definition f__CRISResizeAllocatorClassify",
                generated_clight,
            )
            for composite_name in (
                "CRISPyObject",
                "CRISUnicodeState",
                "CRISPyASCIIObject",
                "CRISPyCompactUnicodeObject",
                "CRISPyUnicodeData",
                "CRISPyUnicodeObject",
            ):
                self.assertIn(
                    f'Definition _{composite_name} : ident',
                    generated_clight,
                )

            classifier_mutation_dir = output / "allocator-classifier-branch"
            classifier_mutation_dir.mkdir()
            classifier_stem = "UnicodeInplacePostStoreObservationClight"
            mutated_classifier_source = rendered_slice.replace(
                "if (result == (void *)0)",
                "if (result != (void *)0)",
                1,
            )
            self.assertNotEqual(mutated_classifier_source, rendered_slice)
            (classifier_mutation_dir / f"{classifier_stem}.c").write_text(
                mutated_classifier_source
            )
            subprocess.run(
                [
                    str(toolchain.clightgen),
                    "-normalize",
                    f"{classifier_stem}.c",
                ],
                cwd=classifier_mutation_dir,
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(classifier_mutation_dir), "ClightGenerated",
                    f"{classifier_stem}.v",
                ],
                cwd=classifier_mutation_dir,
                check=True,
                capture_output=True,
                text=True,
            )
            classifier_certificate = (
                "From compcert Require Import Clight.\n"
                "From CRISCompCert Require Import "
                "CompCertUnicodeInplaceObservation.\n"
                "From ClightGenerated Require Import "
                f"{classifier_stem}.\n\n"
                "Theorem classifier_body_is_source_projection :\n"
                f"  Clight.fn_body {classifier_stem}."
                "f__CRISResizeAllocatorClassify =\n"
                "  unicode_allocator_result_classifier_body\n"
                f"    {classifier_stem}._result {classifier_stem}._t'1\n"
                f"    {classifier_stem}.__CRISObjectReallocCallback\n"
                f"    {classifier_stem}._context {classifier_stem}._pointer\n"
                f"    {classifier_stem}._new_size.\n"
                "Proof. reflexivity. Qed.\n"
            )
            classifier_certificate_path = (
                classifier_mutation_dir / "ClassifierMutationCertificate.v"
            )
            classifier_certificate_path.write_text(classifier_certificate)
            with self.assertRaises(subprocess.CalledProcessError):
                subprocess.run(
                    [
                        str(toolchain.coqc),
                        "-Q", str(output / "common"), "CRISCompCert",
                        "-Q", str(classifier_mutation_dir),
                        "ClightGenerated",
                        classifier_certificate_path.name,
                    ],
                    cwd=classifier_mutation_dir,
                    check=True,
                    capture_output=True,
                    text=True,
                )

            generated = instantiate_rocq(
                rule,
                generic_evidence=generic_evidence,
                construction_evidence=construction,
                installation_report=self.installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=path,
            )
            self.assertIn(
                "Module BinaryOpInplaceAddUnicodeExtracted", generated
            )
            self.assertIn(
                "Definition observable_semantic_sha256", generated
            )
            self.assertIn(
                "else opaque_generic_outside_guard s", generated
            )
            self.assertNotIn("UnicodeAddConstructionExtracted", generated)
            self.assertNotIn("From CRIS.cpython_unicode_add", generated)
            self.assertNotIn("trusted:", generated)
            self.assertNotIn("Axiom ", generated)
            self.assertIn(
                "Definition extracted_clight_bodies_distinct", generated
            )
            self.assertIn(
                "Definition extracted_clight_relational_witness", generated
            )
            self.assertIn(
                "Definition extracted_fast_canonical_relational_witness",
                generated,
            )
            self.assertIn(
                "Definition extracted_generic_canonical_identity", generated
            )
            self.assertIn(
                "Definition extracted_layout_clight_relational_witness",
                generated,
            )
            self.assertIn(
                "Definition extracted_copy_kernel_clight_relational_witness",
                generated,
            )
            self.assertIn(
                "Definition extracted_copy_cell_clight_relational_witness",
                generated,
            )
            self.assertIn(
                "Theorem extracted_copy_cell_execution_is_concrete",
                generated,
            )
            self.assertIn(
                "Definition extracted_copy_four_clight_relational_witness",
                generated,
            )
            self.assertIn(
                "Definition copy_four_pointer_profile", generated
            )
            self.assertIn(
                "Definition copy_four_object_profile", generated
            )
            self.assertIn(
                "Definition unicode_data_layout_semantic_sha256", generated
            )
            self.assertIn("Definition copy_loop_profile", generated)
            self.assertIn("Definition copy_same_kind_profile", generated)
            self.assertIn(
                "Definition resize_allocator_semantic_sha256", generated
            )
            self.assertIn(
                "Definition resize_allocator_resource_outcome_status",
                generated,
            )
            self.assertIn(
                "Definition resize_allocator_raw_observation_status",
                generated,
            )
            self.assertIn(
                "Definition "
                "resize_allocator_relational_external_call_policy",
                generated,
            )
            self.assertIn(
                "Definition "
                "resize_allocator_relational_external_call_scope",
                generated,
            )
            self.assertIn(
                "Definition extracted_resize_allocator_classifier_clight_function",
                generated,
            )
            self.assertIn(
                "Definition extracted_resize_allocator_classifier_body_witness",
                generated,
            )
            self.assertIn(
                "Definition extracted_resize_allocator_memory_error_execution_witness",
                generated,
            )
            self.assertIn(
                "Definition extracted_resize_allocator_success_execution_witness",
                generated,
            )
            self.assertIn(
                "Definition extracted_copy_four_object_clight_relational_witness",
                generated,
            )
            self.assertIn(
                "Definition extracted_copy_four_object_execution_precondition",
                generated,
            )
            self.assertIn(
                "Definition extracted_copy_four_object_clight_execution_witness",
                generated,
            )
            self.assertIn(
                "Definition extracted_copy_loop_object_clight_relational_witness",
                generated,
            )
            self.assertIn(
                "Definition extracted_copy_loop_object_execution_precondition",
                generated,
            )
            self.assertIn(
                "Definition extracted_copy_loop_object_clight_execution_witness",
                generated,
            )
            self.assertIn(
                "Definition extracted_copy_same_kind_object_clight_relational_witness",
                generated,
            )
            self.assertIn(
                "Definition extracted_copy_same_kind_object_execution_precondition",
                generated,
            )
            self.assertIn(
                "Definition extracted_copy_same_kind_object_clight_execution_witness",
                generated,
            )
            self.assertIn(
                "Definition extracted_memcpy_globalenv_binding", generated
            )
            self.assertIn(
                "Definition unicode_host_abi_receipt_id", generated
            )
            self.assertIn(
                "Definition extracted_unicode_abi_sizes_witness", generated
            )
            self.assertIn(
                "Definition extracted_clight_unicode_abi_adequacy_witness",
                generated,
            )
            self.assertIn(
                "Theorem configured_host_unicode_abi_receipt_valid",
                generated,
            )
            self.assertIn(
                "Theorem extracted_unicode_abi_adequacy_valid", generated
            )
            self.assertIn(
                "Theorem extracted_copy_four_execution_is_concrete",
                generated,
            )
            self.assertIn(
                "copy_four_object_execution_ready :", generated
            )
            self.assertIn("copy_loop_execution_ready :", generated)
            self.assertIn(
                "copy_same_kind_execution_ready :", generated
            )
            self.assertIn(
                "Theorem extracted_copy_same_kind_object_execution_is_concrete",
                generated,
            )
            self.assertIn(
                "Theorem extracted_copy_four_object_execution_is_concrete",
                generated,
            )
            self.assertIn(
                "Theorem extracted_copy_loop_object_execution_is_concrete",
                generated,
            )
            self.assertNotIn("copy_loop_from_start_bound :", generated)
            self.assertNotIn("copy_loop_to_start_bound :", generated)
            self.assertNotIn("copy_loop_how_many_bound :", generated)
            self.assertNotIn("copy_four_source_object_bound :", generated)
            self.assertNotIn(
                "copy_four_destination_object_bound :", generated
            )
            self.assertIn("observed_layout_trace", generated)
            self.assertIn("observed_copy_trace", generated)
            self.assertIn("observed_copy_cell_trace", generated)
            self.assertIn("observed_copy_four_trace", generated)
            self.assertIn("observed_copy_four_object_trace", generated)
            self.assertIn("observed_copy_loop_trace", generated)
            self.assertIn("observed_copy_same_kind_trace", generated)
            self.assertIn("copy_cell_load :", generated)
            self.assertIn("copy_cell_store :", generated)
            self.assertIn("copy_four_execution_ready :", generated)
            self.assertIn("Definition ResourceOutcome : Type :=", generated)
            self.assertIn("Definition resource_outcome_code", generated)
            self.assertIn(
                "Lemma resource_outcome_code_is_boolean", generated
            )
            self.assertIn("Definition resource_temps", generated)
            self.assertNotIn(
                "resize_allocator_prefix_capability :", generated
            )
            self.assertNotIn("unicode_realloc_prefix_result", generated)
            allocator_call_execution_marker = (
                "(resize_allocator_callback_values s) "
                "(initial_memory s)\n"
                "          classifier_trace callback_result "
                "classifier_final_memory /\\\n"
                "        ClightBigstep.exec_stmt"
            )
            self.assertIn(allocator_call_execution_marker, generated)
            self.assertIn(
                "Definition allocator_classifier_execution", generated
            )
            self.assertIn(
                "Theorem "
                "allocator_classifier_execution_from_memory_error_callback",
                generated,
            )
            self.assertIn(
                "Theorem allocator_classifier_execution_from_success_callback",
                generated,
            )
            self.assertIn(
                "Memory.Mem.valid_pointer classifier_final_memory",
                generated,
            )
            self.assertIn(
                "allocator_classifier_execution s resource_outcome /\\",
                generated,
            )
            self.assertIn(
                "Definition temporary_environment_observation_policy",
                generated,
            )
            self.assertIn(
                "exists resource_outcome action_final_temps "
                "layout_final_temps\n          copy_final_temps\n"
                "          copy_cell_final_temps",
                generated,
            )
            self.assertNotIn("resource_failure_value :", generated)
            self.assertNotIn("observed_temps :", generated)
            self.assertNotIn("observed_layout_temps :", generated)
            self.assertNotIn("observed_copy_temps :", generated)
            self.assertNotIn(
                "Definition extracted_checked_clight_pair", generated
            )
            with self.assertRaisesRegex(
                TemplateSoundnessError, "omits soundness dependency"
            ):
                validate_generated_template_instantiation(
                    "binary.unicode-add-exact.v1",
                    generated.replace(
                        "exists resource_outcome action_final_temps "
                        "layout_final_temps\n"
                        "          copy_final_temps\n"
                        "          copy_cell_final_temps "
                        "copy_four_final_temps\n"
                        "          copy_four_object_final_temps "
                        "copy_loop_final_temps\n"
                        "          copy_same_kind_final_temps,\n"
                        "          allocator_classifier_execution s "
                        "resource_outcome /\\\n"
                        "          ClightBigstep.exec_stmt",
                        "forall resource_outcome action_final_temps "
                        "layout_final_temps\n"
                        "          copy_final_temps\n"
                        "          copy_cell_final_temps "
                        "copy_four_final_temps\n"
                        "          copy_four_object_final_temps "
                        "copy_loop_final_temps\n"
                        "          copy_same_kind_final_temps,\n"
                        "          allocator_classifier_execution s "
                        "resource_outcome /\\\n"
                        "          ClightBigstep.exec_stmt",
                        1,
                    ),
                    project_root=self.project,
                )
            with self.assertRaisesRegex(
                TemplateSoundnessError, "omits soundness dependency"
            ):
                validate_generated_template_instantiation(
                    "binary.unicode-add-exact.v1",
                    generated.replace(
                        allocator_call_execution_marker,
                        "(resize_allocator_callback_values s) "
                        "(initial_memory s)\n"
                        "          classifier_trace callback_result "
                        "classifier_final_memory /\\\n"
                        "        True",
                        1,
                    ),
                    project_root=self.project,
                )
            with self.assertRaisesRegex(
                TemplateSoundnessError, "omits soundness dependency"
            ):
                validate_generated_template_instantiation(
                    "binary.unicode-add-exact.v1",
                    generated.replace(
                        "allocator_classifier_execution s "
                        "resource_outcome /\\",
                        "True /\\",
                        1,
                    ),
                    project_root=self.project,
                )
            with self.assertRaisesRegex(
                TemplateSoundnessError, "omits soundness dependency"
            ):
                validate_generated_template_instantiation(
                    "binary.unicode-add-exact.v1",
                    generated.replace(
                        "copy_loop_execution_ready :",
                        "copy_loop_execution_missing :",
                        1,
                    ),
                    project_root=self.project,
                )
            with self.assertRaisesRegex(
                TemplateSoundnessError, "omits soundness dependency"
            ):
                validate_generated_template_instantiation(
                    "binary.unicode-add-exact.v1",
                    generated.replace(
                        "copy_four_object_execution_ready :",
                        "copy_four_object_execution_missing :",
                        1,
                    ),
                    project_root=self.project,
                )
            with self.assertRaisesRegex(
                TemplateSoundnessError, "omits soundness dependency"
            ):
                validate_generated_template_instantiation(
                    "binary.unicode-add-exact.v1",
                    generated.replace(
                        "copy_same_kind_execution_ready :",
                        "copy_same_kind_execution_missing :",
                        1,
                    ),
                    project_root=self.project,
                )

            plan = build_proof_plan(
                rule,
                generic_evidence=generic_evidence,
                construction_evidence=construction,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(plan.trust_status, TrustStatus.SOURCE_DERIVED)
            self.assertEqual(len(plan.contracts), 1)
            self.assertEqual(
                plan.contracts[0].semantic_boundary,
                "compcert-unicode-inplace-post-store-observation-quotient",
            )
            self.assertTrue(
                plan.contracts[0].source_contract.startswith(
                    "compcert-unicode-inplace-observation:"
                )
            )

            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.source_path.is_file())
            self.assertTrue(artifact.kernel_path.is_file())
            self.assertNotIn("unicode", " ".join(artifact.rocq_axioms).lower())

            changed_generated = list(evidence.generated_target_bindings)
            changed_generated[-1] = (
                *changed_generated[-1][:-1],
                "0" * 64,
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_unicode_inplace_add_clight_evidence(
                    replace(
                        evidence,
                        generated_target_bindings=tuple(changed_generated),
                    )
                )

            changed_fast_ir = replace(
                evidence.fast_observation_ir,
                success_stack_delta=-1,
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "observable IR"
            ):
                validate_unicode_inplace_add_clight_evidence(
                    replace(evidence, fast_observation_ir=changed_fast_ir)
                )

            changed_fast_segment = replace(
                evidence.fast_segment_projection_ir,
                fallback_layout=replace(
                    evidence.fast_segment_projection_ir.fallback_layout,
                    right_destination="zero",
                ),
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_unicode_inplace_add_clight_evidence(
                    replace(
                        evidence,
                        fast_segment_projection_ir=changed_fast_segment,
                    )
                )

            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_unicode_inplace_add_clight_evidence(
                    replace(
                        evidence,
                        compiled_projection_profile="mutated-projection",
                    )
                )

            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_unicode_inplace_add_clight_evidence(
                    replace(
                        evidence,
                        resize_allocator_semantic_sha256="0" * 64,
                    )
                )

            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_unicode_inplace_add_clight_evidence(
                    replace(
                        evidence,
                        rocq_resize_allocator_success_execution_theorem=(
                            "manual_resize_success_contract"
                        ),
                    )
                )

            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_unicode_inplace_add_clight_evidence(
                    replace(
                        evidence,
                        copy_four_pointer_profile="independent-lane-pointers",
                    )
                )

            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_unicode_inplace_add_clight_evidence(
                    replace(
                        evidence,
                        copy_four_object_profile="opaque-object-pointers",
                    )
                )

            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_unicode_inplace_add_clight_evidence(
                    replace(evidence, copy_loop_profile="single-iteration")
                )

            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_unicode_inplace_add_clight_evidence(
                    replace(
                        evidence,
                        copy_same_kind_profile="opaque-memcpy-contract",
                    )
                )

            with self.assertRaisesRegex(
                CompCertBridgeError, "observable IR"
            ):
                validate_unicode_inplace_add_clight_evidence(
                    replace(
                        evidence,
                        unicode_data_layout_ir=replace(
                            evidence.unicode_data_layout_ir,
                            pointer_size=4,
                        ),
                    )
                )

            with self.assertRaisesRegex(
                CompCertBridgeError, "configured-host Unicode ABI"
            ):
                validate_unicode_inplace_add_clight_evidence(
                    replace(
                        evidence,
                        unicode_host_abi_receipt=replace(
                            evidence.unicode_host_abi_receipt,
                            probe_source_sha256="0" * 64,
                        ),
                    )
                )

            probe_path = (
                output
                / "generated/CPythonUnicodeObjectABILayoutProbe.c"
            )
            mutated_probe_path = (
                output
                / "generated/CPythonUnicodeObjectABILayoutProbeBad.c"
            )
            mutated_probe = probe_path.read_text().replace(
                "sizeof(PyObject) == 16u",
                "sizeof(PyObject) == 17u",
                1,
            )
            self.assertNotEqual(mutated_probe, probe_path.read_text())
            mutated_probe_path.write_text(mutated_probe)
            with self.assertRaises(subprocess.CalledProcessError):
                subprocess.run(
                    [
                        abi_receipt.compiler_executable,
                        *abi_receipt.configured_cc_arguments,
                        *abi_receipt.configured_c_flags,
                        "-std=c11",
                        str(mutated_probe_path),
                        "-o",
                        str(
                            mutated_probe_path.with_suffix("")
                        ),
                    ],
                    cwd=self.cpython,
                    check=True,
                    capture_output=True,
                    text=True,
                )

            # The certificate must depend on semantic equality, not merely on
            # the presence of two differently named generated functions.
            # Changing the fast-only strategy branch result leaves both C
            # functions well-typed but makes the Rocq relational proof fail.
            c_path = (
                output
                / "generated/UnicodeInplacePostStoreObservationClight.c"
            )
            baseline_slice = c_path.read_text()
            mutated_memcpy_slice = baseline_slice.replace(
                "memcpy((unsigned char *)to_data + "
                "to_kind * to_start,",
                "memcpy((unsigned char *)to_data + "
                "to_kind * from_start,",
                1,
            )
            self.assertNotEqual(mutated_memcpy_slice, baseline_slice)
            c_path.write_text(mutated_memcpy_slice)
            subprocess.run(
                [str(toolchain.clightgen), "-normalize", c_path.name],
                cwd=c_path.parent,
                check=True,
                capture_output=True,
                text=True,
            )
            clight_path = c_path.with_suffix(".v")
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(c_path.parent), "ClightGenerated",
                    clight_path.name,
                ],
                cwd=c_path.parent,
                check=True,
                capture_output=True,
                text=True,
            )
            certificate_path = (
                c_path.parent
                / "UnicodeInplacePostStoreObservationClightCertificate.v"
            )
            with self.assertRaises(subprocess.CalledProcessError):
                subprocess.run(
                    [
                        str(toolchain.coqc),
                        "-Q", str(output / "common"), "CRISCompCert",
                        "-Q", str(c_path.parent), "ClightGenerated",
                        certificate_path.name,
                    ],
                    cwd=c_path.parent,
                    check=True,
                    capture_output=True,
                    text=True,
                )

            c_path.write_text(baseline_slice)
            subprocess.run(
                [str(toolchain.clightgen), "-normalize", c_path.name],
                cwd=c_path.parent,
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(c_path.parent), "ClightGenerated",
                    clight_path.name,
                ],
                cwd=c_path.parent,
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(output / "common"), "CRISCompCert",
                    "-Q", str(c_path.parent), "ClightGenerated",
                    certificate_path.name,
                ],
                cwd=c_path.parent,
                check=True,
                capture_output=True,
                text=True,
            )

            mutated_slice = c_path.read_text().replace(
                "if (append_strategy) {\n"
                "        return left_length + right_length;",
                "if (append_strategy) {\n"
                "        return left_length - right_length;",
                1,
            )
            self.assertNotEqual(mutated_slice, c_path.read_text())
            c_path.write_text(mutated_slice)
            subprocess.run(
                [str(toolchain.clightgen), "-normalize", c_path.name],
                cwd=c_path.parent,
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(c_path.parent), "ClightGenerated",
                    clight_path.name,
                ],
                cwd=c_path.parent,
                check=True,
                capture_output=True,
                text=True,
            )
            with self.assertRaises(subprocess.CalledProcessError):
                subprocess.run(
                    [
                        str(toolchain.coqc),
                        "-Q", str(output / "common"), "CRISCompCert",
                        "-Q", str(c_path.parent), "ClightGenerated",
                        certificate_path.name,
                    ],
                    cwd=c_path.parent,
                    check=True,
                    capture_output=True,
                    text=True,
                )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_inplace_helper_arithmetic_is_checked_against_canonical_clight(
        self,
    ) -> None:
        rule, _generic, _construction, path = self._inplace_rule_path()
        baseline = compcert_bridge._extract_unicode_inplace_observation_path(
            cpython_root=self.cpython,
            rule=rule,
            generic_path=path,
        )
        source = (self.cpython / "Objects/unicodeobject.c").read_text()
        append_body = compcert_bridge._top_level_function_body(
            source, "PyUnicode_Append"
        )[0]
        concat_body = compcert_bridge._top_level_function_body(
            source, "PyUnicode_Concat"
        )[0]
        changed_append = append_body.replace(
            "new_len = left_len + right_len;",
            "new_len = left_len - right_len;",
            1,
        )
        changed_concat = concat_body.replace(
            "new_len = left_len + right_len;",
            "new_len = left_len - right_len;",
            1,
        )
        changed_append_overflow = append_body.replace(
            "left_len > PY_SSIZE_T_MAX - right_len",
            "left_len >= PY_SSIZE_T_MAX - right_len",
            1,
        )
        changed_concat_overflow = concat_body.replace(
            "left_len > PY_SSIZE_T_MAX - right_len",
            "left_len >= PY_SSIZE_T_MAX - right_len",
            1,
        )
        changed_append_inplace_copy = append_body.replace(
            "_PyUnicode_FastCopyCharacters("
            "*p_left, left_len, right, 0, right_len);",
            "_PyUnicode_FastCopyCharacters("
            "*p_left, 0, right, 0, right_len);",
            1,
        )
        changed_append_alloc_copy = append_body.replace(
            "_PyUnicode_FastCopyCharacters("
            "res, left_len, right, 0, right_len);",
            "_PyUnicode_FastCopyCharacters("
            "res, 0, right, 0, right_len);",
            1,
        )
        changed_concat_copy = concat_body.replace(
            "_PyUnicode_FastCopyCharacters("
            "result, left_len, right, 0, right_len);",
            "_PyUnicode_FastCopyCharacters("
            "result, 0, right, 0, right_len);",
            1,
        )
        self.assertNotEqual(changed_append, append_body)
        self.assertNotEqual(changed_concat, concat_body)
        self.assertNotEqual(changed_append_overflow, append_body)
        self.assertNotEqual(changed_concat_overflow, concat_body)
        self.assertNotEqual(changed_append_inplace_copy, append_body)
        self.assertNotEqual(changed_append_alloc_copy, append_body)
        self.assertNotEqual(changed_concat_copy, concat_body)
        changed_fast_projection = lower_append_length_projection(
            changed_append
        )
        changed_generic_projection = lower_concat_length_projection(
            changed_concat
        )
        changed_fast_overflow_projection = (
            lower_append_length_projection(changed_append_overflow)
        )
        changed_generic_overflow_projection = (
            lower_concat_length_projection(changed_concat_overflow)
        )
        changed_fast_inplace_segment = lower_append_segment_projection(
            changed_append_inplace_copy
        )
        changed_fast_alloc_segment = lower_append_segment_projection(
            changed_append_alloc_copy
        )
        changed_generic_segment = lower_concat_segment_projection(
            changed_concat_copy
        )
        self.assertEqual(changed_fast_projection.result_operator, "-")
        self.assertEqual(changed_generic_projection.result_operator, "-")
        self.assertEqual(
            changed_fast_overflow_projection.overflow_relation, ">="
        )
        self.assertEqual(
            changed_generic_overflow_projection.overflow_relation, ">="
        )
        self.assertEqual(
            changed_fast_inplace_segment
            .strategy_layout.right_destination,
            "zero",
        )
        self.assertEqual(
            changed_fast_alloc_segment
            .fallback_layout.right_destination,
            "zero",
        )
        self.assertEqual(
            changed_generic_segment.fallback_layout.right_destination,
            "zero",
        )
        support = {
            name: compcert_bridge._top_level_function_body(source, name)[0]
            for name in (
                "unicode_resize",
                "resize_copy",
                "_PyUnicode_ResizeCompact",
                "resize_inplace",
                "_PyUnicode_FastCopyCharacters",
                "_copy_characters",
                "_PyUnicode_IsModifiable",
            )
        }
        macro_source = (
            self.cpython / "Include/internal/pycore_unicodeobject.h"
        ).read_text()
        convert_macro = compcert_bridge._continued_macro_fragment(
            macro_source, "_PyUnicode_CONVERT_BYTES"
        )[0]
        changed_convert_macro = convert_macro.replace(
            "_to[1] = (to_type) _iter[1];",
            "_to[1] = (to_type) _iter[2];",
            1,
        )
        self.assertNotEqual(changed_convert_macro, convert_macro)
        changed_copy_kernel = lower_unicode_copy_kernel(
            fast_copy_body=support["_PyUnicode_FastCopyCharacters"],
            copy_characters_body=support["_copy_characters"],
            convert_bytes_macro=changed_convert_macro,
        )
        self.assertEqual(
            changed_copy_kernel.lane_map,
            ((0, 0), (1, 2), (2, 2), (3, 3)),
        )

        def lower_changed_append(body: str):
            return lower_append_value_observation(
                body,
                resize_body=support["unicode_resize"],
                resize_copy_body=support["resize_copy"],
                compact_resize_body=support["_PyUnicode_ResizeCompact"],
                inplace_resize_body=support["resize_inplace"],
                fast_copy_body=support["_PyUnicode_FastCopyCharacters"],
                copy_characters_body=support["_copy_characters"],
                convert_bytes_macro=convert_macro,
                modifiable_body=support["_PyUnicode_IsModifiable"],
            )

        # These supported source mutations reach the semantic compiler.  The
        # Python lowerer no longer decides that their arithmetic is correct.
        lower_changed_append(changed_append)
        lower_changed_append(changed_append_overflow)
        lower_changed_append(changed_append_inplace_copy)
        lower_changed_append(changed_append_alloc_copy)
        lower_concat_value_observation(changed_concat)
        lower_concat_value_observation(changed_concat_overflow)
        lower_concat_value_observation(changed_concat_copy)

        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            common_dir = output / "common"
            common_dir.mkdir()
            common_source = (
                self.project
                / "tools/cpython_specialize/compcert/"
                "CompCertUnicodeInplaceObservation.v"
            )
            common_copy = common_dir / common_source.name
            shutil.copyfile(common_source, common_copy)
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(common_dir), "CRISCompCert",
                    common_copy.name,
                ],
                cwd=common_dir,
                check=True,
                capture_output=True,
                text=True,
            )

            mutations = (
                (
                    "fast",
                    changed_fast_projection,
                    baseline.generic_length_projection_ir,
                    baseline.fast_segment_projection_ir,
                    baseline.generic_segment_projection_ir,
                    baseline.copy_kernel_ir,
                ),
                (
                    "generic",
                    baseline.fast_length_projection_ir,
                    changed_generic_projection,
                    baseline.fast_segment_projection_ir,
                    baseline.generic_segment_projection_ir,
                    baseline.copy_kernel_ir,
                ),
                (
                    "fast_overflow",
                    changed_fast_overflow_projection,
                    baseline.generic_length_projection_ir,
                    baseline.fast_segment_projection_ir,
                    baseline.generic_segment_projection_ir,
                    baseline.copy_kernel_ir,
                ),
                (
                    "generic_overflow",
                    baseline.fast_length_projection_ir,
                    changed_generic_overflow_projection,
                    baseline.fast_segment_projection_ir,
                    baseline.generic_segment_projection_ir,
                    baseline.copy_kernel_ir,
                ),
                (
                    "fast_inplace_copy",
                    baseline.fast_length_projection_ir,
                    baseline.generic_length_projection_ir,
                    changed_fast_inplace_segment,
                    baseline.generic_segment_projection_ir,
                    baseline.copy_kernel_ir,
                ),
                (
                    "fast_alloc_copy",
                    baseline.fast_length_projection_ir,
                    baseline.generic_length_projection_ir,
                    changed_fast_alloc_segment,
                    baseline.generic_segment_projection_ir,
                    baseline.copy_kernel_ir,
                ),
                (
                    "generic_copy",
                    baseline.fast_length_projection_ir,
                    baseline.generic_length_projection_ir,
                    baseline.fast_segment_projection_ir,
                    changed_generic_segment,
                    baseline.copy_kernel_ir,
                ),
                (
                    "copy_kernel_lane",
                    baseline.fast_length_projection_ir,
                    baseline.generic_length_projection_ir,
                    baseline.fast_segment_projection_ir,
                    baseline.generic_segment_projection_ir,
                    changed_copy_kernel,
                ),
            )
            for (
                label,
                fast_projection,
                generic_projection,
                fast_segment_projection,
                generic_segment_projection,
                copy_kernel,
            ) in mutations:
                with self.subTest(label=label):
                    generated_dir = output / label
                    generated_dir.mkdir()
                    stem = "UnicodeInplacePostStoreObservationClight"
                    c_path = generated_dir / f"{stem}.c"
                    rendered_mutation = (
                        compcert_bridge.render_unicode_inplace_observation_slice(
                            observation_ir=baseline.fast_observation_ir,
                            fast_projection=fast_projection,
                            generic_projection=generic_projection,
                            canonical_projection=(
                                baseline.canonical_length_projection_ir
                            ),
                            fast_segment_projection=(
                                fast_segment_projection
                            ),
                            generic_segment_projection=(
                                generic_segment_projection
                            ),
                            canonical_segment_projection=(
                                baseline.canonical_segment_projection_ir
                            ),
                            copy_kernel=copy_kernel,
                            canonical_copy_kernel=(
                                baseline.canonical_copy_kernel_ir
                            ),
                            unicode_data_layout=(
                                baseline.unicode_data_layout_ir
                            ),
                            canonical_data_layout=(
                                baseline.canonical_unicode_data_layout_ir
                            ),
                            resize_allocator=baseline.resize_allocator_ir,
                        )
                    )
                    if label == "copy_kernel_lane":
                        # This is an actual pointer-read mutation in the
                        # generated four-lane C body, not only a metadata or
                        # checksum change.
                        self.assertIn(
                            "to[1] = from[2];", rendered_mutation
                        )
                        self.assertNotIn(
                            "void _CRISCanonicalCopyFour1To2"
                            "(unsigned short *to, "
                            "const unsigned char *from)\n"
                            "{\n"
                            "    to[0] = from[0];\n"
                            "    to[1] = from[2];",
                            rendered_mutation,
                        )
                    c_path.write_text(rendered_mutation)
                    subprocess.run(
                        [
                            str(toolchain.clightgen),
                            "-normalize", c_path.name,
                        ],
                        cwd=generated_dir,
                        check=True,
                        capture_output=True,
                        text=True,
                    )
                    clight_path = generated_dir / f"{stem}.v"
                    subprocess.run(
                        [
                            str(toolchain.coqc),
                            "-Q", str(generated_dir), "ClightGenerated",
                            clight_path.name,
                        ],
                        cwd=generated_dir,
                        check=True,
                        capture_output=True,
                        text=True,
                    )
                    certificate_path = (
                        generated_dir / f"{stem}Certificate.v"
                    )
                    certificate_path.write_text(
                        compcert_bridge
                        .render_unicode_inplace_distinct_certificate(
                            generated_module=stem,
                            unicode_data_layout=(
                                baseline.unicode_data_layout_ir
                            ),
                        )
                    )
                    with self.assertRaises(subprocess.CalledProcessError):
                        subprocess.run(
                            [
                                str(toolchain.coqc),
                                "-Q", str(common_dir), "CRISCompCert",
                                "-Q", str(generated_dir), "ClightGenerated",
                                certificate_path.name,
                            ],
                            cwd=generated_dir,
                            check=True,
                            capture_output=True,
                            text=True,
                        )

            # A changed typed memory cell remains valid C/Clight, but it no
            # longer has the source-derived load-cast-store body and must make
            # the generated Rocq certificate fail.
            generated_dir = output / "copy_cell_store"
            generated_dir.mkdir()
            stem = "UnicodeInplacePostStoreObservationClight"
            original_cell = (
                "void _CRISCopyCell1To2(unsigned short *to, "
                "const unsigned char *from)\n"
                "{\n"
                "    *to = *from;\n"
                "}"
            )
            changed_cell = original_cell.replace(
                "*to = *from;", "*to = *from + 1;"
            )
            rendered = compcert_bridge.render_unicode_inplace_observation_slice(
                observation_ir=baseline.fast_observation_ir,
                fast_projection=baseline.fast_length_projection_ir,
                generic_projection=baseline.generic_length_projection_ir,
                canonical_projection=baseline.canonical_length_projection_ir,
                fast_segment_projection=baseline.fast_segment_projection_ir,
                generic_segment_projection=(
                    baseline.generic_segment_projection_ir
                ),
                canonical_segment_projection=(
                    baseline.canonical_segment_projection_ir
                ),
                copy_kernel=baseline.copy_kernel_ir,
                canonical_copy_kernel=baseline.canonical_copy_kernel_ir,
                unicode_data_layout=baseline.unicode_data_layout_ir,
                canonical_data_layout=(
                    baseline.canonical_unicode_data_layout_ir
                ),
                resize_allocator=baseline.resize_allocator_ir,
            )
            self.assertIn(original_cell, rendered)
            rendered = rendered.replace(original_cell, changed_cell, 1)
            c_path = generated_dir / f"{stem}.c"
            c_path.write_text(rendered)
            subprocess.run(
                [str(toolchain.clightgen), "-normalize", c_path.name],
                cwd=generated_dir,
                check=True,
                capture_output=True,
                text=True,
            )
            clight_path = generated_dir / f"{stem}.v"
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(generated_dir), "ClightGenerated",
                    clight_path.name,
                ],
                cwd=generated_dir,
                check=True,
                capture_output=True,
                text=True,
            )
            certificate_path = generated_dir / f"{stem}Certificate.v"
            certificate_path.write_text(
                compcert_bridge.render_unicode_inplace_distinct_certificate(
                    generated_module=stem,
                    unicode_data_layout=baseline.unicode_data_layout_ir,
                )
            )
            with self.assertRaises(subprocess.CalledProcessError):
                subprocess.run(
                    [
                        str(toolchain.coqc),
                        "-Q", str(common_dir), "CRISCompCert",
                        "-Q", str(generated_dir), "ClightGenerated",
                        certificate_path.name,
                    ],
                    cwd=generated_dir,
                    check=True,
                    capture_output=True,
                    text=True,
                )

    def test_unicode_resize_allocator_ir_exposes_external_call_boundary(
        self,
    ) -> None:
        unicode_source = (
            self.cpython / "Objects/unicodeobject.c"
        ).read_text()
        allocator_source = (
            self.cpython / "Objects/obmalloc.c"
        ).read_text()
        body = lambda source, name: compcert_bridge._function_fragment(
            source, name
        )[0]
        arguments = dict(
            compact_resize_body=body(
                unicode_source, "_PyUnicode_ResizeCompact"
            ),
            inplace_resize_body=body(unicode_source, "resize_inplace"),
            object_realloc_body=body(
                allocator_source, "PyObject_Realloc"
            ),
            set_allocator_body=body(
                allocator_source, "PyMem_SetAllocator"
            ),
            set_allocator_unlocked_body=body(
                allocator_source, "set_allocator_unlocked"
            ),
            default_object_realloc_body=body(
                allocator_source, "_PyObject_Realloc"
            ),
            pymalloc_realloc_body=body(
                allocator_source, "pymalloc_realloc"
            ),
            raw_realloc_body=body(
                allocator_source, "PyMem_RawRealloc"
            ),
            default_raw_realloc_body=body(
                allocator_source, "_PyMem_RawRealloc"
            ),
            configured_with_pymalloc=True,
        )
        extracted = lower_unicode_resize_allocator(**arguments)
        self.assertEqual(
            extracted.resource_outcome_status,
            "source-control-closed-to-success-or-memory-error",
        )
        self.assertEqual(
            extracted.raw_realloc_observation_status,
            "source-routed-runtime-leaf-opaque-to-refinement",
        )
        self.assertEqual(
            extracted.relational_external_call_policy,
            "same-external-call-execution-witness-parametric",
        )
        self.assertEqual(
            extracted.relational_external_call_scope,
            "source-bound-object-realloc-callback",
        )
        self.assertEqual(
            extracted.default_prefix_routes,
            (
                "same-pymalloc-block",
                "pymalloc-allocate-memcpy-free",
                "raw-realloc-callback",
            ),
        )

        failure_prefix, failure_suffix = arguments[
            "compact_resize_body"
        ].rsplit("PyErr_NoMemory();", 1)
        changed_failure = (
            failure_prefix
            + "PyErr_SetNone(PyExc_ValueError);"
            + failure_suffix
        )
        self.assertNotEqual(
            changed_failure, arguments["compact_resize_body"]
        )
        with self.assertRaises(UnicodeInplaceObservationIRError):
            lower_unicode_resize_allocator(
                **{**arguments, "compact_resize_body": changed_failure}
            )

        changed_dispatch = arguments["object_realloc_body"].replace(
            "_PyObject.realloc(_PyObject.ctx, ptr, new_size)",
            "_PyMem.realloc(_PyMem.ctx, ptr, new_size)",
            1,
        )
        self.assertNotEqual(
            changed_dispatch, arguments["object_realloc_body"]
        )
        with self.assertRaises(UnicodeInplaceObservationIRError):
            lower_unicode_resize_allocator(
                **{**arguments, "object_realloc_body": changed_dispatch}
            )

        changed_raw_dispatch = arguments["raw_realloc_body"].replace(
            "_PyMem_Raw.realloc(_PyMem_Raw.ctx, ptr, new_size)",
            "_PyMem.realloc(_PyMem.ctx, ptr, new_size)",
            1,
        )
        self.assertNotEqual(
            changed_raw_dispatch, arguments["raw_realloc_body"]
        )
        with self.assertRaises(UnicodeInplaceObservationIRError):
            lower_unicode_resize_allocator(
                **{**arguments, "raw_realloc_body": changed_raw_dispatch}
            )

        changed_platform_leaf = arguments[
            "default_raw_realloc_body"
        ].replace("realloc(ptr, size)", "malloc(size)", 1)
        self.assertNotEqual(
            changed_platform_leaf,
            arguments["default_raw_realloc_body"],
        )
        with self.assertRaises(UnicodeInplaceObservationIRError):
            lower_unicode_resize_allocator(
                **{
                    **arguments,
                    "default_raw_realloc_body": changed_platform_leaf,
                }
            )

        rule, _generic, _construction, generic_path = (
            self._inplace_rule_path()
        )
        extracted_path = (
            compcert_bridge._extract_unicode_inplace_observation_path(
                cpython_root=self.cpython,
                rule=rule,
                generic_path=generic_path,
            )
        )
        self.assertEqual(extracted_path.resize_allocator_ir, extracted)
        self.assertEqual(
            extracted_path.resize_allocator_semantic_sha256,
            extracted.semantic_sha256(),
        )
        self.assertEqual(
            len(extracted_path.resize_allocator_source_bindings), 8
        )
        rendered = compcert_bridge.render_unicode_inplace_observation_slice(
            observation_ir=extracted_path.fast_observation_ir,
            fast_projection=extracted_path.fast_length_projection_ir,
            generic_projection=extracted_path.generic_length_projection_ir,
            canonical_projection=(
                extracted_path.canonical_length_projection_ir
            ),
            fast_segment_projection=(
                extracted_path.fast_segment_projection_ir
            ),
            generic_segment_projection=(
                extracted_path.generic_segment_projection_ir
            ),
            canonical_segment_projection=(
                extracted_path.canonical_segment_projection_ir
            ),
            copy_kernel=extracted_path.copy_kernel_ir,
            canonical_copy_kernel=extracted_path.canonical_copy_kernel_ir,
            unicode_data_layout=extracted_path.unicode_data_layout_ir,
            canonical_data_layout=(
                extracted_path.canonical_unicode_data_layout_ir
            ),
            resize_allocator=extracted_path.resize_allocator_ir,
        )
        self.assertIn("_CRISObjectReallocCallback", rendered)
        self.assertIn("_CRISResizeAllocatorClassify", rendered)
        self.assertIn("if (result == (void *)0)", rendered)

    def test_inplace_unmodeled_resize_prefix_mutation_is_rejected(self) -> None:
        source = (self.cpython / "Objects/unicodeobject.c").read_text()
        helper_names = (
            "PyUnicode_Append",
            "unicode_resize",
            "resize_copy",
            "_PyUnicode_ResizeCompact",
            "resize_inplace",
            "_PyUnicode_FastCopyCharacters",
            "_copy_characters",
            "_PyUnicode_IsModifiable",
        )
        helpers = {
            name: compcert_bridge._top_level_function_body(source, name)[0]
            for name in helper_names
        }
        convert_macro = compcert_bridge._continued_macro_fragment(
            (
                self.cpython / "Include/internal/pycore_unicodeobject.h"
            ).read_text(),
            "_PyUnicode_CONVERT_BYTES",
        )[0]
        changed = helpers["resize_copy"].replace(
            "_PyUnicode_FastCopyCharacters("
            "copy, 0, unicode, 0, copy_length);",
            "_PyUnicode_FastCopyCharacters("
            "copy, copy_length, unicode, 0, copy_length);",
            1,
        )
        self.assertNotEqual(changed, helpers["resize_copy"])
        with self.assertRaises(UnicodeInplaceObservationIRError):
            lower_append_value_observation(
                helpers["PyUnicode_Append"],
                resize_body=helpers["unicode_resize"],
                resize_copy_body=changed,
                compact_resize_body=helpers["_PyUnicode_ResizeCompact"],
                inplace_resize_body=helpers["resize_inplace"],
                fast_copy_body=helpers["_PyUnicode_FastCopyCharacters"],
                copy_characters_body=helpers["_copy_characters"],
                convert_bytes_macro=convert_macro,
                modifiable_body=helpers["_PyUnicode_IsModifiable"],
            )

        rule, _generic, _construction, path = self._inplace_rule_path()
        changed_frontier = replace(
            path.semantic_frontier[0],
            contract_id="mutated-unicode-frontier",
        )
        with self.assertRaisesRegex(
            CompCertBridgeError, "does not select Unicode in-place"
        ):
            compcert_bridge._extract_unicode_inplace_observation_path(
                cpython_root=self.cpython,
                rule=rule,
                generic_path=replace(
                    path,
                    semantic_frontier=(
                        changed_frontier,
                        *path.semantic_frontier[1:],
                    ),
                ),
            )

    def test_inplace_generated_store_mutation_is_rejected(self) -> None:
        rule, _generic, _construction, path = self._inplace_rule_path()
        required = (
            "pyconfig.h",
            "Include/object.h",
            "Include/cpython/unicodeobject.h",
            "Include/internal/pycore_unicodeobject.h",
            "Objects/unicodeobject.c",
            "Objects/abstract.c",
            "Objects/obmalloc.c",
            "Python/bytecodes.c",
            "Python/ceval.c",
            "Python/generated_cases.c.h",
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for relative in required:
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.cpython / relative, destination)
            generated_path = root / "Python/generated_cases.c.h"
            generated = generated_path.read_text()
            changed = generated.replace(
                "GETLOCAL(oparg) = value;",
                "GETLOCAL(oparg) = trash;",
                1,
            )
            self.assertNotEqual(changed, generated)
            generated_path.write_text(changed)
            with self.assertRaisesRegex(
                CompCertBridgeError, "generated STORE_FAST target lost"
            ):
                compcert_bridge._extract_unicode_inplace_observation_path(
                    cpython_root=root,
                    rule=rule,
                    generic_path=path,
                )

    def test_inplace_unselected_generic_branch_remains_opaque(self) -> None:
        rule, _generic, _construction, path = self._inplace_rule_path()
        baseline = compcert_bridge._extract_unicode_inplace_observation_path(
            cpython_root=self.cpython,
            rule=rule,
            generic_path=path,
        )
        required = (
            "pyconfig.h",
            "Include/object.h",
            "Include/cpython/unicodeobject.h",
            "Include/internal/pycore_unicodeobject.h",
            "Objects/unicodeobject.c",
            "Objects/abstract.c",
            "Objects/obmalloc.c",
            "Python/bytecodes.c",
            "Python/ceval.c",
            "Python/generated_cases.c.h",
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for relative in required:
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.cpython / relative, destination)

            abstract_path = root / "Objects/abstract.c"
            source = abstract_path.read_text()
            unrelated = source.replace(
                "PyNumber_InPlaceMultiply(PyObject *v, PyObject *w)\n{",
                "PyNumber_InPlaceMultiply(PyObject *v, PyObject *w)\n"
                "{\n    /* unrelated mutation */",
                1,
            )
            self.assertNotEqual(unrelated, source)
            abstract_path.write_text(unrelated)
            self.assertEqual(
                compcert_bridge._extract_unicode_inplace_observation_path(
                    cpython_root=root,
                    rule=rule,
                    generic_path=path,
                ),
                baseline,
            )

            selected = unrelated.replace(
                "func = m->sq_concat;",
                "func = m->sq_repeat;",
                1,
            )
            self.assertNotEqual(selected, unrelated)
            abstract_path.write_text(selected)
            with self.assertRaises(CompCertBridgeError):
                compcert_bridge._extract_unicode_inplace_observation_path(
                    cpython_root=root,
                    rule=rule,
                    generic_path=path,
                )

    def test_314_consuming_source_shape_selects_postlude_capability(
        self,
    ) -> None:
        cpython_314 = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not cpython_314.is_dir():
            self.skipTest("clean CPython 3.14 checkout is unavailable")
        session = analyze_cpython(cpython_314)
        installations = build_installation_report(cpython_314)
        rule = extract_from_session(session, "BINARY_OP_ADD_UNICODE")
        generic_evidence = generic_operation_evidence(
            rule, installations
        )
        construction = unicode_add_construction_evidence(
            rule, build_unicode_add_construction_report(cpython_314)
        )
        path = extract_construction_guard_directed_generic_path(
            rule, cpython_314, construction
        )
        action = compcert_bridge._extract_unicode_add_path(
            cpython_root=cpython_314,
            rule=rule,
            generic_path=path,
        )
        postlude = compcert_bridge._extract_unicode_add_postlude_path(
            cpython_root=cpython_314,
            rule=rule,
            generic_path=path,
        )
        route = compcert_bridge._extract_unicode_add_guarded_route_path(
            cpython_root=cpython_314,
            rule=rule,
            generic_evidence=generic_evidence,
            generic_path=path,
        )
        self.assertEqual(action.opaque_leaf, "PyUnicode_Concat")
        self.assertEqual(
            postlude.canonical_profile,
            compcert_bridge.UNICODE_ADD_CONSUMING_POSTLUDE_PROFILE,
        )
        self.assertEqual(
            route.selector_provider_bindings,
            (
                ("NB_ADD", "PyNumber_Add"),
                ("NB_INPLACE_ADD", "PyNumber_InPlaceAdd"),
            ),
        )
        generated = extract_generated_tier1_binary_postlude(
            cpython_root=cpython_314,
            fast_target=rule.name,
            generic_target=rule.deopt.target,
            fast_action_marker=rule.fast_action.uop,
            generic_action_marker="_" + rule.deopt.target,
            canonical_kind=GENERATED_CONSUMING_BINARY_POSTLUDE_KIND,
            canonical_profile=postlude.canonical_profile,
        )
        validate_generated_tier1_binary_postlude(generated)
        self.assertEqual(
            generated.fast.cleanup_realization, "action-consumes-two"
        )
        self.assertEqual(generated.fast.error_label, "pop_2_error")
        self.assertEqual(
            generated.generic.cleanup_realization, "action-consumes-two"
        )
        self.assertEqual(generated.generic.error_label, "error")

    def test_generated_retained_source_shape_is_content_bound(self) -> None:
        rule, _generic_evidence, _construction, path = self._rule_path()
        postlude = compcert_bridge._extract_unicode_add_postlude_path(
            cpython_root=self.cpython,
            rule=rule,
            generic_path=path,
        )
        generated = extract_generated_tier1_binary_postlude(
            cpython_root=self.cpython,
            fast_target=rule.name,
            generic_target=rule.deopt.target,
            fast_action_marker=rule.fast_action.uop,
            generic_action_marker="_" + rule.deopt.target,
            canonical_kind=GENERATED_RETAINED_BINARY_POSTLUDE_KIND,
            canonical_profile=postlude.canonical_profile,
        )
        validate_generated_tier1_binary_postlude(generated)
        self.assertEqual(
            generated.fast.cleanup_realization,
            "post-action-consumes-two",
        )
        self.assertEqual(generated.fast.error_label, "error")
        self.assertEqual(generated.fast.result_store_offset, -2)
        self.assertEqual(generated.fast.success_stack_delta, -1)
        self.assertEqual(
            generated.generic.cleanup_realization,
            "post-action-consumes-two",
        )
        self.assertRegex(generated.semantic_sha256, r"^[0-9a-f]{64}$")
        self.assertRegex(
            generated.source_witness_sha256, r"^[0-9a-f]{64}$"
        )

    def test_generated_postlude_mutations_fail_closed(self) -> None:
        rule, _generic_evidence, _construction, path = self._rule_path()
        postlude = compcert_bridge._extract_unicode_add_postlude_path(
            cpython_root=self.cpython,
            rule=rule,
            generic_path=path,
        )
        source = (self.cpython / "Python/generated_cases.c.h").read_text()
        start = source.index("TARGET(BINARY_OP_ADD_UNICODE)")
        end = source.index("\n        TARGET(", start + 1)
        target = source[start:end]
        mutations = (
            (
                "result-store",
                "stack_pointer[-2] = res;",
                "stack_pointer[-3] = res;",
                "result store",
            ),
            (
                "stack-delta",
                "stack_pointer += -1;",
                "stack_pointer += -2;",
                "stack delta",
            ),
            (
                "cleanup",
                "PyStackRef_CLOSE_SPECIALIZED(value, "
                "_PyUnicode_ExactDealloc);",
                "(void)value;",
                "cleanup is missing or mixed",
            ),
            (
                "error-label",
                "JUMP_TO_LABEL(error);",
                "JUMP_TO_LABEL(pop_1_error);",
                "unsupported error label",
            ),
        )
        for label, old, new, expected_error in mutations:
            with self.subTest(label=label):
                changed_target = target.replace(old, new, 1)
                self.assertNotEqual(target, changed_target)
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    generated_path = root / "Python/generated_cases.c.h"
                    generated_path.parent.mkdir(parents=True)
                    generated_path.write_text(
                        source[:start] + changed_target + source[end:]
                    )
                    with self.assertRaisesRegex(
                        GeneratedTier1IRError, expected_error
                    ):
                        extract_generated_tier1_binary_postlude(
                            cpython_root=root,
                            fast_target=rule.name,
                            generic_target=rule.deopt.target,
                            fast_action_marker=rule.fast_action.uop,
                            generic_action_marker="_" + rule.deopt.target,
                            canonical_kind=(
                                GENERATED_RETAINED_BINARY_POSTLUDE_KIND
                            ),
                            canonical_profile=postlude.canonical_profile,
                        )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_314_consuming_unicode_closes_kernel_proof(self) -> None:
        cpython_314 = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not cpython_314.is_dir():
            self.skipTest("clean CPython 3.14 checkout is unavailable")
        session = analyze_cpython(cpython_314)
        installations = build_installation_report(cpython_314)
        rule = extract_from_session(session, "BINARY_OP_ADD_UNICODE")
        generic_evidence = generic_operation_evidence(
            rule, installations
        )
        construction = unicode_add_construction_evidence(
            rule, build_unicode_add_construction_report(cpython_314)
        )
        path = extract_construction_guard_directed_generic_path(
            rule, cpython_314, construction
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )

        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            rule_output = output / rule.name
            evidence = build_unicode_add_clight_evidence(
                cpython_root=cpython_314,
                project_root=self.project,
                rule=rule,
                generic_evidence=generic_evidence,
                generic_path=path,
                output_dir=rule_output,
                toolchain=toolchain,
            )
            validate_unicode_add_clight_evidence(evidence)
            validate_unicode_add_macro_binding(rule, evidence)
            self.assertIsNone(evidence.helper)
            self.assertEqual(
                evidence.canonical_postlude_profile,
                compcert_bridge.UNICODE_ADD_CONSUMING_POSTLUDE_PROFILE,
            )
            self.assertEqual(
                evidence.generated_postlude_ir.fast.error_label,
                "pop_2_error",
            )

            generated = instantiate_rocq(
                rule,
                generic_evidence=generic_evidence,
                construction_evidence=construction,
                installation_report=installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=path,
            )
            self.assertIn(
                "generated_consuming_binary_postlude", generated
            )
            self.assertIn(
                "generated_consuming_binary_postlude_valid", generated
            )
            self.assertIn(
                "extracted_generated_postlude_valid_checked", generated
            )
            self.assertNotIn(
                "generated_retained_binary_postlude\n        "
                "extracted_generated_postlude_receipt",
                generated,
            )
            self.assertIn("else opaque_generic_outside_guard s", generated)

            plan = build_proof_plan(
                rule,
                generic_evidence=generic_evidence,
                construction_evidence=construction,
                source_root=cpython_314,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertTrue(any(
                requirement.source_contract
                == "compcert-identical-object-action:" + evidence.evidence_id
                for requirement in plan.contracts
            ))

            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                self.project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            generated_path = rule_output / "generated/UnicodeAddTop.v"
            generated_path.write_text(generated)
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    "-Q", str(rule_output / "common"), "CRISCompCert",
                    "-Q", str(rule_output / "generated"), "ClightGenerated",
                    str(generated_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_314_inventory_selects_consuming_unicode_evidence(self) -> None:
        cpython_314 = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not cpython_314.is_dir():
            self.skipTest("clean CPython 3.14 checkout is unavailable")
        with tempfile.TemporaryDirectory(
            prefix=".compcert-unicode-314-inventory-test-",
            dir=self.project,
        ) as temporary:
            output = Path(temporary)
            report_path = output / "report.json"
            result = template_cli_main([
                "--cpython-root", str(cpython_314),
                "--opcode", "BINARY_OP_ADD_UNICODE",
                "--proof-plan-out", str(output / "plans.json"),
                "--report-out", str(report_path),
                "--rocq-root", str(self.project),
                "--compcert-evidence-out", str(output / "evidence"),
                "--compcert-clightgen",
                os.environ["COMPCERT_CLIGHTGEN"],
                "--compcert-coqc", os.environ["COMPCERT_COQC"],
                "--require-compcert-for-supported",
                "--preserve-canonical-auxiliaries",
            ])
            self.assertEqual(result, 0)
            report = json.loads(report_path.read_text())
            plan = report["plans"][0]
            self.assertEqual(plan["proof_status"], "proved")
            self.assertEqual(plan["kernel_check_status"], "passed")
            self.assertEqual(
                plan["kernel_binding_validation_status"], "passed"
            )
            self.assertEqual(len(plan["contracts"]), 1)
            self.assertTrue(
                plan["contracts"][0]["source_contract"].startswith(
                    "compcert-identical-object-action:"
                )
            )
            tcb = report["tcb_inventory"]
            self.assertEqual(tcb["selected_trusted_contract_count"], 0)
            self.assertEqual(tcb["selected_derived_contract_count"], 1)
            self.assertIn(
                "compcert-evidence:BINARY_OP_ADD_UNICODE",
                {
                    item["provider_id"]
                    for item in report["evidence_providers"]
                },
            )
            generated = (self.project / plan["generated_rocq"]).read_text()
            self.assertIn(
                "generated_consuming_binary_postlude", generated
            )
            self.assertNotIn(
                "generated_retained_binary_postlude\n        "
                "extracted_generated_postlude_receipt",
                generated,
            )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_no_manual_unicode_meaning_closes_kernel_proof(self) -> None:
        rule, generic_evidence, construction, path = self._rule_path()
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            rule_output = output / rule.name
            evidence = build_unicode_add_clight_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                generic_evidence=generic_evidence,
                generic_path=path,
                output_dir=rule_output,
                toolchain=toolchain,
            )
            validate_unicode_add_clight_evidence(evidence)
            validate_unicode_add_macro_binding(rule, evidence)
            self.assertIsNone(evidence.helper)
            self.assertEqual(evidence.opaque_leaf, "PyUnicode_Concat")
            self.assertEqual(
                evidence.generic_selector_cases,
                ("NB_ADD", "NB_INPLACE_ADD"),
            )
            self.assertEqual(path.value_domain, "unicode-add-construction")

            changed_generated_fast = replace(
                evidence.generated_postlude_ir.fast,
                result_store_offset=-3,
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid generated exact-unicode"
            ):
                validate_unicode_add_clight_evidence(
                    replace(
                        evidence,
                        generated_postlude_ir=replace(
                            evidence.generated_postlude_ir,
                            fast=changed_generated_fast,
                        ),
                    )
                )

            changed_route = list(evidence.generic_route_source_bindings)
            changed_route[-1] = (
                changed_route[-1][0],
                "PyUnicode_Append",
                *changed_route[-1][2:],
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_unicode_add_clight_evidence(
                    replace(
                        evidence,
                        generic_route_source_bindings=tuple(changed_route),
                    )
                )
            with self.assertRaisesRegex(
                CompCertBridgeError, "does not bind the current RuleIR"
            ):
                validate_unicode_add_macro_binding(
                    replace(rule, parts=rule.parts[:-1]), evidence
                )

            generated = instantiate_rocq(
                rule,
                generic_evidence=generic_evidence,
                construction_evidence=construction,
                installation_report=self.installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=path,
            )
            self.assertNotIn("From CRIS.cpython_unicode_add", generated)
            self.assertNotIn("UnicodeAddConstructionExtracted", generated)
            self.assertNotIn("character-sequence", generated)
            self.assertNotIn("Axiom ", generated)
            self.assertNotIn("Parameter ", generated)
            self.assertIn(
                "generated_retained_binary_postlude", generated
            )
            self.assertIn(
                "generated_retained_binary_postlude_valid", generated
            )
            self.assertIn(
                evidence.generated_postlude_ir.source_witness_sha256,
                generated,
            )
            self.assertIn("else opaque_generic_outside_guard s", generated)
            self.assertIn(evidence.rocq_relational_theorem, generated)

            plan = build_proof_plan(
                rule,
                generic_evidence=generic_evidence,
                construction_evidence=construction,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertTrue(any(
                requirement.semantic_boundary
                == "compcert-identical-object-action-observation"
                and requirement.source_contract
                == (
                    "compcert-identical-object-action:"
                    + evidence.evidence_id
                )
                for requirement in plan.contracts
            ))

            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                self.project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            generated_path = rule_output / "generated/UnicodeAddTop.v"
            generated_path.write_text(generated)
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    "-Q", str(rule_output / "common"), "CRISCompCert",
                    "-Q", str(rule_output / "generated"), "ClightGenerated",
                    str(generated_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )


class GuardedUnaryClightIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        project = Path(__file__).resolve().parents[3]
        cls.project = project
        cls.cpython = project.parent / "cpython-3.15.0b4"
        if not cls.cpython.is_dir():
            raise unittest.SkipTest("clean CPython 3.16 checkout is unavailable")
        cls.session = analyze_cpython(cls.cpython)
        cls.installations = build_installation_report(cls.cpython)

    def test_generated_unary_targets_are_source_bound_across_revisions(
        self,
    ) -> None:
        roots = (
            self.cpython,
            self.project.parent / "cpython-fresh-3.14-8ece4da",
        )
        names = (
            "TO_BOOL_ALWAYS_TRUE",
            "TO_BOOL_BOOL",
            "TO_BOOL_INT",
            "TO_BOOL_LIST",
            "TO_BOOL_NONE",
            "TO_BOOL_STR",
        )
        for cpython in roots:
            if not cpython.is_dir():
                continue
            session = analyze_cpython(cpython)
            installations = build_installation_report(cpython)
            for name in names:
                with self.subTest(cpython=cpython.name, name=name):
                    rule = extract_from_session(session, name)
                    if rule.fast_action.kind == "macro":
                        markers = tuple(
                            part.name
                            for part in rule.parts
                            if hasattr(part, "body_text")
                            and "res =" in part.body_text
                        )
                        self.assertEqual(len(markers), 1)
                        marker = markers[0]
                    else:
                        marker = rule.fast_action.uop
                    generated = extract_generated_tier1_unary_postlude(
                        cpython_root=cpython,
                        fast_target=rule.name,
                        generic_target=rule.deopt.target,
                        fast_action_marker=marker,
                        generic_action_marker="_" + rule.deopt.target,
                        canonical_profile=(
                            compcert_bridge.GUARDED_UNARY_POSTLUDE_PROFILE
                        ),
                    )
                    validate_generated_tier1_unary_postlude(generated)
                    generated_source = (
                        cpython / "Python/generated_cases.c.h"
                    ).read_text()
                    for target in (generated.fast, generated.generic):
                        bindings = (
                            target.target_binding,
                            target.action_binding,
                            *target.stack_mutation_source_bindings,
                            *target.cleanup_frame_sync_source_bindings,
                        )
                        for binding in bindings:
                            self.assertEqual(
                                sha256(generated_source[
                                    binding.start_offset:
                                    binding.end_offset
                                ].encode()).hexdigest(),
                                binding.content_sha256,
                            )
                    self.assertEqual(
                        generated.canonical_kind,
                        GENERATED_GUARDED_UNARY_TRUTH_POSTLUDE_KIND,
                    )
                    self.assertEqual(generated.fast.guard_deopt_target, "TO_BOOL")
                    self.assertTrue(
                        generated.fast.guard_deopt_before_action
                    )
                    self.assertEqual(
                        generated.generic.result_realization,
                        "pop-push-result",
                    )
                    self.assertEqual(
                        generated.generic.cleanup_realization,
                        "action-cleanup-call",
                    )
                    self.assertEqual(
                        generated.generic.stack_memory_realization,
                        "pop-push-memory",
                    )
                    if cpython.name == "cpython-fresh-3.14-8ece4da":
                        expected_fast_frame = {
                            "TO_BOOL_ALWAYS_TRUE": (
                                "spill-close-restore",
                                -1,
                                "input-excluded",
                            ),
                            "TO_BOOL_BOOL": (
                                "no-cleanup", None, "no-cleanup"
                            ),
                            "TO_BOOL_INT": (
                                "spill-close-restore",
                                -1,
                                "input-excluded",
                            ),
                            "TO_BOOL_LIST": (
                                "spill-close-restore",
                                0,
                                "canonical-result-live",
                            ),
                            "TO_BOOL_NONE": (
                                "no-cleanup", None, "no-cleanup"
                            ),
                            "TO_BOOL_STR": (
                                "spill-close-restore",
                                -1,
                                "input-excluded",
                            ),
                        }[name]
                        expected_generic_frame = (
                            "spill-close-restore",
                            -1,
                            "input-excluded",
                        )
                        expected_frame_relation = {
                            "TO_BOOL_BOOL": (
                                "no-observable-cleanup-context"
                            ),
                            "TO_BOOL_NONE": (
                                "no-observable-cleanup-context"
                            ),
                            "TO_BOOL_LIST": (
                                "canonical-result-root-extension"
                            ),
                        }.get(name, "same-published-popped-prefix")
                        expected_frame_source_variant = (
                            "get-optional-null+set-field"
                        )
                    else:
                        expected_fast_frame = {
                            "TO_BOOL_ALWAYS_TRUE": (
                                "publish-validate-close-invalidate",
                                0,
                                "canonical-result-live",
                            ),
                            "TO_BOOL_BOOL": (
                                "no-cleanup", None, "no-cleanup"
                            ),
                            "TO_BOOL_INT": (
                                "no-explicit-publish",
                                None,
                                "not-published-by-target",
                            ),
                            "TO_BOOL_LIST": (
                                "publish-validate-close-invalidate",
                                0,
                                "canonical-result-live",
                            ),
                            "TO_BOOL_NONE": (
                                "no-cleanup", None, "no-cleanup"
                            ),
                            "TO_BOOL_STR": (
                                "no-explicit-publish",
                                None,
                                "not-published-by-target",
                            ),
                        }[name]
                        expected_generic_frame = (
                            "publish-validate-close-invalidate",
                            -1,
                            "input-excluded",
                        )
                        expected_frame_relation = {
                            "TO_BOOL_BOOL": (
                                "no-observable-cleanup-context"
                            ),
                            "TO_BOOL_NONE": (
                                "no-observable-cleanup-context"
                            ),
                            "TO_BOOL_ALWAYS_TRUE": (
                                "canonical-result-root-extension"
                            ),
                            "TO_BOOL_LIST": (
                                "canonical-result-root-extension"
                            ),
                        }.get(
                            name,
                            (
                                "specialized-nonpublishing-vs-"
                                "generic-published"
                            ),
                        )
                        expected_frame_source_variant = (
                            "direct-get-set+debug-validity-bit"
                        )
                    self.assertEqual(
                        (
                            generated.fast.cleanup_frame_sync_kind,
                            generated.fast.cleanup_frame_stack_offset,
                            generated.fast.cleanup_frame_top_kind,
                        ),
                        expected_fast_frame,
                    )
                    self.assertEqual(
                        (
                            generated.generic.cleanup_frame_sync_kind,
                            generated.generic.cleanup_frame_stack_offset,
                            generated.generic.cleanup_frame_top_kind,
                        ),
                        expected_generic_frame,
                    )
                    self.assertTrue(all(
                        re.fullmatch(
                            r"[0-9a-f]{64}", binding.content_sha256
                        )
                        for binding in (
                            generated.fast
                            .cleanup_frame_sync_source_bindings
                            + generated.generic
                            .cleanup_frame_sync_source_bindings
                        )
                    ))
                    if (
                        cpython.name == "cpython-fresh-3.14-8ece4da"
                        and name in {"TO_BOOL_INT", "TO_BOOL_STR"}
                    ):
                        self.assertEqual(
                            generated.fast.stack_memory_realization,
                            "conditional-balanced-overwrite-memory",
                        )
                    self.assertRegex(
                        generated.source_witness_sha256, r"^[0-9a-f]{64}$"
                    )
                    if name == "TO_BOOL_ALWAYS_TRUE":
                        construction = always_true_construction_evidence(
                            rule,
                            build_to_bool_always_true_construction_report(
                                cpython
                            ),
                        )
                        path = extract_always_true_guard_directed_generic_path(
                            rule, cpython, construction
                        )
                    else:
                        truth = truthiness_evidence(rule, installations)
                        path = extract_truthiness_guard_directed_generic_path(
                            rule,
                            cpython,
                            truth,
                            defer_action_agreement_to_c=True,
                        )
                    from tools.cpython_specialize.guarded_observation_ir import (
                        lower_guarded_unary_observation,
                    )

                    observation = lower_guarded_unary_observation(
                        rule, cpython, path
                    )
                    cleanup = compcert_bridge.build_generated_unary_cleanup_normalization_profile(
                        cpython, observation, generated
                    )
                    cleanup.validate()
                    stack_commit = compcert_bridge.build_generated_unary_stack_commit_normalization_profile(
                        cpython,
                        observation, generated, cleanup
                    )
                    stack_commit.validate()
                    self.assertEqual(
                        stack_commit.cleanup_frame_context_relation,
                        expected_frame_relation,
                    )
                    self.assertEqual(
                        stack_commit.frame_stack_pointer_source_profile
                        .source_variant,
                        expected_frame_source_variant,
                    )
                    stack_commit.frame_stack_pointer_source_profile.validate()
                    if expected_frame_relation == (
                        "no-observable-cleanup-context"
                    ):
                        self.assertEqual(
                            stack_commit.cleanup_frame_adequacy_status,
                            "vacuous-under-cleanup-normalization",
                        )
                        self.assertEqual(
                            stack_commit.cleanup_frame_context_obligations,
                            (),
                        )
                    elif expected_frame_relation == (
                        "specialized-nonpublishing-vs-generic-published"
                    ):
                        frontier = cleanup.specialized_cleanup_frontier
                        self.assertIsNotNone(frontier)
                        frontier.validate()
                        self.assertIsNone(
                            frontier.configured_macro_expansion
                        )
                        self.assertIsNone(
                            frontier.configured_source_functions
                        )
                        self.assertEqual(
                            stack_commit.cleanup_frame_adequacy_status,
                            "source-effect-frontier-open",
                        )
                        self.assertEqual(
                            stack_commit
                            .cleanup_reentrancy_frontier_semantic_sha256,
                            frontier.semantic_sha256,
                        )
                        self.assertEqual(
                            stack_commit.cleanup_reentrancy_frontier_status,
                            "open-source-effect-frontier",
                        )
                        self.assertEqual(
                            stack_commit.cleanup_frame_context_obligations,
                            (
                                *frontier.obligations,
                                "generic-cleanup-published-prefix-safe",
                            ),
                        )
                        if cpython == self.cpython and name == "TO_BOOL_INT":
                            with self.assertRaisesRegex(
                                CompCertBridgeError,
                                "cleanup reentrancy frontier profile",
                            ):
                                replace(
                                    frontier,
                                    status=(
                                        "closed-source-effect-call-closure"
                                    ),
                                ).validate()
                        if name == "TO_BOOL_INT":
                            self.assertIn(
                                "compact-integer-predicate",
                                frontier.guard_entailed_atomic_contracts,
                            )
                            self.assertNotIn(
                                "PyObject_Free",
                                tuple(
                                    atom.source_symbol
                                    for atom in frontier.frontier
                                ),
                            )
                        elif name == "TO_BOOL_STR":
                            self.assertEqual(
                                frontier.relational_shared_leaf_symbols,
                                ("unicode_dealloc",),
                            )
                            self.assertEqual(
                                tuple(
                                    binding[0]
                                    for binding in
                                    frontier.reachable_source_bindings
                                ),
                                ("_PyUnicode_ExactDealloc",),
                            )
                            self.assertEqual(
                                tuple(
                                    (atom.source_symbol, atom.resolution)
                                    for atom in frontier.frontier
                                ),
                                ((
                                    "unicode_dealloc",
                                    "relational-shared-leaf",
                                ),),
                            )
                    else:
                        self.assertEqual(
                            stack_commit.cleanup_frame_adequacy_status,
                            "compiled-clight-observation-kernel-checked",
                        )
                        self.assertEqual(
                            stack_commit.cleanup_frame_context_obligations,
                            (),
                        )
                    self.assertEqual(
                        stack_commit.frame_stack_pointer_source_profile
                        .clight_lowering_kind,
                        (
                            "addressed-stackpointer-cell+configured-"
                            "helper-effect"
                        ),
                    )
                    validate_compact_stackref_observation_source_profile(
                        stack_commit.stackref_observation_source_profile
                    )
                    self.assertEqual(
                        stack_commit.observed_stack_cell_c_type,
                        "void *",
                    )
                    self.assertEqual(
                        stack_commit.observed_stack_cell_width_bits,
                        64,
                    )
                    self.assertEqual(
                        stack_commit.stackref_to_cell_projection,
                        "PyStackRef_AsPyObjectBorrow:erase-ownership-tag",
                    )
                    self.assertEqual(
                        stack_commit.stack_memory_observation,
                        "top-object-pointer+restored-stack-pointer",
                    )
                    self.assertEqual(
                        tuple(
                            binding[0]
                            for binding in (
                                stack_commit
                                .canonical_bool_stackref_source_bindings
                            )
                        ),
                        ("PyStackRef_True", "PyStackRef_False"),
                    )
                    self.assertEqual(
                        stack_commit.canonical_bool_stackref_observation,
                        "tagged-immortal-true-or-false-object-pointer",
                    )
                    expected_stack_kind = {
                        "preserve-input-slot": (
                            "preserved-canonical-input-vs-pop-push"
                        ),
                        "store-result-in-current-slot": (
                            "same-slot-result-vs-pop-push"
                        ),
                        "pop-push-result": (
                            "pop-push-result-on-both-paths"
                        ),
                    }[generated.fast.result_realization]
                    self.assertEqual(
                        stack_commit.normalization_kind,
                        expected_stack_kind,
                    )
                    self.assertEqual(
                        stack_commit.selected_generic_error_mode,
                        (
                            "unreachable-under-guarded-observation-"
                            "precondition"
                        ),
                    )
                    if not generated.fast.cleanup_call_symbols:
                        expected_cleanup_kind = (
                            "guarded-immortal-close-noop"
                        )
                    elif (
                        generated.fast.cleanup_call_symbols
                        == generated.generic.cleanup_call_symbols
                    ):
                        expected_cleanup_kind = "same-close-event"
                    elif generated.fast.cleanup_call_symbols == (
                        "PyStackRef_XCLOSE",
                    ):
                        expected_cleanup_kind = (
                            "nonnull-xclose-to-close-event"
                        )
                    else:
                        expected_cleanup_kind = (
                            "exact-specialized-to-close-event"
                        )
                    self.assertEqual(
                        cleanup.normalization_kind,
                        expected_cleanup_kind,
                    )
                    natural = None
                    singleton = None
                    invariant = observation.representation_invariant
                    if invariant is not None and invariant.kind == (
                        "measure-nonnegative"
                    ):
                        natural = build_natural_measure_source_profile(
                            cpython, invariant
                        )
                    elif invariant is not None and invariant.kind == (
                        "singleton-iff-zero-measure"
                    ):
                        singleton = (
                            compcert_bridge.build_singleton_measure_source_profile(
                                cpython, invariant
                            )
                        )
                    rendered = compcert_bridge.render_guarded_unary_observation_slice(
                        observation,
                        natural,
                        singleton,
                        cleanup,
                        stack_commit,
                    )
                    stack_rendered = (
                        compcert_bridge
                        .render_guarded_unary_stack_commit_slice(
                            stack_commit
                        )
                    )
                    fast_stack = stack_rendered.split(
                        "_CRISFastStackCommit", 1
                    )[1].split("_CRISGenericStackCommit", 1)[0]
                    generic_stack = stack_rendered.split(
                        "_CRISGenericStackCommit", 1
                    )[1]
                    self.assertIn("void **stack_pointer", stack_rendered)
                    self.assertIn("void *result", stack_rendered)
                    self.assertIn("int selected_true", stack_rendered)
                    self.assertNotIn("int *stack_pointer", stack_rendered)
                    self.assertIn(
                        "_CRISFastCleanupFrameContext", stack_rendered
                    )
                    self.assertIn(
                        "_CRISGenericCleanupFrameContext", stack_rendered
                    )
                    self.assertIn(
                        "void ***frame_stackpointer_cell", stack_rendered
                    )
                    expected_observed_frame = (
                        "entry_stack_pointer"
                        if expected_frame_relation
                        == "no-observable-cleanup-context"
                        else "entry_stack_pointer - 1"
                    )
                    self.assertIn(
                        "return " + expected_observed_frame + ";",
                        stack_rendered,
                    )
                    if expected_fast_frame[1] == 0:
                        self.assertIn(
                            "*frame_stackpointer_cell = "
                            "entry_stack_pointer;",
                            stack_rendered,
                        )
                    self.assertIn(
                        "*frame_stackpointer_cell = "
                        "entry_stack_pointer - 1;",
                        stack_rendered,
                    )
                    self.assertIn(
                        "return stack_pointer[-1];", fast_stack
                    )
                    self.assertEqual(
                        generic_stack.count("stack_pointer -= 1;"), 1
                    )
                    self.assertEqual(
                        generic_stack.count("stack_pointer += 1;"), 1
                    )
                    self.assertIn(
                        "stack_pointer[0] = result;", generic_stack
                    )
                    fast_memory = generated.fast.stack_memory_realization
                    if fast_memory == "preserve-input-memory":
                        self.assertNotIn("= result;", fast_stack)
                        self.assertNotEqual(fast_stack, generic_stack)
                    elif fast_memory == (
                        "conditional-balanced-overwrite-memory"
                    ):
                        self.assertIn("if (selected_true)", fast_stack)
                    elif fast_memory == "overwrite-current-memory":
                        self.assertIn(
                            "stack_pointer[-1] = result;", fast_stack
                        )
                        self.assertNotIn(
                            "stack_pointer -= 1;", fast_stack
                        )
                        self.assertNotEqual(fast_stack, generic_stack)
                    elif fast_memory == (
                        "conditional-balanced-overwrite-memory"
                    ):
                        self.assertIn("if (result)", fast_stack)
                        self.assertEqual(
                            fast_stack.count("stack_pointer -= 1;"), 1
                        )
                        self.assertEqual(
                            fast_stack.count("stack_pointer += 1;"), 1
                        )
                        self.assertIn(
                            "stack_pointer[-1] = result;", fast_stack
                        )
                    else:
                        self.assertEqual(fast_memory, "pop-push-memory")
                        self.assertIn(
                            "stack_pointer -= 1;", fast_stack
                        )
                    expected_mentions = (
                        0
                        if cleanup.fast_observable_event_count == 0
                        else 3
                    )
                    self.assertEqual(
                        rendered.count("_CRISStackRefClose("),
                        expected_mentions,
                    )
                    self.assertEqual(
                        rendered.count("_CRISStackCommitBool("),
                        3,
                    )
                    fast_wrapper = rendered.split(
                        "_CRISFast", 1
                    )[1].split("_CRISGeneric", 1)[0]
                    generic_wrapper = rendered.split(
                        "_CRISGeneric", 1
                    )[1]
                    for wrapper in (fast_wrapper, generic_wrapper):
                        commit_position = wrapper.index(
                            "_CRISStackCommitBool("
                        )
                        self.assertLess(
                            commit_position,
                            wrapper.rindex("return result;"),
                        )
                        if cleanup.fast_observable_event_count == 1:
                            self.assertLess(
                                wrapper.index("_CRISStackRefClose("),
                                commit_position,
                            )

    def test_generated_unary_target_mutations_fail_closed(self) -> None:
        source = (
            self.cpython / "Python/generated_cases.c.h"
        ).read_text()
        start = source.index("TARGET(TO_BOOL_LIST)")
        end = source.index("\n        TARGET(", start + 1)
        target = source[start:end]
        mutations = (
            (
                "result-store",
                "stack_pointer[-1] = res;",
                "stack_pointer[-2] = res;",
                "stack realization changed",
            ),
            (
                "cleanup",
                "PyStackRef_XCLOSE(value);",
                "(void)value;",
                "cleanup call is missing",
            ),
            (
                "deopt-target",
                "JUMP_TO_PREDICTED(TO_BOOL);",
                "JUMP_TO_PREDICTED(BINARY_OP);",
                "no longer deopts to TO_BOOL",
            ),
        )
        for label, old, new, expected_error in mutations:
            with self.subTest(label=label):
                changed = target.replace(old, new, 1)
                self.assertNotEqual(target, changed)
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    generated_path = root / "Python/generated_cases.c.h"
                    generated_path.parent.mkdir(parents=True)
                    generated_path.write_text(
                        source[:start] + changed + source[end:]
                    )
                    with self.assertRaisesRegex(
                        GeneratedTier1IRError, expected_error
                    ):
                        extract_generated_tier1_unary_postlude(
                            cpython_root=root,
                            fast_target="TO_BOOL_LIST",
                            generic_target="TO_BOOL",
                            fast_action_marker="_TO_BOOL_LIST",
                            generic_action_marker="_TO_BOOL",
                            canonical_profile=(
                                compcert_bridge
                                .GUARDED_UNARY_POSTLUDE_PROFILE
                            ),
                        )

        generic_start = source.index("TARGET(TO_BOOL)")
        generic_end = source.index("\n        TARGET(", generic_start + 1)
        generic = source[generic_start:generic_end]
        changed_generic = generic.replace(
            "JUMP_TO_LABEL(error);",
            "JUMP_TO_LABEL(pop_1_error);",
            1,
        )
        self.assertNotEqual(generic, changed_generic)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated_path = root / "Python/generated_cases.c.h"
            generated_path.parent.mkdir(parents=True)
            generated_path.write_text(
                source[:generic_start]
                + changed_generic
                + source[generic_end:]
            )
            with self.assertRaisesRegex(
                GeneratedTier1IRError, "generic unary error transfer changed"
            ):
                extract_generated_tier1_unary_postlude(
                    cpython_root=root,
                    fast_target="TO_BOOL_LIST",
                    generic_target="TO_BOOL",
                    fast_action_marker="_TO_BOOL_LIST",
                    generic_action_marker="_TO_BOOL",
                    canonical_profile=(
                        compcert_bridge.GUARDED_UNARY_POSTLUDE_PROFILE
                    ),
                )

    def test_generated_conditional_stack_memory_drift_fails_closed(
        self,
    ) -> None:
        cpython = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not cpython.is_dir():
            self.skipTest("clean CPython 3.14 checkout is unavailable")
        source = (cpython / "Python/generated_cases.c.h").read_text()
        start = source.index("TARGET(TO_BOOL_INT)")
        end = source.index("\n        TARGET(", start + 1)
        target = source[start:end]
        changed = target.replace("else {", "if (1) {", 1)
        self.assertNotEqual(target, changed)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated_path = root / "Python/generated_cases.c.h"
            generated_path.parent.mkdir(parents=True)
            generated_path.write_text(
                source[:start] + changed + source[end:]
            )
            with self.assertRaisesRegex(
                GeneratedTier1IRError,
                "conditional stack balance is not true-selected",
            ):
                extract_generated_tier1_unary_postlude(
                    cpython_root=root,
                    fast_target="TO_BOOL_INT",
                    generic_target="TO_BOOL",
                    fast_action_marker="_TO_BOOL_INT",
                    generic_action_marker="_TO_BOOL",
                    canonical_profile=(
                        compcert_bridge.GUARDED_UNARY_POSTLUDE_PROFILE
                    ),
                )

    def test_generated_cleanup_frame_sync_drift_fails_closed(self) -> None:
        cpython = self.cpython
        source = (cpython / "Python/generated_cases.c.h").read_text()
        start = source.index("TARGET(TO_BOOL_LIST)")
        end = source.index("\n        TARGET(", start + 1)
        target = source[start:end]
        changed = target.replace(
            "_PyFrame_StackPointerValidate(frame);",
            "_PyFrame_StackPointerInvalidate(frame);",
            1,
        )
        self.assertNotEqual(target, changed)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated_path = root / "Python/generated_cases.c.h"
            generated_path.parent.mkdir(parents=True)
            generated_path.write_text(
                source[:start] + changed + source[end:]
            )
            with self.assertRaisesRegex(
                GeneratedTier1IRError,
                "cleanup/frame synchronization changed",
            ):
                extract_generated_tier1_unary_postlude(
                    cpython_root=root,
                    fast_target="TO_BOOL_LIST",
                    generic_target="TO_BOOL",
                    fast_action_marker="_TO_BOOL_LIST",
                    generic_action_marker="_TO_BOOL",
                    canonical_profile=(
                        compcert_bridge.GUARDED_UNARY_POSTLUDE_PROFILE
                    ),
                )

    def test_generated_cleanup_primitive_drift_fails_closed(self) -> None:
        rule = extract_from_session(self.session, "TO_BOOL_LIST")
        truth = truthiness_evidence(rule, self.installations)
        path = extract_truthiness_guard_directed_generic_path(
            rule,
            self.cpython,
            truth,
            defer_action_agreement_to_c=True,
        )
        from tools.cpython_specialize.guarded_observation_ir import (
            lower_guarded_unary_observation,
        )

        observation = lower_guarded_unary_observation(
            rule, self.cpython, path
        )
        marker = (
            next(
                part.name
                for part in rule.parts
                if hasattr(part, "body_text") and "res =" in part.body_text
            )
            if rule.fast_action.kind == "macro"
            else rule.fast_action.uop
        )
        postlude = extract_generated_tier1_unary_postlude(
            cpython_root=self.cpython,
            fast_target=rule.name,
            generic_target=rule.deopt.target,
            fast_action_marker=marker,
            generic_action_marker="_" + rule.deopt.target,
            canonical_profile=compcert_bridge.GUARDED_UNARY_POSTLUDE_PROFILE,
        )
        original_binding_text = compcert_bridge._binding_text

        def changed_binding_text(cpython_root, binding):
            text = original_binding_text(cpython_root, binding)
            if binding[0] == "PyStackRef_CLOSE":
                return text.replace(
                    "Py_DECREF_MORTAL", "Py_INCREF", 1
                )
            return text

        with patch.object(
            compcert_bridge,
            "_binding_text",
            side_effect=changed_binding_text,
        ):
            with self.assertRaisesRegex(
                CompCertBridgeError,
                "stackref close primitive changed",
            ):
                compcert_bridge.build_generated_unary_cleanup_normalization_profile(
                    self.cpython, observation, postlude
                )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_direct_truth_terms_close_on_cpython_314(self) -> None:
        cpython = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not cpython.is_dir():
            self.skipTest("clean CPython 3.14 checkout is unavailable")
        session = analyze_cpython(cpython)
        installations = build_installation_report(cpython)
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        expected = {
            "TO_BOOL_BOOL": (
                "preserve-input-slot",
                "no-cleanup-input-preserved",
            ),
            "TO_BOOL_INT": (
                "store-result-in-current-slot",
                "action-cleanup-call",
            ),
            "TO_BOOL_NONE": (
                "store-result-in-current-slot",
                "no-cleanup-guarded-immortal-singleton",
            ),
        }
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                self.project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            for name, (result_kind, cleanup_kind) in expected.items():
                with self.subTest(name=name):
                    rule = extract_from_session(session, name)
                    truth = truthiness_evidence(rule, installations)
                    path = extract_truthiness_guard_directed_generic_path(
                        rule,
                        cpython,
                        truth,
                        defer_action_agreement_to_c=True,
                    )
                    rule_output = output / name
                    evidence = build_guarded_unary_clight_evidence(
                        cpython_root=cpython,
                        project_root=self.project,
                        rule=rule,
                        generic_path=path,
                        output_dir=rule_output,
                        toolchain=toolchain,
                    )
                    self.assertEqual(
                        evidence.generated_postlude_ir.fast.result_realization,
                        result_kind,
                    )
                    expected_memory_kind = {
                        "TO_BOOL_BOOL": "preserve-input-memory",
                        "TO_BOOL_INT": (
                            "conditional-balanced-overwrite-memory"
                        ),
                        "TO_BOOL_NONE": "overwrite-current-memory",
                    }[name]
                    self.assertEqual(
                        evidence.generated_postlude_ir.fast
                        .stack_memory_realization,
                        expected_memory_kind,
                    )
                    self.assertEqual(
                        evidence.stack_commit_normalization_profile
                        .fast_stack_memory_realization,
                        expected_memory_kind,
                    )
                    self.assertEqual(
                        evidence.generated_postlude_ir.fast.cleanup_realization,
                        cleanup_kind,
                    )
                    generated = instantiate_rocq(
                        rule,
                        truth_evidence=truth,
                        installation_report=installations,
                        compcert_evidence=evidence,
                        helper_contracts=(),
                        generic_path_ir=path,
                    )
                    validate_generated_template_instantiation(
                        "truthiness.exact-value.v1",
                        generated,
                        project_root=self.project,
                    )
                    generated_path = (
                        rule_output / "generated" / f"{name}314Top.v"
                    )
                    generated_path.write_text(generated)
                    subprocess.run(
                        [
                            str(toolchain.coqc),
                            "-Q", str(cris_root), "CRIS",
                            "-Q", str(rule_output / "common"),
                            "CRISCompCert",
                            "-Q", str(rule_output / "generated"),
                            "ClightGenerated",
                            str(generated_path),
                        ],
                        check=True,
                        capture_output=True,
                        text=True,
                    )

    def test_natural_measure_reader_source_drift_fails_closed(self) -> None:
        rule = extract_from_session(self.session, "TO_BOOL_LIST")
        truth = truthiness_evidence(rule, self.installations)
        path = extract_truthiness_guard_directed_generic_path(
            rule,
            self.cpython,
            truth,
            defer_action_agreement_to_c=True,
        )
        from tools.cpython_specialize.guarded_observation_ir import (
            lower_guarded_unary_observation,
        )

        observation = lower_guarded_unary_observation(
            rule, self.cpython, path
        )
        invariant = observation.representation_invariant
        self.assertIsNotNone(invariant)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for source_file in (
                "Include/cpython/listobject.h",
                "Include/object.h",
                "pyconfig.h",
            ):
                destination = root / source_file
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.cpython / source_file, destination)
            reader = root / "Include/cpython/listobject.h"
            source = reader.read_text()
            old = "return Py_SIZE(list);"
            self.assertIn(old, source)
            reader.write_text(source.replace(
                old, "return list->allocated;", 1
            ))
            with self.assertRaisesRegex(
                CompCertBridgeError,
                "measure reader is missing or ambiguous",
            ):
                build_natural_measure_source_profile(root, invariant)

    def test_natural_measure_profile_accepts_source_only_pyconfig(self) -> None:
        rule = extract_from_session(self.session, "TO_BOOL_LIST")
        truth = truthiness_evidence(rule, self.installations)
        path = extract_truthiness_guard_directed_generic_path(
            rule,
            self.cpython,
            truth,
            defer_action_agreement_to_c=True,
        )
        from tools.cpython_specialize.guarded_observation_ir import (
            lower_guarded_unary_observation,
        )

        observation = lower_guarded_unary_observation(
            rule, self.cpython, path
        )
        invariant = observation.representation_invariant
        self.assertIsNotNone(invariant)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for source_file in (
                "Include/cpython/listobject.h",
                "Include/object.h",
                "pyconfig.h.in",
            ):
                destination = root / source_file
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.cpython / source_file, destination)
            profile = build_natural_measure_source_profile(root, invariant)
            profile.validate()
            self.assertEqual(
                profile.source_bindings[-1][1], "pyconfig.h.in"
            )

    def test_singleton_measure_source_drift_fails_closed(self) -> None:
        rule = extract_from_session(self.session, "TO_BOOL_STR")
        truth = truthiness_evidence(rule, self.installations)
        path = extract_truthiness_guard_directed_generic_path(
            rule,
            self.cpython,
            truth,
            defer_action_agreement_to_c=True,
        )
        from tools.cpython_specialize.guarded_observation_ir import (
            lower_guarded_unary_observation,
        )

        observation = lower_guarded_unary_observation(
            rule, self.cpython, path
        )
        invariant = observation.representation_invariant
        self.assertIsNotNone(invariant)
        source_files = (
            "Include/internal/pycore_global_strings.h",
            "Include/internal/pycore_global_objects.h",
            "Include/internal/pycore_runtime_init.h",
            "Include/internal/pycore_runtime_init_generated.h",
            "Include/cpython/unicodeobject.h",
            "Objects/unicodeobject.c",
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for source_file in source_files:
                destination = root / source_file
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.cpython / source_file, destination)
            generated = (
                root / "Include/internal/pycore_runtime_init_generated.h"
            )
            source = generated.read_text()
            old = 'INIT_STR(empty, "")'
            self.assertIn(old, source)
            generated.write_text(source.replace(
                old, 'INIT_STR(empty, "not-empty")', 1
            ))
            with self.assertRaisesRegex(
                CompCertBridgeError, "common guard atom"
            ):
                compcert_bridge.build_singleton_measure_source_profile(
                    root, invariant
                )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_always_true_action_agreement_is_compcert_derived(self) -> None:
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        roots = (
            self.cpython,
            self.project.parent / "cpython-fresh-3.14-8ece4da",
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            for cpython in roots:
                if not cpython.is_dir():
                    continue
                with self.subTest(cpython=cpython.name):
                    session = analyze_cpython(cpython)
                    rule = extract_from_session(
                        session, "TO_BOOL_ALWAYS_TRUE"
                    )
                    report = build_to_bool_always_true_construction_report(
                        cpython
                    )
                    construction = always_true_construction_evidence(
                        rule, report
                    )
                    path = extract_always_true_guard_directed_generic_path(
                        rule, cpython, construction
                    )
                    evidence = build_guarded_unary_clight_evidence(
                        cpython_root=cpython,
                        project_root=self.project,
                        rule=rule,
                        generic_path=path,
                        output_dir=output / cpython.name,
                        toolchain=toolchain,
                    )
                    validate_guarded_unary_macro_binding(rule, evidence)
                    self.assertIsNone(evidence.helper)
                    self.assertEqual(evidence.operation, "truth-test")
                    self.assertEqual(
                        evidence.value_domain,
                        "to-bool-always-true-construction",
                    )
                    self.assertEqual(
                        evidence.guarded_unary_observation_term_kind,
                        "constant-bool",
                    )
                    if (
                        evidence.cleanup_normalization_profile
                        .normalization_kind
                        in {
                            "nonnull-xclose-to-close-event",
                            "same-close-event",
                        }
                    ):
                        self.assertEqual(
                            evidence.cleanup_action_linkage_kind,
                            "concrete-internal-stackref-close",
                        )
                        self.assertIsNotNone(
                            evidence.stackref_cleanup_clight_evidence
                        )
                        self.assertEqual(
                            evidence.concrete_cleanup_source_sha256,
                            evidence.stackref_cleanup_clight_evidence
                            .source_slice_sha256,
                        )
                    else:
                        self.assertEqual(
                            evidence.cleanup_action_linkage_kind,
                            "opaque-normalized-external-event",
                        )
                    self.assertEqual(
                        len(
                            evidence.guarded_unary_observation_ir
                            .context_frontier_bindings
                        ),
                        1,
                    )
                    self.assertEqual(
                        evidence.rocq_postlude_congruence_theorem,
                        "identical_action_observation_bind_congruence",
                    )
                    with self.assertRaisesRegex(
                        CompCertBridgeError,
                        "guarded unary Clight receipt",
                    ):
                        validate_guarded_unary_macro_binding(
                            replace(
                                rule,
                                fast_action=replace(
                                    rule.fast_action,
                                    body=rule.fast_action.body.replace(
                                        "PyStackRef_True",
                                        "PyStackRef_False",
                                        1,
                                    ),
                                ),
                            ),
                            evidence,
                        )
                    installations = build_installation_report(cpython)
                    plan = build_proof_plan(
                        rule,
                        construction_evidence=construction,
                        source_root=cpython,
                        compcert_evidence=evidence,
                        installation_report=installations,
                        helper_contracts=(),
                    )
                    self.assertIs(plan.match_status, MatchStatus.UNIQUE)
                    self.assertTrue(any(
                        requirement.semantic_boundary
                        == (
                            "compcert-identical-unary-"
                            "action+cleanup+clight-stack-memory-observation"
                        )
                        for requirement in plan.contracts
                    ))
                    self.assertTrue(any(
                        requirement.semantic_boundary
                        == "source-effect-frontier-1"
                        for requirement in plan.contracts
                    ))
                    generated = instantiate_rocq(
                        rule,
                        construction_evidence=construction,
                        installation_report=installations,
                        compcert_evidence=evidence,
                        helper_contracts=(),
                        generic_path_ir=path,
                    )
                    self.assertIn(
                        "Definition selected_route_context_contract_ids",
                        generated,
                    )
                    self.assertIn(
                        "Definition extracted_clight_relational_witness",
                        generated,
                    )
                    self.assertNotIn(
                        "apply always_true_refinement", generated
                    )
                    self.assertNotIn("Axiom ", generated)
                    self.assertNotIn("Admitted", generated)

                    rule_output = output / cpython.name
                    cris_root = rule_output / "cris"
                    common = cris_root / "cpython_common"
                    common.mkdir(parents=True)
                    shutil.copyfile(
                        self.project
                        / "sequential/cpython_common/Specialization.v",
                        common / "Specialization.v",
                    )
                    subprocess.run(
                        [
                            str(toolchain.coqc),
                            "-Q", str(cris_root), "CRIS",
                            str(common / "Specialization.v"),
                        ],
                        check=True,
                        capture_output=True,
                        text=True,
                    )
                    generated_path = (
                        rule_output / "generated/AlwaysTrueTop.v"
                    )
                    generated_path.write_text(generated)
                    subprocess.run(
                        [
                            str(toolchain.coqc),
                            "-Q", str(cris_root), "CRIS",
                            "-Q", str(rule_output / "common"),
                            "CRISCompCert",
                            "-Q", str(rule_output / "generated"),
                            "ClightGenerated",
                            str(generated_path),
                        ],
                        check=True,
                        capture_output=True,
                        text=True,
                    )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_inventory_cli_accounts_compcert_as_derived_evidence(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix=".compcert-inventory-test-",
            dir=self.project,
        ) as temporary:
            output = Path(temporary)
            plan_path = output / "plans.json"
            report_path = output / "report.json"
            evidence_root = output / "evidence"
            result = template_cli_main([
                "--cpython-root", str(self.cpython),
                "--opcode", "TO_BOOL_ALWAYS_TRUE",
                "--proof-plan-out", str(plan_path),
                "--report-out", str(report_path),
                "--rocq-root", str(self.project),
                "--compcert-evidence-out", str(evidence_root),
                "--compcert-clightgen",
                os.environ["COMPCERT_CLIGHTGEN"],
                "--compcert-coqc", os.environ["COMPCERT_COQC"],
                "--require-compcert-for-supported",
                "--preserve-canonical-auxiliaries",
            ])
            self.assertEqual(result, 0)
            report = json.loads(report_path.read_text())
            plan = report["plans"][0]
            self.assertEqual(plan["proof_status"], "proved")
            self.assertEqual(plan["kernel_check_status"], "passed")
            self.assertEqual(
                plan["kernel_binding_validation_status"], "passed"
            )
            self.assertEqual(
                plan["generic_path_ir"]["extraction_kind"],
                "guard-directed-source-effect-slice",
            )
            self.assertEqual(
                sum(
                    contract["source_contract"].startswith("compcert-")
                    for contract in plan["contracts"]
                ),
                1,
            )
            tcb = report["tcb_inventory"]
            self.assertEqual(tcb["schema_version"], 2)
            self.assertEqual(tcb["selected_contract_count"], 2)
            self.assertEqual(tcb["selected_trusted_contract_count"], 1)
            self.assertEqual(tcb["selected_derived_contract_count"], 1)
            self.assertIn(
                "compcert-guard-selected-c-evidence",
                {
                    component["component_id"]
                    for component in tcb["components"]
                },
            )
            providers = {
                item["provider_id"] for item in report["evidence_providers"]
            }
            self.assertIn(
                "compcert-evidence:TO_BOOL_ALWAYS_TRUE", providers
            )
            self.assertTrue(
                (self.project / plan["generated_rocq"]).is_file()
            )
            self.assertTrue(
                (self.project / plan["kernel_artifact"]).is_file()
            )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_inventory_cli_removes_compact_add_helper_contract(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix=".compcert-add-inventory-test-",
            dir=self.project,
        ) as temporary:
            output = Path(temporary)
            report_path = output / "report.json"
            result = template_cli_main([
                "--cpython-root", str(self.cpython),
                "--opcode", "BINARY_OP_ADD_INT",
                "--proof-plan-out", str(output / "plans.json"),
                "--report-out", str(report_path),
                "--rocq-root", str(self.project),
                "--compcert-evidence-out", str(output / "evidence"),
                "--compcert-clightgen",
                os.environ["COMPCERT_CLIGHTGEN"],
                "--compcert-coqc", os.environ["COMPCERT_COQC"],
                "--require-compcert-for-supported",
                "--require-compcert-for-helper-actions",
                "--skip-compact-long-c-verification",
                "--preserve-canonical-auxiliaries",
            ])
            self.assertEqual(result, 0)
            report = json.loads(report_path.read_text())
            plan = report["plans"][0]
            self.assertEqual(plan["proof_status"], "proved")
            self.assertEqual(
                plan["positive_proof_binding"]["fast_action_helper"],
                "_PyCompactLong_Add",
            )
            self.assertEqual(len(plan["contracts"]), 1)
            self.assertTrue(
                plan["contracts"][0]["source_contract"].startswith(
                    "compcert-clight:"
                )
            )
            self.assertEqual(
                plan["generic_path_ir"]["semantic_operation"], "add"
            )
            self.assertEqual(
                plan["generic_path_ir"]["extraction_kind"],
                "guard-directed-relevant-path",
            )
            self.assertIn(
                "--require-compcert-for-helper-actions",
                report["run_manifest"]["command_profile"],
            )
            tcb = report["tcb_inventory"]
            self.assertEqual(tcb["selected_trusted_contract_count"], 0)
            self.assertEqual(tcb["selected_derived_contract_count"], 1)

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_helper_requirement_rejects_unknown_compcert_shape(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix=".compcert-helper-requirement-test-",
            dir=self.project,
        ) as temporary:
            output = Path(temporary)
            report_path = output / "report.json"
            with patch(
                "tools.cpython_specialize.templates.cli.compcert_capability",
                return_value=None,
            ):
                result = template_cli_main([
                    "--cpython-root", str(self.cpython),
                    "--opcode", "BINARY_OP_ADD_INT",
                    "--proof-plan-out", str(output / "plans.json"),
                    "--report-out", str(report_path),
                    "--rocq-root", str(self.project),
                    "--compcert-evidence-out", str(output / "evidence"),
                    "--compcert-clightgen",
                    os.environ["COMPCERT_CLIGHTGEN"],
                    "--compcert-coqc", os.environ["COMPCERT_COQC"],
                    "--require-compcert-for-helper-actions",
                    "--skip-compact-long-c-verification",
                    "--preserve-canonical-auxiliaries",
                ])
            self.assertEqual(result, 2)
            report = json.loads(report_path.read_text())
            plan = report["plans"][0]
            self.assertEqual(plan["proof_status"], "open-obligation")
            self.assertTrue(any(
                "helper-bearing action has no source-shaped CompCert capability"
                in diagnostic
                for diagnostic in plan["diagnostics"]
            ))

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_bool_projection_closes_without_manual_contract(self) -> None:
        rule = extract_from_session(self.session, "TO_BOOL_BOOL")
        truth = truthiness_evidence(rule, self.installations)
        path = extract_truthiness_guard_directed_generic_path(
            rule,
            self.cpython,
            truth,
            defer_action_agreement_to_c=True,
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            rule_output = output / rule.name
            evidence = build_guarded_unary_clight_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                generic_path=path,
                output_dir=rule_output,
                toolchain=toolchain,
            )
            guarded_unary_source = (
                rule_output / "generated/GuardedUnaryObservationClight.c"
            ).read_text()
            self.assertNotIn(
                "extern void _CRISStackRefClose", guarded_unary_source
            )
            self.assertIn(
                "void _CRISStackRefClose(_PyStackRef value)",
                guarded_unary_source,
            )
            guarded_unary_clight = (
                rule_output / "generated/GuardedUnaryObservationClight.v"
            ).read_text()
            self.assertIn(
                "(__CRISStackRefClose, "
                "Gfun(Internal f__CRISStackRefClose))",
                guarded_unary_clight,
            )
            validate_guarded_unary_clight_evidence(evidence)
            validate_guarded_unary_macro_binding(rule, evidence)
            self.assertIsNone(evidence.helper)
            self.assertEqual(path.semantic_frontier, ())
            self.assertEqual(
                evidence.guarded_unary_observation_term_kind,
                "guard-domain-bool-projection",
            )
            self.assertEqual(evidence.value_domain, "exact-bool")
            self.assertEqual(
                evidence.generated_postlude_ir.fast.result_realization,
                "preserve-input-slot",
            )
            self.assertEqual(
                evidence.generated_postlude_ir.generic.result_realization,
                "pop-push-result",
            )

            with self.assertRaisesRegex(
                CompCertBridgeError, "guarded unary observation IR"
            ):
                validate_guarded_unary_clight_evidence(replace(
                    evidence,
                    guarded_unary_observation_ir=replace(
                        evidence.guarded_unary_observation_ir,
                        binding_sha256="0" * 64,
                    ),
                ))
            with self.assertRaisesRegex(
                CompCertBridgeError, "does not bind the current RuleIR"
            ):
                validate_guarded_unary_macro_binding(
                    replace(rule, parts=()), evidence
                )

            generated = instantiate_rocq(
                rule,
                truth_evidence=truth,
                installation_report=self.installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=path,
            )
            self.assertIn("Module ToBoolBoolExtracted.", generated)
            self.assertIn("unary_truth_postlude observed_outcome", generated)
            self.assertIn(
                "Definition extracted_generated_unary_postlude_receipt",
                generated,
            )
            self.assertIn(
                "Theorem extracted_generated_unary_postlude_valid_checked",
                generated,
            )
            self.assertIn(
                "generated_unary_postlude_semantic_sha256", generated
            )
            self.assertIn(
                "Definition guarded_unary_observation_ir_semantic_sha256",
                generated,
            )
            self.assertIn("else opaque_generic_outside_guard s", generated)
            self.assertNotIn("From CRIS.cpython_to_bool", generated)
            self.assertNotIn("Axiom ", generated)
            self.assertNotIn("Parameter ", generated)
            self.assertNotIn("Admitted", generated)
            validate_generated_template_instantiation(
                "truthiness.exact-value.v1",
                generated,
                project_root=self.project,
            )

            plan = build_proof_plan(
                rule,
                truth_evidence=truth,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertEqual(plan.generic_path_ir.semantic_frontier, ())
            self.assertTrue(any(
                requirement.semantic_boundary
                == (
                    "compcert-typed-guarded-unary-"
                    "action+cleanup+clight-stack-memory-observation"
                )
                for requirement in plan.contracts
            ))

            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                self.project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            generated_path = rule_output / "generated/BoolTruthTop.v"
            generated_path.write_text(generated)
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    "-Q", str(rule_output / "common"), "CRISCompCert",
                    "-Q", str(rule_output / "generated"), "ClightGenerated",
                    str(generated_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_common_builder_handles_predicate_and_constant_terms(self) -> None:
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        expected = {
            "TO_BOOL_INT": (
                "opaque-predicate-bool",
                "ToBoolIntExtracted",
            ),
            "TO_BOOL_LIST": (
                "natural-measure-bool",
                "ToBoolListExtracted",
            ),
            "TO_BOOL_NONE": ("constant-bool", "ToBoolNoneExtracted"),
            "TO_BOOL_STR": (
                "singleton-measure-bool",
                "ToBoolStrExtracted",
            ),
        }
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                self.project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            for name, (term_kind, module_name) in expected.items():
                with self.subTest(name=name):
                    rule = extract_from_session(self.session, name)
                    truth = truthiness_evidence(rule, self.installations)
                    path = extract_truthiness_guard_directed_generic_path(
                        rule,
                        self.cpython,
                        truth,
                        defer_action_agreement_to_c=True,
                    )
                    evidence = build_guarded_unary_clight_evidence(
                        cpython_root=self.cpython,
                        project_root=self.project,
                        rule=rule,
                        generic_path=path,
                        output_dir=output / name,
                        toolchain=toolchain,
                    )
                    validate_guarded_unary_macro_binding(rule, evidence)
                    if name == "TO_BOOL_INT":
                        frontier = (
                            evidence.cleanup_normalization_profile
                            .specialized_cleanup_frontier
                        )
                        self.assertIsNotNone(frontier)
                        receipt = frontier.configured_macro_expansion
                        self.assertIsNotNone(receipt)
                        receipt.validate()
                        self.assertEqual(
                            {
                                atom.macro_symbol
                                for atom in receipt.expansions
                            },
                            {"_Py_FREELIST_FREE"},
                        )
                        self.assertIn(
                            "NDEBUG", receipt.configured_c_defines
                        )
                        self.assertEqual(
                            {
                                binding[0]
                                for binding in (
                                    receipt.configured_function_bindings
                                )
                            },
                            {
                                "_PyFreeList_Free",
                                "_PyFreeList_Push",
                                "_Py_freelists_GET",
                            },
                        )
                        frontier_symbols = {
                            atom.source_symbol for atom in frontier.frontier
                        }
                        self.assertNotIn(
                            "_Py_FREELIST_FREE", frontier_symbols
                        )
                        self.assertNotIn(
                            "_PY_IS_SMALL_INT", frontier_symbols
                        )
                        self.assertNotIn("dofree", frontier_symbols)
                        self.assertTrue(any(
                            binding[0] == "PyObject_Free"
                            and binding[1] == "Objects/obmalloc.c"
                            for binding in frontier.reachable_source_bindings
                        ))
                        self.assertIn(
                            "+argument-bound-callback-expansion",
                            frontier.source_expansion_policy,
                        )
                        source_receipt = (
                            frontier.configured_source_functions
                        )
                        self.assertIsNotNone(source_receipt)
                        source_receipt.validate()
                        self.assertIn(
                            "Include/internal/pycore_long.h",
                            {
                                unit.source_file
                                for unit in source_receipt.units
                            },
                        )
                        self.assertIn(
                            "Objects/object.c",
                            {
                                unit.source_file
                                for unit in source_receipt.units
                            },
                        )
                        gc_units = tuple(
                            unit
                            for unit in source_receipt.units
                            if unit.source_file
                            == "Include/internal/pycore_gc.h"
                        )
                        self.assertEqual(len(gc_units), 1)
                        self.assertIn(
                            "_PyObject_HAS_GC_BITS",
                            {
                                binding[0]
                                for binding in (
                                    gc_units[0]
                                    .configured_out_source_bindings
                                )
                            },
                        )
                        self.assertNotIn(
                            "_PyObject_ASSERT_FROM", frontier_symbols
                        )
                        self.assertNotIn(
                            "PyObject_IS_GC", frontier_symbols
                        )
                        gil_gc_units = tuple(
                            unit
                            for unit in source_receipt.units
                            if unit.source_file == "Python/gc.c"
                        )
                        free_threaded_gc_units = tuple(
                            unit
                            for unit in source_receipt.units
                            if unit.source_file
                            == "Python/gc_free_threading.c"
                        )
                        self.assertEqual(len(gil_gc_units), 1)
                        self.assertEqual(
                            {
                                binding[0]
                                for binding in (
                                    gil_gc_units[0]
                                    .selected_source_bindings
                                )
                            },
                            {"PyObject_IS_GC"},
                        )
                        self.assertEqual(
                            len(free_threaded_gc_units), 1
                        )
                        self.assertEqual(
                            {
                                binding[0]
                                for binding in (
                                    free_threaded_gc_units[0]
                                    .configured_out_source_bindings
                                )
                            },
                            {"PyObject_IS_GC"},
                        )
                        type_feature = (
                            frontier.guard_selected_type_feature
                        )
                        self.assertIsNotNone(type_feature)
                        type_feature.validate()
                        self.assertEqual(
                            type_feature.exact_type_symbol,
                            "PyLong_Type",
                        )
                        self.assertEqual(
                            type_feature.flags_field,
                            "tp_flags",
                        )
                        self.assertEqual(
                            type_feature.slot_field,
                            "tp_is_gc",
                        )
                        self.assertEqual(
                            type_feature.rocq_theorem,
                            "cris_guard_selected_type_feature_returns_"
                            "zero_without_rhs",
                        )
                        self.assertNotIn(
                            type_feature.short_circuit_effect_binding[4],
                            frontier_symbols,
                        )
                        self.assertLessEqual(
                            set(type_feature.rocq_axioms),
                            set(evidence.rocq_axioms),
                        )
                        self.assertEqual(len(frontier.frontier), 1)
                        self.assertEqual(
                            frontier.frontier[0].resolution,
                            "indirect-runtime-call",
                        )
                        self.assertEqual(
                            frontier.frontier[0].source_file,
                            "Objects/obmalloc.c",
                        )
                        self.assertEqual(
                            len(frontier.mutable_callback_boundaries), 1
                        )
                        callback_boundary = (
                            frontier.mutable_callback_boundaries[0]
                        )
                        callback_boundary.validate()
                        self.assertEqual(
                            callback_boundary.frontier_atom_semantic_sha256,
                            frontier.frontier[0].semantic_sha256,
                        )
                        self.assertEqual(
                            callback_boundary.status,
                            "mutable-whole-record-callback-"
                            "noninterference-required",
                        )
                        self.assertEqual(
                            callback_boundary.callback_field, "free"
                        )
                        self.assertEqual(
                            callback_boundary.context_field, "ctx"
                        )
                        self.assertEqual(
                            callback_boundary.selector_case,
                            "PYMEM_DOMAIN_OBJ",
                        )
                        self.assertEqual(
                            callback_boundary.callback_record_type,
                            "PyMemAllocatorEx",
                        )
                        self.assertEqual(
                            frontier.obligations,
                            (callback_boundary.obligation_id,),
                        )
                        self.assertIn(
                            "+source-derived-mutable-callback-boundary",
                            frontier.source_expansion_policy,
                        )
                        selected_cleanup = (
                            frontier.guard_selected_cleanup_clight_evidence
                        )
                        self.assertIsNotNone(selected_cleanup)
                        selected_cleanup.validate()
                        self.assertEqual(
                            selected_cleanup.status,
                            "guard-selected-exact-cleanup-distinct-clight-"
                            "kernel-checked",
                        )
                        self.assertEqual(
                            selected_cleanup.guard_residualization_kind,
                            "constant-true-selected-generic-branch",
                        )
                        self.assertEqual(
                            selected_cleanup.unselected_effect_symbol,
                            "_CRISUnselectedGuardSelectedDestructor",
                        )
                        self.assertEqual(
                            selected_cleanup.selected_route_kind,
                            "exact-compact-int-freelist",
                        )
                        self.assertEqual(
                            selected_cleanup.selected_effect_symbols,
                            (
                                "_Py_SetImmortal",
                                "_Py_FREELIST_FREE",
                                "PyObject_Free",
                            ),
                        )
                        self.assertEqual(
                            selected_cleanup
                            .covered_frontier_atom_semantic_sha256s,
                            (frontier.frontier[0].semantic_sha256,),
                        )
                        self.assertEqual(
                            selected_cleanup
                            .rocq_destructor_bodies_distinct_theorem,
                            "extracted_guard_selected_destructor_"
                            "bodies_distinct",
                        )
                        self.assertEqual(
                            selected_cleanup
                            .rocq_destructor_projection_theorem,
                            "extracted_guard_selected_destructor_"
                            "projection",
                        )
                        self.assertEqual(
                            selected_cleanup
                            .rocq_cleanup_bodies_distinct_theorem,
                            "extracted_guard_selected_cleanup_"
                            "bodies_distinct",
                        )
                        self.assertEqual(
                            selected_cleanup.rocq_cleanup_projection_theorem,
                            "extracted_guard_selected_cleanup_projection",
                        )
                        self.assertEqual(
                            selected_cleanup
                            .projection_dependency_semantic_sha256s,
                            (
                                receipt.semantic_sha256,
                                source_receipt.semantic_sha256,
                                type_feature.semantic_sha256,
                                callback_boundary.semantic_sha256,
                            ),
                        )
                        self.assertLessEqual(
                            set(selected_cleanup.rocq_axioms),
                            set(evidence.rocq_axioms),
                        )
                        self.assertIn(
                            "+guard-selected-cleanup-clight",
                            frontier.source_expansion_policy,
                        )
                        self.assertTrue(any(
                            binding[1].startswith("__cris_generated__/")
                            for binding in frontier.reachable_source_bindings
                        ))
                        self.assertFalse(any(
                            "__cris_generated__/" in item
                            for item in evidence.source_provenance
                        ))
                        cleanup_c = (
                            output / name / "generated"
                            / "GuardSelectedCleanupClight.c"
                        ).read_text()
                        cleanup_certificate = (
                            output / name / "generated"
                            / "GuardSelectedCleanupClightCertificate.v"
                        ).read_text()
                        self.assertIn(
                            "void _CRISFastGuardSelectedCleanup(", cleanup_c
                        )
                        self.assertIn(
                            "void _CRISGenericGuardSelectedCleanup(",
                            cleanup_c,
                        )
                        self.assertIn("if (1)", cleanup_c)
                        self.assertIn(
                            "_CRISUnselectedGuardSelectedDestructor(op);",
                            cleanup_c,
                        )
                        self.assertIn(
                            "extracted_guard_selected_cleanup_bodies_"
                            "distinct",
                            cleanup_certificate,
                        )
                        self.assertIn(
                            "extracted_guard_selected_cleanup_projection",
                            cleanup_certificate,
                        )
                        self.assertIn(
                            "constant_true_branch_execution_agreement",
                            cleanup_certificate,
                        )
                        self.assertNotIn(
                            "cleanup_function_identity", cleanup_certificate
                        )
                        changed_receipt = replace(
                            receipt,
                            host_preprocessor_version="0.0.0",
                        )
                        changed_frontier = replace(
                            frontier,
                            configured_macro_expansion=changed_receipt,
                        )
                        changed_cleanup = replace(
                            evidence.cleanup_normalization_profile,
                            specialized_cleanup_frontier=changed_frontier,
                        )
                        with self.assertRaisesRegex(
                            CompCertBridgeError,
                            "cleanup normalization",
                        ):
                            validate_guarded_unary_clight_evidence(replace(
                                evidence,
                                cleanup_normalization_profile=changed_cleanup,
                            ))
                        changed_source_receipt = replace(
                            source_receipt,
                            host_preprocessor_version="0.0.0",
                        )
                        changed_source_frontier = replace(
                            frontier,
                            configured_source_functions=(
                                changed_source_receipt
                            ),
                        )
                        changed_source_cleanup = replace(
                            evidence.cleanup_normalization_profile,
                            specialized_cleanup_frontier=(
                                changed_source_frontier
                            ),
                        )
                        with self.assertRaisesRegex(
                            CompCertBridgeError,
                            "cleanup normalization",
                        ):
                            validate_guarded_unary_clight_evidence(replace(
                                evidence,
                                cleanup_normalization_profile=(
                                    changed_source_cleanup
                                ),
                            ))
                    elif name == "TO_BOOL_STR":
                        frontier = (
                            evidence.cleanup_normalization_profile
                            .specialized_cleanup_frontier
                        )
                        self.assertIsNotNone(frontier)
                        frontier.validate()
                        self.assertIsNone(
                            frontier.configured_macro_expansion
                        )
                        self.assertEqual(
                            frontier.relational_shared_leaf_symbols,
                            ("unicode_dealloc",),
                        )
                        self.assertEqual(
                            len(frontier.reachable_region_semantic_sha256s),
                            1,
                        )
                        self.assertEqual(len(frontier.frontier), 1)
                        self.assertEqual(
                            (
                                frontier.frontier[0].source_symbol,
                                frontier.frontier[0].resolution,
                            ),
                            (
                                "unicode_dealloc",
                                "relational-shared-leaf",
                            ),
                        )
                        self.assertEqual(
                            frontier.obligations,
                            (
                                "cleanup-relational-shared-leaf-frame-"
                                "noninterference:"
                                + frontier.frontier[0].semantic_sha256,
                            ),
                        )
                        self.assertIn(
                            "+relational-shared-leaf-cut",
                            frontier.source_expansion_policy,
                        )
                        shared_leaf = (
                            frontier.relational_shared_leaf_clight_evidence
                        )
                        self.assertIsNotNone(shared_leaf)
                        shared_leaf.validate()
                        self.assertEqual(
                            shared_leaf.status,
                            "guard-selected-exact-cleanup-distinct-clight-"
                            "kernel-checked",
                        )
                        self.assertEqual(
                            shared_leaf.guard_residualization_kind,
                            "constant-true-selected-generic-branch",
                        )
                        self.assertEqual(
                            shared_leaf.unselected_effect_symbol,
                            "_CRISUnselectedGuardSelectedDestructor",
                        )
                        self.assertEqual(
                            shared_leaf.selected_route_kind,
                            "exact-shared-leaf",
                        )
                        self.assertEqual(
                            tuple(
                                binding[0]
                                for binding in shared_leaf.source_bindings
                            ),
                            (
                                "_PyUnicode_ExactDealloc",
                                "unicode_dealloc",
                                "_Py_Dealloc",
                                "PyUnicode_Type",
                                "PyStackRef_CLOSE_SPECIALIZED",
                                "PyStackRef_CLOSE",
                                "Py_DECREF_MORTAL_SPECIALIZED",
                                "Py_DECREF_MORTAL",
                            ),
                        )
                        self.assertEqual(
                            shared_leaf.rocq_execution_agreement_theorem,
                            "extracted_guard_selected_destructor_"
                            "execution_agreement",
                        )
                        self.assertEqual(
                            shared_leaf
                            .rocq_destructor_bodies_distinct_theorem,
                            "extracted_guard_selected_destructor_"
                            "bodies_distinct",
                        )
                        self.assertEqual(
                            shared_leaf.rocq_destructor_projection_theorem,
                            "extracted_guard_selected_destructor_"
                            "projection",
                        )
                        self.assertEqual(
                            shared_leaf.rocq_cleanup_bodies_distinct_theorem,
                            "extracted_guard_selected_cleanup_"
                            "bodies_distinct",
                        )
                        self.assertEqual(
                            shared_leaf.rocq_cleanup_projection_theorem,
                            "extracted_guard_selected_cleanup_projection",
                        )
                        self.assertEqual(
                            shared_leaf.rocq_cleanup_execution_agreement_theorem,
                            "extracted_guard_selected_cleanup_execution_"
                            "agreement",
                        )
                        self.assertEqual(
                            tuple(
                                binding[0]
                                for binding in shared_leaf
                                .generated_call_source_bindings
                            ),
                            ("fast", "generic"),
                        )
                        self.assertLessEqual(
                            set(shared_leaf.rocq_axioms),
                            set(evidence.rocq_axioms),
                        )
                        self.assertIn(
                            "+guard-selected-cleanup-clight",
                            frontier.source_expansion_policy,
                        )
                        cleanup_c = (
                            output / name / "generated"
                            / "GuardSelectedCleanupClight.c"
                        ).read_text()
                        cleanup_certificate = (
                            output / name / "generated"
                            / "GuardSelectedCleanupClightCertificate.v"
                        ).read_text()
                        self.assertIn(
                            "void _CRISFastGuardSelectedCleanup(", cleanup_c
                        )
                        self.assertIn(
                            "void _CRISGenericGuardSelectedCleanup(",
                            cleanup_c,
                        )
                        self.assertIn("if (1)", cleanup_c)
                        self.assertIn(
                            "_CRISUnselectedGuardSelectedDestructor(op);",
                            cleanup_c,
                        )
                        self.assertIn(
                            "extracted_guard_selected_cleanup_bodies_"
                            "distinct",
                            cleanup_certificate,
                        )
                        self.assertIn(
                            "extracted_guard_selected_cleanup_projection",
                            cleanup_certificate,
                        )
                        self.assertIn(
                            "constant_true_branch_execution_agreement",
                            cleanup_certificate,
                        )
                        self.assertNotIn(
                            "cleanup_function_identity", cleanup_certificate
                        )
                    self.assertEqual(
                        evidence.guarded_unary_observation_term_kind,
                        term_kind,
                    )
                    frame_helper = (
                        evidence.frame_stack_pointer_clight_evidence
                    )
                    frame_helper.validate()
                    self.assertEqual(
                        frame_helper.source_profile_semantic_sha256,
                        evidence.stack_commit_normalization_profile
                        .frame_stack_pointer_source_profile.semantic_sha256,
                    )
                    self.assertLessEqual(
                        set(frame_helper.rocq_axioms),
                        set(evidence.rocq_axioms),
                    )
                    generated = instantiate_rocq(
                        rule,
                        truth_evidence=truth,
                        installation_report=self.installations,
                        compcert_evidence=evidence,
                        helper_contracts=(),
                        generic_path_ir=path,
                    )
                    self.assertIn(f"Module {module_name}.", generated)
                    self.assertIn(
                        "generated_unary_frame_helper_clight_profile_id",
                        generated,
                    )
                    self.assertIn(
                        "extracted_frame_set_stackpointer_source_contract",
                        generated,
                    )
                    self.assertNotIn("Axiom ", generated)
                    self.assertNotIn("Admitted", generated)
                    plan = build_proof_plan(
                        rule,
                        truth_evidence=truth,
                        source_root=self.cpython,
                        compcert_evidence=evidence,
                        installation_report=self.installations,
                        helper_contracts=(),
                    )
                    self.assertIs(plan.match_status, MatchStatus.UNIQUE)
                    self.assertFalse(any(
                        "__cris_generated__/" in item
                        for item in plan.source_evidence
                    ))
                    if name == "TO_BOOL_INT":
                        self.assertIn(
                            "cleanup_frontier_runtime_precondition",
                            generated,
                        )
                        self.assertIn(
                            "generated_unary_cleanup_frontier_obligations",
                            generated,
                        )
                        self.assertIn(
                            "generated_unary_cleanup_macro_expansion_atoms",
                            generated,
                        )
                        self.assertIn(
                            "generated_unary_cleanup_source_function_units",
                            generated,
                        )
                        self.assertIn(
                            "generated_unary_cleanup_type_feature_"
                            "certificate_sha256",
                            generated,
                        )
                        self.assertIn(
                            "extracted_cleanup_type_feature_slot_"
                            "unreachable",
                            generated,
                        )
                        self.assertIn(
                            "generated_unary_cleanup_mutable_callback_"
                            "semantic_sha256s",
                            generated,
                        )
                        self.assertIn(
                            callback_boundary.obligation_id,
                            generated,
                        )
                        self.assertIn(
                            "cleanup_frame_observer",
                            generated,
                        )
                        self.assertIn(
                            "generated_cleanup_callback_noninterference",
                            generated,
                        )
                        self.assertIn(
                            "extracted_cleanup_frame_observer_"
                            "counterexample",
                            generated,
                        )
                        self.assertIn(
                            "(TruthObservation * option bool)%type",
                            generated,
                        )
                        self.assertIn(
                            "Definition CleanupObservation : Type := "
                            "CObservation",
                            generated,
                        )
                        self.assertIn(
                            "Definition execute_cleanup_after", generated
                        )
                        self.assertIn(
                            "observed_memory action_observation", generated
                        )
                        self.assertIn(
                            "action_postlude_cleanup_observation_bind_"
                            "congruence",
                            generated,
                        )
                        self.assertIn(
                            "generated_unary_cleanup_selected_route_kind",
                            generated,
                        )
                        self.assertIn(
                            "generated_unary_cleanup_selected_route_guard_"
                            "residualization",
                            generated,
                        )
                        self.assertIn(
                            "generated_unary_cleanup_selected_route_"
                            "unselected_effect",
                            generated,
                        )
                        self.assertIn(
                            "extracted_cleanup_selected_destructor_"
                            "bodies_distinct",
                            generated,
                        )
                        self.assertIn(
                            "extracted_cleanup_selected_destructor_"
                            "projection",
                            generated,
                        )
                        self.assertIn(
                            "extracted_guard_selected_cleanup_"
                            "bodies_distinct",
                            generated,
                        )
                        self.assertIn(
                            "extracted_guard_selected_cleanup_projection",
                            generated,
                        )
                        self.assertIn(
                            "extracted_cleanup_callback_observation_"
                            "agreement",
                            generated,
                        )
                        self.assertIn(
                            "extracted_fast_cleanup_callback_"
                            "publication_binding",
                            generated,
                        )
                        self.assertIn(
                            "generated_cleanup_callback_frame_kind_"
                            "agreement",
                            generated,
                        )
                        self.assertNotIn(
                            "cleanup_frontier_runtime_precondition : Prop;",
                            generated,
                        )
                        generated_path = (
                            output / name / "generated/ToBoolIntTop.v"
                        )
                        generated_path.write_text(generated)
                        subprocess.run(
                            [
                                str(toolchain.coqc),
                                "-Q", str(cris_root), "CRIS",
                                "-Q", str(output / name / "common"),
                                "CRISCompCert",
                                "-Q", str(output / name / "generated"),
                                "ClightGenerated",
                                str(generated_path),
                            ],
                            check=True,
                            capture_output=True,
                            text=True,
                        )
                    elif name == "TO_BOOL_STR":
                        self.assertIn(
                            "generated_unary_cleanup_relational_"
                            "shared_leaf_symbols",
                            generated,
                        )
                        self.assertIn(
                            "generated_unary_cleanup_selected_route_"
                            "certificate_sha256",
                            generated,
                        )
                        self.assertIn(
                            "generated_unary_cleanup_selected_route_guard_"
                            "residualization",
                            generated,
                        )
                        self.assertIn(
                            "generated_unary_cleanup_selected_route_"
                            "unselected_effect",
                            generated,
                        )
                        self.assertIn(
                            "extracted_cleanup_selected_destructor_"
                            "bodies_distinct",
                            generated,
                        )
                        self.assertIn(
                            "extracted_cleanup_selected_destructor_"
                            "projection",
                            generated,
                        )
                        self.assertIn(
                            "extracted_guard_selected_cleanup_"
                            "bodies_distinct",
                            generated,
                        )
                        self.assertIn(
                            "extracted_guard_selected_cleanup_projection",
                            generated,
                        )
                        self.assertIn(
                            "extracted_cleanup_selected_destructor_execution_"
                            "agreement",
                            generated,
                        )
                        self.assertIn(
                            "extracted_guard_selected_cleanup_same_state_"
                            "execution_agreement",
                            generated,
                        )
                        self.assertIn(
                            "generated_unary_cleanup_relational_shared_leaf_"
                            "obligations",
                            generated,
                        )
                        self.assertIn(
                            "cleanup-relational-shared-leaf-frame-"
                            "noninterference:",
                            generated,
                        )
                        self.assertIn(
                            "cleanup_frame_observer",
                            generated,
                        )
                        self.assertIn(
                            "extracted_cleanup_frame_observer_counterexample",
                            generated,
                        )
                        self.assertNotIn(
                            "cleanup_residual_frontier_precondition : Prop;",
                            generated,
                        )
                        self.assertIn('"unicode_dealloc"', generated)
                        self.assertIn(
                            "Definition execute_cleanup_after", generated
                        )
                        self.assertIn(
                            "action_postlude_cleanup_observation_bind_"
                            "congruence",
                            generated,
                        )
                        generated_path = (
                            output / name / "generated/ToBoolStrTop.v"
                        )
                        generated_path.write_text(generated)
                        subprocess.run(
                            [
                                str(toolchain.coqc),
                                "-Q", str(cris_root), "CRIS",
                                "-Q", str(output / name / "common"),
                                "CRISCompCert",
                                "-Q", str(output / name / "generated"),
                                "ClightGenerated",
                                str(generated_path),
                            ],
                            check=True,
                            capture_output=True,
                            text=True,
                        )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_list_measure_closes_without_a_helper_contract(self) -> None:
        rule = extract_from_session(self.session, "TO_BOOL_LIST")
        truth = truthiness_evidence(rule, self.installations)
        path = extract_truthiness_guard_directed_generic_path(
            rule,
            self.cpython,
            truth,
            defer_action_agreement_to_c=True,
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            rule_output = output / rule.name
            evidence = build_guarded_unary_clight_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                generic_path=path,
                output_dir=rule_output,
                toolchain=toolchain,
            )
            validate_guarded_unary_clight_evidence(evidence)
            validate_guarded_unary_macro_binding(rule, evidence)
            self.assertIsNone(evidence.helper)
            self.assertEqual(
                evidence.guarded_unary_observation_term_kind,
                "natural-measure-bool",
            )
            profile = evidence.natural_measure_source_profile
            self.assertIsNotNone(profile)
            profile.validate()
            self.assertEqual(profile.reader_symbol, "PyList_GET_SIZE")
            self.assertEqual(profile.storage_field, "ob_size")
            self.assertEqual(len(profile.source_bindings), 6)
            with self.assertRaisesRegex(
                CompCertBridgeError, "natural-measure source profile"
            ):
                validate_guarded_unary_clight_evidence(replace(
                    evidence,
                    natural_measure_source_profile=replace(
                        profile, storage_field="allocated"
                    ),
                ))
            cleanup_profile = evidence.cleanup_normalization_profile
            cleanup_profile.validate()
            stackref_cleanup = evidence.stackref_cleanup_clight_evidence
            self.assertIsNotNone(stackref_cleanup)
            stackref_cleanup.validate()
            self.assertEqual(
                evidence.cleanup_action_linkage_kind,
                "concrete-internal-stackref-close",
            )
            self.assertEqual(
                evidence.concrete_cleanup_source_sha256,
                stackref_cleanup.source_slice_sha256,
            )
            self.assertEqual(
                stackref_cleanup.normalization_kind,
                "nonnull-xclose-to-close-event",
            )
            self.assertEqual(
                stackref_cleanup.source_function_bindings,
                tuple(
                    binding
                    for binding in cleanup_profile.source_bindings
                    if binding[0]
                    in {
                        "PyStackRef_RefcountOnObject",
                        "PyStackRef_CLOSE",
                        "PyStackRef_XCLOSE",
                    }
                ),
            )
            self.assertEqual(
                tuple(
                    (side, symbol, content_hash)
                    for side, symbol, _file, _start, _end, content_hash
                    in stackref_cleanup.generated_call_source_bindings
                ),
                (
                    (
                        "fast",
                        "PyStackRef_XCLOSE",
                        evidence.generated_postlude_ir.fast
                        .cleanup_call_source_bindings[0].content_sha256,
                    ),
                    (
                        "generic",
                        "PyStackRef_CLOSE",
                        evidence.generated_postlude_ir.generic
                        .cleanup_call_source_bindings[0].content_sha256,
                    ),
                ),
            )
            changed_cleanup = replace(
                cleanup_profile,
                fast_observable_event_count=0,
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "cleanup normalization"
            ):
                validate_guarded_unary_clight_evidence(replace(
                    evidence,
                    cleanup_normalization_profile=changed_cleanup,
                ))
            stack_commit_profile = (
                evidence.stack_commit_normalization_profile
            )
            stack_commit_profile.validate()
            self.assertRegex(
                evidence.stack_commit_slice_sha256, r"^[0-9a-f]{64}$"
            )
            self.assertRegex(
                evidence.stack_commit_clight_ast_sha256,
                r"^[0-9a-f]{64}$",
            )
            self.assertEqual(
                evidence.rocq_stack_commit_execution_theorem,
                "extracted_stack_commit_execution_agreement",
            )
            self.assertEqual(
                stack_commit_profile.fast_stack_memory_realization,
                "overwrite-current-memory",
            )
            self.assertEqual(
                stack_commit_profile.generic_stack_memory_realization,
                "pop-push-memory",
            )
            source_frame = (
                evidence.generated_frame_publication_clight_evidence
            )
            source_frame.validate()
            self.assertEqual(
                source_frame.rocq_validity_body_binding_theorems,
                (
                    "extracted_source_stackpointervalidate_body_binding",
                ),
            )
            self.assertEqual(
                source_frame.rocq_validity_globalenv_binding_theorems,
                (
                    "extracted_source_stackpointervalidate_"
                    "globalenv_binding",
                ),
            )
            source_frame_slice = (
                rule_output
                / "generated/GeneratedUnaryFramePublicationClight.c"
            ).read_text()
            self.assertNotIn(
                "#define _PyFrame_SetStackPointer", source_frame_slice
            )
            self.assertIn(
                "_PyFrame_SetStackPointer(frame, stack_pointer);",
                source_frame_slice,
            )
            source_frame_certificate = (
                rule_output
                / "generated/"
                "GeneratedUnaryFramePublicationClightCertificate.v"
            ).read_text()
            self.assertIn(
                source_frame.rocq_validity_body_binding_theorems[0],
                source_frame_certificate,
            )
            self.assertIn(
                "generated_source_frame_publication_call_body",
                source_frame_certificate,
            )
            changed_source_frame = replace(
                source_frame,
                rocq_validity_body_binding_theorems=(),
                semantic_sha256="",
            )
            changed_source_frame = replace(
                changed_source_frame,
                semantic_sha256=(
                    changed_source_frame.expected_semantic_sha256()
                ),
            )
            with self.assertRaisesRegex(
                CompCertBridgeError,
                "generated source frame-publication evidence",
            ):
                changed_source_frame.validate()
            changed_stack_commit = replace(
                stack_commit_profile,
                selected_generic_error_mode="reachable",
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "stack-commit normalization"
            ):
                validate_guarded_unary_clight_evidence(replace(
                    evidence,
                    stack_commit_normalization_profile=(
                        changed_stack_commit
                    ),
                ))
            stackref_profile = (
                stack_commit_profile.stackref_observation_source_profile
            )
            first_binding = stackref_profile.source_bindings[0]
            changed_stackref = replace(
                stackref_profile,
                source_bindings=(
                    first_binding[:-1] + ("0" * 64,),
                ) + stackref_profile.source_bindings[1:],
                semantic_sha256="",
            )
            changed_stackref = replace(
                changed_stackref,
                semantic_sha256=changed_stackref.expected_semantic_sha256(),
            )
            changed_stack_commit = replace(
                stack_commit_profile,
                stackref_observation_source_profile=changed_stackref,
                semantic_sha256="",
            )
            changed_stack_commit = replace(
                changed_stack_commit,
                semantic_sha256=(
                    changed_stack_commit.expected_semantic_sha256()
                ),
            )
            changed_source_evidence = replace(
                evidence,
                stack_commit_normalization_profile=changed_stack_commit,
                evidence_id="",
            )
            changed_source_evidence = replace(
                changed_source_evidence,
                evidence_id=(
                    changed_source_evidence.expected_evidence_id()
                ),
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "guarded unary Clight evidence"
            ):
                validate_guarded_unary_clight_evidence(
                    changed_source_evidence
                )
            changed_stack_slice = replace(
                evidence,
                stack_commit_slice_sha256="0" * 64,
                evidence_id="",
            )
            changed_stack_slice = replace(
                changed_stack_slice,
                evidence_id=changed_stack_slice.expected_evidence_id(),
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "guarded unary Clight evidence"
            ):
                validate_guarded_unary_clight_evidence(
                    changed_stack_slice
                )

            generated = instantiate_rocq(
                rule,
                truth_evidence=truth,
                installation_report=self.installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=path,
            )
            self.assertIn("Module ToBoolListExtracted.", generated)
            self.assertIn("Definition observed_natural_measure", generated)
            self.assertIn("fast_natural_measure_postlude", generated)
            self.assertIn("generic_natural_measure_postlude", generated)
            self.assertIn(
                "generated_unary_postlude_agreement", generated
            )
            self.assertIn(
                "natural_measure_postlude_agreement", generated
            )
            self.assertIn("natural_measure_state_relation", generated)
            self.assertIn(
                "Definition extracted_fast_stack_commit_body_binding",
                generated,
            )
            self.assertIn(
                "Definition extracted_generic_stack_commit_body_binding",
                generated,
            )
            self.assertIn(
                "Definition extracted_cleanup_frame_context_body_binding",
                generated,
            )
            self.assertIn(
                "Definition extracted_cleanup_frame_context_execution_agreement",
                generated,
            )
            self.assertIn(
                "Definition extracted_compiled_frame_publication_adequacy",
                generated,
            )
            self.assertIn(
                "Definition extracted_frame_set_stackpointer_"
                "source_call_contract",
                generated,
            )
            self.assertIn(
                "Definition extracted_stackref_fast_close_"
                "execution_agreement",
                generated,
            )
            self.assertIn(
                "Definition extracted_fast_stackref_cleanup_"
                "call_body_binding",
                generated,
            )
            self.assertIn(
                "Definition extracted_generic_stackref_cleanup_"
                "call_body_binding",
                generated,
            )
            self.assertIn(
                "Definition extracted_generated_stackref_cleanup_"
                "call_execution_agreement",
                generated,
            )
            self.assertIn(
                "Definition extracted_canonical_stackref_cleanup_"
                "call_body_binding",
                generated,
            )
            self.assertIn(
                "Definition extracted_fast_canonical_stackref_cleanup_"
                "execution_agreement",
                generated,
            )
            self.assertIn(
                "Definition generated_unary_stackref_cleanup_"
                "call_source_sha256s",
                generated,
            )
            self.assertIn(
                "Definition generated_unary_stackref_cleanup_"
                "source_projection_kind",
                generated,
            )
            self.assertIn(
                "Definition extracted_source_setter_"
                "globalenv_binding",
                generated,
            )
            self.assertIn(
                "Definition extracted_source_stackpointervalidate_"
                "globalenv_binding",
                generated,
            )
            self.assertIn(
                "Definition extracted_cleanup_frame_root_extension_normalization",
                generated,
            )
            self.assertIn(
                "Definition extracted_cleanup_frame_popped_prefix_normalization",
                generated,
            )
            self.assertIn(
                "Definition extracted_stack_commit_execution_agreement",
                generated,
            )
            self.assertIn(
                "Definition generated_unary_fast_stack_memory_realization",
                generated,
            )
            self.assertIn(
                "Definition generated_unary_stackref_observation_source_sha256",
                generated,
            )
            self.assertIn(
                "Definition generated_unary_observed_stack_cell_width_bits",
                generated,
            )
            self.assertIn(
                "Definition generated_unary_stackref_to_cell_projection",
                generated,
            )
            self.assertIn(
                "Definition generated_unary_stack_memory_observation",
                generated,
            )
            self.assertIn(
                "Definition extracted_fast_path_precondition (s : State)",
                generated,
            )
            self.assertIn("else opaque_generic_outside_guard s", generated)
            self.assertNotIn("Axiom ", generated)
            self.assertNotIn("Parameter ", generated)
            self.assertNotIn("Admitted", generated)
            validate_generated_template_instantiation(
                "truthiness.exact-value.v1",
                generated,
                project_root=self.project,
            )

            plan = build_proof_plan(
                rule,
                truth_evidence=truth,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertTrue(any(
                requirement.semantic_boundary
                == (
                    "compcert-typed-guarded-unary-"
                    "action+cleanup+clight-stack-memory-observation"
                )
                for requirement in plan.contracts
            ))

            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                self.project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            generated_path = rule_output / "generated/ToBoolListTop.v"
            generated_path.write_text(generated)
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    "-Q", str(rule_output / "common"), "CRISCompCert",
                    "-Q", str(rule_output / "generated"), "ClightGenerated",
                    str(generated_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_list_measure_closes_on_cpython_314(self) -> None:
        cpython = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not cpython.is_dir():
            self.skipTest("clean CPython 3.14 checkout is unavailable")
        session = analyze_cpython(cpython)
        installations = build_installation_report(cpython)
        rule = extract_from_session(session, "TO_BOOL_LIST")
        truth = truthiness_evidence(rule, installations)
        path = extract_truthiness_guard_directed_generic_path(
            rule,
            cpython,
            truth,
            defer_action_agreement_to_c=True,
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            rule_output = output / rule.name
            evidence = build_guarded_unary_clight_evidence(
                cpython_root=cpython,
                project_root=self.project,
                rule=rule,
                generic_path=path,
                output_dir=rule_output,
                toolchain=toolchain,
            )
            self.assertEqual(
                evidence.cleanup_normalization_profile.normalization_kind,
                "same-close-event",
            )
            stackref_cleanup = evidence.stackref_cleanup_clight_evidence
            self.assertIsNotNone(stackref_cleanup)
            stackref_cleanup.validate()
            self.assertEqual(
                evidence.cleanup_action_linkage_kind,
                "concrete-internal-stackref-close",
            )
            self.assertEqual(
                evidence.concrete_cleanup_source_sha256,
                stackref_cleanup.source_slice_sha256,
            )
            self.assertEqual(
                tuple(
                    (side, symbol)
                    for side, symbol, *_rest
                    in stackref_cleanup.generated_call_source_bindings
                ),
                (
                    ("fast", "PyStackRef_CLOSE"),
                    ("generic", "PyStackRef_CLOSE"),
                ),
            )
            profile = evidence.natural_measure_source_profile
            self.assertIsNotNone(profile)
            self.assertEqual(
                evidence.generated_frame_publication_clight_evidence
                .rocq_validity_body_binding_theorems,
                (),
            )
            self.assertEqual(
                evidence.generated_frame_publication_clight_evidence
                .rocq_validity_globalenv_binding_theorems,
                (),
            )
            self.assertTrue(any(
                atom == "Py_SIZE"
                for atom, _file, _start, _end, _hash
                in profile.source_bindings
            ))
            generated = instantiate_rocq(
                rule,
                truth_evidence=truth,
                installation_report=installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=path,
            )
            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                self.project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            generated_path = rule_output / "generated/ToBoolList314Top.v"
            generated_path.write_text(generated)
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    "-Q", str(rule_output / "common"), "CRISCompCert",
                    "-Q", str(rule_output / "generated"), "ClightGenerated",
                    str(generated_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_string_singleton_measure_closes_without_helper_contract(
        self,
    ) -> None:
        rule = extract_from_session(self.session, "TO_BOOL_STR")
        truth = truthiness_evidence(rule, self.installations)
        path = extract_truthiness_guard_directed_generic_path(
            rule,
            self.cpython,
            truth,
            defer_action_agreement_to_c=True,
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            rule_output = output / rule.name
            evidence = build_guarded_unary_clight_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                generic_path=path,
                output_dir=rule_output,
                toolchain=toolchain,
            )
            validate_guarded_unary_clight_evidence(evidence)
            validate_guarded_unary_macro_binding(rule, evidence)
            self.assertIsNone(evidence.helper)
            self.assertIsNone(evidence.natural_measure_source_profile)
            self.assertEqual(
                evidence.guarded_unary_observation_term_kind,
                "singleton-measure-bool",
            )
            profile = evidence.singleton_measure_source_profile
            self.assertIsNotNone(profile)
            profile.validate()
            self.assertEqual(
                profile.measure_reader_symbol, "PyUnicode_GET_LENGTH"
            )
            self.assertEqual(profile.measure_storage_field, "length")
            self.assertEqual(profile.logical_representation, "packed-code-in-{0,3}")
            self.assertEqual(len(profile.source_bindings), 12)
            self.assertTrue(any(
                atom.startswith("empty-singleton-accessor:")
                for atom, _file, _start, _end, _hash
                in profile.source_bindings
            ))
            with self.assertRaisesRegex(
                CompCertBridgeError, "singleton-measure source profile"
            ):
                validate_guarded_unary_clight_evidence(replace(
                    evidence,
                    singleton_measure_source_profile=replace(
                        profile, observer_encoding="pointer-name-match"
                    ),
                ))

            generated = instantiate_rocq(
                rule,
                truth_evidence=truth,
                installation_report=self.installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=path,
            )
            self.assertIn("Module ToBoolStrExtracted.", generated)
            self.assertIn(
                "Definition observed_singleton_measure_code", generated
            )
            self.assertIn(
                "fast_singleton_measure_postlude", generated
            )
            self.assertIn(
                "generic_singleton_measure_postlude", generated
            )
            self.assertIn(
                "generated_unary_postlude_agreement", generated
            )
            self.assertIn(
                "singleton_measure_postlude_agreement", generated
            )
            self.assertIn("singleton_measure_state_relation", generated)
            self.assertIn("else opaque_generic_outside_guard s", generated)
            self.assertNotIn("Axiom ", generated)
            self.assertNotIn("Parameter ", generated)
            self.assertNotIn("Admitted", generated)
            validate_generated_template_instantiation(
                "truthiness.exact-value.v1",
                generated,
                project_root=self.project,
            )

            plan = build_proof_plan(
                rule,
                truth_evidence=truth,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertTrue(any(
                requirement.semantic_boundary
                == (
                    "compcert-typed-guarded-unary-"
                    "action+cleanup+clight-stack-memory-observation"
                )
                for requirement in plan.contracts
            ))

            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                self.project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            generated_path = rule_output / "generated/ToBoolStrTop.v"
            generated_path.write_text(generated)
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    "-Q", str(rule_output / "common"), "CRISCompCert",
                    "-Q", str(rule_output / "generated"), "ClightGenerated",
                    str(generated_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_string_singleton_measure_closes_on_cpython_314(self) -> None:
        cpython = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not cpython.is_dir():
            self.skipTest("clean CPython 3.14 checkout is unavailable")
        session = analyze_cpython(cpython)
        installations = build_installation_report(cpython)
        rule = extract_from_session(session, "TO_BOOL_STR")
        truth = truthiness_evidence(rule, installations)
        path = extract_truthiness_guard_directed_generic_path(
            rule,
            cpython,
            truth,
            defer_action_agreement_to_c=True,
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            rule_output = output / rule.name
            evidence = build_guarded_unary_clight_evidence(
                cpython_root=cpython,
                project_root=self.project,
                rule=rule,
                generic_path=path,
                output_dir=rule_output,
                toolchain=toolchain,
            )
            profile = evidence.singleton_measure_source_profile
            self.assertIsNotNone(profile)
            self.assertTrue(any(
                atom == "empty-singleton-accessor:unicode_get_empty"
                for atom, _file, _start, _end, _hash
                in profile.source_bindings
            ))
            generated = instantiate_rocq(
                rule,
                truth_evidence=truth,
                installation_report=installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=path,
            )
            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                self.project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            generated_path = rule_output / "generated/ToBoolStr314Top.v"
            generated_path.write_text(generated)
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    "-Q", str(rule_output / "common"), "CRISCompCert",
                    "-Q", str(rule_output / "generated"), "ClightGenerated",
                    str(generated_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )


class IntTruthClightIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        project = Path(__file__).resolve().parents[3]
        cls.project = project
        cls.cpython = project.parent / "cpython-3.15.0b4"
        if not cls.cpython.is_dir():
            raise unittest.SkipTest("clean CPython 3.16 checkout is unavailable")
        cls.session = analyze_cpython(cls.cpython)
        cls.installations = build_installation_report(cls.cpython)

    def _rule_path(self):
        rule = extract_from_session(self.session, "TO_BOOL_INT")
        truth = truthiness_evidence(rule, self.installations)
        path = extract_truthiness_guard_directed_generic_path(
            rule,
            self.cpython,
            truth,
            defer_action_agreement_to_c=True,
        )
        return rule, truth, path

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_no_manual_int_truth_meaning_closes_kernel_proof(self) -> None:
        rule, truth, path = self._rule_path()
        self.assertEqual(path.semantic_frontier, ())
        self.assertEqual(
            path.diagnostics, ("relational-c-evidence-required",)
        )
        legacy_path = extract_truthiness_guard_directed_generic_path(
            rule, self.cpython, truth
        )
        self.assertTrue(legacy_path.semantic_frontier)
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            rule_output = output / rule.name
            evidence = build_int_truth_clight_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                generic_path=path,
                output_dir=rule_output,
                toolchain=toolchain,
            )
            validate_int_truth_clight_evidence(evidence)
            validate_int_truth_macro_binding(rule, evidence)
            self.assertEqual(
                evidence.guarded_unary_observation_term_kind,
                "opaque-predicate-bool",
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "guarded unary observation IR"
            ):
                validate_int_truth_clight_evidence(replace(
                    evidence,
                    guarded_unary_observation_ir=replace(
                        evidence.guarded_unary_observation_ir,
                        binding_sha256="0" * 64,
                    ),
                ))
            self.assertIsNone(evidence.helper)
            self.assertEqual(evidence.operation, "truth-test")
            self.assertEqual(evidence.opaque_leaf, "_PyLong_IsZero")
            self.assertEqual(evidence.value_domain, "exact-compact-int")
            self.assertEqual(path.value_domain, "truthiness-source-slice")

            changed_route = list(evidence.generic_route_source_bindings)
            changed_route[-1] = (
                changed_route[-1][0],
                "_PyLong_IsPositive",
                *changed_route[-1][2:],
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_int_truth_clight_evidence(
                    replace(
                        evidence,
                        generic_route_source_bindings=tuple(changed_route),
                    )
                )
            with self.assertRaisesRegex(
                CompCertBridgeError, "does not bind the current RuleIR"
            ):
                validate_int_truth_macro_binding(
                    replace(rule, parts=rule.parts[:-1]), evidence
                )

            generated = instantiate_rocq(
                rule,
                truth_evidence=truth,
                installation_report=self.installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=path,
            )
            self.assertNotIn("From CRIS.cpython_to_bool", generated)
            self.assertNotIn("CPythonToBool", generated)
            self.assertNotIn("trusted_PyLong", generated)
            self.assertNotIn("Axiom ", generated)
            self.assertNotIn("Parameter ", generated)
            self.assertNotIn("Admitted", generated)
            self.assertIn("unary_truth_postlude observed_outcome", generated)
            self.assertIn(
                "Definition guarded_unary_observation_ir_semantic_sha256",
                generated,
            )
            self.assertIn("else opaque_generic_outside_guard s", generated)
            self.assertIn(evidence.rocq_relational_theorem, generated)

            with self.assertRaises(TemplateSoundnessError):
                validate_generated_template_instantiation(
                    "truthiness.exact-value.v1",
                    generated.replace(
                        "unary_truth_postlude observed_outcome",
                        "fun _ _ => True",
                    ),
                    project_root=self.project,
                )

            plan = build_proof_plan(
                rule,
                truth_evidence=truth,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertEqual(plan.generic_path_ir.semantic_frontier, ())
            self.assertTrue(any(
                requirement.semantic_boundary
                == "compcert-identical-unary-truth-observation"
                and requirement.source_contract
                == (
                    "compcert-identical-unary-truth:"
                    + evidence.evidence_id
                )
                for requirement in plan.contracts
            ))

            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                self.project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            generated_path = rule_output / "generated/IntTruthTop.v"
            generated_path.write_text(generated)
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    "-Q", str(rule_output / "common"), "CRISCompCert",
                    "-Q", str(rule_output / "generated"), "ClightGenerated",
                    str(generated_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )


class SingletonTruthClightIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        project = Path(__file__).resolve().parents[3]
        cls.project = project
        cls.cpython = project.parent / "cpython-3.15.0b4"
        if not cls.cpython.is_dir():
            raise unittest.SkipTest("clean CPython 3.16 checkout is unavailable")
        cls.session = analyze_cpython(cls.cpython)
        cls.installations = build_installation_report(cls.cpython)

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_none_guard_closes_without_manual_truth_meaning(self) -> None:
        rule = extract_from_session(self.session, "TO_BOOL_NONE")
        truth = truthiness_evidence(rule, self.installations)
        path = extract_truthiness_guard_directed_generic_path(
            rule,
            self.cpython,
            truth,
            defer_action_agreement_to_c=True,
        )
        self.assertEqual(path.semantic_frontier, ())
        self.assertEqual(
            path.diagnostics, ("relational-c-evidence-required",)
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            rule_output = output / rule.name
            evidence = build_singleton_truth_clight_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                generic_path=path,
                output_dir=rule_output,
                toolchain=toolchain,
            )
            validate_singleton_truth_clight_evidence(evidence)
            validate_singleton_truth_macro_binding(rule, evidence)
            self.assertEqual(
                evidence.guarded_unary_observation_term_kind,
                "constant-bool",
            )
            self.assertIsNone(evidence.helper)
            self.assertEqual(evidence.rule_name, "TO_BOOL_NONE")
            self.assertEqual(evidence.value_domain, "none-singleton")

            changed_route = list(evidence.generic_route_source_bindings)
            changed_route[-1] = (
                changed_route[-1][0],
                "Py_IsNotNone",
                *changed_route[-1][2:],
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_singleton_truth_clight_evidence(
                    replace(
                        evidence,
                        generic_route_source_bindings=tuple(changed_route),
                    )
                )
            with self.assertRaisesRegex(
                CompCertBridgeError, "does not bind the current RuleIR"
            ):
                validate_singleton_truth_macro_binding(
                    replace(rule, parts=rule.parts[:-1]), evidence
                )

            generated = instantiate_rocq(
                rule,
                truth_evidence=truth,
                installation_report=self.installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=path,
            )
            self.assertIn("Module ToBoolNoneExtracted.", generated)
            self.assertIn("unary_truth_postlude observed_outcome", generated)
            self.assertIn(
                "Definition guarded_unary_observation_ir_binding_sha256",
                generated,
            )
            self.assertIn("else opaque_generic_outside_guard s", generated)
            self.assertNotIn("From CRIS.cpython_to_bool", generated)
            self.assertNotIn("CPythonToBool", generated)
            self.assertNotIn("Axiom ", generated)
            self.assertNotIn("Parameter ", generated)
            self.assertNotIn("Admitted", generated)
            validate_generated_template_instantiation(
                "truthiness.exact-value.v1",
                generated,
                project_root=self.project,
            )

            plan = build_proof_plan(
                rule,
                truth_evidence=truth,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertEqual(plan.generic_path_ir.semantic_frontier, ())
            self.assertTrue(any(
                requirement.semantic_boundary
                == "compcert-identical-unary-truth-observation"
                and requirement.source_contract
                == (
                    "compcert-identical-unary-truth:"
                    + evidence.evidence_id
                )
                for requirement in plan.contracts
            ))

            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                self.project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            generated_path = rule_output / "generated/SingletonTruthTop.v"
            generated_path.write_text(generated)
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    "-Q", str(rule_output / "common"), "CRISCompCert",
                    "-Q", str(rule_output / "generated"), "ClightGenerated",
                    str(generated_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )


class SharedLeafClightIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        project = Path(__file__).resolve().parents[3]
        cls.project = project
        cls.cpython = project.parent / "cpython-fresh-3.14-8ece4da"
        if not cls.cpython.is_dir():
            raise unittest.SkipTest("clean CPython 3.14 checkout is unavailable")
        cls.session = analyze_cpython(cls.cpython)
        cls.installations = build_installation_report(cls.cpython)

    def _rule_path(self, name: str = "BINARY_OP_ADD_INT"):
        rule = extract_from_session(self.session, name)
        generic_evidence = generic_operation_evidence(
            rule, self.installations
        )
        path = extract_guard_directed_generic_path(
            rule, self.cpython, generic_evidence.switch_cases
        )
        return rule, generic_evidence, path

    def test_generated_exact_int_targets_are_consuming(self) -> None:
        for name in (
            "BINARY_OP_ADD_INT",
            "BINARY_OP_SUBTRACT_INT",
            "BINARY_OP_MULTIPLY_INT",
        ):
            with self.subTest(name=name):
                generated = extract_generated_tier1_binary_postlude(
                    cpython_root=self.cpython,
                    fast_target=name,
                    generic_target="BINARY_OP",
                    fast_action_marker="_" + name,
                    generic_action_marker="_BINARY_OP",
                    canonical_kind=GENERATED_CONSUMING_BINARY_POSTLUDE_KIND,
                    canonical_profile=(
                        compcert_bridge.EXACT_INT_BINARY_POSTLUDE_PROFILE
                    ),
                )
                self.assertEqual(
                    generated.fast.cleanup_realization,
                    "action-consumes-two",
                )
                self.assertEqual(generated.fast.error_label, "pop_2_error")

    def test_exact_guard_records_opaque_shared_leaf_not_compact_subbranch(
        self,
    ) -> None:
        expected = {
            "BINARY_OP_ADD_INT": "long_add",
            "BINARY_OP_SUBTRACT_INT": "long_sub",
            "BINARY_OP_MULTIPLY_INT": "long_mul",
        }
        for name, leaf in expected.items():
            with self.subTest(name=name):
                _rule, _generic, path = self._rule_path(name)
                primitive = tuple(
                    step
                    for step in path.steps
                    if step.kind == "primitive-transition"
                )
                self.assertEqual(len(primitive), 1)
                self.assertEqual(
                    primitive[0].transition,
                    "shared-c-implementation-leaf",
                )
                self.assertEqual(primitive[0].source_symbol, leaf)
                self.assertEqual(
                    primitive[0].branch_outcomes,
                    ("exact-type-number-slot-selected",),
                )
                self.assertEqual(path.value_domain, "exact-int")
                self.assertEqual(path.semantic_frontier, ())

    def test_fast_wrapper_must_delegate_to_generic_selected_leaf(self) -> None:
        rule, _generic, path = self._rule_path()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for source_file in {
                step.source_span.source_file for step in path.steps
            } - {"Objects/longobject.c"}:
                linked = root / source_file
                linked.parent.mkdir(parents=True, exist_ok=True)
                linked.symlink_to(self.cpython / source_file)
            destination = root / "Objects/longobject.c"
            destination.parent.mkdir(parents=True, exist_ok=True)
            source = (self.cpython / "Objects/longobject.c").read_text()
            destination.write_text(source.replace(
                "return (PyObject*)long_add(a, b);",
                "return (PyObject*)long_sub(a, b);",
                1,
            ))
            with self.assertRaisesRegex(
                CompCertBridgeError, "direct shared-leaf wrapper"
            ):
                compcert_bridge._extract_shared_leaf_path(
                    cpython_root=root,
                    helper=rule.fast_action.helper or "",
                    generic_path=path,
                )

    def test_stale_generic_dispatch_prefix_fails_closed(self) -> None:
        rule, _generic, path = self._rule_path()
        first = path.steps[0]
        stale = replace(
            path,
            steps=(
                replace(
                    first,
                    source_span=replace(
                        first.source_span,
                        content_sha256="0" * 64,
                    ),
                ),
                *path.steps[1:],
            ),
        )
        with self.assertRaisesRegex(
            CompCertBridgeError,
            "generic route source span is stale",
        ):
            compcert_bridge._extract_shared_leaf_path(
                cpython_root=self.cpython,
                helper=rule.fast_action.helper or "",
                generic_path=stale,
            )

    def test_fast_postlude_change_fails_closed(self) -> None:
        rule, _generic, path = self._rule_path()
        changed_body = rule.fast_action.body.replace(
            "ERROR_IF ( res_o == NULL )",
            "ERROR_NO_POP ( )",
        )
        self.assertNotEqual(changed_body, rule.fast_action.body)
        changed_parts = tuple(
            replace(
                part,
                body_text=changed_body,
                body_sha256=sha256(changed_body.encode()).hexdigest(),
            )
            if getattr(part, "name", None) == rule.fast_action.uop
            else part
            for part in rule.parts
        )
        changed = replace(
            rule,
            parts=changed_parts,
            fast_action=replace(rule.fast_action, body=changed_body),
        )
        with self.assertRaisesRegex(
            CompCertBridgeError,
            "fast exact-int ownership/error postlude changed",
        ):
            compcert_bridge._extract_shared_leaf_postlude_path(
                cpython_root=self.cpython,
                rule=changed,
                generic_path=path,
            )

    def test_fast_postlude_stack_shape_change_fails_closed(self) -> None:
        rule, _generic, path = self._rule_path()
        changed_parts = tuple(
            replace(part, stack=replace(part.stack, outputs=()))
            if getattr(part, "name", None) == rule.fast_action.uop
            else part
            for part in rule.parts
        )
        changed = replace(rule, parts=changed_parts)
        with self.assertRaisesRegex(
            CompCertBridgeError,
            "canonical 2-to-1 stack effect",
        ):
            compcert_bridge._extract_shared_leaf_postlude_path(
                cpython_root=self.cpython,
                rule=changed,
                generic_path=path,
            )

    def test_generic_postlude_change_fails_closed(self) -> None:
        rule, _generic, path = self._rule_path()
        dispatch = path.steps[0]
        span = dispatch.source_span
        original_span = "\n".join(
            (self.cpython / span.source_file).read_text().splitlines()[
                span.start_line - 1 : span.end_line
            ]
        )
        changed_span = original_span.replace(
            "DECREF_INPUTS();", "INPUTS_DEAD();"
        )
        self.assertNotEqual(changed_span, original_span)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            destination = root / span.source_file
            destination.parent.mkdir(parents=True)
            source = (self.cpython / span.source_file).read_text()
            destination.write_text(source.replace(
                original_span, changed_span, 1
            ))
            changed_dispatch = replace(
                dispatch,
                source_span=replace(
                    span,
                    content_sha256=sha256(changed_span.encode()).hexdigest(),
                ),
            )
            changed_path = replace(
                path, steps=(changed_dispatch, *path.steps[1:])
            )
            with self.assertRaisesRegex(
                CompCertBridgeError,
                "generic exact-int ownership/error postlude changed",
            ):
                compcert_bridge._extract_shared_leaf_postlude_path(
                    cpython_root=root,
                    rule=rule,
                    generic_path=changed_path,
                )

    def test_runtime_guard_route_change_fails_closed(self) -> None:
        rule, generic_evidence, path = self._rule_path()
        guard_uop = rule.guards[0].uop
        changed_parts = []
        for part in rule.parts:
            if getattr(part, "name", None) != guard_uop:
                changed_parts.append(part)
                continue
            changed_body = part.body_text.replace(
                "PyLong_CheckExact", "PyLong_Check"
            )
            self.assertNotEqual(changed_body, part.body_text)
            changed_parts.append(replace(
                part,
                body_text=changed_body,
                body_sha256=sha256(changed_body.encode()).hexdigest(),
            ))
        changed = replace(rule, parts=tuple(changed_parts))
        with self.assertRaisesRegex(
            CompCertBridgeError,
            "runtime guard source shape changed",
        ):
            compcert_bridge._extract_shared_leaf_guarded_route_path(
                cpython_root=self.cpython,
                rule=changed,
                generic_evidence=generic_evidence,
                generic_path=path,
            )

    def test_installer_selector_dominator_change_fails_closed(self) -> None:
        rule, generic_evidence, path = self._rule_path()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for source_file in ("Python/specialize.c", "Python/ceval.c"):
                destination = root / source_file
                destination.parent.mkdir(parents=True, exist_ok=True)
                if source_file == "Python/ceval.c":
                    destination.symlink_to(self.cpython / source_file)
                    continue
                source = (self.cpython / source_file).read_text()
                old = (
                    "if (PyLong_CheckExact(lhs)) {\n"
                    "                specialize(instr, BINARY_OP_ADD_INT);"
                )
                new = old.replace("PyLong_CheckExact", "PyLong_Check")
                self.assertIn(old, source)
                destination.write_text(source.replace(old, new, 1))
            with self.assertRaisesRegex(
                CompCertBridgeError,
                "same-type/exact-long dominators",
            ):
                compcert_bridge._extract_shared_leaf_guarded_route_path(
                    cpython_root=root,
                    rule=rule,
                    generic_evidence=generic_evidence,
                    generic_path=path,
                )

    def test_selector_table_provider_change_fails_closed(self) -> None:
        rule, generic_evidence, path = self._rule_path()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for source_file in ("Python/specialize.c", "Python/ceval.c"):
                destination = root / source_file
                destination.parent.mkdir(parents=True, exist_ok=True)
                if source_file == "Python/specialize.c":
                    destination.symlink_to(self.cpython / source_file)
                    continue
                source = (self.cpython / source_file).read_text()
                old = "[NB_ADD] = PyNumber_Add,"
                new = "[NB_ADD] = PyNumber_Subtract,"
                self.assertIn(old, source)
                destination.write_text(source.replace(old, new, 1))
            with self.assertRaisesRegex(
                CompCertBridgeError,
                "selector table providers disagree",
            ):
                compcert_bridge._extract_shared_leaf_guarded_route_path(
                    cpython_root=root,
                    rule=rule,
                    generic_evidence=generic_evidence,
                    generic_path=path,
                )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_no_manual_exact_int_helper_contracts_close_kernel_proofs(self) -> None:
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            cris_root = output / "cris"
            common = cris_root / "cpython_common"
            common.mkdir(parents=True)
            shutil.copyfile(
                self.project / "sequential/cpython_common/Specialization.v",
                common / "Specialization.v",
            )
            subprocess.run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    str(common / "Specialization.v"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            for name in (
                "BINARY_OP_ADD_INT",
                "BINARY_OP_SUBTRACT_INT",
                "BINARY_OP_MULTIPLY_INT",
            ):
                with self.subTest(name=name):
                    rule, generic_evidence, path = self._rule_path(name)
                    rule_output = output / name
                    evidence = build_shared_leaf_clight_evidence(
                        cpython_root=self.cpython,
                        project_root=self.project,
                        rule=rule,
                        generic_evidence=generic_evidence,
                        generic_path=path,
                        output_dir=rule_output,
                        toolchain=toolchain,
                    )
                    validate_shared_leaf_clight_evidence(evidence)
                    self.assertEqual(
                        evidence.generated_postlude_ir.canonical_kind,
                        GENERATED_CONSUMING_BINARY_POSTLUDE_KIND,
                    )
                    self.assertEqual(
                        evidence.generated_postlude_ir.fast.target, name
                    )
                    self.assertEqual(
                        evidence.generated_postlude_ir.fast.cleanup_realization,
                        "action-consumes-two",
                    )
                    self.assertEqual(
                        len(evidence.generic_route_source_bindings), 8
                    )
                    self.assertEqual(
                        tuple(
                            item[1]
                            for item in evidence.runtime_guard_source_bindings
                        ),
                        (0, 1),
                    )
                    self.assertEqual(
                        evidence.generic_selector_cases,
                        generic_evidence.switch_cases,
                    )
                    self.assertEqual(
                        tuple(
                            provider
                            for _case, provider
                            in evidence.selector_provider_bindings
                        ),
                        tuple(
                            step.source_symbol
                            for step in path.steps
                            if step.kind == "protocol-dispatch"
                        ),
                    )
                    generated = instantiate_rocq(
                        rule,
                        generic_evidence=generic_evidence,
                        installation_report=self.installations,
                        compcert_evidence=evidence,
                        helper_contracts=(),
                        generic_path_ir=path,
                    )
                    self.assertNotIn(
                        f"trusted_{evidence.helper.removeprefix('_')}",
                        generated,
                    )
                    self.assertNotIn("Z.add", generated)
                    self.assertNotIn("Z.sub", generated)
                    self.assertNotIn("Z.mul", generated)
                    self.assertNotIn(
                        "clight_function_entry :", generated
                    )
                    self.assertNotIn("Variable function_entry", generated)
                    self.assertNotIn("Variable ge : genv", generated)
                    self.assertIn("Clight.function_entry2", generated)
                    self.assertIn(
                        "Definition shared_leaf_clight_ge", generated
                    )
                    self.assertIn(
                        evidence.rocq_common_proof_sha256, generated
                    )
                    self.assertIn(
                        evidence.rocq_generated_postlude_proof_sha256,
                        generated,
                    )
                    self.assertIn(
                        evidence.generated_postlude_ir.source_witness_sha256,
                        generated,
                    )
                    self.assertIn(
                        "Definition extracted_fast_wrapper_globalenv_binding",
                        generated,
                    )
                    self.assertIn(
                        "Definition extracted_generic_wrapper_globalenv_binding",
                        generated,
                    )
                    self.assertIn(
                        "Definition extracted_shared_leaf_globalenv_binding",
                        generated,
                    )
                    self.assertIn(
                        "Definition COutcome : Type := CObservation -> Prop",
                        generated,
                    )
                    self.assertIn(
                        "Definition MacroObservation : Type :=", generated
                    )
                    self.assertIn(
                        "Definition canonical_postlude_profile", generated
                    )
                    self.assertIn(
                        "Definition extracted_observable_postlude", generated
                    )
                    self.assertIn(
                        "generated_exact_int_binary_postlude", generated
                    )
                    self.assertIn(
                        "Theorem extracted_observable_postlude_stack_shape",
                        generated,
                    )
                    self.assertNotIn(
                        "observable_postlude_agreement :", generated
                    )
                    self.assertNotIn(
                        "      observable_postlude :", generated
                    )
                    self.assertIn(
                        "relational_observation_bind_congruence", generated
                    )
                    self.assertIn(
                        "Theorem extracted_guard_selected_generic_route",
                        generated,
                    )
                    self.assertNotIn("guarded_generic_route", generated)
                    self.assertIn(
                        "else opaque_generic_outside_guard s", generated
                    )
                    self.assertIn(
                        evidence.rocq_relational_theorem, generated
                    )
                    self.assertIn(
                        'Definition deopt_target : string := "BINARY_OP".',
                        generated,
                    )
                    rule_without_operation_annotation = replace(
                        rule,
                        fast_action=replace(
                            rule.fast_action,
                            semantic_operation=None,
                        ),
                    )
                    generated_without_operation_annotation = instantiate_rocq(
                        rule_without_operation_annotation,
                        generic_evidence=generic_evidence,
                        installation_report=self.installations,
                        compcert_evidence=evidence,
                        helper_contracts=(),
                        generic_path_ir=path,
                    )
                    self.assertEqual(
                        generated_without_operation_annotation, generated
                    )
                    plan = build_proof_plan(
                        rule,
                        generic_evidence=generic_evidence,
                        source_root=self.cpython,
                        compcert_evidence=evidence,
                        installation_report=self.installations,
                        helper_contracts=(),
                    )
                    self.assertIs(plan.match_status, MatchStatus.UNIQUE)
                    self.assertTrue(any(
                        requirement.source_contract
                        == "compcert-shared-leaf:" + evidence.evidence_id
                        for requirement in plan.contracts
                    ))
                    self.assertTrue(all(
                        requirement.exclusions == plan.profile_exclusions
                        for requirement in plan.contracts
                    ))

                    generated_path = (
                        rule_output / "generated/SharedLeafTop.v"
                    )
                    generated_path.write_text(generated)
                    subprocess.run(
                        [
                            str(toolchain.coqc),
                            "-Q", str(cris_root), "CRIS",
                            "-Q", str(rule_output / "common"),
                            "CRISCompCert",
                            "-Q", str(rule_output / "generated"),
                            "ClightGenerated",
                            str(generated_path),
                        ],
                        check=True,
                        capture_output=True,
                        text=True,
                    )

class GuardSelectedGeneratorRenderingTests(unittest.TestCase):
    def test_generator_slice_observes_logical_caller_not_private_frame(
        self,
    ) -> None:
        source = render_guard_selected_for_iter_generator_slice()
        self.assertIn("void *private_entry_frame", source)
        self.assertIn("out->logical_caller = caller;", source)
        self.assertNotIn(
            "out->logical_caller = private_entry_frame;", source
        )
        self.assertEqual(
            source.count("_CRISResumeGenerator(generator, out);"), 2
        )

    def test_generator_certificate_combines_clight_and_entry_quotient(
        self,
    ) -> None:
        certificate = render_guard_selected_iterator_certificate(
            generated_module="GuardSelectedIteratorClight",
            branch_residualization_kind="selected-true-for-iter-step",
            generator_entry_quotient=True,
        )
        self.assertIn(
            "extracted_guard_selected_generator_observation_agreement",
            certificate,
        )
        self.assertIn(
            "generator_continuation_observation_agreement", certificate
        )
        self.assertIn(
            "extracted_guard_selected_iterator_projection", certificate
        )

    def test_send_slice_retains_only_frame_transfer_observations(self) -> None:
        source = render_guard_selected_send_generator_slice()
        for field in (
            "logical_caller",
            "pushed_value",
            "previous_exception",
            "current_exception",
            "return_offset",
            "recursion_after_entry",
            "caller_stack_slots_after_entry",
            "outcome",
            "error",
        ):
            self.assertIn(field, source)
        self.assertEqual(
            source.count("_CRISResumeSelectedSend(receiver, out);"), 2
        )
        self.assertEqual(
            source.count("_CRISUnselectedSend(receiver, out);"), 1
        )
        self.assertIn("if (1)", source)

    def test_send_certificate_combines_clight_and_recursion_step(self) -> None:
        certificate = render_guard_selected_frame_transfer_certificate(
            generated_module="GuardSelectedFrameTransferClight"
        )
        self.assertIn(
            "extracted_guard_selected_frame_transfer_projection",
            certificate,
        )
        self.assertIn(
            "guarded_recursion_entry_normalization", certificate
        )
        self.assertIn(
            "extracted_guard_selected_frame_transfer_execution_agreement",
            certificate,
        )


class GuardSelectedNonPythonCallClightIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project = Path(__file__).resolve().parents[3]
        cls.cpython = cls.project.parent / "cpython-3.15.0b4"
        if not cls.cpython.is_dir():
            raise unittest.SkipTest("CPython CALL checkout is unavailable")
        cls.session = analyze_cpython(cls.cpython)
        cls.rule = extract_from_session(
            cls.session, "CALL_NON_PY_GENERAL"
        )
        cls.installations = build_installation_report(cls.cpython)
        cls.report = build_non_python_general_call_construction_report(
            cls.cpython
        )
        cls.construction = call_non_python_construction_evidence(
            cls.rule, cls.report
        )

    def test_source_shape_selects_non_python_call_capability(self) -> None:
        self.assertEqual(
            compcert_capability(
                self.rule, construction_evidence=self.construction
            ),
            "guard-selected-non-python-call-observation",
        )

    def test_slice_retains_selected_observation_and_unselected_false_branch(
        self,
    ) -> None:
        source = render_guard_selected_non_python_call_slice(
            variant_id="general-vectorcall",
            periodic_provider="opaque_pending_provider",
            provider_arity=1,
            periodic_shape="eval-breaker-gated-provider",
        )
        self.assertEqual(source.count("_CRISSelectedVectorcall("), 3)
        self.assertIn("if (0)", source)
        self.assertIn("out->result = res", source)
        self.assertIn("out->call_error", source)
        self.assertIn("out->periodic_error", source)
        self.assertNotIn("PyFunction", source)
        self.assertNotIn("PyMethod", source)

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_selected_vectorcall_and_periodic_frontiers_close(self) -> None:
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=self.rule,
                installation_report=self.installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=self.construction,
            )
            evidence = bundle.evidence
            validate_guard_selected_non_python_call_clight_evidence(
                evidence
            )
            validate_guard_selected_non_python_call_macro_binding(
                self.rule, evidence
            )
            self.assertEqual(
                evidence.status,
                "guard-selected-non-python-call-clight-kernel-checked",
            )
            self.assertEqual(evidence.frontier_contracts, ())
            self.assertEqual(
                evidence.discharged_frontier_contracts,
                self.construction.remaining_contracts,
            )
            self.assertEqual(
                evidence.generic_path_predicates[-1],
                ("opcode == INSTRUMENTED_CALL", "false"),
            )
            self.assertTrue(all(
                step.source_symbol == "call-generic-selected-non-python"
                for step in bundle.generic_path.steps
                if step.kind == "generic-transition"
            ))

            plan = build_proof_plan(
                self.rule,
                construction_evidence=self.construction,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(plan.trust_status, TrustStatus.SOURCE_DERIVED)
            self.assertEqual(len(plan.contracts), 1)
            self.assertEqual(
                plan.contracts[0].semantic_boundary,
                "compcert-call-non-python-selected-observation",
            )
            self.assertEqual(
                plan.contracts[0].source_contract,
                "compcert-guard-selected-non-python-call:"
                + evidence.evidence_id,
            )
            self.assertFalse(any(
                contract.source_contract.startswith("trusted")
                for contract in plan.contracts
            ))

            generated = instantiate_rocq(
                self.rule,
                installation_report=self.installations,
                construction_evidence=self.construction,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(evidence.rocq_certificate_module, generated)
            self.assertIn("ClightBigstep.exec_stmt", generated)
            self.assertIn(
                "extracted_guard_selected_non_python_call_projection",
                generated,
            )
            self.assertIn(
                "Theorem extracted_conditional_contextual_refinement",
                generated,
            )
            self.assertNotIn("source_non_py_runtime_sound", generated)
            self.assertNotIn("trusted:uop:_CALL_NON_PY_GENERAL", generated)
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=self.rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.kernel_path.is_file())
            self.assertTrue(
                set(artifact.rocq_axioms)
                <= compcert_bridge._ALLOWED_COMPCERT_AXIOMS
            )

            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_non_python_call_clight_evidence(
                    replace(evidence, selected_helper_core_sha256="0" * 64)
                )
            changed_rule = replace(
                self.rule,
                fast_action=replace(
                    self.rule.fast_action,
                    body=self.rule.fast_action.body + "\n/* changed */",
                ),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_non_python_call_macro_binding(
                    changed_rule, evidence
                )
            changed_steps = (
                replace(
                    bundle.generic_path.steps[0],
                    source_symbol="whole-do-call",
                ),
                *bundle.generic_path.steps[1:],
            )
            with self.assertRaises(CompCertBridgeError):
                build_guard_selected_non_python_call_clight_evidence(
                    cpython_root=self.cpython,
                    project_root=self.project,
                    rule=self.rule,
                    construction_evidence=self.construction,
                    generic_path=replace(
                        bundle.generic_path, steps=changed_steps
                    ),
                    output_dir=output / "changed-generic-route",
                    toolchain=toolchain,
                )

            mutation_root = output / "mutated-cpython"
            mutation_python = mutation_root / "Python"
            mutation_python.mkdir(parents=True)
            shutil.copyfile(
                self.cpython / "Python/bytecodes.c",
                mutation_python / "bytecodes.c",
            )
            ceval = (self.cpython / "Python/ceval.c").read_text()
            helper_start = ceval.index(
                "_Py_VectorCallInstrumentation_StackRefSteal"
            )
            close_start = ceval.index(
                "PyStackRef_CLOSE(callable);", helper_start
            )
            ceval = (
                ceval[:close_start]
                + "PyStackRef_XCLOSE(callable);"
                + ceval[close_start + len("PyStackRef_CLOSE(callable);") :]
            )
            (mutation_python / "ceval.c").write_text(ceval)
            with self.assertRaises(CompCertBridgeError):
                build_guard_selected_non_python_call_clight_evidence(
                    cpython_root=mutation_root,
                    project_root=self.project,
                    rule=self.rule,
                    construction_evidence=self.construction,
                    generic_path=bundle.generic_path,
                    output_dir=output / "changed-helper-core",
                    toolchain=toolchain,
                )


class GuardSelectedCallPeriodicClightIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project = Path(__file__).resolve().parents[3]
        cls.cpython = cls.project.parent / "cpython-3.15.0b4"
        if not cls.cpython.is_dir():
            raise unittest.SkipTest("CPython CALL checkout is unavailable")
        cls.session = analyze_cpython(cls.cpython)
        cls.installations = build_installation_report(cls.cpython)
        cls.report = build_builtin_fast_call_construction_report(
            cls.cpython
        )

    def _inputs(self, name: str = "CALL_BUILTIN_FAST"):
        rule = extract_from_session(self.session, name)
        construction = call_builtin_construction_evidence(
            rule, self.report
        )
        return rule, construction

    def test_exact_cfunction_route_selects_periodic_capability(self) -> None:
        for name in (
            "CALL_BUILTIN_FAST",
            "CALL_BUILTIN_FAST_WITH_KEYWORDS",
            "CALL_BUILTIN_O",
        ):
            with self.subTest(name=name):
                rule, construction = self._inputs(name)
                self.assertEqual(
                    compcert_capability(
                        rule, construction_evidence=construction
                    ),
                    "guard-selected-call-payload-periodic-observation",
                )

    def test_periodic_slice_keeps_provider_opaque(self) -> None:
        source = render_guard_selected_call_periodic_slice(
            periodic_provider="opaque_periodic_provider",
            provider_arity=2,
        )
        self.assertEqual(
            source.count("opaque_periodic_provider(tstate, frame)"), 2
        )
        self.assertEqual(source.count("if (err != 0)"), 2)
        self.assertNotIn("PyErr", source)
        gated = render_guard_selected_call_periodic_slice(
            periodic_provider="opaque_pending_provider",
            provider_arity=1,
            periodic_shape="eval-breaker-gated-provider",
        )
        self.assertEqual(
            gated.count("_CRISEmscriptenSignalsPeriodically();"), 2
        )
        self.assertEqual(
            gated.count("_CRISQSBRQuiescentState(tstate);"), 2
        )
        self.assertEqual(
            gated.count("_CRISPeriodicEventsPending(tstate)"), 2
        )
        self.assertEqual(
            gated.count("opaque_pending_provider(tstate)"), 2
        )

    def test_payload_slice_keeps_residual_domain_typed_and_symmetric(
        self,
    ) -> None:
        _rule, construction = self._inputs()
        observable_ir = construction.builtin_call_observable_ir
        self.assertIsNotNone(observable_ir)
        assert observable_ir is not None
        source = render_guard_selected_call_payload_slice(observable_ir)
        self.assertEqual(source.count("_CRISObserveNativePayload("), 3)
        self.assertEqual(
            source.count("_CRISObserveAdmissibleOutcome("), 3
        )
        self.assertIn("_CRISFastAdmissibleOutcome", source)
        self.assertIn("_CRISGenericAdmissibleOutcome", source)
        certificate = render_guard_selected_call_payload_certificate(
            generated_module="GuardSelectedCallPayloadClight",
            ir=observable_ir,
        )
        self.assertIn(
            "extracted_admissible_residual_clight_identity",
            certificate,
        )
        self.assertIn(
            "extracted_admissible_residual_execution_agreement",
            certificate,
        )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_common_periodic_suffix_is_source_derived_and_kernel_bound(
        self,
    ) -> None:
        # METH_O used to be routed through a fixed-purpose/manual contract.
        # Exercise the common exact-C-function builder directly so this test
        # fails if that legacy frontier is reintroduced.
        rule, construction = self._inputs("CALL_BUILTIN_O")
        self.assertEqual(construction.variant_id, "builtin-o")
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                installation_report=self.installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=construction,
            )
            evidence = bundle.evidence
            validate_guard_selected_call_periodic_clight_evidence(
                evidence
            )
            validate_guard_selected_call_periodic_macro_binding(
                rule, evidence
            )
            self.assertEqual(
                evidence.status,
                "guard-selected-call-observable-clight-kernel-checked",
            )
            self.assertEqual(
                evidence.periodic_shape,
                "direct-provider-error-check",
            )
            self.assertEqual(
                evidence.periodic_provider, "check_periodics_at_end"
            )
            self.assertEqual(evidence.periodic_prelude_atoms, ())
            self.assertEqual(
                evidence.discharged_frontier_contract,
                "periodic-check-preserves-call-outcome",
            )
            self.assertEqual(
                evidence.native_payload_fast_guard_effect_protocol,
                "guard-evaluation-prefix-before-native-action",
            )
            self.assertEqual(
                evidence.native_payload_fast_guard_layout_kind,
                "separate-prefix-members",
            )
            self.assertTrue(
                evidence.native_payload_fast_guard_source_bindings
            )
            self.assertEqual(
                evidence.frontier_contracts,
                (
                    "generic-recursion-entry-and-restore-observation",
                    "generic-function-result-validation-observation",
                ),
            )
            self.assertEqual(
                evidence.native_payload_discharged_obligation,
                "same-native-cfunction-call-payload",
            )
            self.assertEqual(
                evidence.native_payload_residual_obligations,
                (
                    "generic-recursion-entry-and-restore-observation",
                    "generic-function-result-validation-observation",
                ),
            )
            self.assertEqual(
                evidence.native_payload_conditionally_discharged_obligations,
                evidence.native_payload_residual_obligations,
            )
            self.assertEqual(
                {
                    item[0]: (item[1], item[3])
                    for item in evidence.native_payload_observable_preconditions
                },
                {
                    "recursion-entry-success": (
                        "recursion-entry-expression-evaluates-zero-and-"
                        "restore-has-no-observable-effect",
                        (
                            "native-entry-projection",
                            "recursion-entry",
                            "recursion-restore",
                        ),
                    ),
                    "native-result-error-coherence": (
                        "result-nonnull-xor-error-set",
                        (
                            "fast-provider",
                            "vectorcall-tstate",
                            "result-validation",
                        ),
                    ),
                },
            )

            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(plan.trust_status, TrustStatus.SOURCE_DERIVED)
            self.assertFalse(any(
                diagnostic.severity is ContractLintSeverity.ERROR
                for diagnostic in lint_selected_contracts(
                    (plan,), catalog=()
                )
            ))
            self.assertEqual(len(plan.contracts), 5)
            self.assertEqual(
                {item.semantic_boundary for item in plan.contracts},
                {
                    "compcert-call-native-payload-observation",
                    "compcert-call-common-periodic-observation",
                    "source-assembled-specialized-transition",
                    "source-effect-generic-recursion-observation",
                    "source-effect-generic-result-validation-observation",
                },
            )
            payload_contract = next(
                item for item in plan.contracts
                if item.semantic_boundary
                == "compcert-call-native-payload-observation"
            )
            self.assertEqual(
                payload_contract.contract_id,
                "cpython.compcert.call-native-payload.exact-cfunction."
                "guard-selected-observation.v1",
            )
            self.assertEqual(
                payload_contract.source_contract,
                "compcert-guard-selected-call-native-payload:"
                + evidence.native_payload_evidence_id,
            )
            periodic_contract = next(
                item for item in plan.contracts
                if item.semantic_boundary
                == "compcert-call-common-periodic-observation"
            )
            self.assertEqual(
                periodic_contract.contract_id,
                "cpython.compcert.call-periodic.exact-cfunction."
                "guard-selected-observation.v1",
            )
            self.assertTrue(
                periodic_contract.source_contract.startswith(
                    "compcert-guard-selected-call-periodic:"
                )
            )
            source_contracts = {
                item.semantic_boundary: item.source_contract
                for item in plan.contracts
            }
            self.assertTrue(source_contracts[
                "source-assembled-specialized-transition"
            ].startswith("source-derived-specialized-transition:"))
            self.assertTrue(source_contracts[
                "source-effect-generic-recursion-observation"
            ].startswith(
                "compcert-guard-selected-call-admissible-residual:"
            ))
            self.assertTrue(source_contracts[
                "source-effect-generic-result-validation-observation"
            ].startswith(
                "compcert-guard-selected-call-admissible-residual:"
            ))

            generated = instantiate_rocq(
                rule,
                installation_report=self.installations,
                construction_evidence=construction,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertNotIn("then extracted_specialized input", generated)
            self.assertIn(
                "generic_builtin_call (extracted_state input)", generated
            )
            self.assertIn(
                "builtin_refinement_with_periodic_receipt", generated
            )
            self.assertIn(
                "extracted_native_payload_source_agreement", generated
            )
            self.assertIn(
                "extracted_admissible_residual_source_agreement",
                generated,
            )
            self.assertIn(
                evidence.native_payload_rocq_residual_relational_theorem,
                generated,
            )
            self.assertIn(
                "extracted_guard_selected_call_route", generated
            )
            self.assertIn("source_builtin_observable_boundary", generated)
            self.assertNotIn("source_builtin_runtime_sound", generated)
            self.assertNotIn("builtin_direct_contract", generated)
            self.assertIn(
                "apply extracted_refinement", generated
            )
            self.assertIn(evidence.rocq_certificate_module, generated)
            self.assertIn(
                evidence.native_payload_rocq_certificate_module,
                generated,
            )
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.kernel_path.is_file())

            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_call_periodic_clight_evidence(
                    replace(evidence, periodic_body_sha256="0" * 64)
                )
            changed_rule = replace(
                rule,
                fast_action=replace(
                    rule.fast_action,
                    body=rule.fast_action.body + "\n/* changed */",
                ),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_call_periodic_macro_binding(
                    changed_rule, evidence
                )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_heldout_314_consuming_call_uses_the_same_periodic_builder(
        self,
    ) -> None:
        cpython = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not cpython.is_dir():
            self.skipTest("held-out CPython 3.14 checkout is unavailable")
        session = analyze_cpython(cpython)
        installations = build_installation_report(cpython)
        report = build_builtin_fast_call_construction_report(cpython)
        rule = extract_from_session(session, "CALL_BUILTIN_FAST")
        construction = call_builtin_construction_evidence(rule, report)
        self.assertEqual(
            construction.variant_id, "builtin-fastcall-consuming"
        )
        _current_rule, current_construction = self._inputs()
        current_ir = current_construction.builtin_call_observable_ir
        heldout_ir = construction.builtin_call_observable_ir
        self.assertIsNotNone(current_ir)
        self.assertIsNotNone(heldout_ir)
        assert current_ir is not None and heldout_ir is not None
        current_preconditions = {
            item.semantic_kind: item
            for item in current_ir.observable_preconditions
        }
        heldout_preconditions = {
            item.semantic_kind: item
            for item in heldout_ir.observable_preconditions
        }
        self.assertEqual(
            {
                kind: item.semantic_sha256
                for kind, item in current_preconditions.items()
            },
            {
                kind: item.semantic_sha256
                for kind, item in heldout_preconditions.items()
            },
        )
        self.assertNotEqual(
            current_preconditions[
                "recursion-entry-success"
            ].binding_sha256,
            heldout_preconditions[
                "recursion-entry-success"
            ].binding_sha256,
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=cpython,
                project_root=self.project,
                rule=rule,
                installation_report=installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=construction,
            )
            evidence = bundle.evidence
            validate_guard_selected_call_periodic_clight_evidence(
                evidence
            )
            validate_guard_selected_call_periodic_macro_binding(
                rule, evidence
            )
            self.assertEqual(evidence.periodic_uop, "_CHECK_PERIODIC")
            self.assertEqual(
                evidence.periodic_shape,
                "eval-breaker-gated-provider",
            )
            self.assertEqual(
                evidence.periodic_provider, "_Py_HandlePending"
            )
            self.assertEqual(len(evidence.periodic_prelude_atoms), 3)
            self.assertEqual(
                evidence.frontier_contracts,
                (
                    "generic-recursion-entry-and-restore-observation",
                    "generic-function-result-validation-observation",
                ),
            )
            self.assertEqual(
                evidence.native_payload_discharged_obligation,
                "same-native-cfunction-call-payload",
            )
            self.assertEqual(
                evidence.native_payload_residual_obligations,
                (
                    "generic-recursion-entry-and-restore-observation",
                    "generic-function-result-validation-observation",
                ),
            )
            self.assertEqual(
                evidence.native_payload_conditionally_discharged_obligations,
                evidence.native_payload_residual_obligations,
            )
            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=cpython,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(plan.trust_status, TrustStatus.SOURCE_DERIVED)
            self.assertEqual(len(plan.contracts), 5)
            self.assertEqual(
                {item.semantic_boundary for item in plan.contracts},
                {
                    "compcert-call-native-payload-observation",
                    "compcert-call-common-periodic-observation",
                    "source-assembled-specialized-transition",
                    "source-effect-generic-recursion-observation",
                    "source-effect-generic-result-validation-observation",
                },
            )
            generated = instantiate_rocq(
                rule,
                installation_report=installations,
                construction_evidence=construction,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(
                "builtin_refinement_with_periodic_receipt", generated
            )
            self.assertIn(
                "extracted_native_payload_source_agreement", generated
            )
            self.assertIn(
                "extracted_admissible_residual_source_agreement",
                generated,
            )
            self.assertIn("source_builtin_observable_boundary", generated)
            self.assertNotIn("source_builtin_runtime_sound", generated)
            self.assertNotIn("builtin_direct_contract", generated)
            self.assertNotIn("then extracted_specialized input", generated)
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.kernel_path.is_file())

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_heldout_314_builtin_o_closes_without_helper_contracts(
        self,
    ) -> None:
        """METH_O follows the same source-derived capability on held-out C."""

        cpython = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not cpython.is_dir():
            self.skipTest("held-out CPython 3.14 checkout is unavailable")
        session = analyze_cpython(cpython)
        installations = build_installation_report(cpython)
        report = build_builtin_fast_call_construction_report(cpython)
        rule = extract_from_session(session, "CALL_BUILTIN_O")
        construction = call_builtin_construction_evidence(rule, report)
        self.assertEqual(construction.variant_id, "builtin-o")
        self.assertEqual(
            compcert_capability(rule, construction_evidence=construction),
            "guard-selected-call-payload-periodic-observation",
        )

        current_rule, current_construction = self._inputs("CALL_BUILTIN_O")
        self.assertEqual(current_rule.family, rule.family)
        current_ir = current_construction.builtin_call_observable_ir
        heldout_ir = construction.builtin_call_observable_ir
        self.assertIsNotNone(current_ir)
        self.assertIsNotNone(heldout_ir)
        assert current_ir is not None and heldout_ir is not None
        self.assertEqual(
            {
                item.semantic_kind: item.semantic_sha256
                for item in current_ir.observable_preconditions
            },
            {
                item.semantic_kind: item.semantic_sha256
                for item in heldout_ir.observable_preconditions
            },
        )

        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=cpython,
                project_root=self.project,
                rule=rule,
                installation_report=installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=construction,
            )
            evidence = bundle.evidence
            validate_guard_selected_call_periodic_clight_evidence(evidence)
            validate_guard_selected_call_periodic_macro_binding(
                rule, evidence
            )
            self.assertEqual(
                evidence.native_payload_discharged_obligation,
                "same-native-cfunction-call-payload",
            )
            self.assertEqual(
                evidence.frontier_contracts,
                (
                    "generic-recursion-entry-and-restore-observation",
                    "generic-function-result-validation-observation",
                ),
            )

            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=cpython,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(plan.trust_status, TrustStatus.SOURCE_DERIVED)
            self.assertEqual(len(plan.contracts), 5)
            self.assertFalse(any(
                diagnostic.severity is ContractLintSeverity.ERROR
                for diagnostic in lint_selected_contracts(
                    (plan,), catalog=()
                )
            ))

            generated = instantiate_rocq(
                rule,
                installation_report=installations,
                construction_evidence=construction,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(
                "generic_builtin_call (extracted_state input)", generated
            )
            self.assertNotIn(
                "then extracted_specialized input", generated
            )
            self.assertNotIn("builtin_direct_contract", generated)
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.kernel_path.is_file())
            self.assertTrue(
                set(artifact.rocq_axioms)
                <= ALLOWED_FINAL_SPECIALIZATION_AXIOMS
            )


class GuardSelectedMethodDescriptorCallClightIntegrationTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project = Path(__file__).resolve().parents[3]
        cls.cpython = cls.project.parent / "cpython-3.15.0b4"
        if not cls.cpython.is_dir():
            raise unittest.SkipTest(
                "CPython method-descriptor checkout is unavailable"
            )
        cls.session = analyze_cpython(cls.cpython)
        cls.installations = build_installation_report(cls.cpython)
        cls.report = build_method_descriptor_call_construction_report(
            cls.cpython
        )

    def _inputs(self, name: str):
        rule = extract_from_session(self.session, name)
        construction = call_method_descriptor_construction_evidence(
            rule, self.report
        )
        return rule, construction

    def test_four_routes_select_common_native_payload_capability(self) -> None:
        for name in (
            "CALL_METHOD_DESCRIPTOR_FAST",
            "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
            "CALL_METHOD_DESCRIPTOR_NOARGS",
            "CALL_METHOD_DESCRIPTOR_O",
        ):
            with self.subTest(name=name):
                rule, construction = self._inputs(name)
                self.assertEqual(
                    compcert_capability(
                        rule, construction_evidence=construction
                    ),
                    "guard-selected-call-payload-periodic-observation",
                )
                self.assertIsNotNone(
                    construction.native_call_observable_ir
                )
                self.assertIsNone(
                    construction.builtin_call_observable_ir
                )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_four_current_routes_close_without_helper_contracts(
        self,
    ) -> None:
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            for name in (
                "CALL_METHOD_DESCRIPTOR_FAST",
                "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
                "CALL_METHOD_DESCRIPTOR_NOARGS",
                "CALL_METHOD_DESCRIPTOR_O",
            ):
                with self.subTest(name=name):
                    rule, construction = self._inputs(name)
                    bundle = build_guard_selected_compcert_evidence(
                        cpython_root=self.cpython,
                        project_root=self.project,
                        rule=rule,
                        installation_report=self.installations,
                        output_dir=output,
                        toolchain=toolchain,
                        construction_evidence=construction,
                    )
                    evidence = bundle.evidence
                    validate_guard_selected_call_periodic_clight_evidence(
                        evidence
                    )
                    validate_guard_selected_call_periodic_macro_binding(
                        rule, evidence
                    )
                    self.assertEqual(
                        evidence.operation,
                        "exact-method-descriptor-direct-call-with-"
                        "periodic-effects",
                    )
                    self.assertEqual(
                        evidence.native_payload_discharged_obligation,
                        "same-native-method-descriptor-call-payload",
                    )
                    self.assertEqual(
                        evidence.frontier_contracts,
                        (
                            "generic-method-descriptor-validation-"
                            "observation",
                            "generic-recursion-entry-and-restore-"
                            "observation",
                            "generic-function-result-validation-"
                            "observation",
                        ),
                    )
                    plan = build_proof_plan(
                        rule,
                        construction_evidence=construction,
                        source_root=self.cpython,
                        compcert_evidence=evidence,
                        installation_report=self.installations,
                        helper_contracts=(),
                    )
                    self.assertIs(
                        plan.trust_status, TrustStatus.SOURCE_DERIVED
                    )
                    self.assertEqual(len(plan.contracts), 6)
                    self.assertFalse(any(
                        item.source_contract.startswith("trusted")
                        for item in plan.contracts
                    ))
                    self.assertEqual(
                        {
                            item.semantic_boundary
                            for item in plan.contracts
                        },
                        {
                            "compcert-call-native-payload-observation",
                            "compcert-call-common-periodic-observation",
                            "source-assembled-specialized-transition",
                            "source-effect-generic-method-descriptor-"
                            "validation-observation",
                            "source-effect-generic-recursion-observation",
                            "source-effect-generic-result-validation-"
                            "observation",
                        },
                    )
                    contracts_by_boundary = {
                        item.semantic_boundary: item
                        for item in plan.contracts
                    }
                    self.assertEqual(
                        contracts_by_boundary[
                            "compcert-call-native-payload-observation"
                        ].contract_id,
                        "cpython.compcert.call-native-payload."
                        "exact-method-descriptor."
                        "guard-selected-observation.v1",
                    )
                    self.assertEqual(
                        contracts_by_boundary[
                            "compcert-call-common-periodic-observation"
                        ].contract_id,
                        "cpython.compcert.call-periodic."
                        "exact-method-descriptor."
                        "guard-selected-observation.v1",
                    )
                    generated = instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=construction,
                        compcert_evidence=evidence,
                        helper_contracts=(),
                        generic_path_ir=bundle.generic_path,
                    )
                    self.assertIn(
                        "generic_method_descriptor_call "
                        "(extracted_state input)",
                        generated,
                    )
                    self.assertNotIn(
                        "then extracted_specialized input", generated
                    )
                    self.assertIn(
                        "method_descriptor_refinement_with_periodic_receipt",
                        generated,
                    )
                    self.assertIn(
                        "source_method_descriptor_observable_boundary",
                        generated,
                    )
                    self.assertNotIn(
                        "method_descriptor_direct_contract", generated
                    )
                    artifact = compile_compcert_specialization_artifact(
                        project_root=self.project,
                        output_dir=output,
                        rule=rule,
                        generated_source=generated,
                        toolchain=toolchain,
                    )
                    self.assertTrue(artifact.kernel_path.is_file())
                    self.assertTrue(
                        set(artifact.rocq_axioms)
                        <= ALLOWED_FINAL_SPECIALIZATION_AXIOMS
                    )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_heldout_314_consuming_route_uses_same_builder(self) -> None:
        cpython = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not cpython.is_dir():
            self.skipTest("held-out CPython 3.14 checkout is unavailable")
        session = analyze_cpython(cpython)
        installations = build_installation_report(cpython)
        report = build_method_descriptor_call_construction_report(cpython)
        rule = extract_from_session(
            session, "CALL_METHOD_DESCRIPTOR_FAST"
        )
        construction = call_method_descriptor_construction_evidence(
            rule, report
        )
        self.assertEqual(
            construction.variant_id, "descriptor-fastcall-consuming"
        )
        observable = construction.native_call_observable_ir
        self.assertIsNotNone(observable)
        assert observable is not None
        self.assertEqual(
            observable.fast_guard_layout_kind, "inline-action-prefix"
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=cpython,
                project_root=self.project,
                rule=rule,
                installation_report=installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=construction,
            )
            evidence = bundle.evidence
            validate_guard_selected_call_periodic_clight_evidence(evidence)
            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=cpython,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            self.assertIs(plan.trust_status, TrustStatus.SOURCE_DERIVED)
            generated = instantiate_rocq(
                rule,
                installation_report=installations,
                construction_evidence=construction,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(
                "method_descriptor_refinement_with_periodic_receipt",
                generated,
            )
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.kernel_path.is_file())
            self.assertTrue(
                set(artifact.rocq_axioms)
                <= ALLOWED_FINAL_SPECIALIZATION_AXIOMS
            )


class GuardSelectedFrameTransferClightIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project = Path(__file__).resolve().parents[3]
        cls.cpython = cls.project.parent / "cpython-3.15.0b4"
        if not cls.cpython.is_dir():
            raise unittest.SkipTest(
                "CPython 3.16 checkout is unavailable"
            )

    def _repaired_inputs(self, output: Path):
        diagnosis, preflight = (
            preflight_frame_transfer_recursion_guard_insertion(
                self.cpython,
                opcode="SEND_GEN",
                require_clean_source=False,
            )
        )
        self.assertEqual(diagnosis["status"], "missing-source-guard")
        source_path = (
            output
            / "source-after"
            / preflight.manifest["source_after_sha256"]
            / preflight.manifest["source_file"]
        )
        source_path.parent.mkdir(parents=True)
        source_path.write_text(preflight.changed_source)
        self.assertEqual(
            sha256(source_path.read_bytes()).hexdigest(),
            preflight.manifest["source_after_sha256"],
        )
        source_overrides = {"Python/bytecodes.c": source_path}
        installations = build_installation_report(
            self.cpython, bytecodes_source=source_path
        )
        construction = send_construction_evidence(
            preflight.patched_rule,
            build_send_construction_report(
                self.cpython,
                bytecodes_source=source_path,
                selected_targets=(preflight.patched_rule.name,),
            ),
        )
        return (
            preflight,
            source_overrides,
            installations,
            construction,
        )

    def _generic_effect_slice_receipt(self, source: str):
        lines = source.splitlines(keepends=True)
        owner = next(
            index for index, line in enumerate(lines)
            if "op(_SEND," in line
        )
        start = next(
            index for index in range(owner, len(lines))
            if "PyStackRef_AsPyObjectBorrow(receiver)" in lines[index]
        )
        end = next(
            index for index in range(start, len(lines))
            if "DISPATCH_INLINED(gen_frame)" in lines[index]
        )
        with tempfile.TemporaryDirectory() as temporary:
            source_path = Path(temporary) / "Python/bytecodes.c"
            source_path.parent.mkdir(parents=True)
            source_path.write_text(source)
            return (
                compcert_bridge
                ._send_generic_frame_observable_effect_slice_receipt(
                    self.cpython,
                    source_file="Python/bytecodes.c",
                    start_line=start + 1,
                    end_line=end + 1,
                    source_overrides={
                        "Python/bytecodes.c": source_path
                    },
                )
            )

    def test_send_gen_selects_frame_transfer_capability(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            (
                preflight,
                _source_overrides,
                _installations,
                construction,
            ) = self._repaired_inputs(Path(temporary))
            self.assertEqual(
                compcert_capability(
                    preflight.patched_rule,
                    construction_evidence=construction,
                ),
                "guard-selected-frame-transfer-observation",
            )
            source = construction.guard_directed_source
            self.assertIsNotNone(source)
            assert source is not None
            self.assertEqual(len(source.generic_bindings), 1)
            selected = source.generic_bindings[0]
            self.assertEqual(
                selected.capability,
                "send-generic-selected-branch:generator-frame-entry",
            )
            self.assertEqual(len(selected.selected_source_spans), 1)
            self.assertEqual(
                selected.selected_source_spans[0].source_file,
                "Python/bytecodes.c",
            )
            self.assertEqual(len(selected.selected_effects), 31)
            self.assertEqual(len(source.frontier_contracts), 3)

    def test_send_frame_effect_receipt_is_stack_spelling_independent(
        self,
    ) -> None:
        _diagnosis, preflight = (
            preflight_frame_transfer_recursion_guard_insertion(
                self.cpython,
                opcode="SEND_GEN",
                require_clean_source=False,
            )
        )
        alternate = preflight.changed_source.replace(
            "            SAVE_STACK();",
            "            SYNC_SP();",
            1,
        ).replace(
            "            RELOAD_STACK();",
            "            SYNC_SP();",
            1,
        )
        self.assertNotEqual(alternate, preflight.changed_source)
        with tempfile.TemporaryDirectory() as temporary:
            source_path = Path(temporary) / "Python/bytecodes.c"
            source_path.parent.mkdir(parents=True)
            source_path.write_text(alternate)
            rule = extract_from_session(
                analyze_cpython_source_file(self.cpython, source_path),
                "SEND_GEN",
            )
            _profile, bindings, _atoms = (
                compcert_bridge._send_fast_frame_observable_effect_receipt(
                    self.cpython,
                    rule,
                    source_overrides={"Python/bytecodes.c": source_path},
                )
            )
        roles = tuple(item[0] for item in bindings)
        self.assertEqual(roles[:7], (
            "stack-value-publication",
            "previous-exception-link",
            "current-exception-link",
            "return-offset-publication",
            "caller-frame-link",
            "current-frame-publication",
            "recursion-counter-decrement",
        ))
        self.assertTrue(all(
            role == "post-entry-stack-ip-transition"
            for role in roles[7:]
        ))

    def test_send_frame_effect_receipt_rejects_exception_link_deletion(
        self,
    ) -> None:
        _diagnosis, preflight = (
            preflight_frame_transfer_recursion_guard_insertion(
                self.cpython,
                opcode="SEND_GEN",
                require_clean_source=False,
            )
        )
        mutated = preflight.changed_source.replace(
            "            tstate->exc_info = &gen->gi_exc_state;\n",
            "",
        )
        self.assertNotEqual(mutated, preflight.changed_source)
        with tempfile.TemporaryDirectory() as temporary:
            source_path = Path(temporary) / "Python/bytecodes.c"
            source_path.parent.mkdir(parents=True)
            source_path.write_text(mutated)
            rule = extract_from_session(
                analyze_cpython_source_file(self.cpython, source_path),
                "SEND_GEN",
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "exception linkage"
            ):
                compcert_bridge._send_fast_frame_observable_effect_receipt(
                    self.cpython,
                    rule,
                    source_overrides={"Python/bytecodes.c": source_path},
                )

    def test_send_generic_effect_receipt_is_stack_spelling_independent(
        self,
    ) -> None:
        _diagnosis, preflight = (
            preflight_frame_transfer_recursion_guard_insertion(
                self.cpython,
                opcode="SEND_GEN",
                require_clean_source=False,
            )
        )
        lines = preflight.changed_source.splitlines(keepends=True)
        owner = next(
            index for index, line in enumerate(lines)
            if "op(_SEND," in line
        )
        sync = next(
            index for index in range(owner, len(lines))
            if "SYNC_SP();" in lines[index]
        )
        self.assertLess(
            sync,
            next(
                index for index in range(sync, len(lines))
                if "DISPATCH_INLINED(gen_frame)" in lines[index]
            ),
        )
        lines[sync] = lines[sync].replace("SYNC_SP", "SAVE_STACK")
        _profile, bindings, _atoms, projection = (
            self._generic_effect_slice_receipt("".join(lines))
        )
        self.assertEqual(tuple(item[0] for item in bindings), (
            "generic-stack-value-publication",
            "generic-stackref-heap-safety",
            "generic-pre-dispatch-stack-sync",
            "generic-previous-exception-link",
            "generic-current-exception-link",
            "generic-return-offset-publication",
            "generic-caller-frame-link",
            "generic-checked-frame-dispatch",
        ))
        self.assertEqual(projection[0], (0, "write"))
        self.assertEqual(projection[-1][1], "call")

    def test_send_generic_effect_receipt_rejects_exception_link_deletion(
        self,
    ) -> None:
        _diagnosis, preflight = (
            preflight_frame_transfer_recursion_guard_insertion(
                self.cpython,
                opcode="SEND_GEN",
                require_clean_source=False,
            )
        )
        lines = preflight.changed_source.splitlines(keepends=True)
        owner = next(
            index for index, line in enumerate(lines)
            if "op(_SEND," in line
        )
        link = next(
            index for index in range(owner, len(lines))
            if "tstate->exc_info = &gen->gi_exc_state;" in lines[index]
        )
        lines[link] = "\n"
        with self.assertRaisesRegex(
            CompCertBridgeError, "exception linkage"
        ):
            self._generic_effect_slice_receipt("".join(lines))

    def test_send_generic_effect_receipt_ignores_unselected_branch(
        self,
    ) -> None:
        _diagnosis, preflight = (
            preflight_frame_transfer_recursion_guard_insertion(
                self.cpython,
                opcode="SEND_GEN",
                require_clean_source=False,
            )
        )
        baseline = self._generic_effect_slice_receipt(
            preflight.changed_source
        )
        mutated = preflight.changed_source.replace(
            "_PyForIter_VirtualIteratorNext(tstate",
            "_PyForIter_VirtualIteratorNext_MUTATED(tstate",
            1,
        )
        self.assertNotEqual(mutated, preflight.changed_source)
        changed = self._generic_effect_slice_receipt(mutated)
        self.assertEqual(changed, baseline)

    def test_send_gen_targeted_construction_ignores_unselected_branch(
        self,
    ) -> None:
        _diagnosis, preflight = (
            preflight_frame_transfer_recursion_guard_insertion(
                self.cpython,
                opcode="SEND_GEN",
                require_clean_source=False,
            )
        )
        mutated = preflight.changed_source.replace(
            "_PyForIter_VirtualIteratorNext(tstate",
            "_PyForIter_VirtualIteratorNext_MUTATED(tstate",
            1,
        )
        self.assertNotEqual(mutated, preflight.changed_source)
        with tempfile.TemporaryDirectory() as temporary:
            source_path = Path(temporary) / "Python/bytecodes.c"
            source_path.parent.mkdir(parents=True)
            source_path.write_text(mutated)
            rule = extract_from_session(
                analyze_cpython_source_file(self.cpython, source_path),
                "SEND_GEN",
            )
            report = build_send_construction_report(
                self.cpython,
                bytecodes_source=source_path,
                selected_targets=(rule.name,),
            )
            construction = send_construction_evidence(rule, report)
        self.assertEqual(len(report.installation_paths), 1)
        source = construction.guard_directed_source
        self.assertIsNotNone(source)
        assert source is not None
        self.assertEqual(
            tuple(
                binding.capability
                for binding in source.generic_bindings
            ),
            (
                "send-generic-selected-branch:generator-frame-entry",
            ),
        )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_send_gen_closes_frame_transfer_without_macro_contract(
        self,
    ) -> None:
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            repaired = prove_frame_transfer_recursion_guard_repair(
                self.cpython,
                opcode="SEND_GEN",
                project_root=self.project,
                output_dir=output,
                toolchain=toolchain,
                require_clean_source=False,
            )
            preflight = repaired.preflight
            rule = preflight.patched_rule
            bundle = repaired.rule_evidence
            evidence = bundle.evidence
            validate_guard_selected_frame_transfer_clight_evidence(evidence)
            validate_guard_selected_frame_transfer_macro_binding(
                rule, evidence
            )
            self.assertEqual(
                evidence.status,
                "guard-selected-frame-transfer-clight-kernel-checked",
            )
            self.assertEqual(evidence.variant_id, "generator-frame-entry")
            self.assertEqual(len(evidence.frontier_contracts), 2)

            plan = repaired.proof_plan
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(plan.trust_status, TrustStatus.CONTRACTS_USED)
            self.assertEqual(len(plan.contracts), 3)
            self.assertTrue(any(
                contract.source_contract
                == "compcert-guard-selected-frame-transfer:"
                + evidence.evidence_id
                for contract in plan.contracts
            ))
            self.assertFalse(any(
                contract.source_contract == "trusted:macro:SEND_GEN"
                for contract in plan.contracts
            ))

            artifact = repaired.specialization_artifact
            generated = artifact.source_path.read_text()
            self.assertIn(evidence.rocq_relational_theorem, generated)
            self.assertIn("extracted_source_recursion_step", generated)
            self.assertIn(
                "assemble_selected_stage_obligations", generated
            )
            self.assertNotIn("source_generic_step_sound", generated)
            self.assertTrue(artifact.kernel_path.is_file())
            self.assertTrue(set(artifact.rocq_axioms) <= {
                "ClassicalDedekindReals.sig_not_dec",
                "ClassicalDedekindReals.sig_forall_dec",
                "inline_assembly_sem",
                "Events.inline_assembly_sem",
                "FunctionalExtensionality.functional_extensionality_dep",
                "external_functions_sem",
                "Events.external_functions_sem",
                "Classical_Prop.classic",
            })
            repair_receipt = repaired.receipt
            validate_frame_transfer_compcert_repair(repair_receipt)
            self.assertEqual(repair_receipt["opcode"], "SEND_GEN")
            self.assertEqual(repair_receipt["rule_family"], "SEND")
            self.assertEqual(
                repair_receipt["evidence_kind"],
                "guard-selected-frame-transfer",
            )
            self.assertEqual(
                repair_receipt["helper_semantic_contracts"], 0
            )
            self.assertEqual(
                repair_receipt["compcert"]
                ["generic_observable_effect_profile_sha256"],
                evidence.generic_observable_effect_profile_sha256,
            )
            self.assertEqual(
                repair_receipt["compcert"]
                ["generic_observable_effect_source_bindings"],
                [
                    list(binding)
                    for binding in (
                        evidence
                        .generic_observable_effect_source_bindings
                    )
                ],
            )
            self.assertEqual(
                repair_receipt["remaining_state_invariants"],
                list(evidence.frontier_contracts),
            )
            tampered_receipt = json.loads(json.dumps(repair_receipt))
            tampered_receipt["compcert"][
                "generic_observable_effect_profile_sha256"
            ] = "0" * 64
            identity_payload = dict(tampered_receipt)
            identity_payload.pop("materialization_id")
            tampered_receipt["materialization_id"] = sha256(
                json.dumps(
                    identity_payload,
                    sort_keys=True,
                    separators=(",", ":"),
                ).encode()
            ).hexdigest()
            with self.assertRaisesRegex(
                GuardRepairMaterializationError,
                "overstates its semantic closure",
            ):
                validate_frame_transfer_compcert_repair(
                    tampered_receipt
                )
class GuardSelectedIteratorClightIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project = Path(__file__).resolve().parents[3]
        cls.cpython = cls.project.parent / "cpython-3.15.0b4"
        if not cls.cpython.is_dir():
            raise unittest.SkipTest("clean CPython 3.16 checkout is unavailable")
        cls.session = analyze_cpython(cls.cpython)
        cls.installations = build_installation_report(cls.cpython)
        cls.construction_report = build_get_iter_construction_report(
            cls.cpython
        )

    def _inputs(self, name: str = "GET_ITER_SELF"):
        rule = extract_from_session(self.session, name)
        construction = get_iter_construction_evidence(
            rule, self.construction_report
        )
        return rule, construction

    def _for_iter_inputs(self, name: str):
        report = getattr(type(self), "for_iter_construction", None)
        if report is None:
            report = build_for_iter_construction_report(self.cpython)
            type(self).for_iter_construction = report
        rule = extract_from_session(self.session, name)
        return rule, for_iter_construction_evidence(rule, report)

    def test_self_route_selects_typed_compcert_capability(self) -> None:
        rule, construction = self._inputs()
        self.assertEqual(
            compcert_capability(
                rule, construction_evidence=construction
            ),
            "guard-selected-iterator-observation",
        )
        virtual = extract_from_session(self.session, "GET_ITER_VIRTUAL")
        virtual_construction = get_iter_construction_evidence(
            virtual, self.construction_report
        )
        self.assertEqual(
            compcert_capability(
                virtual, construction_evidence=virtual_construction
            ),
            "guard-selected-iterator-observation",
        )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_selected_self_route_closes_without_macro_contract(self) -> None:
        rule, construction = self._inputs()
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                installation_report=self.installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=construction,
            )
            evidence = bundle.evidence
            validate_guard_selected_iterator_clight_evidence(evidence)
            validate_guard_selected_iterator_macro_binding(rule, evidence)
            self.assertEqual(
                evidence.status,
                "guard-selected-iterator-distinct-clight-kernel-checked",
            )
            self.assertEqual(
                evidence.source_projection_kind,
                "installer-virtual-false+runtime-self-true+"
                "unchanged-iterable+null-marker+no-error",
            )
            self.assertTrue(set(evidence.rocq_axioms) <= {
                "ClassicalDedekindReals.sig_not_dec",
                "ClassicalDedekindReals.sig_forall_dec",
                "inline_assembly_sem",
                "Events.inline_assembly_sem",
                "FunctionalExtensionality.functional_extensionality_dep",
                "external_functions_sem",
                "Events.external_functions_sem",
                "Classical_Prop.classic",
            })

            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(
                plan.trust_status,
                TrustStatus.CONTRACTS_USED,
                msg=plan.diagnostics,
            )
            self.assertTrue(any(
                contract.source_contract
                == "compcert-guard-selected-iterator:" + evidence.evidence_id
                for contract in plan.contracts
            ))
            self.assertFalse(any(
                contract.source_contract == "trusted:macro:GET_ITER_SELF"
                for contract in plan.contracts
            ))

            generated = instantiate_rocq(
                rule,
                installation_report=self.installations,
                construction_evidence=construction,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(evidence.rocq_relational_theorem, generated)
            self.assertIn("Definition extracted_distinct_source_bodies", generated)
            self.assertNotIn("source_generic_branch_order_sound", generated)
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.kernel_path.is_file())

            self.assertTrue(set(artifact.rocq_axioms) <= {
                "ClassicalDedekindReals.sig_not_dec",
                "ClassicalDedekindReals.sig_forall_dec",
                "inline_assembly_sem",
                "Events.inline_assembly_sem",
                "FunctionalExtensionality.functional_extensionality_dep",
                "external_functions_sem",
                "Events.external_functions_sem",
                "Classical_Prop.classic",
            })

            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_guard_selected_iterator_clight_evidence(
                    replace(evidence, source_projection_kind="unchecked")
                )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_selected_virtual_route_closes_without_macro_contract(self) -> None:
        rule, construction = self._inputs("GET_ITER_VIRTUAL")
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                installation_report=self.installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=construction,
            )
            evidence = bundle.evidence
            validate_guard_selected_iterator_clight_evidence(evidence)
            validate_guard_selected_iterator_macro_binding(rule, evidence)
            self.assertEqual(
                evidence.selected_marker_kind, "tagged-zero-marker"
            )
            self.assertEqual(
                evidence.branch_residualization_kind, "virtual-true-first"
            )
            self.assertEqual(evidence.frontier_contracts, ())
            drifted = replace(
                evidence,
                runtime_guard_conditions=(
                    "tp -> tp_iter != PyObject_SelfIter",
                    "tp -> _tp_iteritem != NULL",
                ),
            )
            drifted = replace(
                drifted, evidence_id=drifted.expected_evidence_id()
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_guard_selected_iterator_clight_evidence(drifted)
            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(plan.trust_status, TrustStatus.SOURCE_DERIVED)
            self.assertTrue(any(
                contract.source_contract
                == "compcert-guard-selected-iterator:" + evidence.evidence_id
                for contract in plan.contracts
            ))
            self.assertTrue(all(
                contract.source_contract.startswith("compcert-")
                for contract in plan.contracts
            ))
            generated = instantiate_rocq(
                rule,
                installation_report=self.installations,
                construction_evidence=construction,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(evidence.rocq_relational_theorem, generated)
            self.assertNotIn("source_generic_branch_order_sound", generated)
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.kernel_path.is_file())

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_repaired_self_route_is_source_derived_with_zero_frontier(self) -> None:
        preflight = preflight_inline_exit_guard_insertion(
            self.cpython,
            opcode="GET_ITER_SELF",
            anchor_condition="tp -> tp_iter != PyObject_SelfIter",
            added_condition="tp -> _tp_iteritem != NULL",
        )
        rule = preflight.patched_rule
        construction = get_iter_construction_evidence(
            rule, self.construction_report
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                installation_report=self.installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=construction,
            )
            evidence = bundle.evidence
            self.assertEqual(
                evidence.runtime_guard_conditions,
                (
                    "tp -> _tp_iteritem != NULL",
                    "tp -> tp_iter != PyObject_SelfIter",
                ),
            )
            self.assertEqual(evidence.frontier_contracts, ())
            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(plan.trust_status, TrustStatus.SOURCE_DERIVED)
            self.assertEqual(len(plan.contracts), 1)
            generated = instantiate_rocq(
                rule,
                installation_report=self.installations,
                construction_evidence=construction,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            logical_source = (
                self.project / "sequential/cpython_get_iter/GetIter.v"
            )
            logical_kernel = logical_source.with_suffix(".vo")
            if logical_kernel.is_file():
                manifest = certify_inline_exit_guard_repair(
                    preflight,
                    compcert_evidence=evidence,
                    specialization_artifact=artifact,
                    logical_proof_source=logical_source,
                    logical_kernel_artifact=logical_kernel,
                    logical_theorem="self_precedence_guard_refinement",
                )
                self.assertEqual(
                    manifest["status"], "kernel-checked-source-derived"
                )
                self.assertEqual(manifest["human_semantic_contracts"], 0)

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_selected_list_for_iter_uses_configured_provider(self) -> None:
        rule, construction = self._for_iter_inputs("FOR_ITER_LIST")
        self.assertEqual(
            compcert_capability(
                rule, construction_evidence=construction
            ),
            "guard-selected-iterator-observation",
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                installation_report=self.installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=construction,
            )
            evidence = bundle.evidence
            self.assertEqual(
                evidence.source_projection_kind,
                "runtime-exact-list+configured-gil+"
                "installer-tagged-marker+list-slot+yield-or-exhaustion",
            )
            self.assertEqual(len(evidence.frontier_contracts), 1)
            roles = tuple(
                role
                for role, *_rest
                in evidence.generic_route_source_bindings
            )
            self.assertEqual(
                roles.count("generic-transition-provider"), 3
            )
            self.assertTrue({
                "configured-build",
                "configured-source-unit",
                "configured-provider-projection",
            } <= set(roles))
            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(
                plan.trust_status,
                TrustStatus.CONTRACTS_USED,
                msg=plan.diagnostics,
            )
            self.assertEqual(len(plan.contracts), 2)
            self.assertFalse(any(
                contract.source_contract == "trusted:macro:FOR_ITER_LIST"
                or "frontier.2" in contract.source_contract
                for contract in plan.contracts
            ))
            generated = instantiate_rocq(
                rule,
                installation_report=self.installations,
                construction_evidence=construction,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(evidence.rocq_relational_theorem, generated)
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.kernel_path.is_file())

            missing_configuration = replace(
                evidence,
                generic_route_source_bindings=tuple(
                    route
                    for route in evidence.generic_route_source_bindings
                    if route[0] != "configured-provider-projection"
                ),
            )
            missing_configuration = replace(
                missing_configuration,
                evidence_id=missing_configuration.expected_evidence_id(),
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_guard_selected_iterator_clight_evidence(
                    missing_configuration
                )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_selected_tuple_for_iter_replaces_macro_and_step_contracts(
        self,
    ) -> None:
        rule, construction = self._for_iter_inputs("FOR_ITER_TUPLE")
        self.assertEqual(
            compcert_capability(
                rule, construction_evidence=construction
            ),
            "guard-selected-iterator-observation",
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                installation_report=self.installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=construction,
            )
            evidence = bundle.evidence
            self.assertEqual(
                evidence.source_projection_kind,
                "runtime-exact-tuple+installer-tagged-marker+tuple-slot+"
                "yield-or-exhaustion",
            )
            self.assertEqual(len(evidence.frontier_contracts), 1)
            self.assertEqual(
                sum(
                    role == "generic-transition-provider"
                    for role, *_rest
                    in evidence.generic_route_source_bindings
                ),
                2,
            )
            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(plan.trust_status, TrustStatus.CONTRACTS_USED)
            self.assertEqual(len(plan.contracts), 2)
            self.assertTrue(any(
                contract.source_contract
                == "compcert-guard-selected-iterator:"
                + evidence.evidence_id
                for contract in plan.contracts
            ))
            self.assertFalse(any(
                contract.source_contract == "trusted:macro:FOR_ITER_TUPLE"
                or "frontier.2" in contract.source_contract
                for contract in plan.contracts
            ))
            generated = instantiate_rocq(
                rule,
                installation_report=self.installations,
                construction_evidence=construction,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(evidence.rocq_relational_theorem, generated)
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.kernel_path.is_file())

            drifted_routes = tuple(
                route
                for route in evidence.generic_route_source_bindings
                if route[0] != "generic-transition-provider"
            )
            drifted = replace(
                evidence,
                generic_route_source_bindings=drifted_routes,
            )
            drifted = replace(
                drifted, evidence_id=drifted.expected_evidence_id()
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_guard_selected_iterator_clight_evidence(drifted)

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_selected_range_for_iter_follows_tp_iternext_and_box_error(
        self,
    ) -> None:
        rule, construction = self._for_iter_inputs("FOR_ITER_RANGE")
        self.assertEqual(
            compcert_capability(
                rule, construction_evidence=construction
            ),
            "guard-selected-iterator-observation",
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                installation_report=self.installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=construction,
            )
            evidence = bundle.evidence
            self.assertEqual(
                evidence.source_projection_kind,
                "runtime-exact-range+configured-gil+null-marker+"
                "tp-iternext+state-boxing+yield-exhaust-error",
            )
            self.assertEqual(len(evidence.frontier_contracts), 1)
            roles = tuple(
                role
                for role, *_rest
                in evidence.generic_route_source_bindings
            )
            self.assertEqual(
                roles.count("generic-transition-provider"), 2
            )
            self.assertEqual(
                roles.count("boxing-null-error-source"), 9
            )
            self.assertTrue({
                "configured-build",
                "configured-source-unit",
                "configured-provider-projection",
            } <= set(roles))
            self.assertTrue({
                "range-state-transition",
                "integer-boxing-null-error-coherence",
            } <= set(evidence.semantic_atoms))

            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(
                plan.trust_status,
                TrustStatus.CONTRACTS_USED,
                msg=plan.diagnostics,
            )
            self.assertEqual(len(plan.contracts), 2)
            self.assertFalse(any(
                contract.source_contract == "trusted:macro:FOR_ITER_RANGE"
                or "frontier.2" in contract.source_contract
                or "frontier.3" in contract.source_contract
                for contract in plan.contracts
            ))

            generated = instantiate_rocq(
                rule,
                installation_report=self.installations,
                construction_evidence=construction,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(evidence.rocq_relational_theorem, generated)
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.kernel_path.is_file())

            missing_boxing_control = replace(
                evidence,
                generic_route_source_bindings=tuple(
                    route
                    for route in evidence.generic_route_source_bindings
                    if not (
                        route[0] == "boxing-null-error-source"
                        and route[1] == "_PyErr_SetRaisedException"
                    )
                ),
            )
            missing_boxing_control = replace(
                missing_boxing_control,
                evidence_id=missing_boxing_control.expected_evidence_id(),
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_guard_selected_iterator_clight_evidence(
                    missing_boxing_control
                )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_generator_for_iter_fails_closed_without_recursion_guard(
        self,
    ) -> None:
        rule, construction = self._for_iter_inputs("FOR_ITER_GEN")
        self.assertEqual(
            compcert_capability(
                rule, construction_evidence=construction
            ),
            "guard-selected-iterator-observation",
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            with self.assertRaisesRegex(
                CompCertEvidenceFactoryError,
                "lacks the source-derived recursion guard "
                "_CHECK_RECURSION_REMAINING before its first stateful "
                "frame action",
            ):
                build_guard_selected_compcert_evidence(
                    cpython_root=self.cpython,
                    project_root=self.project,
                    rule=rule,
                    installation_report=self.installations,
                    output_dir=output,
                    toolchain=toolchain,
                    construction_evidence=construction,
                )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_repaired_generator_for_iter_closes_frame_resumption(
        self,
    ) -> None:
        diagnosis, preflight = (
            preflight_frame_transfer_recursion_guard_insertion(
                self.cpython,
                opcode="FOR_ITER_GEN",
                # This checkout also contains the user's unrelated CALL
                # repair.  The complete before/after file contents are still
                # hashed, and all proof inputs below use the immutable
                # after-image rather than the working tree.
                require_clean_source=False,
            )
        )
        self.assertEqual(diagnosis["status"], "missing-source-guard")
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            source_path = (
                output
                / "source-after"
                / preflight.manifest["source_after_sha256"]
                / preflight.manifest["source_file"]
            )
            source_path.parent.mkdir(parents=True)
            source_path.write_text(preflight.changed_source)
            self.assertEqual(
                sha256(source_path.read_bytes()).hexdigest(),
                preflight.manifest["source_after_sha256"],
            )
            source_overrides = {"Python/bytecodes.c": source_path}
            installations = build_installation_report(
                self.cpython, bytecodes_source=source_path
            )
            construction_report = build_for_iter_construction_report(
                self.cpython, bytecodes_source=source_path
            )
            rule = preflight.patched_rule
            construction = for_iter_construction_evidence(
                rule, construction_report
            )
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                installation_report=installations,
                output_dir=output / "compcert",
                toolchain=toolchain,
                construction_evidence=construction,
                source_overrides=source_overrides,
            )
            evidence = bundle.evidence
            validate_guard_selected_iterator_clight_evidence(evidence)
            validate_guard_selected_iterator_macro_binding(rule, evidence)
            self.assertIn(
                "tstate -> py_recursion_remaining <= 1",
                evidence.runtime_guard_conditions,
            )
            self.assertIn(
                "generator-recursion-balance", evidence.semantic_atoms
            )
            self.assertEqual(len(evidence.frontier_contracts), 1)
            self.assertEqual(
                evidence.frontier_contracts[0],
                "the FOR_ITER input state originates from the selected "
                "iterator producer and current type slots preserve that "
                "protocol",
            )

            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(plan.trust_status, TrustStatus.CONTRACTS_USED)
            self.assertEqual(len(plan.contracts), 2)
            self.assertFalse(any(
                contract.source_contract == "trusted:macro:FOR_ITER_GEN"
                for contract in plan.contracts
            ))
            self.assertTrue(any(
                contract.source_contract
                == "compcert-guard-selected-iterator:"
                + evidence.evidence_id
                for contract in plan.contracts
            ))

            generated = instantiate_rocq(
                rule,
                installation_report=installations,
                construction_evidence=construction,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(evidence.rocq_relational_theorem, generated)
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output / "compcert",
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.kernel_path.is_file())
            self.assertTrue(set(artifact.rocq_axioms) <= {
                "ClassicalDedekindReals.sig_not_dec",
                "ClassicalDedekindReals.sig_forall_dec",
                "inline_assembly_sem",
                "Events.inline_assembly_sem",
                "FunctionalExtensionality.functional_extensionality_dep",
                "external_functions_sem",
                "Events.external_functions_sem",
                "Classical_Prop.classic",
            })
            repair_receipt = certify_frame_transfer_compcert_repair(
                preflight,
                compcert_evidence=evidence,
                specialization_artifact=artifact,
            )
            validate_frame_transfer_compcert_repair(repair_receipt)
            self.assertEqual(
                repair_receipt["status"],
                "kernel-checked-observable-repair",
            )
            self.assertEqual(
                repair_receipt["source"]["after_sha256"],
                preflight.manifest["source_after_sha256"],
            )
            self.assertEqual(
                repair_receipt["helper_semantic_contracts"], 0
            )
            self.assertEqual(
                repair_receipt["remaining_state_invariants"],
                list(evidence.frontier_contracts),
            )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_selected_virtual_for_iter_uses_shared_opaque_slot(self) -> None:
        rule, construction = self._for_iter_inputs("FOR_ITER_VIRTUAL")
        self.assertEqual(
            compcert_capability(
                rule, construction_evidence=construction
            ),
            "guard-selected-iterator-observation",
        )
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                installation_report=self.installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=construction,
            )
            evidence = bundle.evidence
            self.assertEqual(
                evidence.source_projection_kind,
                "runtime-tagged-marker+shared-dynamic-iteritem+"
                "yield-or-exhaustion-or-error",
            )
            self.assertEqual(len(evidence.frontier_contracts), 1)
            self.assertFalse(any(
                role == "generic-transition-provider"
                for role, *_rest in evidence.generic_route_source_bindings
            ))
            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(plan.trust_status, TrustStatus.CONTRACTS_USED)
            self.assertEqual(len(plan.contracts), 2)
            self.assertFalse(any(
                contract.source_contract
                == "trusted:uop:_FOR_ITER_VIRTUAL"
                for contract in plan.contracts
            ))
            generated = instantiate_rocq(
                rule,
                installation_report=self.installations,
                construction_evidence=construction,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(evidence.rocq_relational_theorem, generated)
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.kernel_path.is_file())

            missing_relation = replace(
                evidence,
                generic_route_source_bindings=tuple(
                    route
                    for route in evidence.generic_route_source_bindings
                    if route[0] != "generic-specialized-relation"
                ),
            )
            missing_relation = replace(
                missing_relation,
                evidence_id=missing_relation.expected_evidence_id(),
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_guard_selected_iterator_clight_evidence(
                    missing_relation
                )

            drifted_guard = replace(
                evidence,
                runtime_guard_conditions=(
                    "PyStackRef_IsTaggedInt ( null_or_index )",
                ),
            )
            drifted_guard = replace(
                drifted_guard,
                evidence_id=drifted_guard.expected_evidence_id(),
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "invalid or overstated"
            ):
                validate_guard_selected_iterator_clight_evidence(
                    drifted_guard
                )


if __name__ == "__main__":
    unittest.main()
