From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallBuiltinFast CallMethodDescriptor
  CallOneArg CallFixedPurpose.
From CRIS.cpython_call.generated Require Import
  CallPythonFrameConstructionExtracted
  CallNonPythonGeneralConstructionExtracted
  CallBuiltinFastConstructionExtracted
  CallMethodDescriptorConstructionExtracted
  CallOneArgBuiltinClassConstructionExtracted
  CallFixedPurposeOneArgConstructionExtracted.

Module CallHdr.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallBuiltinFast CPythonCallMethodDescriptor CPythonCallOneArg
    CPythonCallFixedPurpose.

  Definition py_exact_args :=
    fnsig "CPython.CALL_PY_EXACT_ARGS.dispatch"
      (fntyp CallPythonFrameConstructionExtracted.InstalledInput Outcome).
  Definition bound_method_exact_args :=
    fnsig "CPython.CALL_BOUND_METHOD_EXACT_ARGS.dispatch"
      (fntyp CallPythonFrameConstructionExtracted.InstalledInput Outcome).
  Definition py_general :=
    fnsig "CPython.CALL_PY_GENERAL.dispatch"
      (fntyp CallPythonFrameConstructionExtracted.InstalledInput Outcome).
  Definition bound_method_general :=
    fnsig "CPython.CALL_BOUND_METHOD_GENERAL.dispatch"
      (fntyp CallPythonFrameConstructionExtracted.InstalledInput Outcome).
  Definition non_py_general :=
    fnsig "CPython.CALL_NON_PY_GENERAL.dispatch"
      (fntyp CallNonPythonGeneralConstructionExtracted.NonPyInstalledInput Outcome).
  Definition builtin_fast :=
    fnsig "CPython.CALL_BUILTIN_FAST.dispatch"
      (fntyp CallBuiltinFastConstructionExtracted.BuiltinInstalledInput Outcome).
  Definition builtin_fast_with_keywords :=
    fnsig "CPython.CALL_BUILTIN_FAST_WITH_KEYWORDS.dispatch"
      (fntyp CallBuiltinFastConstructionExtracted.BuiltinInstalledInput Outcome).
  Definition method_descriptor_fast :=
    fnsig "CPython.CALL_METHOD_DESCRIPTOR_FAST.dispatch"
      (fntyp
        CallMethodDescriptorConstructionExtracted.MethodDescriptorInstalledInput
        Outcome).
  Definition method_descriptor_fast_with_keywords :=
    fnsig "CPython.CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS.dispatch"
      (fntyp
        CallMethodDescriptorConstructionExtracted.MethodDescriptorInstalledInput
        Outcome).
  Definition method_descriptor_noargs :=
    fnsig "CPython.CALL_METHOD_DESCRIPTOR_NOARGS.dispatch"
      (fntyp
        CallMethodDescriptorConstructionExtracted.MethodDescriptorInstalledInput
        Outcome).
  Definition method_descriptor_o :=
    fnsig "CPython.CALL_METHOD_DESCRIPTOR_O.dispatch"
      (fntyp
        CallMethodDescriptorConstructionExtracted.MethodDescriptorInstalledInput
        Outcome).
  Definition type_one :=
    fnsig "CPython.CALL_TYPE_1.dispatch"
      (fntyp
        (CallOneArgBuiltinClassConstructionExtracted.OneArgInstalledInput
          CallTypeOne) Outcome).
  Definition str_one :=
    fnsig "CPython.CALL_STR_1.dispatch"
      (fntyp
        (CallOneArgBuiltinClassConstructionExtracted.OneArgInstalledInput
          CallStrOne) Outcome).
  Definition tuple_one :=
    fnsig "CPython.CALL_TUPLE_1.dispatch"
      (fntyp
        (CallOneArgBuiltinClassConstructionExtracted.OneArgInstalledInput
          CallTupleOne) Outcome).
  Definition builtin_o :=
    fnsig "CPython.CALL_BUILTIN_O.dispatch"
      (fntyp
        (CallFixedPurposeOneArgConstructionExtracted.FixedPurposeInstalledInput
          CallBuiltinO) Outcome).
  Definition len :=
    fnsig "CPython.CALL_LEN.dispatch"
      (fntyp
        (CallFixedPurposeOneArgConstructionExtracted.FixedPurposeInstalledInput
          CallLen) Outcome).
End CallHdr.
