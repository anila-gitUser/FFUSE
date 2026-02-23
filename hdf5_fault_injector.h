#ifndef HDF5_FAULT_INJECTOR_H
#define HDF5_FAULT_INJECTOR_H

#include <stdint.h>

typedef enum {
    FAULT_NONE = 0,
    FAULT_SIGNATURE = 1,
    FAULT_HEADER = 2,
    FAULT_TRUNCATE = 3,
    FAULT_DATA = 4
} fault_type_t;

typedef struct {
    fault_type_t type;
    uint32_t offset;
    uint32_t num_bytes;
} fault_config_t;

/* Initialize fault injection configuration */
int fault_inject_init(fault_type_t type);

/* Inject fault into file descriptor or path */
int inject_fault_fd(int fd, fault_config_t *config);
int inject_fault_path(const char *path, fault_config_t *config);

/* Run h5dump and capture output */
int run_h5dump_with_logging(const char *h5_file, const char *log_file);

/* Cleanup */
void fault_inject_cleanup();

#endif
