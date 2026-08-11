"""Source-bound trusted contracts for CPython guard-domain equivalence.

These contracts justify an *empty* exact-type-to-subclass mutation domain.
They are intentionally keyed by CPython commit as well as by the complete
source-file digest.  A new CPython revision therefore cannot silently inherit
the conclusion merely because a type symbol kept the same name.

The first trusted boundary is the CPython rule that a type without
``Py_TPFLAGS_BASETYPE`` has no proper runtime subtype.  Rocq proves guard
equivalence in the resulting closed value universe; this catalog binds that
universe assumption to the reviewed C declaration.

The second boundary records a slightly subtler empty extension: relaxing
``PyCFunction_CheckExact`` to ``PyCFunction_Check`` while retaining
``METH_O`` admits no new source-reachable callable.  ``PyCFunction_Type`` is
not a base type and its one built-in static subtype, ``PyCMethod_Type``, is
created only for the mutually exclusive
``METH_METHOD | METH_FASTCALL | METH_KEYWORDS`` convention.  This fact is
kept separate from plain type finality so the report does not pretend that
``PyCMethod_Type`` itself is absent.
"""

from __future__ import annotations

from typing import Any


_SHARED_315_FINAL_TYPES: dict[str, dict[str, Any]] = {
    "PyFunction_Type": {
        "contract_id": (
            "cpython.type-finality.PyFunction_Type.d2fa8fb0.v1"
        ),
        "type_symbol": "PyFunction_Type",
        "source_file": "Objects/funcobject.c",
        "source_file_sha256": (
            "d2fa8fb0789bdcf0760788bc58ef73d2"
            "de8af54c844fac8e7e8b3676dc456b37"
        ),
        "declaration_line": 1185,
        "flags_line": 1205,
        "flags_expression": (
            "Py_TPFLAGS_DEFAULT | Py_TPFLAGS_HAVE_GC | "
            "Py_TPFLAGS_HAVE_VECTORCALL | Py_TPFLAGS_METHOD_DESCRIPTOR"
        ),
        "trusted_rule": (
            "absence of Py_TPFLAGS_BASETYPE excludes proper runtime subtypes"
        ),
    },
    "PyGen_Type": {
        "contract_id": "cpython.type-finality.PyGen_Type.98c7ca7b.v1",
        "type_symbol": "PyGen_Type",
        "source_file": "Objects/genobject.c",
        "source_file_sha256": (
            "98c7ca7b9fe4c5a959a54f493f87ff51"
            "a5ce3e14e8960748ca65f7982b841a21"
        ),
        "declaration_line": 1042,
        "flags_line": 1063,
        "flags_expression": "Py_TPFLAGS_DEFAULT | Py_TPFLAGS_HAVE_GC",
        "trusted_rule": (
            "absence of Py_TPFLAGS_BASETYPE excludes proper runtime subtypes"
        ),
    },
    "PyCoro_Type": {
        "contract_id": "cpython.type-finality.PyCoro_Type.98c7ca7b.v1",
        "type_symbol": "PyCoro_Type",
        "source_file": "Objects/genobject.c",
        "source_file_sha256": (
            "98c7ca7b9fe4c5a959a54f493f87ff51"
            "a5ce3e14e8960748ca65f7982b841a21"
        ),
        "declaration_line": 1393,
        "flags_line": 1414,
        "flags_expression": "Py_TPFLAGS_DEFAULT | Py_TPFLAGS_HAVE_GC",
        "trusted_rule": (
            "absence of Py_TPFLAGS_BASETYPE excludes proper runtime subtypes"
        ),
    },
    "_PyAsyncGenASend_Type": {
        "contract_id": (
            "cpython.type-finality._PyAsyncGenASend_Type.98c7ca7b.v1"
        ),
        "type_symbol": "_PyAsyncGenASend_Type",
        "source_file": "Objects/genobject.c",
        "source_file_sha256": (
            "98c7ca7b9fe4c5a959a54f493f87ff51"
            "a5ce3e14e8960748ca65f7982b841a21"
        ),
        "declaration_line": 2116,
        "flags_line": 2137,
        "flags_expression": "Py_TPFLAGS_DEFAULT | Py_TPFLAGS_HAVE_GC",
        "trusted_rule": (
            "absence of Py_TPFLAGS_BASETYPE excludes proper runtime subtypes"
        ),
    },
    "PyRangeIter_Type": {
        "contract_id": "cpython.type-finality.PyRangeIter_Type.3b617974.v1",
        "type_symbol": "PyRangeIter_Type",
        "source_file": "Objects/rangeobject.c",
        "source_file_sha256": (
            "3b617974f7c5d5bc02993a821395dfd37"
            "6e875f801ea836738697ce94079e4e6"
        ),
        "declaration_line": 955,
        "flags_line": 976,
        "flags_expression": "Py_TPFLAGS_DEFAULT",
        "trusted_rule": (
            "absence of Py_TPFLAGS_BASETYPE excludes proper runtime subtypes"
        ),
    },
}


_SUPPORTED_COMMITS = {
    "0a6fa6274a6c0ab38758302e85e1625920dbd2ad": "3.15.0b4",
    "f20b504b17d1b35a1404b80ff3578dc9e4762660": "3.15.0rc1+dev",
    "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d": "3.14-maintenance",
}


_FINALITY_SOURCE_OVERRIDES: dict[tuple[str, str], dict[str, Any]] = {
    (
        "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d",
        "PyGen_Type",
    ): {
        "contract_id": "cpython.type-finality.PyGen_Type.9f130a9c.v1",
        "source_file_sha256": (
            "9f130a9c1fac701a80116f142b5dc72b7"
            "2f004401fe5053a6510e0c768024e0f"
        ),
        "declaration_line": 862,
        "flags_line": 883,
    },
    (
        "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d",
        "PyCoro_Type",
    ): {
        "contract_id": "cpython.type-finality.PyCoro_Type.9f130a9c.v1",
        "source_file_sha256": (
            "9f130a9c1fac701a80116f142b5dc72b7"
            "2f004401fe5053a6510e0c768024e0f"
        ),
        "declaration_line": 1223,
        "flags_line": 1244,
    },
    (
        "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d",
        "_PyAsyncGenASend_Type",
    ): {
        "contract_id": (
            "cpython.type-finality._PyAsyncGenASend_Type.9f130a9c.v1"
        ),
        "source_file_sha256": (
            "9f130a9c1fac701a80116f142b5dc72b7"
            "2f004401fe5053a6510e0c768024e0f"
        ),
        "declaration_line": 1921,
        "flags_line": 1942,
    },
    (
        "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d",
        "PyRangeIter_Type",
    ): {
        "contract_id": (
            "cpython.type-finality.PyRangeIter_Type.01462a44.v1"
        ),
        "source_file_sha256": (
            "01462a44bba17c63bf6ffa41e0196542e"
            "4160a6183f22581c4ce8729b7fbf556"
        ),
        "declaration_line": 917,
        "flags_line": 938,
    },
}


def type_finality_contract(
    *, source_commit: object, type_symbol: str
) -> dict[str, Any] | None:
    """Return a fresh contract payload only for a reviewed source commit."""

    if not isinstance(source_commit, str):
        return None
    source_version = _SUPPORTED_COMMITS.get(source_commit)
    base = _SHARED_315_FINAL_TYPES.get(type_symbol)
    if source_version is None or base is None:
        return None
    source_binding = _FINALITY_SOURCE_OVERRIDES.get(
        (source_commit, type_symbol), {}
    )
    return {
        **base,
        **source_binding,
        "source_commit": source_commit,
        "source_version": source_version,
        "domain_extension": "empty",
        "conclusion": (
            f"PyObject_TypeCheck(x, &{type_symbol}) iff "
            f"Py_TYPE(x) == &{type_symbol}"
        ),
    }


def combined_type_finality_contract(
    *, source_commit: object, type_symbols: tuple[str, ...]
) -> dict[str, Any] | None:
    """Bind an empty subtype extension for every type in a guard union."""

    if not type_symbols or len(set(type_symbols)) != len(type_symbols):
        return None
    components = [
        type_finality_contract(
            source_commit=source_commit, type_symbol=type_symbol
        )
        for type_symbol in type_symbols
    ]
    if any(component is None for component in components):
        return None
    typed_components = [
        component for component in components if component is not None
    ]
    assert isinstance(source_commit, str)
    return {
        "contract_id": (
            "cpython.type-finality.union."
            + "+".join(type_symbols)
            + f".{source_commit[:8]}.v1"
        ),
        "source_commit": source_commit,
        "source_version": _SUPPORTED_COMMITS[source_commit],
        "type_symbols": list(type_symbols),
        "component_contracts": typed_components,
        "domain_extension": "empty",
        "trusted_rule": (
            "absence of Py_TPFLAGS_BASETYPE for every exact type in the "
            "guard union excludes every proper runtime subtype"
        ),
        "conclusion": (
            "replacing every exact-type test in the union with its subtype "
            "test admits no new source-reachable value"
        ),
    }


_PYC_FUNCTION_METH_O_DOMAIN: dict[str, Any] = {
    "contract_id": "cpython.guard-domain.PyCFunction_Type.METH_O.632721a7.v1",
    "type_symbol": "PyCFunction_Type",
    "proper_static_subtype": "PyCMethod_Type",
    "source_files": [
        {
            "source_file": "Include/methodobject.h",
            "source_file_sha256": (
                "422d20251b8e5ce94f1a9681705d2d49f"
                "fc6a5966896b60da63fa4382a38f135"
            ),
            "exact_check_line": 16,
            "subtype_check_line": 17,
            "method_convention_lines": [125, 133],
        },
        {
            "source_file": "Objects/methodobject.c",
            "source_file_sha256": (
                "632721a7c4eb04fcd60dc98cbd91cea0a"
                "5ddeed7ee949ca6d30b4fce41c797dc"
            ),
            "constructor_lines": [47, 113],
            "calling_convention_lines": [51, 74],
            "exact_type_lines": [356, 390],
            "proper_static_subtype_lines": [392, 397],
        },
    ],
    "retained_guard": "PyCFunction_GET_FLAGS(x) == METH_O",
    "trusted_rule": (
        "source-reachable PyCFunction-compatible METH_O values have exact "
        "PyCFunction_Type; PyCMethod_Type requires the mutually exclusive "
        "METH_METHOD | METH_FASTCALL | METH_KEYWORDS convention"
    ),
}


_PYC_FUNCTION_RETAINED_CONVENTIONS = {
    "METH_O": "METH_O",
    "METH_FASTCALL": "METH_FASTCALL",
    "METH_FASTCALL | METH_KEYWORDS": "METH_FASTCALL_KEYWORDS",
}


def pycfunction_calling_convention_domain_contract(
    *, source_commit: object, retained_convention: str
) -> dict[str, Any] | None:
    """Return exact/subtype equivalence under a reviewed retained convention."""

    if not isinstance(source_commit, str):
        return None
    source_version = _SUPPORTED_COMMITS.get(source_commit)
    convention_slug = _PYC_FUNCTION_RETAINED_CONVENTIONS.get(
        retained_convention
    )
    if source_version is None or convention_slug is None:
        return None
    return {
        **_PYC_FUNCTION_METH_O_DOMAIN,
        "contract_id": (
            "cpython.guard-domain.PyCFunction_Type."
            f"{convention_slug}.632721a7.v1"
        ),
        "source_commit": source_commit,
        "source_version": source_version,
        "retained_guard": (
            f"PyCFunction_GET_FLAGS(x) == {retained_convention}"
        ),
        "domain_extension": "empty",
        "conclusion": (
            f"PyCFunction_Check(x) && flags(x) == {retained_convention} iff "
            "PyCFunction_CheckExact(x) && "
            f"flags(x) == {retained_convention}"
        ),
    }


def pycfunction_meth_o_domain_contract(
    *, source_commit: object
) -> dict[str, Any] | None:
    """Compatibility wrapper for the retained METH_O domain contract."""

    return pycfunction_calling_convention_domain_contract(
        source_commit=source_commit, retained_convention="METH_O"
    )


_PYTHON_VECTORCALL_SOURCE_FILES: dict[str, dict[str, str]] = {
    "0a6fa6274a6c0ab38758302e85e1625920dbd2ad": {
        "Python/bytecodes.c": (
            "ea2c40ef2292ab6a3d8fc3645bbdfdc6"
            "31dcfdbf2f3d20928def6520a8ba5eef"
        ),
        "Python/ceval.c": (
            "088657024cbb7f9fe48d937a3966188fc"
            "9d09ee0748b97e1985e711e97806862"
        ),
        "Objects/call.c": (
            "f53fabf8134e1c3255af2d40d7cc9a17"
            "0374e16cf00ff41df7d36adafdfb71ef"
        ),
        "Objects/classobject.c": (
            "4b233dc011038ebad2733e1a528c02a80"
            "ac7fdcd66c6bd2c2b52246885779386"
        ),
        "Include/internal/pycore_call.h": (
            "fd1b6430ea7aaa05d3373285613ec86a"
            "ba3051a27a3d8c7af54f5da01800ee68"
        ),
    },
    "f20b504b17d1b35a1404b80ff3578dc9e4762660": {
        "Python/bytecodes.c": (
            "e101f04b5063694504085b1e1fbdeebe"
            "8db333285aa9daf26e5f650ce8cfa6fc"
        ),
        "Python/ceval.c": (
            "088657024cbb7f9fe48d937a3966188fc"
            "9d09ee0748b97e1985e711e97806862"
        ),
        "Objects/call.c": (
            "f53fabf8134e1c3255af2d40d7cc9a17"
            "0374e16cf00ff41df7d36adafdfb71ef"
        ),
        "Objects/classobject.c": (
            "4b233dc011038ebad2733e1a528c02a80"
            "ac7fdcd66c6bd2c2b52246885779386"
        ),
        "Include/internal/pycore_call.h": (
            "fd1b6430ea7aaa05d3373285613ec86a"
            "ba3051a27a3d8c7af54f5da01800ee68"
        ),
    },
    "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d": {
        "Python/bytecodes.c": (
            "7bf5ada874d6c8244f16c38be5c36e7a"
            "4eff1a7349e4c9a6c901d8475727e095"
        ),
        "Python/ceval.c": (
            "7b0206ef3aee2369cfa7c952fb31de2a"
            "3aa4b438ccdc0d7fae85b25642b28fe2"
        ),
        "Objects/call.c": (
            "4dce61b58a40d633e55461077e47fb0a"
            "3474c5291c5c2e7f0fadc528ade0cb3d"
        ),
        "Objects/classobject.c": (
            "e40cc5e6daa42b0b68d7b25f6736fc6"
            "cf12fe148a2ccae01f84fdd810e3ac627"
        ),
        "Include/internal/pycore_call.h": (
            "6de80e6ce3ba6c77c8db90c2bb206f9c"
            "d7aacc2ba3110c3bfa0d9cc2b4797fd9"
        ),
    },
}


def python_vectorcall_dispatch_contract(
    *, source_commit: object, call_form: str
) -> dict[str, Any] | None:
    """Bind raw vectorcall's Python-callable route to reviewed C sources.

    This contract is intentionally unavailable for an unknown commit.  The
    Rocq model consumes only its semantic consequence: raw vectorcall on an
    exact Python function or exact bound method has the ordinary Python-call
    result/exception/PEP-523/recursion observations within the current
    profile.  Refcount lifetime, tracing/profiling and signal timing remain
    explicit profile exclusions rather than silently assumed equivalences.
    """

    if not isinstance(source_commit, str):
        return None
    if call_form not in {"positional", "keyword", "extended"}:
        return None
    source_version = _SUPPORTED_COMMITS.get(source_commit)
    source_files = _PYTHON_VECTORCALL_SOURCE_FILES.get(source_commit)
    if source_version is None or source_files is None:
        return None
    if call_form == "extended":
        reviewed_chain = [
            "CALL_EX_NON_PY_GENERAL -> PyObject_Call -> _PyObject_Call",
            "_PyObject_Call -> _PyVectorcall_Call",
            "PyFunction_Type -> _PyFunction_Vectorcall -> _PyEval_Vector",
        ]
        trusted_rule = (
            "for an exact Python function with the default vectorcall slot, "
            "the direct PyObject_Call route preserves ordinary "
            "CALL_FUNCTION_EX return, exception, PEP-523, recursion and "
            "periodic-check observations under the declared profile"
        )
        conclusion = (
            "the exact-default-Python-function routing exclusion may be "
            "removed without changing contextual observations in this profile"
        )
    else:
        reviewed_chain = [
            "_Py_VectorCall_StackRefSteal -> PyObject_Vectorcall",
            "PyFunction_Type -> _PyFunction_Vectorcall -> _PyEval_Vector",
            "PyMethod_Type -> method_vectorcall -> _PyObject_VectorcallPrepend",
        ]
        trusted_rule = (
            "for exact Python functions and exact bound methods, raw "
            "vectorcall preserves ordinary Python-call return, exception, "
            "PEP-523 and recursion observations under the declared profile"
        )
        conclusion = (
            "the PyFunction_Check/PyMethod_Type routing exclusion may be "
            "removed without changing contextual observations in this profile"
        )
    return {
        "contract_id": (
            "cpython.vectorcall.python-dispatch."
            f"{call_form}.{source_commit[:8]}.v1"
        ),
        "source_commit": source_commit,
        "source_version": source_version,
        "call_form": call_form,
        "source_files": [
            {"source_file": path, "source_file_sha256": digest}
            for path, digest in source_files.items()
        ],
        "reviewed_chain": reviewed_chain,
        "trusted_rule": trusted_rule,
        "profile_conditions": [
            "reference-counting excluded",
            "tracing/profiling excluded",
            "signal-handling excluded",
            "Tier-2/JIT excluded",
        ],
        "relaxation_domain": "nonempty-python-callable-route",
        "conclusion": conclusion,
    }
