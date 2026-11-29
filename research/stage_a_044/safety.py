"""File safety preserves035 access AND default ACL refusal without ctypes import."""
import os
from pathlib import Path
from research.ffi_043 import closure


def secure(path):
    path=closure.safe(Path(path))
    for item in (path,*path.parents):
        try:attrs=os.listxattr(item,follow_symlinks=False)
        except OSError:raise closure.Hold('ACL_CHECK_UNAVAILABLE') from None
        closure.need(not {'system.posix_acl_access','system.posix_acl_default'}&set(attrs),'ACL_REVIEW_REQUIRED')
    return path


def pin(path,expected=None):secure(path);return closure.pin(path,expected)
