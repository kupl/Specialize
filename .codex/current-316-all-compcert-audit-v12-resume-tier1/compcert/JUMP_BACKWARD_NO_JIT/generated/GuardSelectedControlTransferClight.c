extern int _CRISCheckPeriodic(void);
extern void _CRISObservedPeriodicException(int error_code);
extern void _CRISObservedBackwardTarget(unsigned int target_offset);

int _CRISFast(unsigned int current_offset, unsigned int oparg) {
    int error_code = _CRISCheckPeriodic();
    if (error_code != 0) {
        _CRISObservedPeriodicException(error_code);
        return -1;
    }
    _CRISObservedBackwardTarget(current_offset - oparg);
    return 0;
}

int _CRISGeneric(unsigned int current_offset, unsigned int oparg) {
    int error_code = _CRISCheckPeriodic();
    if (error_code != 0) {
        _CRISObservedPeriodicException(error_code);
        return -1;
    }
    _CRISObservedBackwardTarget(current_offset - oparg);
    return 0;
}
