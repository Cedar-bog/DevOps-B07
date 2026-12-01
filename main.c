#include <stdio.h>
#include <stdlib.h>

#include "policy.h"
#include "shipping.h"

int main(int argc, char **argv) {
    if (argc != 2) {
        fputs("usage: app WEIGHT\n", stderr);
        return 2;
    }

    char *end = NULL;
    long weight = strtol(argv[1], &end, 10);
    if (*end != '\0' || weight < 1 || weight > 100) {
        fputs("weight must be between 1 and 100\n", stderr);
        return 2;
    }

    int cost = base_shipping_cost((int)weight);
    if (weight >= HEAVY_PARCEL_WEIGHT) {
        cost += HEAVY_PARCEL_FEE;
    }
    printf("%d\n", cost);
    return 0;
}
