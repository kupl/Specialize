#include "Python.h"

extern unsigned int cris_type_feature_rhs(void);

unsigned int cris_guard_selected_type_feature(void)
{
    return ((((Py_TPFLAGS_DEFAULT | Py_TPFLAGS_BASETYPE | Py_TPFLAGS_LONG_SUBCLASS | _Py_TPFLAGS_MATCH_SELF) & (( 1UL << 14 ))) != 0) &&
            cris_type_feature_rhs());
}
