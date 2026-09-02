#include <assert.h>

typedef void *_PyStackRef;

typedef struct _PyInterpreterFrame {
    _PyStackRef *stackpointer;
} _PyInterpreterFrame;
static inline _PyStackRef *
_PyFrame_GetStackPointer(_PyInterpreterFrame *frame)
{
    return frame->stackpointer;
}

static inline void
_PyFrame_SetStackPointer(_PyInterpreterFrame *frame, _PyStackRef *stack_pointer)
{
    frame->stackpointer = stack_pointer;
}

static inline void
_PyFrame_StackPointerValidate(_PyInterpreterFrame *frame)
{
#ifdef Py_DEBUG
/* Avoid bloating the JIT code */
#ifndef _Py_JIT
    assert(frame->stackpointer_valid == 0);
#endif
    frame->stackpointer_valid = 1;
#endif
}

static inline void
_PyFrame_StackPointerInvalidate(_PyInterpreterFrame *frame)
{
#ifdef Py_DEBUG
/* Avoid bloating the JIT code */
#ifndef _Py_JIT
    assert(frame->stackpointer_valid == 1);
#endif
    frame->stackpointer_valid = 0;
#endif
}

_PyStackRef *_CRISFrameGetProbe(_PyInterpreterFrame *frame)
{
    return _PyFrame_GetStackPointer(frame);
}

void _CRISFrameSetProbe(_PyInterpreterFrame *frame, _PyStackRef *stack_pointer)
{
    _PyFrame_SetStackPointer(frame, stack_pointer);
}

void _CRISFrameValidateProbe(_PyInterpreterFrame *frame)
{
    _PyFrame_StackPointerValidate(frame);
}

void _CRISFrameInvalidateProbe(_PyInterpreterFrame *frame)
{
    _PyFrame_StackPointerInvalidate(frame);
}

_PyStackRef *_CRISFastSourceFramePrefix(_PyInterpreterFrame *frame, _PyStackRef *stack_pointer)
{
    _PyFrame_SetStackPointer(frame, stack_pointer);
    _PyFrame_StackPointerValidate(frame);
    return stack_pointer;
}

_PyStackRef *_CRISGenericSourceFramePrefix(_PyInterpreterFrame *frame, _PyStackRef *stack_pointer)
{
    stack_pointer += -1;
    _PyFrame_SetStackPointer(frame, stack_pointer);
    _PyFrame_StackPointerValidate(frame);
    return stack_pointer;
}
