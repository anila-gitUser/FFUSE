#ifndef HDF5_ERROR_ANALYZER_H
#define HDF5_ERROR_ANALYZER_H

#include <time.h>
#include <sys/types.h>

typedef enum {
	IO_READ_ERROR,
	IO_WRITE_ERROR,
	IO_TIMEOUT,
	IO_PARTIAL_READ,
	IO_PARTIAL_WRITE
} io_error_type_t;

typedef struct {
	time_t timestamp;
	io_error_type_t error_type;
	const char *file_path;
	size_t size;
	off_t offset;
	int error_code;
} io_error_record_t;

/* Log I/O error */
void log_io_error(io_error_type_t type, const char *path, size_t size, off_t offset, int err);

/* Generate error report */
void generate_error_report(const char *output_file);

/* Initialize error logging */
int init_error_logging(const char *log_file);

/* Cleanup */
void cleanup_error_logging();

#endif
