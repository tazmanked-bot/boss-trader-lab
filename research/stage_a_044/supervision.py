"""Static reuse of reviewed037/038 validators; no provisioning/ctypes import.
Original producer code paths remain bound to original files. No new receiver.
"""
import hashlib
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import stat
import time
from types import SimpleNamespace
from research.ffi_043 import closure
from . import safety
Refused=closure.Hold
ROOT=Path(__file__).resolve().parents[1]
need=closure.need
p=SimpleNamespace(need=need,secure=safety.secure,hash_file=lambda path:(safety.pin(Path(path))[1]['sha256'],None))

KIND='independent-recorder-observer-037-v1'
CADENCE=900
TTL=15
POLICY='windows-operational-supervision-038-v1'
UNCERTAINTY='UNRESOLVED_NOT_HARDWARE_SAFETY'
STATE='host-evidence.json'
WINDOWS=ROOT/'windows_038'
def strict_json(raw):
    def pairs(items):
        out={}
        for key,value in items:
            p.need(key not in out,'DUPLICATE_JSON_KEY');out[key]=value
        return out
    def invalid(value):raise Refused('NONFINITE_JSON')
    value=json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)
    p.need(type(value) is dict,'STATUS_OBJECT');return value


def process_identity(pid):
    p.need(type(pid) is int and pid>0,'OBSERVER_PID')
    text=Path('/proc/'+str(pid)+'/stat').read_text();fields=text.rsplit(')',1)[1].split()
    p.need(fields[0] not in ('Z','X'),'OBSERVER_NOT_RUNNING')
    return fields[19]


def boot_id():return Path('/proc/sys/kernel/random/boot_id').read_text().strip()


def validate_evidence(value,recorder_id,cadence,*,now=None,monotonic=None):
    """Detect stale/dead observers even when their last measurement was healthy."""
    now=time.time() if now is None else now;monotonic=time.monotonic() if monotonic is None else monotonic
    p.need(type(value) is dict,'HEALTH_OBJECT')
    p.need(value.get('version')=='external-recorder-health-037-v1' and value.get('recorder_id')==recorder_id,'HEALTH_IDENTITY')
    p.need(type(cadence) is int and cadence==CADENCE and type(value.get('collection_cadence_seconds')) is int and value.get('collection_cadence_seconds')==CADENCE,'RECORDER_CADENCE_900_REQUIRED')
    observer=value.get('observer',{})
    p.need(type(observer) is dict,'OBSERVER_SCHEMA')
    p.need(observer.get('kind')==KIND and observer.get('live') is True,'OBSERVER_STOPPED_OR_UNKNOWN')
    p.need(observer.get('boot_id')==boot_id(),'OBSERVER_BOOT_CHANGED')
    p.need(observer.get('code_sha256')==p.hash_file(ROOT/'recorder_health_037.py')[0],'OBSERVER_CODE_CHANGED')
    heartbeat=observer.get('heartbeat_monotonic')
    p.need(type(heartbeat) in (int,float) and __import__('math').isfinite(heartbeat)
           and 0<=monotonic-heartbeat<=TTL,'OBSERVER_HEARTBEAT_STALE')
    try:identity=process_identity(observer.get('pid'))
    except (OSError,ValueError):raise Refused('OBSERVER_LOST') from None
    p.need(identity==observer.get('start_ticks'),'OBSERVER_PID_REUSED')
    p.need(type(value.get('measured_at')) is int and 0<=now-value['measured_at']<=TTL,'OBSERVER_MEASUREMENT_STALE')
    p.need(value.get('healthy') is True,'RECORDER_UNHEALTHY:'+str(value.get('recorder_reason','UNKNOWN')))
    stamp=value.get('last_collection_at')
    p.need(type(stamp) is int and 0<=now-stamp<=2*CADENCE+30,'RECORDER_COLLECTION_STALE')
    # No physical-host authority exists in this delivery; manually flipping it is rejected.
    p.need(value.get('desktop_stable') is False and value.get('host_stability')=='HOLD_PHYSICAL_HOST_NOT_OBSERVED','OBSERVER_CANNOT_ATTEST_HOST_STABILITY')
    return {'recorder':'MEASURED_HEALTHY','observer':'LIVE_FRESH','physical_host':'HOLD',
            'last_collection_at':stamp,'cadence_seconds':CADENCE,'measurement':value.get('measurement')}

recorder=SimpleNamespace(strict_json=strict_json,boot_id=boot_id,process_identity=process_identity,validate_evidence=validate_evidence)
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)


def digest(value):return hashlib.sha256(canonical(value).encode()).hexdigest()


def boot_clock():return time.clock_gettime(time.CLOCK_BOOTTIME)


def read(path):
    p.secure(Path(path))
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),'rb') as stream:data=stream.read(16385)
    p.need(len(data)<=16384,'HOST_EVIDENCE_LIMIT');return recorder.strict_json(data)


def policy(config):
    value=config.get('host_supervision')
    p.need(type(value) is dict and set(value)=={'policy','directory','vm_uuid','ssh_peer','review_ref'},'HOST_POLICY_SCHEMA')
    p.need(value['policy']==POLICY and type(value['review_ref']) is str and value['review_ref'].strip(),'HOST_POLICY_REVIEW_REQUIRED')
    path=Path(value['directory']);p.need(path.is_absolute() and path==path.resolve(),'HOST_DIRECTORY_PATH')
    p.secure(path);s=path.stat();p.need(s.st_uid==os.getuid() and s.st_mode&0o777==0o700,'HOST_DIRECTORY_PRIVATE')
    p.need(bool(re.fullmatch('[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',value['vm_uuid'])),'VM_UUID')
    ipaddress.ip_address(value['ssh_peer'])
    for other in (config['job'],config['source'],config['health_file'],*config['protected_roots']):
        other=Path(other).resolve();p.need(not path.is_relative_to(other) and not other.is_relative_to(path),'HOST_DIRECTORY_OVERLAP')
    return value


def observer_scope(value):
    observer=value['observer']
    return {key:observer[key] for key in ('pid','start_ticks','boot_id','session','code_sha256')}


def current_observer(plan):
    value=read(plan['config']['health_file'])
    recorder.validate_evidence(value,plan['config']['recorder_id'],plan['config']['collection_cadence_seconds'])
    return value


def code_hashes():
    return {name:p.hash_file(WINDOWS/name)[0] for name in ('HostSupervisor038.ps1','HostProbe038.ps1')}


def finite(value,low,high,reason):
    p.need(type(value) in (int,float) and math.isfinite(value) and low<=value<=high,reason)


def binding(value):return {k:value[k] for k in ('session','scope_sha256','producer')}


def receiver_command(pid,plan):
    raw=Path('/proc/'+str(pid)+'/cmdline').read_bytes()
    p.need(len(raw)<=16384,'HOST_RECEIVER_CMDLINE_LIMIT')
    args=raw.split(b'\0')
    expected=[b'-m',b'research.host_supervision_038',b'serve']
    p.need(any(args[i:i+3]==expected for i in range(len(args))),'HOST_RECEIVER_COMMAND_BINDING')
    for key,value in ((b'--plan',str(Path(plan['job'])/'plan.json').encode()),(b'--expected-plan-sha',digest(plan).encode())):
        p.need(args.count(key)==1 and args.index(key)+1<len(args) and args[args.index(key)+1]==value,'HOST_RECEIVER_COMMAND_SCOPE')


def check(plan,health):
    try:return _check(plan,health)
    except (KeyError,TypeError,AttributeError):raise Refused('HOST_EVIDENCE_SCHEMA') from None


def _check(plan,health):
    cfg=policy(plan['config']);value=read(Path(cfg['directory'])/STATE)
    p.need(value.get('version')==POLICY and value.get('valid') is True,'HOST_SUPERVISION_LOST')
    p.need(value['scope']['plan_sha256']==digest(plan) and value['scope']['guest_boot']==recorder.boot_id()
           and value['scope']['observer']==observer_scope(health) and value['scope']['vm_uuid'].lower()==cfg['vm_uuid'].lower()
           and value['scope']['scripts']==code_hashes() and value['scope']['policy']==POLICY
           and value['scope']['transport']=={'kind':'EXISTING_AUTHENTICATED_SSH','peer':cfg['ssh_peer'],'server_port':22}
           and value['scope_sha256']==digest(value['scope']),'HOST_PLAN_BOOT_OBSERVER_MISMATCH')
    producer=value['producer']
    p.need(producer['boot_id']==recorder.boot_id() and producer['code_sha256']==p.hash_file((ROOT/'host_supervision_038.py'))[0],'HOST_RECEIVER_REVISION_OR_BOOT')
    try:ident=recorder.process_identity(producer['pid'])
    except (OSError,ValueError):raise Refused('HOST_RECEIVER_LOST') from None
    p.need(ident==producer['start_ticks'],'HOST_RECEIVER_PID_REUSED')
    receiver_command(producer['pid'],plan)
    for clock,key in ((time.monotonic,'receipt_monotonic'),(boot_clock,'receipt_boottime'),(time.time,'receipt_wall')):
        finite(value[key],0,2**53,'HOST_RECEIPT_CLOCK');p.need(0<=clock()-value[key]<=TTL,'HOST_HEARTBEAT_STALE_OR_RESUMED')
    p.need(not ((Path(cfg['directory'])/'STOP').exists() or (Path(cfg['directory'])/'STOP').is_symlink()),'HOST_OWNER_STOP')
    return {'policy':POLICY,'binding':binding(value),'seq':value['accepted_seq'],
            'hardware_uncertainty':UNCERTAINTY,'physical_hardware_verified':False,'scope':value['scope']}


def prove(plan,seconds=16):
    p.need(type(seconds) is int and 15<=seconds<=30,'HOST_PROOF_DURATION')
    started=boot_clock();first=None;seen=set()
    while boot_clock()-started<seconds:
        health=current_observer(plan);current=check(plan,health)
        if first is None:first=current
        p.need(current['binding']==first['binding'],'HOST_SESSION_CHANGED_DURING_PROOF')
        seen.add(current['seq']);time.sleep(.2)
    p.need(len(seen)>=3,'HOST_THREE_HEARTBEATS_REQUIRED')
    return {'mode':'HARMLESS_OPERATIONAL_SUPERVISION_PROOF_NOT_COMPILATION','binding':first['binding'],
            'unique_heartbeats':len(seen),'seconds':seconds,'hardware_uncertainty':UNCERTAINTY}
