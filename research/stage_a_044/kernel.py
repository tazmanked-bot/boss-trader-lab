"""Static040 collector reuse with a model-free parent dependency graph.
No provisioning module import: inherited035 provision imports ctypes eagerly.
No generated code execution. Adaptations are reviewed ordinary source files.
"""
import contextlib
import fcntl
import hashlib
import math
import os
from pathlib import Path
import secrets
import selectors
import signal
import stat
import subprocess
import sys
import time
from types import SimpleNamespace
from research.ffi_043 import closure
from . import safety
from research.ffi_043.control import LIMITS
from research import memory_headroom_037 as memory
from . import cpu as portable,supervision as host
need=closure.need
Refused=closure.Hold
p=SimpleNamespace(need=need,secure=safety.secure)
WORKER=Path(__file__).resolve().parents[1]/'runtime_worker_040.py'
def descendants(pid):
    found={}
    def visit(p):
        try:
            raw=Path(f'/proc/{p}/stat').read_text();found[p]=raw.rsplit(')',1)[1].split()[19]
            for c in Path(f'/proc/{p}/task/{p}/children').read_text().split():visit(int(c))
        except (FileNotFoundError,ProcessLookupError):pass
        except OSError:found[p]='UNVERIFIED'
    visit(pid);return found


def still_present(p,start):
    if start=='UNVERIFIED':return True
    try:return Path(f'/proc/{p}/stat').read_text().rsplit(')',1)[1].split()[19]==start
    except FileNotFoundError:return False
    except OSError:return True

process=SimpleNamespace(descendants=descendants,still_present=still_present)
@contextlib.contextmanager
def single_executor(parent):
    """Lock the delegation directory inode across all job directories; no socket."""
    path=Path(parent);p.need(path.is_absolute() and path==path.resolve(),'CGROUP_LOCK_PATH')
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise Refused('BUILD_OR_QUALIFICATION_BUSY') from None
        yield
    finally:os.close(fd)
def age(created,maximum,reason):need(type(created) in (int,float) and math.isfinite(created) and 0<=time.time()-created<=maximum,reason)


def tool_identities(snapshot):
    return {name:old.identity(tool.get('resolved',tool.get('path'))) for name,tool in snapshot['tools'].items()}


def group_metrics(group):
    need(group is not None and group.path is not None,'PRIVATE_CGROUP_REQUIRED')
    path=group.path
    limits={key:(path/key).read_text().strip() for key in ('memory.max','memory.swap.max','pids.max','cpu.max','memory.oom.group')}
    need(limits=={'memory.max':str(LIMITS['memory_max_bytes']),'memory.swap.max':'0','pids.max':'8','cpu.max':'100000 100000','memory.oom.group':'1'},'RUNTIME_CGROUP_LIMIT_DRIFT')
    peak=int((path/'memory.peak').read_text());events=dict(line.split() for line in (path/'memory.events').read_text().splitlines())
    need(peak>=0 and all(key in events for key in ('max','oom','oom_kill')),'MEMORY_MEASUREMENT_REQUIRED')
    return {'cpu_seconds':group.cpu_seconds()-group.start_cpu,'memory_peak_bytes':peak,'memory_events':{k:int(events[k]) for k in ('max','oom','oom_kill')},'limits':limits}


def capture(argv,root,group,check,*,wall=30,cpu=20,cap=8192):
    """Internal fixed-argv caller; separate bounded streams, same inherited gate/reap model."""
    need(0<wall<=30 and type(cpu) is int and 0<cpu<=20 and 0<cap<=8192,'CAPTURE_BUDGET')
    check();started=time.monotonic();streams={'stdout':bytearray(),'stderr':bytearray()};tracked={};child=None;error=None;code=None;metrics=None
    gate,release=os.pipe()
    try:
        child=subprocess.Popen([sys.executable,'-I','-S','-B',str(WORKER),str(gate),str(cpu),*argv],cwd=root,
            env={'PATH':'/nonexistent','LC_ALL':'C'},stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            start_new_session=True,close_fds=True,pass_fds=(gate,))
        os.close(gate);gate=None
        if group:group.attach(child.pid)
        os.write(release,b'1');os.close(release);release=None
        with selectors.DefaultSelector() as sel:
            for key,stream in (('stdout',child.stdout),('stderr',child.stderr)):
                os.set_blocking(stream.fileno(),False);sel.register(stream,selectors.EVENT_READ,key)
            while sel.get_map() or child.poll() is None:
                tracked.update(process.descendants(child.pid));check()
                need(time.monotonic()-started<wall,'WALL_TIMEOUT')
                if group:need(group.cpu_seconds()-group.start_cpu<cpu,'GROUP_CPU_BUDGET')
                for key,_ in sel.select(.05):
                    raw=os.read(key.fd,8193)
                    if not raw:sel.unregister(key.fileobj);continue
                    remaining=cap-sum(len(v) for v in streams.values());streams[key.data].extend(raw[:remaining]);need(len(raw)<=remaining,'COMBINED_OUTPUT_LIMIT')
            code=child.wait(timeout=1);need(code==0,'PHASE_NONZERO_EXIT')
    except BaseException as exc:error=exc
    finally:
        for fd in (gate,release):
            if fd is not None:os.close(fd)
        if child is not None:
            tracked.update(process.descendants(child.pid))
            if group:
                try:group.kill()
                except OSError:error=Refused('CGROUP_KILL_UNVERIFIED')
            with contextlib.suppress(ProcessLookupError):os.killpg(child.pid,signal.SIGKILL)
            for pid,stamp in tracked.items():
                if pid!=child.pid and process.still_present(pid,stamp):
                    with contextlib.suppress(ProcessLookupError):os.kill(pid,signal.SIGKILL)
            try:child.wait(timeout=3)
            except subprocess.TimeoutExpired:error=Refused('DIRECT_CHILD_UNREAPED')
            child.stdout.close();child.stderr.close()
            deadline=time.monotonic()+3
            while group and not group.empty() and time.monotonic()<deadline:time.sleep(.02)
            if group and not group.empty():error=Refused('CGROUP_CLEANUP_UNVERIFIED')
            if group:
                try:metrics=group_metrics(group)
                except (OSError,ValueError) as exc:error=exc
            if any(process.still_present(pid,stamp) for pid,stamp in tracked.items()):error=Refused('DESCENDANT_CLEANUP_UNVERIFIED')
    if metrics is not None:
        if metrics['memory_peak_bytes']>LIMITS['memory_max_bytes'] or any(metrics['memory_events'].values()):error=Refused('MEMORY_BUDGET_EVENT')
        if not math.isfinite(metrics['cpu_seconds']) or metrics['cpu_seconds']>=cpu:error=Refused('GROUP_CPU_BUDGET')
    receipt={'exit_code':code if code is not None else (child.returncode if child else None),'elapsed_seconds':time.monotonic()-started,
             'direct_child_reaped':child is not None and child.poll() is not None,'cgroup_empty':group.empty() if group else None,
             'metrics':metrics,'error':str(error) if error else None,'stdout_bytes':len(streams['stdout']),'stderr_bytes':len(streams['stderr'])}
    if error:
        error.receipt=receipt;error.captures={k:bytes(v) for k,v in streams.items()};raise error
    return {k:bytes(v) for k,v in streams.items()},receipt


def stopped(path):return Path(path).exists() or Path(path).is_symlink()
def identity(path):
    s=Path(path).lstat();return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,stat.S_IMODE(s.st_mode)]


def health(plan):
    # Same037 independent recorder validator +038 authenticated receiver checks.
    value=host.read(plan['config']['health_file'])
    host.recorder.validate_evidence(value,plan['config']['recorder_id'],plan['config']['collection_cadence_seconds'])
    return {'recorder':value,'host_supervision':host.check(plan,value),'hardware_uncertainty':host.UNCERTAINTY,'physical_hardware_verified':False}


class RuntimeCgroup:
    """Reviewed035/037/039 limit policy, configured8 PIDs before attach."""
    def __init__(self,parent):self.parent=Path(parent);self.path=None
    def __enter__(self):
        root=Path('/sys/fs/cgroup').resolve()
        need(self.parent.is_absolute() and self.parent==self.parent.resolve() and self.parent.is_relative_to(root) and self.parent!=root,'DELEGATED_CGROUP_REQUIRED')
        need(self.parent.stat().st_uid==os.getuid(),'CGROUP_OWNERSHIP')
        need({'memory','cpu','pids'}<=set((self.parent/'cgroup.subtree_control').read_text().split()),'CONTROLLERS_NOT_DELEGATED')
        need(not list(self.parent.glob('boss-035-*')) and not list(self.parent.glob('boss-044-*')),'PREVIOUS_PRIVATE_SCOPE_REVIEW_REQUIRED')
        self.path=self.parent/('boss-044-'+secrets.token_hex(12));self.path.mkdir()
        try:
            for key,value in {'memory.max':str(3*1024**3),'memory.swap.max':'0','cpu.max':'100000 100000','pids.max':'8','memory.oom.group':'1'}.items():(self.path/key).write_text(value)
            need((self.path/'cgroup.kill').exists(),'CGROUP_KILL_REQUIRED');self.start_cpu=self.cpu_seconds();group_metrics(self);return self
        except BaseException:
            self.path.rmdir();self.path=None;raise
    def attach(self,pid):(self.path/'cgroup.procs').write_text(str(pid))
    def cpu_seconds(self):return int(dict(line.split() for line in (self.path/'cpu.stat').read_text().splitlines())['usage_usec'])/1e6
    def kill(self):(self.path/'cgroup.kill').write_text('1')
    def empty(self):return not (self.path/'cgroup.procs').read_text().strip()
    def __exit__(self,*_):
        if self.path is None:return
        if not self.empty():self.kill()
        need(self.empty(),'OWN_CGROUP_CLEANUP_UNVERIFIED');self.path.rmdir()


def revalidate(parent):
    # Immutable040 preparation is archived configuration provenance only; never accepts its old
    # namespace/native receipts. Do not import its provision dependency/ctypes.
    need(parent['version']=='runtime-activation-040-v1' and parent['state']=='PREPARED_NATIVE_HOLD' and parent['limits']==LIMITS,'FRESH_040_PREPARATION_REQUIRED')
    # Its historical timestamp is NOT a044 approval/qualification. The new044
    # plan starts its own1800s window only after current files/CPU/boot are checked.
    need(parent['qualification_lifetime_seconds']==600 and parent['plan_lifetime_seconds']==1800,'PARENT_TIME_POLICY')
    need(parent['gates']=={'native_runtime':'HOLD','inference':'HOLD','AEP_Gate_B':'HOLD','buy_authorization':'NONE'},'PARENT_GATES')
    root=Path(__file__).resolve().parents[2]
    for name,sha in parent['codes'].items():need(safety.pin(root/name)[1]['sha256']==sha,'PARENT_040_SOURCE_DRIFT')
    need(parent['host']['boot_id']==host.boot_id() and parent['cpu']==portable.compatibility(),'PARENT_BOOT_CPU_DRIFT')
    need(parent['tool_identities']==tool_identities(parent['snapshot']),'PARENT_TOOL_REPLACED')
    need(str(Path(sys.executable).resolve())==str(Path(parent['tools']['python']['resolved']).resolve()),'PINNED_SYSTEM_PYTHON_REQUIRED')
    for entry in parent['tools'].values():
        path=entry.get('resolved',entry.get('path'));need(safety.pin(Path(path))[1]['sha256']==entry['sha256'],'PARENT_TOOL_HASH_DRIFT')
    need(closure.strict(safety.pin(Path(parent['job'])/'plan.json')[0])==parent and stat.S_IMODE((Path(parent['job'])/'plan.json').stat().st_mode)==0o400,'IMMUTABLE_PARENT_PREPARATION')
    need(not stopped(Path(parent['job'])/'STOP'),'PARENT_STOP')
    return parent

old=SimpleNamespace(identity=identity,recorder=host.recorder,RuntimeCgroup=RuntimeCgroup)
build=SimpleNamespace(single_executor=single_executor,health=health,memory=memory)
