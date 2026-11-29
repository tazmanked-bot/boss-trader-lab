"""Immutable four-stage scope and persistent TEST-ONLY one-shot ledger.

No native authorization is issued. Native CLI paths always HOLD before imports.
The persistent core is exercised offline with injected supervision/measurements.
"""
import argparse
import fcntl
import json
import math
import os
from pathlib import Path
import secrets
import time
from . import closure
from .types import native_hold,ABI_SHA,need
from research.abi_042 import definitions as abi,worker as old

GATES={'ffi':'HOLD','native_loading':'HOLD','tokenization':'HOLD','inference':'HOLD','AEP_Gate_B':'HOLD','buy_authorization':'NONE'}
LIMITS={'context':2048,'output_tokens':64,'threads':1,'batch':64,'wall_seconds':30,'cpu_seconds':20,'memory_max_bytes':3*1024**3,'swap_max_bytes':0,
        'pids_max':8,'cpu_quota_percent':100,'nice':10,'output_max_bytes':8192,'available_ram_min_bytes':4*1024**3}
from .phases import STAGES,ALLOWED


def age(value,maximum,reason):need(type(value) in (int,float) and math.isfinite(value) and 0<=time.time()-value<=maximum,reason)
def write_new(path,value):closure.write_new(path,(closure.canonical(value)+'\n').encode())
def read(path):
    raw,_=closure.pin(Path(path));need(len(raw)<=8*1024**2,'RECORD_BOUND');return closure.strict(raw)

def plan(parent,profile,job,host_directory):
    closure.validate(profile);need(parent['version']=='runtime-activation-040-v1' and parent['limits']==LIMITS,'PARENT_LIMIT_POLICY')
    age(parent['created_at'],1800,'FRESH_PARENT_PLAN_REQUIRED')
    need(parent['qualification_lifetime_seconds']==600 and parent['plan_lifetime_seconds']==1800,'PARENT_TIME_POLICY')
    need(parent['snapshot']['model']['sha256']==old.MODEL_SHA,'MODEL_PIN')
    need(not profile['missing_exports'] and not profile['modules']['missing'],'INCOMPLETE_STATIC_CLOSURE')
    job=Path(job);host_directory=Path(host_directory)
    for path in (job,host_directory):
        need(path.is_absolute() and path==path.resolve() and not path.exists() and not path.is_symlink(),'NEW_SCOPE_DIRECTORY_REQUIRED');closure.safe(path.parent)
        for protected in (parent['job'],parent['config']['host_supervision']['directory'],*parent['config']['protected_roots']):
            other=Path(protected).resolve();need(not path.is_relative_to(other) and not other.is_relative_to(path),'SCOPE_DIRECTORY_OVERLAP')
    need(not job.is_relative_to(host_directory) and not host_directory.is_relative_to(job),'HOST_SCOPE_OVERLAP')
    config=json.loads(closure.canonical(parent['config']));config['job']=str(job);config['health_file']=str(job/'evidence/recorder-health.json');config['host_supervision']['directory']=str(host_directory)
    raw,members=closure.bundle_bytes();need(closure.hashlib.sha256(raw).hexdigest()==profile['bundle_sha256'] and members==profile['bundle_members'],'BUNDLE_CODE_DRIFT')
    phases={}
    for phase in STAGES:
        with_library=phase!='ffi';with_model=phase in ('vocabulary','response');mounts=[]
        for item in profile['read_only_file_mounts']:
            if not with_library and item['destination'].startswith('/runtime/'):continue
            mounts.append(item)
        if with_model:mounts.append({'source':parent['snapshot']['model_path'],'destination':'/model/model.gguf'})
        argv=[profile['interpreter'],'-I','-S','-B','/worker/bridge043.pyz','--phase',phase,'--input','/input/scope.json']
        phases[phase]={'argv':argv,'argv_sha256':closure.digest(argv),'read_only_file_mounts':mounts,'profile_sha256':closure.digest({'mounts':mounts,'bundle':profile['bundle_sha256']}),
            'allowed_calls':ALLOWED[phase],'libllama':with_library,'model':with_model,'model_mode':'FULL' if phase=='response' else 'VOCAB_ONLY' if with_model else 'NONE',
            'namespace_qualification':'REQUIRED_FOR_THIS_EXACT_FILE_PROFILE','owner_approval':'SEPARATE_ONE_SHOT_REQUIRED'}
    value={'version':'staged-ffi-043-v1','parent_sha256':closure.digest(parent),'job':str(job),'config':config,'host':parent['host'],'tools':parent['tools'],'closure_sha256':profile['sha256'],'bundle_sha256':profile['bundle_sha256'],
           'abi_sha256':ABI_SHA,'boot':parent['host']['boot_id'],'cpu':parent['cpu'],'model_sha256':old.MODEL_SHA,'artifacts_sha256':closure.digest(parent['snapshot']['artifacts']),
           'created_at':parent['created_at'],'qualification_seconds':600,'approval_seconds':120,'receipt_seconds':120,'plan_seconds':1800,'heartbeat_seconds':15,
           'limits':dict(LIMITS),'phases':phases,'native_enabled':False,'gates':dict(GATES),'nonce':secrets.token_hex(24)}
    value['sha256']=closure.digest(value);return value


def validate_plan(value):
    need(value['sha256']==closure.digest({k:v for k,v in value.items() if k!='sha256'}),'SCOPE_DIGEST_DRIFT')
    need(value['native_enabled'] is False and value['abi_sha256']==ABI_SHA and value['limits']==LIMITS and value['gates']==GATES,'SCOPE_POLICY_DRIFT')
    need((value['qualification_seconds'],value['approval_seconds'],value['receipt_seconds'],value['plan_seconds'],value['heartbeat_seconds'])==(600,120,120,1800,15),'SCOPE_TIME_POLICY_DRIFT')
    age(value['created_at'],1800,'PLAN_EXPIRED')
    need(set(value['phases'])==set(STAGES),'PHASE_SET')
    for name,phase in value['phases'].items():
        need(phase['allowed_calls']==ALLOWED[name] and phase['argv_sha256']==closure.digest(phase['argv']),'PHASE_PROTOCOL_DRIFT')
        need(len(phase['argv'])==9 and phase['argv'][1:5]==['-I','-S','-B','/worker/bridge043.pyz'] and phase['argv'][-4:]==['--phase',name,'--input','/input/scope.json'],'EXACT_PHASE_ARGV')
    return True


class Ledger:
    """Persistent synthetic ledger; NOT a producer of native authority/proof."""
    def __init__(self,directory,scope,current):
        self.root=closure.safe(Path(directory));need(self.root.is_dir() and self.root.stat().st_uid==os.getuid() and stat_mode(self.root)==0o700,'PRIVATE_LEDGER_DIR')
        self.scope=scope;self.current=current
    def guard(self,binding=None,phase=None):
        validate_plan(self.scope);value=self.current()
        need(value['mode']=='SYNTHETIC_CONTEXT_NOT_NATIVE_PROOF' and value['scope_sha256']==self.scope['sha256'],'CONTEXT_KIND_OR_SCOPE')
        need(value['boot']==self.scope['boot'] and value['closure_sha256']==self.scope['closure_sha256'] and value['bundle_sha256']==self.scope['bundle_sha256'],'BOOT_CLOSURE_CODE_DRIFT')
        need(value['integrity'] is True and value['stop'] is False and value['cpu']==self.scope['cpu'],'STOP_CPU_OR_INTEGRITY')
        need(value['available_ram_bytes']>=4*1024**3,'RAM_HEADROOM_HOLD')
        age(value['heartbeat_at'],15,'HOST_OBSERVER_STALE')
        if phase is not None:
            profile=self.scope['phases'][phase]['profile_sha256'];need(profile in value['qualified_profiles'],'WRONG_NAMESPACE_PROFILE');age(value['qualified_profiles'][profile],600,'QUALIFICATION_EXPIRED')
        if binding is not None:need(value['binding']==binding,'HOST_OBSERVER_BINDING_CHANGED')
        return value
    def approve_test(self,phase,review_ref):
        need(phase in STAGES and type(review_ref) is str and bool(review_ref.strip()),'PHASE_REVIEW_REQUIRED');context=self.guard(phase=phase)
        value={'mode':'SYNTHETIC_APPROVAL_NEVER_NATIVE','scope_sha256':self.scope['sha256'],'phase':phase,'argv_sha256':self.scope['phases'][phase]['argv_sha256'],
            'profile_sha256':self.scope['phases'][phase]['profile_sha256'],'binding':context['binding'],'created_at':time.time(),'expires_at':time.time()+120,
            'review_ref':review_ref,'nonce':secrets.token_hex(24),'native_authorized':False}
        write_new(self.root/(phase+'-approval.json'),value);write_new(self.root/(phase+'-approval-pin.json'),{'sha256':closure.digest(value)});return value
    def evaluate_test(self,phase,run):
        need(phase in STAGES,'PHASE');context=self.guard(phase=phase);approval=read(self.root/(phase+'-approval.json'));anchor=read(self.root/(phase+'-approval-pin.json'))
        need(anchor=={'sha256':closure.digest(approval)} and approval['mode']=='SYNTHETIC_APPROVAL_NEVER_NATIVE' and approval['native_authorized'] is False,'APPROVAL_FORGERY')
        need(approval['scope_sha256']==self.scope['sha256'] and approval['phase']==phase and approval['argv_sha256']==self.scope['phases'][phase]['argv_sha256'] and approval['profile_sha256']==self.scope['phases'][phase]['profile_sha256'],'APPROVAL_SCOPE_PHASE_ARGV')
        need(approval['binding']==context['binding'],'FOREIGN_BINDING');age(approval['created_at'],120,'APPROVAL_EXPIRED');need(0<approval['expires_at']-time.time()<=120,'APPROVAL_EXPIRED')
        prerequisites=[]
        for previous in STAGES[:STAGES.index(phase)]:
            record=read(self.root/(previous+'-result.json'));need(record['operation']=='SYNTHETIC_ONLY_PASS' and record['scope_sha256']==self.scope['sha256'] and record['binding']==context['binding'],'PREREQUISITE_RECEIPT')
            age(record['created_at'],600 if previous=='ffi' else 120,'PREREQUISITE_EXPIRED');prerequisites.append((previous,record))
        lock=os.open(self.root/'.ledger.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:
            need(stat_mode(self.root/'.ledger.lock')==0o600,'LOCK_MODE');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            write_new(self.root/(phase+'-attempt.json'),{'mode':'SYNTHETIC_ONLY','approval_sha256':closure.digest(approval),'created_at':time.time()})
            started=time.monotonic();created=time.time()
            def check():
                self.guard(context['binding'],phase=phase);need(time.time()<approval['expires_at'],'APPROVAL_EXPIRED_DURING_PHASE');need(time.monotonic()-started<30,'WALL_TIMEOUT')
                for old_phase,record in prerequisites:age(record['created_at'],600 if old_phase=='ffi' else 120,'PREREQUISITE_EXPIRED_DURING_PHASE')
            result={'mode':'SYNTHETIC_ONLY_NOT_NATIVE_RECEIPT','phase':phase,'scope_sha256':self.scope['sha256'],'binding':context['binding'],'created_at':created,'operation':'FAIL','native_execution_count':0}
            try:
                output,measurement=run(check);check()
                need(type(measurement) is dict and set(measurement)=={'mode','exit_code','cpu_seconds','memory_peak_bytes','stderr_bytes','direct_child_reaped','cgroup_empty'} and measurement['mode']=='INJECTED_NOT_KERNEL'
                     and type(measurement['exit_code']) is int and measurement['exit_code']==0 and measurement['direct_child_reaped'] is True and measurement['cgroup_empty'] is True,'MEASUREMENT_OR_CLEANUP_UNVERIFIED')
                need(type(measurement['cpu_seconds']) in (int,float) and math.isfinite(measurement['cpu_seconds']) and 0<=measurement['cpu_seconds']<20,'CPU_BUDGET')
                need(type(measurement['memory_peak_bytes']) is int and 0<=measurement['memory_peak_bytes']<=3*1024**3,'MEMORY_BUDGET')
                need(type(measurement['stderr_bytes']) is int and 0<=measurement['stderr_bytes']<=8192,'STDERR_BOUND')
                need(len(closure.canonical(output).encode())+measurement['stderr_bytes']<=8192,'OUTPUT_LIMIT');result.update(operation='SYNTHETIC_ONLY_PASS',output=output,measurement=measurement)
            except (ValueError,OSError) as exc:result['reason']=str(exc)
            write_new(self.root/(phase+'-result.json'),result);return result
        finally:os.close(lock)


def stat_mode(path):return Path(path).lstat().st_mode&0o777

def future_owner_context(parent,scope,profile):
    native_hold()
    # Concrete reuse of040 continuous validators, unreachable in this assignment.
    from research import runtime_activation_040 as base
    base.revalidate(parent);closure.validate(profile);base.guard(parent,None)
    health=base.build.health(scope)
    return {'binding':health['host_supervision']['binding'],'boot':base.old.recorder.boot_id(),'cpu':base.portable.compatibility()}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action');parser.set_defaults(action='status');sub.add_parser('status');sub.add_parser('demo')
    q=sub.add_parser('scope');q.add_argument('--parent-plan',required=True);q.add_argument('--closure',required=True);q.add_argument('--output',required=True);q.add_argument('--job',required=True);q.add_argument('--host-directory',required=True)
    for action in ('qualify-ffi','qualify-library','vocabulary','response'):
        q=sub.add_parser(action);q.add_argument('--scope',required=True);q.add_argument('--approval',required=True)
    args=parser.parse_args(argv)
    try:
        if args.action=='status':result={'operation':'REAL_NOT_RUN','native_enabled':False,'gates':GATES}
        elif args.action=='demo':
            from .bridge import Bridge
            from .synthetic import CtypesDouble,NativeDouble
            from .lifecycle import run
            first=Bridge(CtypesDouble(),NativeDouble().functions,phase='vocabulary');tokens=run(first,'tokenization')
            second=Bridge(CtypesDouble(),NativeDouble().functions);answer=run(second,'first-response',prior=tokens)
            result={'operation':'CONCRETE_MARSHALLING_SYNTHETIC_PASS','tokenization':tokens,'response':answer,'native_execution_count':0,'ctypes_imported':False,'gates':GATES}
        elif args.action=='scope':
            result=plan(read(args.parent_plan),read(args.closure),args.job,args.host_directory);need(Path(args.output)==Path(args.job)/'plan.json','SCOPE_PLAN_PATH');
            os.mkdir(args.job,0o700);os.mkdir(args.host_directory,0o700)
            for folder in ('home','tmp','evidence'):os.mkdir(Path(args.job)/folder,0o700)
            write_new(Path(args.job)/'observer-config.json',result['config']);write_new(args.output,result);result={'operation':'REVIEW_SCOPE_CREATED_NATIVE_HOLD','scope_sha256':result['sha256'],'native_enabled':False}
        else:native_hold()
        print(json.dumps(result,indent=2,sort_keys=True));return 0
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print(json.dumps({'operation':'HOLD','reason':str(exc),'native_enabled':False,'gates':GATES},sort_keys=True));return 2

if __name__=='__main__':raise SystemExit(main())
