/* Helpers shared by the libquag sources (not part of the API). */
#ifndef QUAG_INTERNAL_H
#define QUAG_INTERNAL_H

#include "quag.h"

/* Output into a caller buffer: counts every byte, writes what fits, always NUL-terminates (cap > 0). */
typedef struct qw { char *out; size_t cap; size_t len; } qw;

qw qw_new(char *out, size_t cap);
void qw_put(qw *w, const char *s, size_t n);
void qw_cstr(qw *w, const char *s);
void qw_u64(qw *w, uint64_t v);
void qw_i64(qw *w, int64_t v);
/* `v` with `decimals` digits after the point, rounded half away from zero, the same on every platform. */
void qw_fixed(qw *w, double v, int decimals, bool plus_sign);
/* As qw_fixed, then trailing zeros (and a bare point) dropped. */
void qw_fixed_trim(qw *w, double v, int decimals);
size_t qw_end(qw *w);

/* Decodes one UTF-8 character at s[*i] (invalid bytes → U+FFFD, one byte), advancing *i. */
uint32_t q_utf8_next(const char *s, size_t len, size_t *i);
/* Cells one character takes. */
size_t q_char_width(uint32_t c);

#endif
