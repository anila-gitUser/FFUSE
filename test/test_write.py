from config.paths import get_fuse_mount_path

# test_write.py
with open("/home/anila/fuse_mount_test/test.h5", "wb") as f:
    f.write(b"hello world")
