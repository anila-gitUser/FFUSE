/*
  FUSE: Filesystem in Userspace
  Copyright (C) 2001-2007  Miklos Szeredi <miklos@szeredi.hu>
  Copyright (C) 2011       Sebastian Pipping <sebastian@pipping.org>

  This program can be distributed under the terms of the GNU GPLv2.
  See the file GPL2.txt.
*/

/** @file
 *
 * This file system mirrors the existing file system hierarchy of the
 * system, starting at the root file system. This is implemented by
 * just "passing through" all requests to the corresponding user-space
 * libc functions. Its performance is terrible.
 *
 * Compile with
 *
 *     gcc -Wall passthrough.c `pkg-config fuse3 --cflags --libs` -o passthrough
 *
 * ## Source code ##
 * \include passthrough.c
 */


#define FUSE_USE_VERSION FUSE_MAKE_VERSION(3, 18)

#define _GNU_SOURCE
#define HAVE_UTIMENSAT 1

#ifdef linux
/* For pread()/pwrite()/utimensat() */
#define _XOPEN_SOURCE 700
#endif

#include <fuse.h>
#include <stdio.h>
#include <string.h>
#include <stdbool.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <dirent.h>
#include <errno.h>
#include <sys/time.h>
#include <ctype.h>
#include <signal.h>
#ifdef HAVE_SETXATTR
#include <sys/xattr.h>
#endif

#include "passthrough_helpers.h"
#include "hdf5_fault_injector.h"
#include <stdlib.h>
#include <time.h>
#include <limits.h>

static int fi_fail_rate = 0;      // percentage (0–100)
static int fi_delay_ms = 0;       // artificial delay
static int fi_drop_writes = 0;    // int or boolean???
bool fi_permanent_write = false;
float fi_transient_write_error_rate = 0.0;
bool fi_silent_corruption = false;  // Initialize to false
float fi_corruption_rate = 0.0;   // bit corruption rate (0.0 - 1.0)
static int fi_error_code = 0;     // specific error code to inject (0 = none)
static int fi_short_read_bytes = 0;    // bytes to short reads by (0 = none)
static int fi_short_write_bytes = 0;   // bytes to short writes by (0 = none)

/* Simple JSON parser for fault injection config */
static int parse_fault_injection_config(const char *config_path)
{
	fprintf(stderr, "[CONFIG] Attempting to load config from: '%s'\n", config_path);
	FILE *f = fopen(config_path, "r");
	if (!f) {
		fprintf(stderr, "[CONFIG] Failed to open config file '%s'\n", config_path);
		fprintf(stderr, "[CONFIG] Current working directory: ");
		char cwd[PATH_MAX];
		if (getcwd(cwd, sizeof(cwd)) != NULL) {
			fprintf(stderr, "%s\n", cwd);
		} else {
			fprintf(stderr, "unknown\n");
		}
		return -1;
	}
	fprintf(stderr, "[CONFIG] Successfully opened config file '%s'\n", config_path);

	/* Read entire file */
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
			/* Skip whitespace and ':' */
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

/* Extract silent_corruption */
	char *silent_key = strstr(fi_start, "\"silent_corruption\"");
	if (silent_key) {
		char *value_start = strchr(silent_key, ':');
		if (value_start) {
			while (*value_start && (*value_start == ':' || isspace(*value_start))) {
				value_start++;
			}
			int silent_value = (strncmp(value_start, "true", 4) == 0) || (strncmp(value_start, "1", 1) == 0);
			fi_silent_corruption = silent_value;
			fprintf(stderr, "[CONFIG] Silent corruption set to: %s\n", silent_value ? "true" : "false");
		}
	}

	/* Extract corruption_rate */
	char *corruption_rate_key = strstr(fi_start, "\"corruption_rate\"");
	if (corruption_rate_key) {
		sscanf(corruption_rate_key, "\"corruption_rate\": %f", &fi_corruption_rate);
		fprintf(stderr, "[CONFIG] Corruption rate set to: %f (%.2f%%)\n", fi_corruption_rate, fi_corruption_rate * 100.0);
	}

/* Extract error_code */
	char *error_code_key = strstr(fi_start, "\"error_code\"");
	if (error_code_key) {
		sscanf(error_code_key, "\"error_code\": %d", &fi_error_code);
	}

	/* Extract short_read_bytes */
	char *short_read_key = strstr(fi_start, "\"short_read_bytes\"");
	if (short_read_key) {
		sscanf(short_read_key, "\"short_read_bytes\": %d", &fi_short_read_bytes);
	}

	/* Extract short_write_bytes */
	char *short_write_key = strstr(fi_start, "\"short_write_bytes\"");
	if (short_write_key) {
		sscanf(short_write_key, "\"short_write_bytes\": %d", &fi_short_write_bytes);
	}

	free(buf);
	fprintf(stderr, "Loaded fault injection config from %s\n", config_path);
	return 0;
}

static char startup_cwd[PATH_MAX] = "";
static char active_config_path[PATH_MAX] = "";

static void sighup_handler(int sig)
{
	(void)sig;  // Unused parameter
	
	fprintf(stderr, "\n[SIGHUP] Reloading fault injection configuration from %s\n", active_config_path[0] ? active_config_path : "config/args_baseline.json");
	
	if (parse_fault_injection_config(active_config_path[0] ? active_config_path : "config/args_baseline.json") == 0) {
		fprintf(stderr, "[SIGHUP] Configuration reloaded successfully\n");
	} else {
		fprintf(stderr, "[SIGHUP] Failed to reload configuration\n");
	}
}

static void fi_init(void)
{
	struct sigaction sa;
	
	sa.sa_handler = sighup_handler;
	sigemptyset(&sa.sa_mask);
	sa.sa_flags = SA_RESTART;
	sigaction(SIGHUP, &sa, NULL);
	
	char startup_args[PATH_MAX] = "";
	/* build startup_args safely */
	size_t needed = strlen(startup_cwd) + 1 + strlen("config/args_baseline.json"); /* +1 for '/' */
	if (needed < sizeof(startup_args)) {
		int ret = snprintf(startup_args, sizeof(startup_args), "%s/config/args_baseline.json", startup_cwd);
		if (ret < 0 || (size_t)ret >= sizeof(startup_args)) {
			/* snprintf failed or truncated unexpectedly; treat as not found */
			startup_args[0] = '\0';
		}
	} else {
		/* path would overflow buffer -> don't use it */
		startup_args[0] = '\0';
	}

	const char *env_config = getenv("FI_CONFIG_PATH");
	fprintf(stderr, "[CONFIG] FI_CONFIG_PATH environment variable: %s\n", 
	        env_config ? env_config : "not set");
	
	const char *config_paths[] = {
		env_config ? env_config : NULL,
		"config/args_silent_corruption.json",        // silent corruption configuration
		"config/args_baseline.json",                 // default configuration
		NULL
	};

	for (int i = 0; config_paths[i] != NULL; i++) {
		if (config_paths[i] == NULL)
			continue;
		fprintf(stderr, "[CONFIG] Trying config path [%d]: '%s'\n", i, config_paths[i]);
		if (parse_fault_injection_config(config_paths[i]) == 0) {
			strncpy(active_config_path, config_paths[i], sizeof(active_config_path) - 1);
			active_config_path[sizeof(active_config_path) - 1] = '\0';
			fprintf(stderr, "[CONFIG] Successfully loaded fault injection config from: %s\n", active_config_path);
			break;  // Successfully loaded, stop searching
		}
	}

	if (active_config_path[0] == '\0') {
		strncpy(active_config_path, "config/args_baseline.json", sizeof(active_config_path) - 1);
		active_config_path[sizeof(active_config_path) - 1] = '\0';
		fprintf(stderr, "[CONFIG] Warning: No config loaded, using default: %s\n", active_config_path);
	} else {
		fprintf(stderr, "[CONFIG] Active config path: %s\n", active_config_path);
	}

	// /* Environment variables override config file */
	// if (getenv("FI_DELAY_MS")) {
	// 	fi_delay_ms = atoi(getenv("FI_DELAY_MS"));
	// }
	// if (getenv("FI_FAIL_RATE")) {
	// 	fi_fail_rate = atoi(getenv("FI_FAIL_RATE"));
	// }
	// if (getenv("FI_TRANSIENT_WRITE_ERROR_RATE")) {
	// 	fi_transient_write_error_rate = atof(getenv("FI_TRANSIENT_WRITE_ERROR_RATE"));
	// }
	// if (getenv("FI_PERMANENT_WRITE")) {
	// 	fi_permanent_write = (getenv("FI_PERMANENT_WRITE") != NULL);
	// }
	// if (getenv("FI_DROP_WRITES")) {
	// 	fi_drop_writes = atoi(getenv("FI_DROP_WRITES"));
	// }

fprintf(stderr,
	"Fault Injection settings:\n"
	"  FI_DELAY_MS=%d\n"
     "  FI_FAIL_RATE=%d\n"
     "  FI_DROP_WRITES=%s\n"
     "  FI_TRANSIENT_WRITE_ERROR_RATE=%.3f\n"
     "  FI_SILENT_CORRUPTION=%s\n"
     "  FI_CORRUPTION_RATE=%.4f\n"
     "  FI_ERROR_CODE=%d\n"
     "  FI_SHORT_READ_BYTES=%d\n"
     "  FI_SHORT_WRITE_BYTES=%d\n",
	fi_delay_ms,
	fi_fail_rate,
	fi_drop_writes ? "true" : "false",
	fi_transient_write_error_rate,
	fi_silent_corruption ? "true" : "false",
	fi_corruption_rate,
	fi_error_code,
	fi_short_read_bytes,
	fi_short_write_bytes);
}


static int fill_dir_plus = 0;
static int readdir_zero_ino;

static int should_fail_permanent_write(void)
{
    if (fi_fail_rate <= 0){
        return 0;
	}
	int random_value = rand() % 100;
	fprintf(stderr, "random_value in should_fail_permanent_write() =%d\n", random_value);
    return random_value < fi_fail_rate;
}

static inline bool should_fail_transient_write_error(double p) {
    return ((double)rand() / RAND_MAX) < p;
}

static int maybe_delay(void)
{
    if (fi_delay_ms > 0) {
        usleep(fi_delay_ms * 1000);
        fprintf(stderr, "FI Delayed writing! \n");
    }
	return 0; // It should not return -EIO on completion, 0 means success
}

static void *xmp_init(struct fuse_conn_info *conn,
		      struct fuse_config *cfg)
{
	(void) conn;
	cfg->use_ino = !readdir_zero_ino;

	/* parallel_direct_writes feature depends on direct_io features.
	   To make parallel_direct_writes valid, need either set cfg->direct_io
	   in current function (recommended in high level API) or set fi->direct_io
	   in xmp_create() or xmp_open(). */
	// cfg->direct_io = 1;
	  /* cfg->parallel_direct_writes not available in libfuse 3.14 */


	/* Pick up changes from lower filesystem right away. This is
	   also necessary for better hardlink support. When the kernel
	   calls the unlink() handler, it does not know the inode of
	   the to-be-removed entry and can therefore not invalidate
	   the cache of the associated inode - resulting in an
	   incorrect st_nlink value being reported for any remaining
	   hardlinks to this inode. */
	if (!cfg->auto_cache) {
		cfg->entry_timeout = 0;
		cfg->attr_timeout = 0;
		cfg->negative_timeout = 0;
	}
	fi_init();

   	srand(time(NULL));
	return NULL;
}

static int xmp_getattr(const char *path, struct stat *stbuf,
		       struct fuse_file_info *fi)
{
	(void) fi;
	int res;

	res = lstat(path, stbuf);
	if (res == -1)
		return -errno;

	return 0;
}

static int xmp_access(const char *path, int mask)
{
	int res;

	res = access(path, mask);
	if (res == -1)
		return -errno;

	return 0;
}

static int xmp_readlink(const char *path, char *buf, size_t size)
{
	int res;

	res = readlink(path, buf, size - 1);
	if (res == -1)
		return -errno;

	buf[res] = '\0';
	return 0;
}


static int xmp_readdir(const char *path, void *buf, fuse_fill_dir_t filler,
		       off_t offset, struct fuse_file_info *fi,
		       enum fuse_readdir_flags flags)
{
	DIR *dp;
	struct dirent *de;

	(void) offset;
	(void) fi;
	(void) flags;

	dp = opendir(path);
	if (dp == NULL)
		return -errno;

	while ((de = readdir(dp)) != NULL) {
		struct stat st;
		if (fill_dir_plus) {
			fstatat(dirfd(dp), de->d_name, &st,
				AT_SYMLINK_NOFOLLOW);
		} else {
			memset(&st, 0, sizeof(st));
			st.st_ino = de->d_ino;
			st.st_mode = de->d_type << 12;
		}
		if (readdir_zero_ino)
			st.st_ino = 0;
		if (filler(buf, de->d_name, &st, 0, fill_dir_plus))
			break;
	}

	closedir(dp);
	return 0;
}

static int xmp_mknod(const char *path, mode_t mode, dev_t rdev)
{
	int res;

	res = mknod_wrapper(AT_FDCWD, path, NULL, mode, rdev);
	if (res == -1)
		return -errno;

	return 0;
}

static int xmp_mkdir(const char *path, mode_t mode)
{
	int res;

	res = mkdir(path, mode);
	if (res == -1)
		return -errno;

	return 0;
}

static int xmp_unlink(const char *path)
{
	int res;

	res = unlink(path);
	if (res == -1)
		return -errno;

	return 0;
}

static int xmp_rmdir(const char *path)
{
	int res;

	res = rmdir(path);
	if (res == -1)
		return -errno;

	return 0;
}

static int xmp_symlink(const char *from, const char *to)
{
	int res;

	res = symlink(from, to);
	if (res == -1)
		return -errno;

	return 0;
}

static int xmp_rename(const char *from, const char *to, unsigned int flags)
{
	int res;

	if (flags)
		return -EINVAL;

	res = rename(from, to);
	if (res == -1)
		return -errno;

	return 0;
}

static int xmp_link(const char *from, const char *to)
{
	int res;

	res = link(from, to);
	if (res == -1)
		return -errno;

	return 0;
}

static int xmp_chmod(const char *path, mode_t mode,
		     struct fuse_file_info *fi)
{
	(void) fi;
	int res;

	res = chmod(path, mode);
	if (res == -1)
		return -errno;

	return 0;
}

static int xmp_chown(const char *path, uid_t uid, gid_t gid,
		     struct fuse_file_info *fi)
{
	(void) fi;
	int res;

	res = lchown(path, uid, gid);
	if (res == -1)
		return -errno;

	return 0;
}

static int xmp_truncate(const char *path, off_t size,
			struct fuse_file_info *fi)
{
	int res;

	if (fi != NULL)
		res = ftruncate(fi->fh, size);
	else
		res = truncate(path, size);
	if (res == -1)
		return -errno;

	return 0;
}

#ifdef HAVE_UTIMENSAT
static int xmp_utimens(const char *path, const struct timespec ts[2],
		       struct fuse_file_info *fi)
{
	(void) fi;
	int res;

	/* don't use utime/utimes since they follow symlinks */
	res = utimensat(0, path, ts, AT_SYMLINK_NOFOLLOW);
	if (res == -1)
		return -errno;

	return 0;
}
#endif

static int xmp_create(const char *path, mode_t mode,
		      struct fuse_file_info *fi)
{
	int res;

	res = open(path, fi->flags, mode);
	if (res == -1)
		return -errno;

	fi->fh = res;
	return 0;
}

static int xmp_open(const char *path, struct fuse_file_info *fi)
{
	int res;

	res = open(path, fi->flags);
	if (res == -1)
		return -errno;

        /* Enable direct_io when open has flags O_DIRECT to enjoy the feature
        parallel_direct_writes (i.e., to get a shared lock, not exclusive lock,
        for writes to the same file). */
	if (fi->flags & O_DIRECT) {
		fi->direct_io = 1;
		//fi->parallel_direct_writes = 1; not available in libfuse  3.14.0
	}

	fi->fh = res;
	return 0;
}

static int xmp_read(const char *path, char *buf, size_t size, off_t offset,
		    struct fuse_file_info *fi)
{
	int fd;
	int res;

	if(fi == NULL)
		fd = open(path, O_RDWR);  // Open read-write for silent corruption support
	else
		fd = fi->fh;
	
	if (fd == -1)
		return -errno;

	// Fault injection logic for reads
	fprintf(stderr, "[FI] xmp_read(...) path=%s, size=%zu, offset=%ld\n", path, size, offset);
	
	// FI: Delay on reads
	if (fi_delay_ms) {
		fprintf(stderr, "[FI] Adding read delay: %dms\n", fi_delay_ms);
		maybe_delay();
	}

	// FI: Specific error code injection if set
	if (fi_error_code > 0) {
		fprintf(stderr, "[FI] INJECTING ERROR CODE: %d (EIO=%d, EAGAIN=%d, EINTR=%d, ENOMEM=%d, ENOSPC=%d)\n",
			fi_error_code, EIO, EAGAIN, EINTR, ENOMEM, ENOSPC);
		if(fi == NULL) close(fd);
		return -fi_error_code;
	}

	// FI: Fail read permanently on fail_rate
	if (fi_fail_rate > 0 && should_fail_permanent_write()) {
		int error_to_return = EIO;
		fprintf(stderr, "[FI] READ FAILED: %d (fail_rate=%d%%)\n", error_to_return, fi_fail_rate);
		if(fi == NULL) close(fd);
		return -error_to_return;
	}

	// FI: Transient read errors
	if (fi_transient_write_error_rate > 0 &&
		should_fail_transient_write_error(fi_transient_write_error_rate)) {
		int error_to_return = EINTR;  // Use EINTR for transient errors
		fprintf(stderr, "[FI] TRANSIENT READ ERROR: %d (rate=%.3f)\n", error_to_return, fi_transient_write_error_rate);
		if(fi == NULL) close(fd);
		return -error_to_return;
	}

	// FI: Short read - return fewer bytes than requested
	if (fi_short_read_bytes > 0 && (int)size > fi_short_read_bytes) {
		// Read the actual amount, then return less than requested
		res = pread(fd, buf, size, offset);
		if (res == -1) {
			res = -errno;
		} else {
			// Return fewer bytes than we actually read
			int short_size = res - fi_short_read_bytes;
			if (short_size < 0)
				short_size = 0;
			fprintf(stderr, "[FI] SHORT READ: requested=%zu, read=%d, returning=%d (short by=%d bytes)\n",
				size, res, short_size, fi_short_read_bytes);
			res = short_size;
		}
	} else {
		res = pread(fd, buf, size, offset);
		if (res == -1)
			res = -errno;
	}

	// FI: Silent data corruption - corrupt file on disk (for .h5, .pt files and LAMMPS checkpoints)
	bool should_corrupt = false;
	if (fi_silent_corruption && res > 0) {
		const char *basename = strrchr(path, '/');
		basename = basename ? basename + 1 : path;
		should_corrupt = (strstr(path, ".h5") != NULL) ||
		                 (strstr(path, ".pt") != NULL) ||
		                 (strncmp(basename, "restart.", 8) == 0);  // LAMMPS restart files
	}
	if (should_corrupt) {
		if (rand() % 1000 < (int)(fi_corruption_rate * 1000)) {  // Use corruption_rate setting
			// Corrupt bytes in the backing file, not just the buffer
			off_t file_corrupt_offset = offset + 10 + (rand() % (res > 20 ? res - 20 : 10));
			unsigned int num_bytes = 1 + (rand() % 4);  // 1-4 bytes
			unsigned char bad_data[] = {0xDE, 0xAD, 0xBE, 0xEF};
			
			// Open file separately for writing corruption
			int corruption_fd = open(path, O_RDWR);
			if (corruption_fd == -1) {
				fprintf(stderr, "[FI] SILENT CORRUPTION: Failed to open file for corruption: %s\n", path);
				perror("open");
			} else {
				fprintf(stderr, "[FI] SILENT CORRUPTION: Opening separate fd for corruption\n");
				
				// Write corruption to the backing file using separate FD
				off_t lseek_result = lseek(corruption_fd, file_corrupt_offset, SEEK_SET);
				if (lseek_result == -1) {
					fprintf(stderr, "[FI] SILENT CORRUPTION: lseek failed at offset %ld\n", (long)file_corrupt_offset);
					perror("lseek");
				} else {
					fprintf(stderr, "[FI] SILENT CORRUPTION: lseek succeeded to offset %ld\n", (long)lseek_result);
				}
				
				ssize_t written_signed = write(corruption_fd, bad_data, num_bytes);
				size_t written = (written_signed >= 0) ? (size_t)written_signed : 0;
				
				fprintf(stderr, "[FI] SILENT CORRUPTION: write() returned %zd (requested %u bytes)\n", 
					written_signed, num_bytes);
					
				if (written_signed == -1) {
					perror("write");
				}
				
				close(corruption_fd);  // Close the separate corruption fd
				
				if (written > 0) {
					fprintf(stderr, "[FI] SILENT CORRUPTION: corrupted %zu bytes at file offset %ld (read offset=%lu, read res=%d)\n",
						written, (long)file_corrupt_offset, (unsigned long)offset, res);
					
					// Update the buffer to match the corruption we just wrote
					if (file_corrupt_offset >= offset && 
					    file_corrupt_offset < (off_t)(offset + res)) {
						unsigned int buf_offset = file_corrupt_offset - offset;
						unsigned int bytes_in_buffer = num_bytes;
						if (buf_offset + bytes_in_buffer > (unsigned int)res)
							bytes_in_buffer = res - buf_offset;
						
						for (unsigned int i = 0; i < bytes_in_buffer && i < 4; i++) {
							((unsigned char*)buf)[buf_offset + i] = bad_data[i];
						}
					}
				}
			}
		}
	}

	if(fi == NULL)
		close(fd);
	return res;
}

static int xmp_write(const char *path, const char *buf, size_t size,
		     off_t offset, struct fuse_file_info *fi)
{
	fprintf(stderr, "[FI] In function xmp_write(...) \n");
	int fd;
	int res;

	(void) fi;
	if(fi == NULL)
		fd = open(path, O_WRONLY);
	else
		fd = fi->fh;
	
	if (fd == -1)
		return -errno;

	// Fault injection logic
	fprintf(stderr, "[FI] Applying fault injection logic now! \n");
	
	// FI: Delay
	fprintf(stderr, "[FI] Delay Value = %d ms\n", fi_delay_ms);
	if (fi_delay_ms) {
		fprintf(stderr, "[FI] Going to add delay \n");
		maybe_delay();
		fprintf(stderr, "[FI] delay added \n");
}

	// FI: Specific error code injection if set
	if (fi_error_code > 0) {
		fprintf(stderr, "[FI] INJECTING WRITE ERROR CODE: %d (EIO=%d, EAGAIN=%d, EINTR=%d, ENOMEM=%d, ENOSPC=%d)\n",
			fi_error_code, EIO, EAGAIN, EINTR, ENOMEM, ENOSPC);
		close(fd);
		return -fi_error_code;
	}

	// FI: Permanent write failure
	if (fi_fail_rate > 0 && should_fail_permanent_write()) {
		int error_to_return = EIO;
		fprintf(stderr, "[FI] permanent write fault injected: %d (fail_rate=%d%%)\n", error_to_return, fi_fail_rate);
		close(fd);
		return -error_to_return;
	}

	// FI: Transient faults
	if (fi_transient_write_error_rate > 0 &&
		should_fail_transient_write_error(fi_transient_write_error_rate)) {
		int error_to_return = EAGAIN;  // Use EAGAIN for transient write errors
		fprintf(stderr, "[FI] transient write error: %d (rate=%.3f)\n", error_to_return, fi_transient_write_error_rate);
		close(fd);
		return -error_to_return;
	}

	// FI: Drop writes
   	 if (fi_drop_writes &&
	   		 should_fail_permanent_write()) {
       		 fprintf(stderr, "[FI] write dropped\n");
       		 return size;   // lie: report success
   	 }

	// FI: HDF5-specific corruption (for checkpoint files) - only in Phase 5 and 7
	bool should_corrupt_write = false;
	if (fi_silent_corruption) {
		const char *basename = strrchr(path, '/');
		basename = basename ? basename + 1 : path;
		should_corrupt_write = (strstr(path, ".h5") != NULL) ||
		                       (strstr(path, ".pt") != NULL) ||
		                       (strncmp(basename, "restart.", 8) == 0);  // LAMMPS restart files
	}
	if (should_corrupt_write) {
		fault_config_t hdf5_config = {
			.type = FAULT_DATA,
			.offset = 100 + (rand() % 1000),
			.num_bytes = 4
		};
		if (rand() % 100 < 5) {  // 5% chance
			fprintf(stderr, "[FI] HDF5 data corruption at offset %u\n", hdf5_config.offset);
			inject_fault_fd(fd, &hdf5_config);
		}
	}

	// FI: Short write - report writing fewer bytes than requested
	if (fi_short_write_bytes > 0 && (int)size > fi_short_write_bytes) {
		// Actually write all the data, but report less
		res = pwrite(fd, buf, size, offset);
		if (res == -1) {
			res = -errno;
		} else {
			// Report writing fewer bytes than we actually wrote
			int short_size = res - fi_short_write_bytes;
			if (short_size < 0)
				short_size = 0;
			fprintf(stderr, "[FI] SHORT WRITE: requested=%zu, wrote=%d, returning=%d (short by=%d bytes)\n",
				size, res, short_size, fi_short_write_bytes);
			res = short_size;
		}
	} else {
		res = pwrite(fd, buf, size, offset);
		if (res == -1)
			res = -errno;
	}

	if(fi == NULL)
		close(fd);
	return res;
}

static int xmp_statfs(const char *path, struct statvfs *stbuf)
{
	int res;

	res = statvfs(path, stbuf);
	if (res == -1)
		return -errno;

	return 0;
}

static int xmp_release(const char *path, struct fuse_file_info *fi)
{
	(void) path;
	close(fi->fh);
	return 0;
}

static int xmp_fsync(const char *path, int isdatasync,
		     struct fuse_file_info *fi)
{
	/* Just a stub.	 This method is optional and can safely be left
	   unimplemented */

	(void) path;
	(void) isdatasync;
	(void) fi;
	return 0;
}

static int xmp_fallocate(const char *path, int mode,
			off_t offset, off_t length, struct fuse_file_info *fi)
{
	int fd;
	int res;

	(void) fi;

	if(fi == NULL)
		fd = open(path, O_WRONLY);
	else
		fd = fi->fh;
	
	if (fd == -1)
		return -errno;

	res = do_fallocate(fd, mode, offset, length);

	if(fi == NULL)
		close(fd);
	return res;
}

#ifdef HAVE_SETXATTR
/* xattr operations are optional and can safely be left unimplemented */
static int xmp_setxattr(const char *path, const char *name, const char *value,
			size_t size, int flags)
{
	int res = lsetxattr(path, name, value, size, flags);
	if (res == -1)
		return -errno;
	return 0;
}

static int xmp_getxattr(const char *path, const char *name, char *value,
			size_t size)
{
	int res = lgetxattr(path, name, value, size);
	if (res == -1)
		return -errno;
	return res;
}

static int xmp_listxattr(const char *path, char *list, size_t size)
{
	int res = llistxattr(path, list, size);
	if (res == -1)
		return -errno;
	return res;
}

static int xmp_removexattr(const char *path, const char *name)
{
	int res = lremovexattr(path, name);
	if (res == -1)
		return -errno;
	return 0;
}
#endif /* HAVE_SETXATTR */

#ifdef HAVE_COPY_FILE_RANGE
static ssize_t xmp_copy_file_range(const char *path_in,
				   struct fuse_file_info *fi_in,
				   off_t offset_in, const char *path_out,
				   struct fuse_file_info *fi_out,
				   off_t offset_out, size_t len, int flags)
{
	int fd_in, fd_out;
	ssize_t res;

	if(fi_in == NULL)
		fd_in = open(path_in, O_RDONLY);
	else
		fd_in = fi_in->fh;

	if (fd_in == -1)
		return -errno;

	if(fi_out == NULL)
		fd_out = open(path_out, O_WRONLY);
	else
		fd_out = fi_out->fh;

	if (fd_out == -1) {
		close(fd_in);
		return -errno;
	}

	res = copy_file_range(fd_in, &offset_in, fd_out, &offset_out, len,
			      flags);
	if (res == -1)
		res = -errno;

	if (fi_out == NULL)
		close(fd_out);
	if (fi_in == NULL)
		close(fd_in);

	return res;
}
#endif

static off_t xmp_lseek(const char *path, off_t off, int whence, struct fuse_file_info *fi)
{
	int fd;
	off_t res;

	if (fi == NULL)
		fd = open(path, O_RDONLY);
	else
		fd = fi->fh;

	if (fd == -1)
		return -errno;

	res = lseek(fd, off, whence);
	if (res == -1)
		res = -errno;

	if (fi == NULL)
		close(fd);
	return res;
}

#ifdef HAVE_STATX
static int xmp_statx(const char *path, int flags, int mask, struct statx *stxbuf,
		     struct fuse_file_info *fi)
{
	int fd = -1;
	int res;

	if (fi)
		fd = fi->fh;

	res = statx(fd, path, flags | AT_SYMLINK_NOFOLLOW, mask, stxbuf);
	if (res == -1)
		return -errno;

	return 0;
}
#endif

static const struct fuse_operations xmp_oper = {
	.init           = xmp_init,
	.getattr	= xmp_getattr,
	.access		= xmp_access,
	.readlink	= xmp_readlink,
	.readdir	= xmp_readdir,
	.mknod		= xmp_mknod,
	.mkdir		= xmp_mkdir,
	.symlink	= xmp_symlink,
	.unlink		= xmp_unlink,
	.rmdir		= xmp_rmdir,
	.rename		= xmp_rename,
	.link		= xmp_link,
	.chmod		= xmp_chmod,
	.chown		= xmp_chown,
	.truncate	= xmp_truncate,
#ifdef HAVE_UTIMENSAT
	.utimens	= xmp_utimens,
#endif
	.open		= xmp_open,
	.create 	= xmp_create,
	.read		= xmp_read,
	.write		= xmp_write,
	.statfs		= xmp_statfs,
	.release	= xmp_release,
	.fsync		= xmp_fsync,
	.fallocate	= xmp_fallocate,
#ifdef HAVE_SETXATTR
	.setxattr	= xmp_setxattr,
	.getxattr	= xmp_getxattr,
	.listxattr	= xmp_listxattr,
	.removexattr	= xmp_removexattr,
#endif
#ifdef HAVE_COPY_FILE_RANGE
	.copy_file_range = xmp_copy_file_range,
#endif
	.lseek		= xmp_lseek,
#ifdef HAVE_STATX
	.statx		= xmp_statx,
#endif
};

int main(int argc, char *argv[])
{
	enum { MAX_ARGS = 10 };
	int i,new_argc;
	char *new_argv[MAX_ARGS];

	umask(0);

	/* Record the working directory at process startup so fi_init()
	   can prefer args.json from the directory where the user started
	   the process. This avoids requiring absolute paths. */
	if (getcwd(startup_cwd, sizeof(startup_cwd)) == NULL) {
		startup_cwd[0] = '\0';
	}

	/* Process the "--plus" option apart */
	for (i=0, new_argc=0; (i<argc) && (new_argc<MAX_ARGS); i++) {
		if (!strcmp(argv[i], "--plus")) {
			fill_dir_plus = FUSE_FILL_DIR_PLUS;
		} else if (!strcmp(argv[i], "--readdir-zero-inodes")) {
			// Return zero inodes from readdir
			readdir_zero_ino = 1;
		} else {
			new_argv[new_argc++] = argv[i];
		}
	}
	return fuse_main(new_argc, new_argv, &xmp_oper, NULL);
}
