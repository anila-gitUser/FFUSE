#include "hdf5_fault_injector.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>

static fault_config_t g_fault_config = {FAULT_NONE, 0, 0};

int fault_inject_init(fault_type_t type) {
    g_fault_config.type = type;
    return 0;
}

int inject_fault_fd(int fd, fault_config_t *config) {
    if (!config || config->type == FAULT_NONE) {
        return 0;
    }

    unsigned char buffer[512];
    //ssize_t bytes_read;

    lseek(fd, config->offset, SEEK_SET);
    
    switch (config->type) {
        case FAULT_SIGNATURE:
            /* Corrupt first 8 bytes (HDF5 signature) */
            write(fd, "\0" "BADDATA", 8);
            fprintf(stderr, "[FAULT] Corrupted HDF5 signature\n");
            break;
            
        case FAULT_HEADER:
            /* Corrupt header bytes */
            memset(buffer, 0xFF, config->num_bytes);
            write(fd, buffer, config->num_bytes);
            fprintf(stderr, "[FAULT] Corrupted %u bytes at offset %u\n", 
                    config->num_bytes, config->offset);
            break;
            
        case FAULT_DATA:
            /* Corrupt data chunk */
            unsigned char bad_data[] = {0xDE, 0xAD, 0xBE, 0xEF};
            write(fd, bad_data, sizeof(bad_data));
            fprintf(stderr, "[FAULT] Corrupted data chunk at offset %u\n", 
                    config->offset);
            break;
            
        default:
            return -1;
    }
    
    return 0;
}

int inject_fault_path(const char *path, fault_config_t *config) {
    if (!path || !config || config->type == FAULT_NONE) {
        return -1;
    }

    int fd = open(path, O_RDWR);
    if (fd < 0) {
        perror("open");
        return -1;
    }

    int ret = inject_fault_fd(fd, config);
    close(fd);
    return ret;
}

int run_h5dump_with_logging(const char *h5_file, const char *log_file) {
    if (!h5_file) {
        return -1;
    }

    FILE *cmd_pipe, *log_fp = NULL;
    char command[512];
    char buffer[256];

    if (log_file) {
        log_fp = fopen(log_file, "w");
        if (!log_fp) {
            perror("fopen log");
            return -1;
        }
    }

    snprintf(command, sizeof(command), "h5dump %s 2>&1", h5_file);
    cmd_pipe = popen(command, "r");
    
    if (!cmd_pipe) {
        perror("popen");
        if (log_fp) fclose(log_fp);
        return -1;
    }

    while (fgets(buffer, sizeof(buffer), cmd_pipe) != NULL) {
        if (log_fp) {
            fprintf(log_fp, "%s", buffer);
        }
        fprintf(stdout, "%s", buffer);
    }

    int exit_status = pclose(cmd_pipe);
    
    if (log_fp) {
        fclose(log_fp);
    }

    return exit_status;
}

void fault_inject_cleanup() {
    memset(&g_fault_config, 0, sizeof(g_fault_config));
}
