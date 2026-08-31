typedef struct {
    void *receiver;
    void *null_marker;
    void *logical_caller;
    void *pushed_value;
    void *previous_exception;
    void *current_exception;
    unsigned short return_offset;
    long recursion_after_entry;
    unsigned long caller_stack_slots_after_entry;
    void *result;
    int outcome;
    int error;
} _CRISSendGeneratorObservation;

extern void _CRISResumeSelectedSend(
    void *receiver, _CRISSendGeneratorObservation *out);
extern void _CRISUnselectedSend(
    void *receiver, _CRISSendGeneratorObservation *out);

void _CRISFastSendSelected(
    void *receiver, void *null_marker, void *caller,
    void *pushed_value, void *previous_exception,
    void *current_exception, unsigned long instruction_size,
    unsigned long oparg, long recursion_remaining,
    _CRISSendGeneratorObservation *out)
{
    out->receiver = receiver;
    out->null_marker = null_marker;
    out->logical_caller = caller;
    out->pushed_value = pushed_value;
    out->previous_exception = previous_exception;
    out->current_exception = current_exception;
    out->return_offset = (unsigned short)(instruction_size + oparg);
    out->recursion_after_entry = recursion_remaining - 1;
    out->caller_stack_slots_after_entry = 2;
    out->result = (void *)0;
    out->outcome = 0;
    out->error = 0;
    _CRISResumeSelectedSend(receiver, out);
}

void _CRISGenericSendSelected(
    void *receiver, void *null_marker, void *caller,
    void *pushed_value, void *previous_exception,
    void *current_exception, unsigned long instruction_size,
    unsigned long oparg, long recursion_remaining,
    _CRISSendGeneratorObservation *out)
{
    if (1) {
        out->receiver = receiver;
    out->null_marker = null_marker;
    out->logical_caller = caller;
    out->pushed_value = pushed_value;
    out->previous_exception = previous_exception;
    out->current_exception = current_exception;
    out->return_offset = (unsigned short)(instruction_size + oparg);
    out->recursion_after_entry = recursion_remaining - 1;
    out->caller_stack_slots_after_entry = 2;
    out->result = (void *)0;
    out->outcome = 0;
    out->error = 0;
    _CRISResumeSelectedSend(receiver, out);
    }
    else {
        _CRISUnselectedSend(receiver, out);
    }
}
