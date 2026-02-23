#include "hdf5_fault_injector.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>

typedef struct {
    const char *test_name;
    fault_type_t fault_type;
    const char *test_file;
} test_case_t;

void run_test(test_case_t *test) {
    printf("\n========================================\n");
    printf("Test: %s\n", test->test_name);
    printf("========================================\n");
    
    /* Initialize fault injection */
    fault_inject_init(test->fault_type);
    
    /* Inject fault before h5dump reads */
    fault_config_t config = {
        .type = test->fault_type,
        .offset = (test->fault_type == FAULT_SIGNATURE) ? 0 : 8,
        .num_bytes = 4
    };
    
    if (test->fault_type != FAULT_NONE) {
        printf("[INJECT] Injecting fault type %d into %s\n", 
               test->fault_type, test->test_file);
        inject_fault_path(test->test_file, &config);
    }
    
    /* Run h5dump (simulating FUSE passthrough read) */
    printf("[RUN] Executing h5dump...\n");
    run_h5dump_with_logging(test->test_file, NULL);
    
    fault_inject_cleanup();
    printf("\n");
}

int main(int argc, char *argv[]) {
    printf("HDF5 Fault Injection with FUSE Passthrough Testing\n");
    printf("=====================================================\n\n");

    test_case_t tests[] = {
        {"Normal HDF5 file", FAULT_NONE, "test_normal.h5"},
        {"Corrupted signature", FAULT_SIGNATURE, "test_sig_corrupt.h5"},
        {"Corrupted header", FAULT_HEADER, "test_header_corrupt.h5"},
        {"Corrupted data", FAULT_DATA, "test_data_corrupt.h5"},
    };

    int num_tests = sizeof(tests) / sizeof(tests[0]);

    for (int i = 0; i < num_tests; i++) {
        run_test(&tests[i]);
    }

    printf("========================================\n");
    printf("All tests completed!\n");
    printf("========================================\n");

    return 0;
}
