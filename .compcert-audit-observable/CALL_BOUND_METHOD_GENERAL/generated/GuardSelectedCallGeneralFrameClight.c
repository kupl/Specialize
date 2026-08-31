typedef struct {
    void *callable;
    void *self_or_null;
    void *ordered_positional_arguments;
    unsigned long total_argument_count;
    void *returned_frame;
    void *python_exception;
    unsigned long caller_stack_slots_after_provider;
    unsigned short return_offset;
    long recursion_after_success;
    void *current_frame;
    int error;
    int outcome;
} _CRISCallGeneralFrameObservation;

extern void *_CRISGeneralFrameProvider(
    void *callable, void *self_or_null, void *arguments,
    unsigned long total_arguments,
    _CRISCallGeneralFrameObservation *out);
extern void _CRISContinueSelectedGeneralCall(
    void *callable, _CRISCallGeneralFrameObservation *out);
extern void _CRISUnselectedGeneralCall(
    void *callable, _CRISCallGeneralFrameObservation *out);

void _CRISFastGeneralCallFrame(
    void *callable, void *self_or_null, void *bound_function, void *bound_self, void *arguments,
    unsigned long oparg, int has_self, unsigned long instruction_size,
    unsigned long caller_stack_slots, long recursion_remaining,
    _CRISCallGeneralFrameObservation *out)
{
    void *selected_callable = bound_function;
    void *selected_self_or_null = bound_self;
    unsigned long total_arguments =
        oparg + (has_self ? 1UL : 0UL);
    out->callable = selected_callable;
    out->self_or_null = selected_self_or_null;
    out->ordered_positional_arguments = arguments;
    out->total_argument_count = total_arguments;
    out->caller_stack_slots_after_provider =
        caller_stack_slots - (oparg + 2UL);
    void *new_frame = _CRISGeneralFrameProvider(
        selected_callable, selected_self_or_null, arguments,
        total_arguments, out);
    out->returned_frame = new_frame;
    if (new_frame == (void *)0) {
        out->error = 1;
        out->outcome = 2;
    }
    else {
        out->return_offset = (unsigned short)instruction_size;
        out->recursion_after_success = recursion_remaining - 1;
        out->current_frame = new_frame;
        out->error = 0;
        out->outcome = 0;
        _CRISContinueSelectedGeneralCall(selected_callable, out);
    }
}

void _CRISGenericSelectedGeneralCallFrame(
    void *callable, void *self_or_null, void *bound_function, void *bound_self, void *arguments,
    unsigned long oparg, int has_self, unsigned long instruction_size,
    unsigned long caller_stack_slots, long recursion_remaining,
    _CRISCallGeneralFrameObservation *out)
{
    if (1) {
        void *selected_callable = bound_function;
    void *selected_self_or_null = bound_self;
    unsigned long total_arguments =
        oparg + (has_self ? 1UL : 0UL);
    out->callable = selected_callable;
    out->self_or_null = selected_self_or_null;
    out->ordered_positional_arguments = arguments;
    out->total_argument_count = total_arguments;
    out->caller_stack_slots_after_provider =
        caller_stack_slots - (oparg + 2UL);
    void *new_frame = _CRISGeneralFrameProvider(
        selected_callable, selected_self_or_null, arguments,
        total_arguments, out);
    out->returned_frame = new_frame;
    if (new_frame == (void *)0) {
        out->error = 1;
        out->outcome = 2;
    }
    else {
        out->return_offset = (unsigned short)instruction_size;
        out->recursion_after_success = recursion_remaining - 1;
        out->current_frame = new_frame;
        out->error = 0;
        out->outcome = 0;
        _CRISContinueSelectedGeneralCall(selected_callable, out);
    }
    }
    else {
        _CRISUnselectedGeneralCall(callable, out);
    }
}
