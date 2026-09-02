typedef long long CRISPy_ssize_t;
typedef unsigned long long CRIS_size_t;

extern void *memcpy(
    void *destination, const void *source, CRIS_size_t count);

extern void *_CRISObjectReallocCallback(
    void *context, void *pointer, CRIS_size_t new_size);

typedef struct CRISPyObject {
    long long ob_refcnt_full;
    void *ob_type;
} CRISPyObject;

struct CRISUnicodeState {
    unsigned int interned : 2;
    unsigned int kind : 3;
    unsigned int compact : 1;
    unsigned int ascii : 1;
    unsigned int statically_allocated : 1;
    unsigned int : 24;
};

typedef struct CRISPyASCIIObject {
    CRISPyObject ob_base;
    CRISPy_ssize_t length;
    CRISPy_ssize_t hash;
    struct CRISUnicodeState state;
} CRISPyASCIIObject;

typedef struct CRISPyCompactUnicodeObject {
    CRISPyASCIIObject _base;
    CRISPy_ssize_t utf8_length;
    char *utf8;
} CRISPyCompactUnicodeObject;

typedef union CRISPyUnicodeData {
    void *any;
    unsigned char *latin1;
    unsigned short *ucs2;
    unsigned int *ucs4;
} CRISPyUnicodeData;

typedef struct CRISPyUnicodeObject {
    CRISPyCompactUnicodeObject _base;
    CRISPyUnicodeData data;
} CRISPyUnicodeObject;

long long _CRISFast(long long left_length, long long right_length, long long maximum_length, int resource_failure, int append_strategy)
{
    if (right_length > maximum_length) {
        return -1;
    }
    if (left_length > maximum_length - right_length) {
        return -1;
    }
    if (left_length != 0) {
        if (right_length != 0) {
            if (resource_failure) {
                return -2;
            }
        }
    }
    if (append_strategy) {
        return left_length + right_length;
    }
    return left_length + right_length;
}

long long _CRISGeneric(long long left_length, long long right_length, long long maximum_length, int resource_failure, int append_strategy)
{
    if (right_length > maximum_length) {
        return -1;
    }
    if (left_length > maximum_length - right_length) {
        return -1;
    }
    if (left_length != 0) {
        if (right_length != 0) {
            if (resource_failure) {
                return -2;
            }
        }
    }
    return left_length + right_length;
}

long long _CRISCanonical(long long left_length, long long right_length, long long maximum_length, int resource_failure, int append_strategy)
{
    if (right_length > maximum_length) {
        return -1;
    }
    if (left_length > maximum_length - right_length) {
        return -1;
    }
    if (left_length != 0) {
        if (right_length != 0) {
            if (resource_failure) {
                return -2;
            }
        }
    }
    return left_length + right_length;
}

long long _CRISFastLayout(long long left_length, long long right_length, int append_strategy)
{
    if (append_strategy) {
        return ((((((((((0) * 7 + 0)) * 7 + left_length)) * 7 + left_length)) * 7 + 0)) * 7 + right_length);
    }
    return ((((((((((0) * 7 + 0)) * 7 + left_length)) * 7 + left_length)) * 7 + 0)) * 7 + right_length);
}

long long _CRISGenericLayout(long long left_length, long long right_length, int append_strategy)
{
    return ((((((((((0) * 7 + 0)) * 7 + left_length)) * 7 + left_length)) * 7 + 0)) * 7 + right_length);
}

long long _CRISCanonicalLayout(long long left_length, long long right_length, int append_strategy)
{
    return ((((((((((0) * 7 + 0)) * 7 + left_length)) * 7 + left_length)) * 7 + 0)) * 7 + right_length);
}

unsigned long long _CRISCopyKernel(unsigned long long source0, unsigned long long source1, unsigned long long source2, unsigned long long source3, unsigned long long from_kind, unsigned long long to_kind, unsigned long long from_start, unsigned long long to_start, unsigned long long how_many)
{
    unsigned long long destination0 = 0;
    unsigned long long destination1 = 0;
    unsigned long long destination2 = 0;
    unsigned long long destination3 = 0;
    unsigned long long memcpy_destination = to_kind * to_start;
    unsigned long long memcpy_source = from_kind * from_start;
    unsigned long long memcpy_count = to_kind * how_many;
    destination0 = source0;
    destination1 = source1;
    destination2 = source2;
    destination3 = source3;
    from_start += 4;
    to_start += 4;
    return ((((((((((((((((((((((((((((((((((((((destination0) * 11 + destination1)) * 11 + destination2)) * 11 + destination3)) * 11 + from_start)) * 11 + to_start)) * 11 + memcpy_destination)) * 11 + memcpy_source)) * 11 + memcpy_count)) * 11 + 1)) * 11 + 2)) * 11 + 1)) * 11 + 4)) * 11 + 2)) * 11 + 4)) * 11 + 0)) * 11 + 0)) * 11 + 1)) * 11 + 1)) * 11 + 0);
}

unsigned long long _CRISCanonicalCopyKernel(unsigned long long source0, unsigned long long source1, unsigned long long source2, unsigned long long source3, unsigned long long from_kind, unsigned long long to_kind, unsigned long long from_start, unsigned long long to_start, unsigned long long how_many)
{
    unsigned long long destination0 = 0;
    unsigned long long destination1 = 0;
    unsigned long long destination2 = 0;
    unsigned long long destination3 = 0;
    unsigned long long memcpy_destination = to_kind * to_start;
    unsigned long long memcpy_source = from_kind * from_start;
    unsigned long long memcpy_count = to_kind * how_many;
    destination0 = source0;
    destination1 = source1;
    destination2 = source2;
    destination3 = source3;
    from_start += 4;
    to_start += 4;
    return ((((((((((((((((((((((((((((((((((((((destination0) * 11 + destination1)) * 11 + destination2)) * 11 + destination3)) * 11 + from_start)) * 11 + to_start)) * 11 + memcpy_destination)) * 11 + memcpy_source)) * 11 + memcpy_count)) * 11 + 1)) * 11 + 2)) * 11 + 1)) * 11 + 4)) * 11 + 2)) * 11 + 4)) * 11 + 0)) * 11 + 0)) * 11 + 1)) * 11 + 1)) * 11 + 0);
}

void _CRISCopyCell1To1(unsigned char *to, const unsigned char *from)
{
    *to = *from;
}
void _CRISCopyCell2To2(unsigned short *to, const unsigned short *from)
{
    *to = *from;
}
void _CRISCopyCell4To4(unsigned int *to, const unsigned int *from)
{
    *to = *from;
}
void _CRISCopyCell1To2(unsigned short *to, const unsigned char *from)
{
    *to = *from;
}
void _CRISCopyCell1To4(unsigned int *to, const unsigned char *from)
{
    *to = *from;
}
void _CRISCopyCell2To4(unsigned int *to, const unsigned short *from)
{
    *to = *from;
}

void _CRISCanonicalCopyCell1To1(unsigned char *to, const unsigned char *from)
{
    *to = *from;
}
void _CRISCanonicalCopyCell2To2(unsigned short *to, const unsigned short *from)
{
    *to = *from;
}
void _CRISCanonicalCopyCell4To4(unsigned int *to, const unsigned int *from)
{
    *to = *from;
}
void _CRISCanonicalCopyCell1To2(unsigned short *to, const unsigned char *from)
{
    *to = *from;
}
void _CRISCanonicalCopyCell1To4(unsigned int *to, const unsigned char *from)
{
    *to = *from;
}
void _CRISCanonicalCopyCell2To4(unsigned int *to, const unsigned short *from)
{
    *to = *from;
}

void _CRISCopyFour1To2(unsigned short *to, const unsigned char *from)
{
    to[0] = from[0];
    to[1] = from[1];
    to[2] = from[2];
    to[3] = from[3];
}
void _CRISCopyFour1To4(unsigned int *to, const unsigned char *from)
{
    to[0] = from[0];
    to[1] = from[1];
    to[2] = from[2];
    to[3] = from[3];
}
void _CRISCopyFour2To4(unsigned int *to, const unsigned short *from)
{
    to[0] = from[0];
    to[1] = from[1];
    to[2] = from[2];
    to[3] = from[3];
}

void _CRISCanonicalCopyFour1To2(unsigned short *to, const unsigned char *from)
{
    to[0] = from[0];
    to[1] = from[1];
    to[2] = from[2];
    to[3] = from[3];
}
void _CRISCanonicalCopyFour1To4(unsigned int *to, const unsigned char *from)
{
    to[0] = from[0];
    to[1] = from[1];
    to[2] = from[2];
    to[3] = from[3];
}
void _CRISCanonicalCopyFour2To4(unsigned int *to, const unsigned short *from)
{
    to[0] = from[0];
    to[1] = from[1];
    to[2] = from[2];
    to[3] = from[3];
}

void _CRISCopyFourObject1To2(CRISPyObject *to_object, const CRISPyObject *from_object)
{
    void *to_data;
    const void *from_data;
    CRISPyASCIIObject *to_ascii = (CRISPyASCIIObject *)to_object;
    const CRISPyASCIIObject *from_ascii = (const CRISPyASCIIObject *)from_object;
    if (to_ascii->state.compact) {
        if (to_ascii->state.ascii) {
            to_data = (void *)(to_ascii + 1);
        }
        else {
            to_data = (void *)((CRISPyCompactUnicodeObject *)to_object + 1);
        }
    }
    else {
        to_data = ((CRISPyUnicodeObject *)to_object)->data.any;
    }
    if (from_ascii->state.compact) {
        if (from_ascii->state.ascii) {
            from_data = (const void *)(from_ascii + 1);
        }
        else {
            from_data = (const void *)((const CRISPyCompactUnicodeObject *)from_object + 1);
        }
    }
    else {
        from_data = ((const CRISPyUnicodeObject *)from_object)->data.any;
    }
    unsigned short *to = (unsigned short *)to_data;
    const unsigned char *from = (const unsigned char *)from_data;
    to[0] = from[0];
    to[1] = from[1];
    to[2] = from[2];
    to[3] = from[3];
}
void _CRISCopyFourObject1To4(CRISPyObject *to_object, const CRISPyObject *from_object)
{
    void *to_data;
    const void *from_data;
    CRISPyASCIIObject *to_ascii = (CRISPyASCIIObject *)to_object;
    const CRISPyASCIIObject *from_ascii = (const CRISPyASCIIObject *)from_object;
    if (to_ascii->state.compact) {
        if (to_ascii->state.ascii) {
            to_data = (void *)(to_ascii + 1);
        }
        else {
            to_data = (void *)((CRISPyCompactUnicodeObject *)to_object + 1);
        }
    }
    else {
        to_data = ((CRISPyUnicodeObject *)to_object)->data.any;
    }
    if (from_ascii->state.compact) {
        if (from_ascii->state.ascii) {
            from_data = (const void *)(from_ascii + 1);
        }
        else {
            from_data = (const void *)((const CRISPyCompactUnicodeObject *)from_object + 1);
        }
    }
    else {
        from_data = ((const CRISPyUnicodeObject *)from_object)->data.any;
    }
    unsigned int *to = (unsigned int *)to_data;
    const unsigned char *from = (const unsigned char *)from_data;
    to[0] = from[0];
    to[1] = from[1];
    to[2] = from[2];
    to[3] = from[3];
}
void _CRISCopyFourObject2To4(CRISPyObject *to_object, const CRISPyObject *from_object)
{
    void *to_data;
    const void *from_data;
    CRISPyASCIIObject *to_ascii = (CRISPyASCIIObject *)to_object;
    const CRISPyASCIIObject *from_ascii = (const CRISPyASCIIObject *)from_object;
    if (to_ascii->state.compact) {
        if (to_ascii->state.ascii) {
            to_data = (void *)(to_ascii + 1);
        }
        else {
            to_data = (void *)((CRISPyCompactUnicodeObject *)to_object + 1);
        }
    }
    else {
        to_data = ((CRISPyUnicodeObject *)to_object)->data.any;
    }
    if (from_ascii->state.compact) {
        if (from_ascii->state.ascii) {
            from_data = (const void *)(from_ascii + 1);
        }
        else {
            from_data = (const void *)((const CRISPyCompactUnicodeObject *)from_object + 1);
        }
    }
    else {
        from_data = ((const CRISPyUnicodeObject *)from_object)->data.any;
    }
    unsigned int *to = (unsigned int *)to_data;
    const unsigned short *from = (const unsigned short *)from_data;
    to[0] = from[0];
    to[1] = from[1];
    to[2] = from[2];
    to[3] = from[3];
}

void _CRISCanonicalCopyFourObject1To2(CRISPyObject *to_object, const CRISPyObject *from_object)
{
    void *to_data;
    const void *from_data;
    CRISPyASCIIObject *to_ascii = (CRISPyASCIIObject *)to_object;
    const CRISPyASCIIObject *from_ascii = (const CRISPyASCIIObject *)from_object;
    if (to_ascii->state.compact) {
        if (to_ascii->state.ascii) {
            to_data = (void *)(to_ascii + 1);
        }
        else {
            to_data = (void *)((CRISPyCompactUnicodeObject *)to_object + 1);
        }
    }
    else {
        to_data = ((CRISPyUnicodeObject *)to_object)->data.any;
    }
    if (from_ascii->state.compact) {
        if (from_ascii->state.ascii) {
            from_data = (const void *)(from_ascii + 1);
        }
        else {
            from_data = (const void *)((const CRISPyCompactUnicodeObject *)from_object + 1);
        }
    }
    else {
        from_data = ((const CRISPyUnicodeObject *)from_object)->data.any;
    }
    unsigned short *to = (unsigned short *)to_data;
    const unsigned char *from = (const unsigned char *)from_data;
    to[0] = from[0];
    to[1] = from[1];
    to[2] = from[2];
    to[3] = from[3];
}
void _CRISCanonicalCopyFourObject1To4(CRISPyObject *to_object, const CRISPyObject *from_object)
{
    void *to_data;
    const void *from_data;
    CRISPyASCIIObject *to_ascii = (CRISPyASCIIObject *)to_object;
    const CRISPyASCIIObject *from_ascii = (const CRISPyASCIIObject *)from_object;
    if (to_ascii->state.compact) {
        if (to_ascii->state.ascii) {
            to_data = (void *)(to_ascii + 1);
        }
        else {
            to_data = (void *)((CRISPyCompactUnicodeObject *)to_object + 1);
        }
    }
    else {
        to_data = ((CRISPyUnicodeObject *)to_object)->data.any;
    }
    if (from_ascii->state.compact) {
        if (from_ascii->state.ascii) {
            from_data = (const void *)(from_ascii + 1);
        }
        else {
            from_data = (const void *)((const CRISPyCompactUnicodeObject *)from_object + 1);
        }
    }
    else {
        from_data = ((const CRISPyUnicodeObject *)from_object)->data.any;
    }
    unsigned int *to = (unsigned int *)to_data;
    const unsigned char *from = (const unsigned char *)from_data;
    to[0] = from[0];
    to[1] = from[1];
    to[2] = from[2];
    to[3] = from[3];
}
void _CRISCanonicalCopyFourObject2To4(CRISPyObject *to_object, const CRISPyObject *from_object)
{
    void *to_data;
    const void *from_data;
    CRISPyASCIIObject *to_ascii = (CRISPyASCIIObject *)to_object;
    const CRISPyASCIIObject *from_ascii = (const CRISPyASCIIObject *)from_object;
    if (to_ascii->state.compact) {
        if (to_ascii->state.ascii) {
            to_data = (void *)(to_ascii + 1);
        }
        else {
            to_data = (void *)((CRISPyCompactUnicodeObject *)to_object + 1);
        }
    }
    else {
        to_data = ((CRISPyUnicodeObject *)to_object)->data.any;
    }
    if (from_ascii->state.compact) {
        if (from_ascii->state.ascii) {
            from_data = (const void *)(from_ascii + 1);
        }
        else {
            from_data = (const void *)((const CRISPyCompactUnicodeObject *)from_object + 1);
        }
    }
    else {
        from_data = ((const CRISPyUnicodeObject *)from_object)->data.any;
    }
    unsigned int *to = (unsigned int *)to_data;
    const unsigned short *from = (const unsigned short *)from_data;
    to[0] = from[0];
    to[1] = from[1];
    to[2] = from[2];
    to[3] = from[3];
}

void _CRISCopyLoopObject1To2(CRISPyObject *to_object, const CRISPyObject *from_object, unsigned long long from_start, unsigned long long to_start, unsigned long long how_many)
{
    void *to_data;
    const void *from_data;
    CRISPyASCIIObject *to_ascii = (CRISPyASCIIObject *)to_object;
    const CRISPyASCIIObject *from_ascii = (const CRISPyASCIIObject *)from_object;
    if (to_ascii->state.compact) {
        if (to_ascii->state.ascii) {
            to_data = (void *)(to_ascii + 1);
        }
        else {
            to_data = (void *)((CRISPyCompactUnicodeObject *)to_object + 1);
        }
    }
    else {
        to_data = ((CRISPyUnicodeObject *)to_object)->data.any;
    }
    if (from_ascii->state.compact) {
        if (from_ascii->state.ascii) {
            from_data = (const void *)(from_ascii + 1);
        }
        else {
            from_data = (const void *)((const CRISPyCompactUnicodeObject *)from_object + 1);
        }
    }
    else {
        from_data = ((const CRISPyUnicodeObject *)from_object)->data.any;
    }
    unsigned short *to = (unsigned short *)to_data + to_start;
    const unsigned char *iter = (const unsigned char *)from_data + from_start;
    const unsigned char *end = iter + how_many;
    unsigned long long unrolled_count = how_many - (how_many % 4ULL);
    const unsigned char *unrolled_end = iter + unrolled_count;
    while (iter < unrolled_end) {
        to[0] = iter[0];
        to[1] = iter[1];
        to[2] = iter[2];
        to[3] = iter[3];
        iter += 4;
        to += 4;
    }
    while (iter < end) {
        *to = *iter;
        to += 1;
        iter += 1;
    }
}
void _CRISCopyLoopObject1To4(CRISPyObject *to_object, const CRISPyObject *from_object, unsigned long long from_start, unsigned long long to_start, unsigned long long how_many)
{
    void *to_data;
    const void *from_data;
    CRISPyASCIIObject *to_ascii = (CRISPyASCIIObject *)to_object;
    const CRISPyASCIIObject *from_ascii = (const CRISPyASCIIObject *)from_object;
    if (to_ascii->state.compact) {
        if (to_ascii->state.ascii) {
            to_data = (void *)(to_ascii + 1);
        }
        else {
            to_data = (void *)((CRISPyCompactUnicodeObject *)to_object + 1);
        }
    }
    else {
        to_data = ((CRISPyUnicodeObject *)to_object)->data.any;
    }
    if (from_ascii->state.compact) {
        if (from_ascii->state.ascii) {
            from_data = (const void *)(from_ascii + 1);
        }
        else {
            from_data = (const void *)((const CRISPyCompactUnicodeObject *)from_object + 1);
        }
    }
    else {
        from_data = ((const CRISPyUnicodeObject *)from_object)->data.any;
    }
    unsigned int *to = (unsigned int *)to_data + to_start;
    const unsigned char *iter = (const unsigned char *)from_data + from_start;
    const unsigned char *end = iter + how_many;
    unsigned long long unrolled_count = how_many - (how_many % 4ULL);
    const unsigned char *unrolled_end = iter + unrolled_count;
    while (iter < unrolled_end) {
        to[0] = iter[0];
        to[1] = iter[1];
        to[2] = iter[2];
        to[3] = iter[3];
        iter += 4;
        to += 4;
    }
    while (iter < end) {
        *to = *iter;
        to += 1;
        iter += 1;
    }
}
void _CRISCopyLoopObject2To4(CRISPyObject *to_object, const CRISPyObject *from_object, unsigned long long from_start, unsigned long long to_start, unsigned long long how_many)
{
    void *to_data;
    const void *from_data;
    CRISPyASCIIObject *to_ascii = (CRISPyASCIIObject *)to_object;
    const CRISPyASCIIObject *from_ascii = (const CRISPyASCIIObject *)from_object;
    if (to_ascii->state.compact) {
        if (to_ascii->state.ascii) {
            to_data = (void *)(to_ascii + 1);
        }
        else {
            to_data = (void *)((CRISPyCompactUnicodeObject *)to_object + 1);
        }
    }
    else {
        to_data = ((CRISPyUnicodeObject *)to_object)->data.any;
    }
    if (from_ascii->state.compact) {
        if (from_ascii->state.ascii) {
            from_data = (const void *)(from_ascii + 1);
        }
        else {
            from_data = (const void *)((const CRISPyCompactUnicodeObject *)from_object + 1);
        }
    }
    else {
        from_data = ((const CRISPyUnicodeObject *)from_object)->data.any;
    }
    unsigned int *to = (unsigned int *)to_data + to_start;
    const unsigned short *iter = (const unsigned short *)from_data + from_start;
    const unsigned short *end = iter + how_many;
    unsigned long long unrolled_count = how_many - (how_many % 4ULL);
    const unsigned short *unrolled_end = iter + unrolled_count;
    while (iter < unrolled_end) {
        to[0] = iter[0];
        to[1] = iter[1];
        to[2] = iter[2];
        to[3] = iter[3];
        iter += 4;
        to += 4;
    }
    while (iter < end) {
        *to = *iter;
        to += 1;
        iter += 1;
    }
}

void _CRISCanonicalCopyLoopObject1To2(CRISPyObject *to_object, const CRISPyObject *from_object, unsigned long long from_start, unsigned long long to_start, unsigned long long how_many)
{
    void *to_data;
    const void *from_data;
    CRISPyASCIIObject *to_ascii = (CRISPyASCIIObject *)to_object;
    const CRISPyASCIIObject *from_ascii = (const CRISPyASCIIObject *)from_object;
    if (to_ascii->state.compact) {
        if (to_ascii->state.ascii) {
            to_data = (void *)(to_ascii + 1);
        }
        else {
            to_data = (void *)((CRISPyCompactUnicodeObject *)to_object + 1);
        }
    }
    else {
        to_data = ((CRISPyUnicodeObject *)to_object)->data.any;
    }
    if (from_ascii->state.compact) {
        if (from_ascii->state.ascii) {
            from_data = (const void *)(from_ascii + 1);
        }
        else {
            from_data = (const void *)((const CRISPyCompactUnicodeObject *)from_object + 1);
        }
    }
    else {
        from_data = ((const CRISPyUnicodeObject *)from_object)->data.any;
    }
    unsigned short *to = (unsigned short *)to_data + to_start;
    const unsigned char *iter = (const unsigned char *)from_data + from_start;
    const unsigned char *end = iter + how_many;
    unsigned long long unrolled_count = how_many - (how_many % 4ULL);
    const unsigned char *unrolled_end = iter + unrolled_count;
    while (iter < unrolled_end) {
        to[0] = iter[0];
        to[1] = iter[1];
        to[2] = iter[2];
        to[3] = iter[3];
        iter += 4;
        to += 4;
    }
    while (iter < end) {
        *to = *iter;
        to += 1;
        iter += 1;
    }
}
void _CRISCanonicalCopyLoopObject1To4(CRISPyObject *to_object, const CRISPyObject *from_object, unsigned long long from_start, unsigned long long to_start, unsigned long long how_many)
{
    void *to_data;
    const void *from_data;
    CRISPyASCIIObject *to_ascii = (CRISPyASCIIObject *)to_object;
    const CRISPyASCIIObject *from_ascii = (const CRISPyASCIIObject *)from_object;
    if (to_ascii->state.compact) {
        if (to_ascii->state.ascii) {
            to_data = (void *)(to_ascii + 1);
        }
        else {
            to_data = (void *)((CRISPyCompactUnicodeObject *)to_object + 1);
        }
    }
    else {
        to_data = ((CRISPyUnicodeObject *)to_object)->data.any;
    }
    if (from_ascii->state.compact) {
        if (from_ascii->state.ascii) {
            from_data = (const void *)(from_ascii + 1);
        }
        else {
            from_data = (const void *)((const CRISPyCompactUnicodeObject *)from_object + 1);
        }
    }
    else {
        from_data = ((const CRISPyUnicodeObject *)from_object)->data.any;
    }
    unsigned int *to = (unsigned int *)to_data + to_start;
    const unsigned char *iter = (const unsigned char *)from_data + from_start;
    const unsigned char *end = iter + how_many;
    unsigned long long unrolled_count = how_many - (how_many % 4ULL);
    const unsigned char *unrolled_end = iter + unrolled_count;
    while (iter < unrolled_end) {
        to[0] = iter[0];
        to[1] = iter[1];
        to[2] = iter[2];
        to[3] = iter[3];
        iter += 4;
        to += 4;
    }
    while (iter < end) {
        *to = *iter;
        to += 1;
        iter += 1;
    }
}
void _CRISCanonicalCopyLoopObject2To4(CRISPyObject *to_object, const CRISPyObject *from_object, unsigned long long from_start, unsigned long long to_start, unsigned long long how_many)
{
    void *to_data;
    const void *from_data;
    CRISPyASCIIObject *to_ascii = (CRISPyASCIIObject *)to_object;
    const CRISPyASCIIObject *from_ascii = (const CRISPyASCIIObject *)from_object;
    if (to_ascii->state.compact) {
        if (to_ascii->state.ascii) {
            to_data = (void *)(to_ascii + 1);
        }
        else {
            to_data = (void *)((CRISPyCompactUnicodeObject *)to_object + 1);
        }
    }
    else {
        to_data = ((CRISPyUnicodeObject *)to_object)->data.any;
    }
    if (from_ascii->state.compact) {
        if (from_ascii->state.ascii) {
            from_data = (const void *)(from_ascii + 1);
        }
        else {
            from_data = (const void *)((const CRISPyCompactUnicodeObject *)from_object + 1);
        }
    }
    else {
        from_data = ((const CRISPyUnicodeObject *)from_object)->data.any;
    }
    unsigned int *to = (unsigned int *)to_data + to_start;
    const unsigned short *iter = (const unsigned short *)from_data + from_start;
    const unsigned short *end = iter + how_many;
    unsigned long long unrolled_count = how_many - (how_many % 4ULL);
    const unsigned short *unrolled_end = iter + unrolled_count;
    while (iter < unrolled_end) {
        to[0] = iter[0];
        to[1] = iter[1];
        to[2] = iter[2];
        to[3] = iter[3];
        iter += 4;
        to += 4;
    }
    while (iter < end) {
        *to = *iter;
        to += 1;
        iter += 1;
    }
}

void _CRISCopySameKindObject(CRISPyObject *to_object, const CRISPyObject *from_object, unsigned long long from_start, unsigned long long to_start, unsigned long long how_many)
{
    const CRISPyASCIIObject *from_ascii = (const CRISPyASCIIObject *)from_object;
    CRISPyASCIIObject *to_ascii = (CRISPyASCIIObject *)to_object;
    unsigned long long from_kind = from_ascii->state.kind;
    unsigned long long to_kind = to_ascii->state.kind;
    const void *from_data;
    void *to_data;
    if (from_ascii->state.compact) {
        if (from_ascii->state.ascii) {
            from_data = (const void *)(from_ascii + 1);
        }
        else {
            from_data = (const void *)((const CRISPyCompactUnicodeObject *)from_object + 1);
        }
    }
    else {
        from_data = ((const CRISPyUnicodeObject *)from_object)->data.any;
    }
    if (to_ascii->state.compact) {
        if (to_ascii->state.ascii) {
            to_data = (void *)(to_ascii + 1);
        }
        else {
            to_data = (void *)((CRISPyCompactUnicodeObject *)to_object + 1);
        }
    }
    else {
        to_data = ((CRISPyUnicodeObject *)to_object)->data.any;
    }
    if (from_kind == to_kind) {
        memcpy((unsigned char *)to_data + to_kind * to_start,
               (const unsigned char *)from_data + from_kind * from_start,
               to_kind * how_many);
    }
}

void _CRISCanonicalCopySameKindObject(CRISPyObject *to_object, const CRISPyObject *from_object, unsigned long long from_start, unsigned long long to_start, unsigned long long how_many)
{
    const CRISPyASCIIObject *from_ascii = (const CRISPyASCIIObject *)from_object;
    CRISPyASCIIObject *to_ascii = (CRISPyASCIIObject *)to_object;
    unsigned long long from_kind = from_ascii->state.kind;
    unsigned long long to_kind = to_ascii->state.kind;
    const void *from_data;
    void *to_data;
    if (from_ascii->state.compact) {
        if (from_ascii->state.ascii) {
            from_data = (const void *)(from_ascii + 1);
        }
        else {
            from_data = (const void *)((const CRISPyCompactUnicodeObject *)from_object + 1);
        }
    }
    else {
        from_data = ((const CRISPyUnicodeObject *)from_object)->data.any;
    }
    if (to_ascii->state.compact) {
        if (to_ascii->state.ascii) {
            to_data = (void *)(to_ascii + 1);
        }
        else {
            to_data = (void *)((CRISPyCompactUnicodeObject *)to_object + 1);
        }
    }
    else {
        to_data = ((CRISPyUnicodeObject *)to_object)->data.any;
    }
    if (from_kind == to_kind) {
        memcpy((unsigned char *)to_data + to_kind * to_start,
               (const unsigned char *)from_data + from_kind * from_start,
               to_kind * how_many);
    }
}

int _CRISResizeAllocatorClassify(void *context, void *pointer, CRIS_size_t new_size)
{
    void *result = _CRISObjectReallocCallback(
        context, pointer, new_size);
    if (result == (void *)0) {
        return 1;
    }
    return 0;
}
