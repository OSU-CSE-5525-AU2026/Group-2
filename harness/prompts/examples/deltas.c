#include <stdlib.h>

double *func0(const double *x, int n, int *out_n) {
    double *diffs = malloc(n * sizeof(double));
    *out_n = 0;
    for (int i = 1; i < n; i++)
        diffs[(*out_n)++] = x[i] - x[i - 1];
    return diffs;
}
