static int _CRISCompare(long left, long right, unsigned int selector) {
    switch (selector) {
    case 0: return left < right;
    case 1: return left <= right;
    case 2: return left == right;
    case 3: return left != right;
    case 4: return left > right;
    case 5: return left >= right;
    default: return 0;
    }
}

int _CRISFast(long left, long right, unsigned int selector) {
    return _CRISCompare(left, right, selector);
}

int _CRISGeneric(long left, long right, unsigned int selector) {
    return _CRISCompare(left, right, selector);
}
