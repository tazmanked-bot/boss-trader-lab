"""Actual owner-operated Stage A parent. Idle by default; execution needs fresh approval.

Development must never invoke owner execution actions. No ctypes/model import in
this supervisor. Inherited generic native paths remain unchanged and disabled.
"""
import argparse
import contextlib
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import stat
import sys
import time
from . import kernel as base
from research.ffi_043 import closure
from . import safety
from research.ffi_043.control import LIMITS
from . import profile,worker

VERSION='stage-a-parent-044-v1'
GATES={'Stage_A':'SEPARATE_OWNER_ONE_SHOT_REQUIRED','Stage_B':'HOLD','Stage_C':'HOLD','Stage_D':'HOLD','AEP_Gate_B':'HOLD','BUY_AUTHORIZATION':'NONE'}
need=closure.need
PHASES=('namespace','ffi')
CHECKS={'net_pid_isolated':True,'exact_ro_files':True,'no_credentials_model_llama':True,'rlimits_verified':True,'single_cpu_nice10':True}


def codepins():
    # Bind all repository Python engineering dependencies without following
    # symlinks. The observer/040 process code is included, not just this package.
    paths=sorted(set((profile.ROOT/'research').rglob('*.py'))|set((profile.ROOT/'research/windows_038').glob('*.ps1'))|{profile.ROOT/'research/stage_a_044/reuse-sources.json'})
    return {str(p.relative_to(profile.ROOT)):safety.pin(p)[1] for p in paths}


def read(path):return closure.strict(safety.pin(Path(path))[0])
def write(path,value):closure.write_new(path,(closure.canonical(value)+'\n').encode());Path(path).chmod(0o400)
def age(created,maxage,reason):base.age(created,maxage,reason)
def seal(value):return dict(value,sha256=closure.digest(value))
def unseal(value):need(value['sha256']==closure.digest({k:v for k,v in value.items() if k!='sha256'}),'RECORD_DIGEST_DRIFT')


def prepare(parent_path,closure_path,job,host_directory,review_ref,*,apply=False):
    need(type(review_ref) is str and bool(review_ref.strip()),'REVIEW_REFERENCE_REQUIRED')
    parent=read(parent_path);base.revalidate(parent);files,bundle=profile.derive(closure_path)
    need(files['interpreter']==str(Path(sys.executable).resolve()),'EXACT_TARGET_INTERPRETER_REQUIRED')
    job=Path(job);host_directory=Path(host_directory)
    for path in (job,host_directory):
        need(path.is_absolute() and path==path.resolve() and not path.exists() and not path.is_symlink(),'FRESH_PRIVATE_PATH_REQUIRED');safety.secure(path.parent)
        for protected in (parent['job'],parent['config']['host_supervision']['directory'],parent['snapshot']['model_path'],parent['snapshot']['stage'],*parent['config']['protected_roots']):
            other=Path(protected).resolve();need(not path.is_relative_to(other) and not other.is_relative_to(path),'PROTECTED_OR_OLD_SCOPE_OVERLAP')
    need(not job.is_relative_to(host_directory) and not host_directory.is_relative_to(job),'HOST_JOB_OVERLAP')
    config=json.loads(closure.canonical(parent['config']));config['job']=str(job);config['health_file']=str(job/'evidence/recorder-health.json');config['host_supervision'].update(directory=str(host_directory),review_ref=review_ref)
    value={'version':VERSION,'phase':'STAGE_A_ONLY','job':str(job),'config':config,'tools':parent['tools'],'host':parent['host'],'cpu':parent['cpu'],
           'parent_role':'CONFIGURATION_PROVENANCE_ONLY_NOT_AUTHORIZATION','parent_path':str(Path(parent_path)),'parent_pin':safety.pin(Path(parent_path))[1],'profile':files,'limits':dict(LIMITS),'gates':GATES,
           'created_at':time.time(),'nonce':secrets.token_hex(32),'codes':codepins(),'review_ref':review_ref,'qualification_seconds':600,'approval_seconds':120,'receipt_seconds':120,'plan_seconds':1800,'heartbeat_seconds':15}
    value['commands']={phase:profile.argv(value,phase) for phase in PHASES};value=seal(value)
    if not apply:return {'operation':'PASSIVE_PREVIEW_ONLY','writes':0,'plan':value}
    job.mkdir(mode=0o700);host_directory.mkdir(mode=0o700)
    for name in ('home','tmp','evidence'):(job/name).mkdir(mode=0o700)
    closure.write_new(job/'worker.pyz',bundle);(job/'worker.pyz').chmod(0o400)
    write(job/'observer-config.json',config);write(job/'plan.json',value)
    base.host.policy(config)
    return {'operation':'PREPARED_EXECUTION_HOLD','plan_sha256':value['sha256'],'host_plan_sha256':base.host.digest(value),'plan':str(job/'plan.json'),'gates':GATES}


def guard(plan,binding=None):
    age(plan['created_at'],1800,'PLAN_EXPIRED')
    need(not base.stopped(Path(plan['job'])/'STOP'),'STOP')
    need(plan['cpu']==base.portable.compatibility() and plan['host']['boot_id']==base.old.recorder.boot_id(),'CPU_OR_BOOT_DRIFT')
    directories={str((profile.ROOT/name).parent) for name in plan['codes']}|{str(Path(path).parent) for path in plan['profile']['files']}
    for directory in directories:safety.secure(Path(directory))
    for name,pin in plan['codes'].items():
        need(base.old.identity(profile.ROOT/name)==pin['identity'],'CODE_IDENTITY_DRIFT')
    for path,pin in plan['profile']['files'].items():
        s=Path(path).lstat();identity=[s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,stat.S_IMODE(s.st_mode)]
        need(identity==pin['identity'],'CLOSURE_IDENTITY_DRIFT')
    safety.pin(Path(plan['profile']['source_record']['path']),plan['profile']['source_record'])
    safety.pin(Path(plan['profile']['source_bundle']['path']),plan['profile']['source_bundle'])
    for name,target in plan['profile']['source_aliases'].items():
        need(os.readlink(Path(plan['profile']['source_stage'])/name)==target,'SOURCE_ALIAS_DRIFT')
    safety.pin(Path(plan['job'])/'worker.pyz',{'sha256':plan['profile']['worker_sha256']})
    safety.pin(Path(plan['parent_path']),plan['parent_pin'])
    parent=read(plan['parent_path'])
    need(base.tool_identities(parent['snapshot'])==parent['tool_identities'],'TOOL_DRIFT')
    capacity=base.build.memory.snapshot(plan['config']['cgroup_parent'])
    need(capacity['status']=='PASS' and capacity['available_bytes']>=4*1024**3,'RAM_HEADROOM_HOLD')
    health=base.build.health(plan)
    if binding is not None:need(health['host_supervision']['binding']==binding,'HOST_OR_OBSERVER_BINDING_CHANGED')
    return health['host_supervision']['binding']


def validate(plan):
    unseal(plan);need(plan['parent_role']=='CONFIGURATION_PROVENANCE_ONLY_NOT_AUTHORIZATION' and plan['version']==VERSION and plan['phase']=='STAGE_A_ONLY' and plan['limits']==LIMITS and plan['gates']==GATES,'STAGE_A_POLICY_DRIFT')
    need((plan['qualification_seconds'],plan['approval_seconds'],plan['receipt_seconds'],plan['plan_seconds'],plan['heartbeat_seconds'])==(600,120,120,1800,15),'TIME_POLICY_DRIFT')
    need(plan['codes']==codepins(),'CODE_OR_DEPENDENCY_DRIFT');profile.validate(plan['profile'])
    safety.pin(Path(plan['parent_path']),plan['parent_pin']);parent=read(plan['parent_path']);base.revalidate(parent)
    need(plan['tools']==parent['tools'] and plan['host']==parent['host'] and plan['cpu']==parent['cpu'],'PARENT_SCOPE_DRIFT')
    expected=json.loads(closure.canonical(parent['config']));expected['job']=plan['job'];expected['health_file']=str(Path(plan['job'])/'evidence/recorder-health.json');expected['host_supervision'].update(directory=plan['config']['host_supervision']['directory'],review_ref=plan['review_ref'])
    need(plan['config']==expected,'RECORDER_OR_CONTAINMENT_CONFIG_DRIFT');base.host.policy(plan['config'])
    root=safety.secure(Path(plan['job']));need(root.stat().st_uid==os.getuid() and stat.S_IMODE(root.stat().st_mode)==0o700,'PRIVATE_JOB')
    for name in ('home','tmp','evidence'):
        p=safety.secure(root/name);need(p.is_dir() and stat.S_IMODE(p.stat().st_mode)==0o700,'PRIVATE_SCRATCH')
    for name,value in (('plan.json',plan),('observer-config.json',plan['config'])):
        need(read(root/name)==value and stat.S_IMODE((root/name).stat().st_mode)==0o400,'IMMUTABLE_PREPARATION')
    need(plan['commands']=={phase:profile.argv(plan,phase) for phase in PHASES},'EXACT_MOUNTS_OR_ARGV_DRIFT')
    need(str(Path(sys.executable).resolve())==plan['profile']['interpreter'],'TARGET_PARENT_INTERPRETER')
    return guard(plan)


def complete_capture(raw,receipt):
    need(type(raw) is dict and set(raw)=={'stdout','stderr'} and all(type(x) is bytes for x in raw.values()),'CAPTURE_SCHEMA')
    need(sum(map(len,raw.values()))<=8192 and receipt.get('error') is None,'CAPTURE_ERROR_OR_LIMIT')
    need(type(receipt.get('exit_code')) is int and receipt['exit_code']==0 and receipt.get('direct_child_reaped') is True and receipt.get('cgroup_empty') is True,'CRASH_OR_CLEANUP_UNVERIFIED')
    need(type(receipt.get('elapsed_seconds')) in (int,float) and math.isfinite(receipt['elapsed_seconds']) and 0<=receipt['elapsed_seconds']<30,'WALL_MEASUREMENT')
    m=receipt.get('metrics');need(type(m) is dict,'KERNEL_METRICS_MISSING')
    need(type(m.get('cpu_seconds')) in (int,float) and math.isfinite(m['cpu_seconds']) and 0<=m['cpu_seconds']<20,'CPU_MEASUREMENT')
    need(type(m.get('memory_peak_bytes')) is int and 0<m['memory_peak_bytes']<=3*1024**3,'MEMORY_MEASUREMENT')
    need(m.get('limits')=={'memory.max':str(3*1024**3),'memory.swap.max':'0','pids.max':'8','cpu.max':'100000 100000','memory.oom.group':'1'},'KERNEL_LIMIT_MEASUREMENT')
    need(m.get('memory_events')=={'max':0,'oom':0,'oom_kill':0} and all(type(v) is int for v in m['memory_events'].values()),'MEMORY_EVENT')
    need(receipt.get('stdout_bytes')==len(raw['stdout']) and receipt.get('stderr_bytes')==len(raw['stderr']),'CAPTURE_SIZE_MEASUREMENT')
    return True


def parse_child(phase,raw):
    need(raw['stderr']==b'','CHILD_STDERR_REFUSAL');value=closure.strict(raw['stdout'])
    need(value['checks']==CHECKS and all(v is True for v in value['checks'].values()),'CHILD_NAMESPACE_PROOF')
    if phase=='namespace':need(value=={'operation':'STAGE_A_NAMESPACE_PASS','checks':CHECKS,'ctypes_imported':False},'HARMLESS_CHILD_PROOF')
    else:
        need(set(value)=={'operation','abi_sha256','layouts','callback_roundtrips','compiled_C_ABI_verified','libllama_loaded','model_loaded','tokenization','inference','checks'},'FFI_CHILD_FIELDS')
        need(value['operation']=='STAGE_A_PYTHON_FFI_PASS' and value['abi_sha256']==profile.data.ABI_SHA and type(value['callback_roundtrips']) is int and value['callback_roundtrips']==6,'FFI_PROOF')
        need(all(value[k] is False for k in ('compiled_C_ABI_verified','libllama_loaded','model_loaded','tokenization','inference')),'FORBIDDEN_NATIVE_CLAIM')
        need(value['layouts']=={name:{'size':v['size'],'alignment':v['alignment'],'offsets':{f['name']:f['offset'] for f in v['fields']}} for name,v in profile.data.LAYOUTS.items()},'PYTHON_LAYOUT_PROOF')
    return value


def qualification(plan,binding):
    root=Path(plan['job']);value=read(root/'namespace-result.json');unseal(value)
    need(value['version']==VERSION and value['phase']=='namespace' and value['plan_sha256']==plan['sha256'] and value['binding']==binding and value['operation']=='PASS' and value['gates']==GATES and value['mode']=='OWNER_LOCAL_KERNEL_OBSERVATION','NAMESPACE_RECEIPT_SCOPE')
    age(value['created_at'],600,'NAMESPACE_QUALIFICATION_EXPIRED')
    need(value['argv_sha256']==closure.digest(plan['commands']['namespace']),'QUALIFIED_ARGV_DRIFT')
    raw={name:safety.pin(root/'evidence'/('namespace.'+name),{'sha256':value['captures'][name]})[0] for name in ('stdout','stderr')}
    complete_capture(raw,value['measurement']);parse_child('namespace',raw)
    proof=value['host_proof'];need(proof['binding']==binding and type(proof['unique_heartbeats']) is int and proof['unique_heartbeats']>=3 and proof['seconds']==16 and proof['hardware_uncertainty']==base.host.UNCERTAINTY,'HOST_PROOF_REQUIRED')
    return value


def approve(plan,phase,review_ref,*,authorize=False):
    need(phase in PHASES and authorize is True and type(review_ref) is str and bool(review_ref.strip()),'SEPARATE_EXPLICIT_OWNER_PHASE_APPROVAL_REQUIRED')
    binding=validate(plan)
    with base.build.single_executor(plan['config']['cgroup_parent']):
        qualified=qualification(plan,binding) if phase=='ffi' else None
        need(not any(base.stopped(Path(plan['job'])/(phase+s)) for s in ('-attempt.json','-result.json')),'ONE_SHOT_SPENT')
        created=time.time();value={'version':VERSION,'phase':phase,'plan_sha256':plan['sha256'],'argv_sha256':closure.digest(plan['commands'][phase]),
              'profile_sha256':plan['profile']['sha256'],'worker_sha256':plan['profile']['worker_sha256'],'binding':binding,'review_ref':review_ref,
              'qualification_sha256':qualified['sha256'] if qualified else None,'created_at':created,'expires_at':created+120,'nonce':secrets.token_hex(32),
              'owner_authorized':True,'one_attempt':True,'llama_authorized':False,'model_authorized':False}
        write(Path(plan['job'])/(phase+'-approval.json'),value);write(Path(plan['job'])/(phase+'-approval-pin.json'),{'sha256':closure.digest(value)})
    return {'operation':'OWNER_ONE_SHOT_'+phase.upper()+'_APPROVAL_RECORDED','approval_sha256':closure.digest(value),'gates':GATES}


def approval(plan,phase,binding):
    root=Path(plan['job']);value=read(root/(phase+'-approval.json'));pin=read(root/(phase+'-approval-pin.json'))
    need(set(value)=={'version','phase','plan_sha256','argv_sha256','profile_sha256','worker_sha256','binding','review_ref','qualification_sha256','created_at','expires_at','nonce','owner_authorized','one_attempt','llama_authorized','model_authorized'},'APPROVAL_FIELDS')
    need(pin=={'sha256':closure.digest(value)} and value['version']==VERSION and value['phase']==phase and value['plan_sha256']==plan['sha256'] and value['binding']==binding,'APPROVAL_FORGERY_OR_BINDING')
    need(value['argv_sha256']==closure.digest(plan['commands'][phase]) and value['profile_sha256']==plan['profile']['sha256'] and value['worker_sha256']==plan['profile']['worker_sha256'],'APPROVAL_CODE_PROFILE_ARGV')
    need(value['owner_authorized'] is True and value['one_attempt'] is True and value['llama_authorized'] is False and value['model_authorized'] is False,'APPROVAL_AUTHORITY')
    need(type(value['nonce']) is str and len(value['nonce'])==64 and all(ch in '0123456789abcdef' for ch in value['nonce']) and type(value['review_ref']) is str and bool(value['review_ref'].strip()),'APPROVAL_REVIEW_NONCE')
    age(value['created_at'],120,'APPROVAL_EXPIRED');need(type(value['expires_at']) in (int,float) and math.isfinite(value['expires_at']) and 0<value['expires_at']-time.time()<=120 and value['expires_at']==value['created_at']+120,'APPROVAL_EXPIRY')
    if phase=='ffi':need(value['qualification_sha256']==qualification(plan,binding)['sha256'],'CHANGED_QUALIFICATION')
    else:need(value['qualification_sha256'] is None,'FOREIGN_QUALIFICATION')
    return value


def execute(plan,phase,expected_sha,*,owner_execute=False):
    need(phase in PHASES,'STAGE_B_C_D_HOLD');need(owner_execute is True and expected_sha==plan['sha256'],'EXPLICIT_EXACT_OWNER_EXECUTION_REQUIRED')
    binding=validate(plan);root=Path(plan['job'])
    with base.build.single_executor(plan['config']['cgroup_parent']):
        auth=approval(plan,phase,binding)
        need(not any(base.stopped(root/(phase+s)) for s in ('-attempt.json','-result.json')) and not base.stopped(root/'CLEANUP_POISON'),'ONE_SHOT_SPENT_OR_POISONED')
        # Exclusive persistent attempt exists before any child or native action.
        write(root/(phase+'-attempt.json'),{'plan_sha256':plan['sha256'],'approval_sha256':closure.digest(auth),'created_at':time.time()})
        result={'version':VERSION,'phase':phase,'plan_sha256':plan['sha256'],'binding':binding,'argv_sha256':closure.digest(plan['commands'][phase]),'created_at':time.time(),'gates':GATES,'operation':'FAIL','mode':'OWNER_LOCAL_KERNEL_OBSERVATION'}
        raw={'stdout':b'','stderr':b''};measurement={}
        def check():
            guard(plan,binding);age(auth['created_at'],120,'APPROVAL_EXPIRED_DURING_PHASE');need(time.time()<auth['expires_at'],'APPROVAL_EXPIRED_DURING_PHASE')
            need(read(root/(phase+'-approval-pin.json'))=={'sha256':closure.digest(auth)} and read(root/(phase+'-approval.json'))==auth,'APPROVAL_CHANGED_DURING_PHASE')
            if phase=='ffi':qualification(plan,binding)
        try:
            if phase=='namespace':
                result['host_proof']=base.host.prove(plan,seconds=16);need(result['host_proof']['binding']==binding,'HOST_CHANGED_DURING_PROOF')
            check()
            argv=plan['commands'][phase];ro=[argv[i+2] for i,x in enumerate(argv) if x=='--ro-bind']
            launch={'mode':phase,'one_shot':True,'nonce':auth['nonce'],'abi_sha256':profile.data.ABI_SHA,'parent_net':os.readlink('/proc/self/ns/net'),'parent_pid':os.readlink('/proc/self/ns/pid'),'ro_files':ro}
            write(root/(phase+'-launch.json'),launch)
            with base.old.RuntimeCgroup(plan['config']['cgroup_parent']) as group:
                base.group_metrics(group)
                raw,measurement=base.capture(argv,root,group,check)
                check();complete_capture(raw,measurement);result['child']=parse_child(phase,raw)
            # Full byte validation after kernel cleanup; does not touch model in child.
            validate(plan);check();result['operation']='PASS'
        except (ValueError,OSError,KeyError,TypeError) as exc:
            raw=getattr(exc,'captures',raw);measurement=getattr(exc,'receipt',measurement);result['reason']=str(exc)[:256]
        result['measurement']=measurement;result['captures']={k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
        try:complete_capture(raw,measurement)
        except (ValueError,KeyError,TypeError):result['operation']='FAIL';result.setdefault('reason','MEASUREMENT_INCOMPLETE_OR_UNCLEAN')
        if measurement.get('direct_child_reaped') is not True or measurement.get('cgroup_empty') is not True:
            write(root/'CLEANUP_POISON',{'phase':phase,'reason':'CLEANUP_UNVERIFIED'})
        for key,value in raw.items():closure.write_new(root/'evidence'/(phase+'.'+key),value);(root/'evidence'/(phase+'.'+key)).chmod(0o400)
        result=seal(result);write(root/(phase+'-result.json'),result)
        return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action');parser.set_defaults(action='status');sub.add_parser('status')
    q=sub.add_parser('prepare')
    for key in ('parent-plan','closure','job','host-directory','review-ref'):q.add_argument('--'+key,required=True)
    q.add_argument('--apply',action='store_true')
    for action in ('approve','execute'):
        q=sub.add_parser(action);q.add_argument('--plan',required=True);q.add_argument('--phase',choices=PHASES,required=True)
        if action=='approve':q.add_argument('--review-ref',required=True);q.add_argument('--authorize-phase',action='store_true')
        else:q.add_argument('--expected-plan-sha',required=True);q.add_argument('--owner-execute',action='store_true')
    args=parser.parse_args(argv)
    try:
        if args.action=='status':value={'operation':'REAL_NOT_RUN','Stage_A_execution':'HOLD_PENDING_SEPARATE_OWNER_APPROVAL','gates':GATES}
        elif args.action=='prepare':value=prepare(args.parent_plan,args.closure,args.job,args.host_directory,args.review_ref,apply=args.apply)
        else:
            plan=read(args.plan);need(Path(args.plan)==Path(plan['job'])/'plan.json','EXACT_PLAN_PATH')
            value=approve(plan,args.phase,args.review_ref,authorize=args.authorize_phase) if args.action=='approve' else execute(plan,args.phase,args.expected_plan_sha,owner_execute=args.owner_execute)
        print(json.dumps(value,indent=2,sort_keys=True));return 2 if value.get('operation')=='FAIL' else 0
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(json.dumps({'operation':'REFUSED','reason':str(exc)[:256],'gates':GATES},sort_keys=True));return 2

if __name__=='__main__':raise SystemExit(main())
