#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <stdbool.h>

static int fi_fail_rate = 0;
static int fi_delay_ms = 0;
static int fi_drop_writes = 0;
bool fi_permanent_write = false;
float fi_transient_write_error_rate = 0.0;

/* Simple JSON parser for fault injection config */
static int parse_fault_injection_config(const char *config_path)
{
	FILE *f = fopen(config_path, "r");
	if (!f) {
		fprintf(stderr, "Warning: Could not open config file '%s'\n", config_path);
		return -1;
	}

	if (fseek(f, 0, SEEK_END) != 0) {
		fclose(f);
		return -1;
	}
	long sz = ftell(f);
	if (sz < 0) {
		fclose(f);
		return -1;
	}
	rewind(f);

	char *buf = malloc(sz + 1);
	if (!buf) {
		fclose(f);
		return -1;
	}
	if (fread(buf, 1, sz, f) != (size_t)sz) {
		free(buf);
		fclose(f);
		return -1;
	}
	buf[sz] = '\0';
	fclose(f);

	/* Parse fault_injection section using simple string search */
	char *fi_start = strstr(buf, "\"fault_injection\"");
	if (!fi_start) {
		free(buf);
		return -1;
	}

	/* Extract delay_ms */
	char *delay_key = strstr(fi_start, "\"delay_ms\"");
	if (delay_key) {
		sscanf(delay_key, "\"delay_ms\": %d", &fi_delay_ms);
	}

	/* Extract fail_rate */
	char *fail_key = strstr(fi_start, "\"fail_rate\"");
	if (fail_key) {
		sscanf(fail_key, "\"fail_rate\": %d", &fi_fail_rate);
	}

	/* Extract transient_write_error_rate */
	char *transient_key = strstr(fi_start, "\"transient_write_error_rate\"");
	if (transient_key) {
		sscanf(transient_key, "\"transient_write_error_rate\": %f", &fi_transient_write_error_rate);
	}

	/* Extract permanent_write */
	char *perm_key = strstr(fi_start, "\"permanent_write\"");
	if (perm_key) {
		char *value_start = strchr(perm_key, ':');
		if (value_start) {
			while (*value_start && (*value_start == ':' || isspace(*value_start))) {
				value_start++;
			}
			fi_permanent_write = (strncmp(value_start, "true", 4) == 0);
		}
	}

	/* Extract drop_writes */
	char *drop_key = strstr(fi_start, "\"drop_writes\"");
	if (drop_key) {
		sscanf(drop_key, "\"drop_writes\": %d", &fi_drop_writes);
	}

	free(buf);
	fprintf(stderr, "Loaded fault injection config from %s\n", config_path);
	return 0;
}

int main(int argc, char *argv[])
{
	if (argc < 2) {
		fprintf(stderr, "Usage: %s <config.json>\n", argv[0]);
		return 1;
	}

	fprintf(stderr, "Testing JSON parser with %s\n", argv[1]);
	if (parse_fault_injection_config(argv[1]) == 0) {
		printf("Parsed values:\n");
		printf("  delay_ms: %d\n", fi_delay_ms);
		printf("  fail_rate: %d\n", fi_fail_rate);
		printf("  transient_write_error_rate: %.3f\n", fi_transient_write_error_rate);
		printf("  permanent_write: %s\n", fi_permanent_write ? "true" : "false");
		printf("  drop_writes: %d\n", fi_drop_writes);
		return 0;
	} else {
		fprintf(stderr, "Failed to parse config\n");
		return 1;
	}
}
