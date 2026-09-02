static int _CRISCompare(int same_object, int equal_payload, int negate) {
    int equal = same_object ? 1 : equal_payload;
    return negate ? !equal : equal;
}

int _CRISFast(int same_object, int equal_payload, int negate) {
    return _CRISCompare(same_object, equal_payload, negate);
}

int _CRISGeneric(int same_object, int equal_payload, int negate) {
    return _CRISCompare(same_object, equal_payload, negate);
}
