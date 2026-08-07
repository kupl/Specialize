from __future__ import annotations

from .families.pure_binary import PURE_BINARY_TEMPLATES
from .families.exact_sequence import EXACT_SEQUENCE_TEMPLATES
from .families.exact_comparison import EXACT_COMPARISON_TEMPLATES
from .families.direct_subscript import DIRECT_SUBSCRIPT_TEMPLATES
from .families.truthiness import EXACT_TRUTHINESS_TEMPLATES
from .families.hybrid_getitem import HYBRID_GETITEM_TEMPLATES
from .families.load_global import LOAD_GLOBAL_TEMPLATES
from .families.load_attr import LOAD_ATTR_TEMPLATES
from .families.load_attr_callable import LOAD_ATTR_CALLABLE_TEMPLATES
from .families.load_attr_method import LOAD_ATTR_METHOD_TEMPLATES
from .families.load_attr_class import LOAD_ATTR_CLASS_TEMPLATES
from .families.store_attr import STORE_ATTR_TEMPLATES
from .families.call_frame import CALL_FRAME_TEMPLATES
from .families.call_extended import CALL_EXTENDED_TEMPLATES
from .families.call_non_python import CALL_NON_PYTHON_TEMPLATES
from .families.call_builtin import CALL_BUILTIN_TEMPLATES
from .families.call_method_descriptor import CALL_METHOD_DESCRIPTOR_TEMPLATES
from .families.call_fixed_purpose import CALL_FIXED_PURPOSE_TEMPLATES
from .families.call_alloc_init import CALL_ALLOC_INIT_TEMPLATES
from .families.control_transfer import CONTROL_TRANSFER_TEMPLATES
from .families.send import SEND_TEMPLATES
from .families.iterator import ITERATOR_TEMPLATES
from .families.store_subscr import STORE_SUBSCR_TEMPLATES
from .families.contains_op import CONTAINS_OP_TEMPLATES
from .families.unicode_add import UNICODE_ADD_TEMPLATES
from .families.binary_extend import BINARY_EXTEND_TEMPLATES
from .families.to_bool_always_true import TO_BOOL_ALWAYS_TRUE_TEMPLATES
from .families.load_super_attr import LOAD_SUPER_ATTR_TEMPLATES
from .families.load_const import LOAD_CONST_TEMPLATES
from .schema import TemplateSpec


TEMPLATES: tuple[TemplateSpec, ...] = (
    PURE_BINARY_TEMPLATES
    + EXACT_SEQUENCE_TEMPLATES
    + EXACT_TRUTHINESS_TEMPLATES
    + EXACT_COMPARISON_TEMPLATES
    + DIRECT_SUBSCRIPT_TEMPLATES
    + HYBRID_GETITEM_TEMPLATES
    + LOAD_GLOBAL_TEMPLATES
    + LOAD_ATTR_TEMPLATES
    + LOAD_ATTR_CALLABLE_TEMPLATES
    + LOAD_ATTR_METHOD_TEMPLATES
    + LOAD_ATTR_CLASS_TEMPLATES
    + STORE_ATTR_TEMPLATES
    + CALL_FRAME_TEMPLATES
    + CALL_EXTENDED_TEMPLATES
    + CALL_NON_PYTHON_TEMPLATES
    + CALL_BUILTIN_TEMPLATES
    + CALL_METHOD_DESCRIPTOR_TEMPLATES
    + CALL_FIXED_PURPOSE_TEMPLATES
    + CALL_ALLOC_INIT_TEMPLATES
    + CONTROL_TRANSFER_TEMPLATES
    + SEND_TEMPLATES
    + ITERATOR_TEMPLATES
    + STORE_SUBSCR_TEMPLATES
    + CONTAINS_OP_TEMPLATES
    + UNICODE_ADD_TEMPLATES
    + BINARY_EXTEND_TEMPLATES
    + TO_BOOL_ALWAYS_TRUE_TEMPLATES
    + LOAD_SUPER_ATTR_TEMPLATES
    + LOAD_CONST_TEMPLATES
)


def registered_templates() -> tuple[TemplateSpec, ...]:
    return TEMPLATES
