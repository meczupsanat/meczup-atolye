"""Make a completed file rename durable before recording its database reference."""
import os


def sync_parent(path):
    if os.name == 'posix':
        descriptor = os.open(path.parent, os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0))
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
