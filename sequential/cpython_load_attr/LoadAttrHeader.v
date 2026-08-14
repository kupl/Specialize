From CRIS.common Require Import CRIS.
From CRIS.cpython_load_attr Require Import
  LoadAttrInstanceValue LoadAttrCacheInvariant LoadAttrSlot LoadAttrWithHint
  LoadAttrModule LoadAttrMethod LoadAttrClass.
From CRIS.cpython_load_attr.generated Require Import
  LoadAttrSlotConstructionExtracted LoadAttrWithHintConstructionExtracted
  LoadAttrModuleConstructionExtracted LoadAttrMethodConstructionExtracted
  LoadAttrClassExtracted LoadAttrClassWithMetaclassCheckExtracted.

Module LoadAttrHdr.
  Import CPythonLoadAttr CPythonLoadAttrCache.

  (** [CertifiedInput] contains an installer snapshot, a source-classified
      mutation transition, and ordinary runtime data.  It carries no final
      routing or [cache_sound] premise. *)
  Definition run :=
    fnsig "CPython.LOAD_ATTR_INSTANCE_VALUE.dispatch"
      (fntyp CertifiedInput Outcome).

  Definition slot :=
    fnsig "CPython.LOAD_ATTR_SLOT.dispatch"
      (fntyp
        LoadAttrSlotConstructionExtracted.InstalledInput
        CPythonLoadAttrSlot.Outcome).

  Definition with_hint :=
    fnsig "CPython.LOAD_ATTR_WITH_HINT.dispatch"
      (fntyp
        LoadAttrWithHintConstructionExtracted.HintInstalledInput
        CPythonLoadAttrWithHint.Outcome).

  Definition module_attr :=
    fnsig "CPython.LOAD_ATTR_MODULE.dispatch"
      (fntyp
        LoadAttrModuleConstructionExtracted.ModuleInstalledInput
        CPythonLoadAttrModule.Outcome).

  Definition method_with_values :=
    fnsig "CPython.LOAD_ATTR_METHOD_WITH_VALUES.dispatch"
      (fntyp
        (LoadAttrMethodConstructionExtracted.InstalledInput
          CPythonLoadAttrMethod.MethodWithValues)
        CPythonLoadAttrMethod.Outcome).

  Definition method_no_dict :=
    fnsig "CPython.LOAD_ATTR_METHOD_NO_DICT.dispatch"
      (fntyp
        (LoadAttrMethodConstructionExtracted.InstalledInput
          CPythonLoadAttrMethod.MethodNoDict)
        CPythonLoadAttrMethod.Outcome).

  Definition method_lazy_dict :=
    fnsig "CPython.LOAD_ATTR_METHOD_LAZY_DICT.dispatch"
      (fntyp
        (LoadAttrMethodConstructionExtracted.InstalledInput
          CPythonLoadAttrMethod.MethodLazyDict)
        CPythonLoadAttrMethod.Outcome).

  Definition nondescriptor_with_values :=
    fnsig "CPython.LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES.dispatch"
      (fntyp
        (LoadAttrMethodConstructionExtracted.InstalledInput
          CPythonLoadAttrMethod.NondescriptorWithValues)
        CPythonLoadAttrMethod.Outcome).

  Definition nondescriptor_no_dict :=
    fnsig "CPython.LOAD_ATTR_NONDESCRIPTOR_NO_DICT.dispatch"
      (fntyp
        (LoadAttrMethodConstructionExtracted.InstalledInput
          CPythonLoadAttrMethod.NondescriptorNoDict)
        CPythonLoadAttrMethod.Outcome).

  Definition class_attr :=
    fnsig "CPython.LOAD_ATTR_CLASS.dispatch"
      (fntyp
        LoadAttrClassExtracted.Input
        CPythonLoadAttrClass.Outcome).

  Definition class_with_metaclass_check :=
    fnsig "CPython.LOAD_ATTR_CLASS_WITH_METACLASS_CHECK.dispatch"
      (fntyp
        LoadAttrClassWithMetaclassCheckExtracted.Input
        CPythonLoadAttrClass.Outcome).
End LoadAttrHdr.
