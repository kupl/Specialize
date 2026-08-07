From CRIS.common Require Import CRIS.
From CRIS.cpython_load_attr Require Import
  LoadAttrInstanceValue LoadAttrCacheInvariant LoadAttrSlot LoadAttrWithHint
  LoadAttrModule LoadAttrMethod LoadAttrClass.
From CRIS.cpython_load_attr.generated Require Import
  LoadAttrVersionedPropertyConstructionExtracted
  LoadAttrMethodConstructionExtracted LoadAttrClassConstructionExtracted.

Module LoadAttrHdr.
  Import CPythonLoadAttr CPythonLoadAttrCache.

  (** [CertifiedInput] carries the cache-construction/type-version contract;
      [cache_sound] is derived from it rather than accepted as an input. *)
  Definition run :=
    fnsig "CPython.LOAD_ATTR_INSTANCE_VALUE.dispatch"
      (fntyp CertifiedInput Outcome).

  Definition slot :=
    fnsig "CPython.LOAD_ATTR_SLOT.dispatch"
      (fntyp
        LoadAttrVersionedPropertyConstructionExtracted.InstalledInput
        CPythonLoadAttrSlot.Outcome).

  Definition with_hint :=
    fnsig "CPython.LOAD_ATTR_WITH_HINT.dispatch"
      (fntyp
        LoadAttrVersionedPropertyConstructionExtracted.HintInstalledInput
        CPythonLoadAttrWithHint.Outcome).

  Definition module_attr :=
    fnsig "CPython.LOAD_ATTR_MODULE.dispatch"
      (fntyp
        LoadAttrVersionedPropertyConstructionExtracted.ModuleInstalledInput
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
        (LoadAttrClassConstructionExtracted.InstalledInput
          CPythonLoadAttrClass.ClassImmutableMetaclass)
        CPythonLoadAttrClass.Outcome).

  Definition class_with_metaclass_check :=
    fnsig "CPython.LOAD_ATTR_CLASS_WITH_METACLASS_CHECK.dispatch"
      (fntyp
        (LoadAttrClassConstructionExtracted.InstalledInput
          CPythonLoadAttrClass.ClassWithMetaclassCheck)
        CPythonLoadAttrClass.Outcome).
End LoadAttrHdr.
