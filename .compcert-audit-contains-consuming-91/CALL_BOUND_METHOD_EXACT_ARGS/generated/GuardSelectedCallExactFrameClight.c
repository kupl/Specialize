typedef struct {
    void *callable;
    void *self_or_null;
    void *ordered_positional_arguments;
    unsigned long argument_count;
    unsigned long total_argument_count;
    void *frame_base;
    void *previous_frame;
    unsigned long caller_stack_slots_after_entry;
    unsigned short return_offset;
    long recursion_after_entry;
    void *current_frame;
    int error;
    int outcome;
} _CRISCallExactFrameObservation;

extern void _CRISContinueSelectedExactCall(
    void *callable, _CRISCallExactFrameObservation *out);
extern void _CRISUnselectedExactCall(
    void *callable, _CRISCallExactFrameObservation *out);

void _CRISFastExactCallFrame(
    void *callable, void *self_or_null, void *bound_function, void *bound_self, void *arguments,
    void *frame_base, void *previous_frame, unsigned long oparg,
    int has_self, unsigned long instruction_size,
    unsigned long caller_stack_slots, long recursion_remaining,
    _CRISCallExactFrameObservation *out)
{
    void *selected_callable = bound_function;
    void *selected_self_or_null = bound_self;
    out->callable = selected_callable;
    out->self_or_null = selected_self_or_null;
    out->ordered_positional_arguments = arguments;
    out->argument_count = oparg;
    out->total_argument_count = oparg + (has_self ? 1UL : 0UL);
    out->frame_base = frame_base;
    out->previous_frame = previous_frame;
    out->caller_stack_slots_after_entry =
        caller_stack_slots - (oparg + 2UL);
    out->return_offset = (unsigned short)instruction_size;
    out->recursion_after_entry = recursion_remaining - 1;
    out->current_frame = frame_base;
    out->error = 0;
    out->outcome = 0;
    _CRISContinueSelectedExactCall(selected_callable, out);
}

void _CRISGenericSelectedExactCallFrame(
    void *callable, void *self_or_null, void *bound_function, void *bound_self, void *arguments,
    void *frame_base, void *previous_frame, unsigned long oparg,
    int has_self, unsigned long instruction_size,
    unsigned long caller_stack_slots, long recursion_remaining,
    _CRISCallExactFrameObservation *out)
{
    if (1) {
        void *selected_callable = bound_function;
    void *selected_self_or_null = bound_self;
    out->callable = selected_callable;
    out->self_or_null = selected_self_or_null;
    out->ordered_positional_arguments = arguments;
    out->argument_count = oparg;
    out->total_argument_count = oparg + (has_self ? 1UL : 0UL);
    out->frame_base = frame_base;
    out->previous_frame = previous_frame;
    out->caller_stack_slots_after_entry =
        caller_stack_slots - (oparg + 2UL);
    out->return_offset = (unsigned short)instruction_size;
    out->recursion_after_entry = recursion_remaining - 1;
    out->current_frame = frame_base;
    out->error = 0;
    out->outcome = 0;
    _CRISContinueSelectedExactCall(selected_callable, out);
    }
    else {
        _CRISUnselectedExactCall(callable, out);
    }
}
