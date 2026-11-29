"""Parent-gated resource setup; internal fixed-argv executor, never a public CLI."""
import os
import resource
import select
import sys

fd=int(sys.argv[1]);cpu=int(sys.argv[2])
if not select.select([fd],[],[],2)[0] or os.read(fd,1)!=b'1':raise SystemExit(90)
os.close(fd);os.umask(0o077);os.nice(10)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
for key,cap in ((resource.RLIMIT_CPU,cpu),(resource.RLIMIT_CORE,0),(resource.RLIMIT_NOFILE,64),(resource.RLIMIT_FSIZE,0)):
    _,hard=resource.getrlimit(key);cap=cap if hard<0 else min(hard,cap);resource.setrlimit(key,(cap,cap))
os.execve(sys.argv[3],sys.argv[3:],{'PATH':'/nonexistent','HOME':'/nonexistent','LC_ALL':'C'})
