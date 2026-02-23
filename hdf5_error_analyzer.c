#include "hdf5_error_analyzer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_ERRORS 1000

static io_error_record_t error_log[MAX_ERRORS];
static int error_count = 0;
static FILE *log_fp = NULL;

int init_error_logging(const char *log_file) {
	if (!log_file) return -1;
	log_fp = fopen(log_file, "w");
	if (!log_fp) {
		perror("fopen");
		return -1;
	}
	fprintf(log_fp, "timestamp,error_type,file_path,size,offset,error_code\n");
	return 0;
}

void log_io_error(io_error_type_t type, const char *path, size_t size, off_t offset, int err) {
	if (error_count >= MAX_ERRORS) return;

	io_error_record_t *rec = &error_log[error_count++];
	rec->timestamp = time(NULL);
	rec->error_type = type;
	rec->file_path = path;
	rec->size = size;
	rec->offset = offset;
	rec->error_code = err;

	if (log_fp) {
		fprintf(log_fp, "%ld,%d,%s,%zu,%ld,%d\n",
			rec->timestamp, rec->error_type, rec->file_path, 
			rec->size, rec->offset,     // ← off_t stored here
			rec->error_code);
		fflush(log_fp);
	}

	fprintf(stderr, "[ERROR LOG] Type=%d Path=%s Size=%zu Offset=%ld\n", 
		type, path, size, offset);
}

void generate_error_report(const char *output_file) {
	FILE *report = fopen(output_file, "w");
	if (!report) {
		perror("fopen report");
		return;
	}

	fprintf(report, "=== HDF5 I/O Error Report ===\n");
	fprintf(report, "Total errors: %d\n\n", error_count);

	int read_errors = 0, write_errors = 0, timeout_errors = 0;

	for (int i = 0; i < error_count; i++) {
		io_error_record_t *rec = &error_log[i];
		
		if (rec->error_type == IO_READ_ERROR) read_errors++;
		else if (rec->error_type == IO_WRITE_ERROR) write_errors++;
		else if (rec->error_type == IO_TIMEOUT) timeout_errors++;

		fprintf(report, "[%ld] Type=%d Path=%s Size=%zu Offset=%ld Err=%d\n",
			rec->timestamp, rec->error_type, rec->file_path,
			rec->size, rec->offset, rec->error_code);
	}

	fprintf(report, "\n=== Summary ===\n");
	fprintf(report, "Read errors: %d\n", read_errors);
	fprintf(report, "Write errors: %d\n", write_errors);
	fprintf(report, "Timeout errors: %d\n", timeout_errors);

	fclose(report);
}

void cleanup_error_logging() {
	if (log_fp) {
		fclose(log_fp);
		log_fp = NULL;
	}
}
