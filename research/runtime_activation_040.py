"""Fixed Build3 runtime preparation, harmless namespace qualification and one-shot smoke.

No default activity. Native smoke requires a later explicit owner approval.
Tokenization/inference are fail-closed: the pinned CLI's embedded HTTP/chat path
has no reviewed token/stop measurement adapter. No arbitrary command interface.
"""
import argparse
import contextlib
import hashlib
import json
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
from research import runtime_admission_039 as old, controlled_build_037 as build
from research import host_supervision_038 as host, portable_runtime_036 as portable
from research.qualification_035 import provision as p, process
from research.llama_analyst_033 import Refused

VERSION='runtime-activation-040-v1'
LIMITS=dict(old.LIMITS)
GATES=dict(old.GATES)
RESULT_SHA='bbd963f9a5ef02407a25003f2dfaebb6d56b64edd38ccfae707cb7bbfc8449a2'
PLAN_FILE_SHA='792b55448b6aa6f03cfdcef2d1a816b01e25ff575791917ae8d7b4a6f99c7aaa'
QUALIFICATION_SECONDS=600
PHASES=('namespace','smoke','tokenization','first-response')
BLOCKER='PINNED_CLI_EMBEDDED_HTTP_CHAT_AND_TOKEN_STOP_ADAPTER_HOLD'
ROOT=Path(__file__).resolve().parent
WORKER=ROOT/'runtime_worker_040.py'
PROBE=ROOT/'runtime_probe_040.sh'
COMPACT_PROMPT='Synthetic research only: a fictional spot candle closed at 100 after 99. No tools or trading authority. Return only {"status":"RESEARCH_ONLY","authority":"NONE"}.'
COMPACT_SCHEMA={'type':'object','properties':{'status':{'const':'RESEARCH_ONLY'},'authority':{'const':'NONE'}},'required':['status','authority'],'additionalProperties':False}


def need(value,reason):p.need(value,reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def codes():return {str(f.relative_to(ROOT.parent)):old.hashed(f)['sha256'] for f in (Path(__file__),WORKER,PROBE,Path(old.__file__),Path(host.__file__),Path(process.__file__),Path(p.__file__))}
def stopped(path):return Path(path).exists() or Path(path).is_symlink()
def age(created,maximum,reason):need(type(created) in (int,float) and math.isfinite(created) and 0<=time.time()-created<=maximum,reason)


def probe_tools(snapshot):
    """No ldd/tool execution: passive ELF validation against the same five loaders."""
    known={entry['name']:entry for entry in snapshot['artifacts']['explicit_system_mounts']}
    tools={}
    for name,path in (('dash','/usr/bin/dash'),('readlink','/usr/bin/readlink')):
        path=p.secure(Path(path).resolve(strict=True));pin=old.hashed(path,16*1024**2)
        meta=build.passive_elf(path,pin['sha256'])
        need(not meta['paths'] and set(meta['needed'])<=set(known),'PROBE_FILE_ONLY_LOADER_CLOSURE_HOLD')
        need(meta['interpreter'] and any(str(Path(meta['interpreter']).resolve())==e['path'] for e in known.values()),'PROBE_INTERPRETER_CLOSURE_HOLD')
        tools[name]={'path':str(path),'pin':pin}
    return tools


def tool_identities(snapshot):
    return {name:old.identity(tool.get('resolved',tool.get('path'))) for name,tool in snapshot['tools'].items()}


def base_argv(snapshot,job):
    # Reuse the exact reviewed 039 namespace/mount/environment construction.
    argv=old.native_mount_blueprint(snapshot,job,COMPACT_SCHEMA)
    return argv[:argv.index('--')]


def ro_mounts(argv):
    mounts=[]
    for i,part in enumerate(argv):
        if part=='--ro-bind':mounts.append((argv[i+1],argv[i+2]))
    need(len({target for _,target in mounts})==len(mounts),'DUPLICATE_MOUNT_DESTINATION')
    return mounts


def phase_argv(plan,phase):
    need(phase in PHASES,'UNKNOWN_PHASE')
    base=base_argv(plan['snapshot'],plan['job'])
    if phase=='smoke':return base+['--','/runtime/bin/llama-cli','--version']
    if phase in ('tokenization','first-response'):raise Refused(BLOCKER)
    tools=plan['probe_tools'];destinations=[target for _,target in ro_mounts(base)]
    # The only overlay difference is three pinned read-only trusted probe files.
    # No runtime/library/model directory is widened for the substitute process.
    base+=['--dir','/probe','--ro-bind',tools['dash']['path'],'/probe/dash',
           '--ro-bind',tools['readlink']['path'],'/probe/readlink','--ro-bind',str(PROBE),'/probe/check.sh']
    return base+['--','/probe/dash','/probe/check.sh',os.readlink('/proc/self/ns/net'),os.readlink('/proc/self/ns/pid'),*destinations]


def prepare(build_job,model,job,host_directory,review_ref,*,accept_local_build=False,accept_publisher=False,apply=False):
    need(type(review_ref) is str and bool(review_ref.strip()),'REVIEW_REFERENCE_REQUIRED')
    snapshot=old.inspect_inputs(build_job,model,RESULT_SHA)
    need(snapshot['build_plan_file']['sha256']==PLAN_FILE_SHA,'BUILD3_PLAN_FILE_PIN')
    need(snapshot['publisher_reference']['matches_candidate'] is True,'PUBLISHER_PIN_MISMATCH')
    model_path=Path(snapshot['model_path']);need(stat.S_IMODE(model_path.stat().st_mode)==0o400 and stat.S_IMODE(model_path.parent.stat().st_mode)==0o700,'VERIFIED_PRIVATE_MODEL_REQUIRED')
    job=Path(job);directory=Path(host_directory)
    for path in (job,directory):
        need(path.is_absolute() and path==path.resolve() and not stopped(path),'NEW_PRIVATE_RUNTIME_AND_HOST_PATHS_REQUIRED');p.secure(path.parent)
        for protected in (snapshot['build_job'],snapshot['model_path'],*snapshot['config']['protected_roots'],snapshot['config']['host_supervision']['directory']):
            other=Path(protected).resolve();need(not path.is_relative_to(other) and not other.is_relative_to(path),'RUNTIME_OR_HOST_OVERLAP')
    need(not job.is_relative_to(directory) and not directory.is_relative_to(job),'HOST_JOB_OVERLAP')
    config=json.loads(host.canonical(snapshot['config']));config['job']=str(job);config['health_file']=str(job/'evidence/recorder-health.json')
    config['host_supervision'].update(directory=str(directory),review_ref=review_ref)
    plan={'version':VERSION,'state':'PREPARED_NATIVE_HOLD','job':str(job),'snapshot':snapshot,'limits':LIMITS,'gates':GATES,
          'codes':codes(),'tools':snapshot['tools'],'config':config,'host':{'boot_id':old.recorder.boot_id()},'cpu':snapshot['cpu'],
          'created_at':time.time(),'nonce':secrets.token_hex(32),'policy':{'local_build_attestation_accepted':accept_local_build is True,
          'publisher_license_reference_accepted':accept_publisher is True,'review_ref':review_ref,'reproducible_build_claim':False},
          'probe_tools':probe_tools(snapshot),'tool_identities':tool_identities(snapshot),'prompt':COMPACT_PROMPT,'schema':COMPACT_SCHEMA,
          'phase_policy':{'namespace':'HARMLESS_TRUSTED_SUBSTITUTE_ONLY','smoke':'LATER_EXPLICIT_OWNER_ONE_SHOT_REQUIRED',
          'tokenization':BLOCKER,'first-response':BLOCKER},'plan_lifetime_seconds':1800,'qualification_lifetime_seconds':QUALIFICATION_SECONDS}
    capacity=build.memory.snapshot(config['cgroup_parent']);need(capacity['status']=='PASS' and capacity['available_bytes']>=LIMITS['available_ram_min_bytes'],'RAM_HEADROOM_HOLD')
    plan['commands']={phase:phase_argv(plan,phase) for phase in ('namespace','smoke')}
    if not apply:return {'operation':'DRY_RUN','plan':plan,'writes':0,'gates':GATES}
    mask=os.umask(0o077)
    try:
        job.mkdir(mode=0o700);directory.mkdir(mode=0o700)
        host.policy(config)
        for name in ('home','tmp','evidence'):(job/name).mkdir(mode=0o700)
        for name,raw in (('prompt.txt',COMPACT_PROMPT),('schema.json',host.canonical(COMPACT_SCHEMA))):
            with (job/name).open('x') as f:f.write(raw)
            (job/name).chmod(0o400)
        build.new_json(job/'observer-config.json',config);(job/'observer-config.json').chmod(0o400)
        build.new_json(job/'plan.json',plan);(job/'plan.json').chmod(0o400)
    finally:os.umask(mask)
    return {'operation':'PREPARED_NATIVE_HOLD','plan_sha256':host.digest(plan),'plan':str(job/'plan.json'),'gates':GATES}


def revalidate(plan):
    need(plan.get('version')==VERSION and plan.get('state')=='PREPARED_NATIVE_HOLD','RUNTIME_PLAN_VERSION')
    age(plan['created_at'],1800,'RUNTIME_PLAN_EXPIRED')
    need(plan['limits']==LIMITS and plan['gates']==GATES and plan['codes']==codes(),'RUNTIME_CODE_OR_LIMIT_DRIFT')
    need(plan['plan_lifetime_seconds']==1800 and plan['qualification_lifetime_seconds']==QUALIFICATION_SECONDS,'RUNTIME_FRESHNESS_DRIFT')
    need(plan['phase_policy']=={'namespace':'HARMLESS_TRUSTED_SUBSTITUTE_ONLY','smoke':'LATER_EXPLICIT_OWNER_ONE_SHOT_REQUIRED','tokenization':BLOCKER,'first-response':BLOCKER},'RUNTIME_PHASE_POLICY_DRIFT')
    saved=plan['snapshot'];current=old.inspect_inputs(saved['build_job'],saved['model_path'],RESULT_SHA)
    need(current==saved and current['build_plan_file']['sha256']==PLAN_FILE_SHA,'RUNTIME_BYTES_OR_BUILD_DRIFT')
    expected=json.loads(host.canonical(saved['config']));expected['job']=plan['job'];expected['health_file']=str(Path(plan['job'])/'evidence/recorder-health.json');expected['host_supervision'].update(directory=plan['config']['host_supervision']['directory'],review_ref=plan['policy']['review_ref'])
    need(plan['config']==expected and plan['tools']==saved['tools'] and plan['host']['boot_id']==old.recorder.boot_id() and plan['cpu']==portable.compatibility(),'RUNTIME_SCOPE_OR_CPU_DRIFT')
    need(plan['probe_tools']==probe_tools(saved) and plan['tool_identities']==tool_identities(saved),'PROBE_OR_TOOL_REPLACED')
    need(plan['prompt']==COMPACT_PROMPT and plan['schema']==COMPACT_SCHEMA,'COMPACT_INPUT_DRIFT')
    need(set(plan['policy'])=={'local_build_attestation_accepted','publisher_license_reference_accepted','review_ref','reproducible_build_claim'}
         and all(type(plan['policy'][k]) is bool for k in ('local_build_attestation_accepted','publisher_license_reference_accepted','reproducible_build_claim'))
         and plan['policy']['reproducible_build_claim'] is False,'PROVENANCE_POLICY_SCHEMA')
    need(plan['commands']=={phase:phase_argv(plan,phase) for phase in ('namespace','smoke')},'FIXED_PHASE_ARGV_CHANGED')
    need(old.hashed(Path(sys.executable).resolve())['sha256']==plan['tools']['python']['sha256'],'PINNED_SYSTEM_PYTHON_REQUIRED')
    host.policy(plan['config']);root=p.secure(Path(plan['job']));need(root.is_dir() and stat.S_IMODE(root.stat().st_mode)==0o700,'PRIVATE_JOB_REQUIRED')
    p.secure(root/'observer-config.json');need(stat.S_IMODE((root/'observer-config.json').stat().st_mode)==0o400 and old.read_record(root/'observer-config.json')[0]==plan['config'],'OBSERVER_CONFIG_DRIFT')
    need(stat.S_IMODE((root/'plan.json').stat().st_mode)==0o400 and old.read_record(root/'plan.json')[0]==plan,'IMMUTABLE_PLAN_FILE_DRIFT')
    for name,want in (('prompt.txt',COMPACT_PROMPT),('schema.json',host.canonical(COMPACT_SCHEMA))):
        p.secure(root/name);need(stat.S_IMODE((root/name).stat().st_mode)==0o400 and (root/name).read_text()==want,'PREPARED_INPUT_DRIFT')
    for name in ('home','tmp','evidence'):
        folder=p.secure(root/name);need(folder.is_dir() and stat.S_IMODE(folder.stat().st_mode)==0o700,'PRIVATE_SUBDIRECTORY_REQUIRED')
    guard(plan,None)
    return current


def guard(plan,binding):
    age(plan['created_at'],1800,'RUNTIME_PLAN_EXPIRED')
    root=Path(plan['job']);saved=plan['snapshot'];need(not stopped(root/'STOP'),'RUNTIME_STOP')
    need(plan['codes']==codes() and plan['tool_identities']==tool_identities(saved),'RUNTIME_CODE_OR_TOOL_CHANGED')
    need(stat.S_IMODE(Path(saved['model_path']).parent.stat().st_mode)==0o700,'PRIVATE_MODEL_DIRECTORY_CHANGED')
    for path,pin in [(saved['model_path'],saved['model']['identity']),*((str(Path(saved['stage'])/name),ident) for name,ident in saved['artifact_identities'].items()),*saved['system_identities'].items()]:
        p.secure(Path(path));need(old.identity(path)==pin,'RUNTIME_FILE_REPLACED')
    for name,target in saved['raw_aliases'].items():need(os.readlink(Path(saved['stage'])/name)==target,'RUNTIME_ALIAS_CHANGED')
    for tool in plan['probe_tools'].values():need(old.identity(tool['path'])==tool['pin']['identity'],'PROBE_REPLACED')
    need(plan['cpu']==portable.compatibility(),'CPU_DRIFT')
    capacity=build.memory.snapshot(plan['config']['cgroup_parent']);need(capacity['status']=='PASS' and capacity['available_bytes']>=LIMITS['available_ram_min_bytes'],'RAM_HEADROOM_HOLD')
    if binding is not None:need(build.health(plan)['host_supervision']['binding']==binding,'HOST_OR_OBSERVER_SESSION_CHANGED')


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


def measurement(phase,raw,receipt,*,synthetic=False):
    need(phase in PHASES and set(raw)=={'stdout','stderr'} and all(type(v) is bytes for v in raw.values()),'CAPTURE_SCHEMA')
    need(sum(map(len,raw.values()))<=8192,'CAPTURE_OUTPUT_BOUND')
    value={'phase':phase,'mode':'SYNTHETIC_SUBSTITUTE' if synthetic else 'OWNER_LOCAL_OBSERVATION','exit_code':receipt.get('exit_code'),
           'wall_seconds':receipt.get('elapsed_seconds'),'cpu_seconds':(receipt.get('metrics') or {}).get('cpu_seconds'),
           'memory_peak_bytes':(receipt.get('metrics') or {}).get('memory_peak_bytes'),'direct_child_reaped':receipt.get('direct_child_reaped'),
           'cgroup_empty':receipt.get('cgroup_empty'),'stdout_sha256':sha(raw['stdout']),'stderr_sha256':sha(raw['stderr']),
           'stdout_bytes':len(raw['stdout']),'stderr_bytes':len(raw['stderr']),'actual_prompt_tokens':None,'actual_generated_tokens':None,
           'stop_reason':'UNAVAILABLE_PINNED_CLI_NO_REVIEWED_STRUCTURED_REPORT','truncated':None,'error':receipt.get('error'),
           'numerical_validation':'NOT_PERFORMED','trading_authority':'NONE','gates':GATES}
    if phase in ('namespace','smoke'):
        value.update(actual_prompt_tokens=None,actual_generated_tokens=None,stop_reason='NOT_APPLICABLE_NO_MODEL_PHASE',truncated=False)
    value['measurement_complete']=all(value.get(k) is not None for k in ('exit_code','wall_seconds','cpu_seconds','memory_peak_bytes','direct_child_reaped','cgroup_empty'))
    if phase in ('tokenization','first-response'):value['measurement_complete']=False # actual token/stop adapter is not implemented
    if value['exit_code'] is not None:need(type(value['exit_code']) is int,'INVALID_EXIT_MEASUREMENT')
    for key in ('direct_child_reaped','cgroup_empty'):
        if value[key] is not None:need(type(value[key]) is bool,'INVALID_CLEANUP_MEASUREMENT')
    for key in ('wall_seconds','cpu_seconds'):
        if value[key] is not None:need(type(value[key]) in (int,float) and math.isfinite(value[key]) and value[key]>=0,'INVALID_MEASUREMENT')
    if value['memory_peak_bytes'] is not None:need(type(value['memory_peak_bytes']) is int and 0<=value['memory_peak_bytes']<=LIMITS['memory_max_bytes'],'INVALID_MEMORY_MEASUREMENT')
    return value


def load_receipt(plan,phase,binding):
    root=Path(plan['job']);value,_=old.read_record(root/(phase+'-result.json'))
    need(value.get('version')==VERSION and value.get('phase')==phase and value.get('plan_sha256')==host.digest(plan) and value.get('binding')==binding,'PHASE_RECEIPT_SCOPE')
    need(value.get('argv_sha256')==host.digest(phase_argv(plan,phase)),'PRIOR_PHASE_ARGV_MISMATCH')
    age(value['created_at'],plan['qualification_lifetime_seconds'] if phase=='namespace' else 120,'QUALIFICATION_OR_PHASE_RECEIPT_EXPIRED')
    need(value.get('operation')=='PASS' and value.get('gates')==GATES,'PRIOR_PHASE_FAILED')
    record=value['measurement']
    need(record.get('measurement_complete') is True and record.get('exit_code')==0 and type(record['exit_code']) is int
         and record.get('direct_child_reaped') is True and record.get('cgroup_empty') is True and record.get('error') is None,'PRIOR_PHASE_MEASUREMENTS_MISSING')
    need(record.get('phase')==phase and record.get('mode')=='OWNER_LOCAL_OBSERVATION' and record.get('gates')==GATES,'PRIOR_PHASE_MEASUREMENT_SCOPE')
    for key,ceiling in (('wall_seconds',30),('cpu_seconds',20),('memory_peak_bytes',LIMITS['memory_max_bytes'])):
        need(type(record.get(key)) in (int,float) and math.isfinite(record[key]) and 0<=record[key]<=ceiling,'PRIOR_PHASE_MEASUREMENT_BOUND')
    for stream in ('stdout','stderr'):
        path=p.secure(root/'evidence'/(phase+'.'+stream))
        with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
            need(stat.S_ISREG(os.fstat(f.fileno()).st_mode),'PRIOR_CAPTURE_REGULAR_FILE');captured=f.read(8193)
        need(type(record.get(stream+'_bytes')) is int and len(captured)==record[stream+'_bytes'] and len(captured)<=8192 and sha(captured)==record.get(stream+'_sha256'),'PRIOR_PHASE_CAPTURE_CHANGED')
    if phase=='namespace':
        need(value.get('checks')=={'exact_runtime_file_ro_mounts':True,'isolated_net_pid_and_credentials':True,'probe_overlay_only':True},'NAMESPACE_QUALIFICATION_INCOMPLETE')
        proof=value.get('host_proof',{});need(proof.get('binding')==binding and type(proof.get('unique_heartbeats')) is int and proof['unique_heartbeats']>=3 and proof.get('seconds')==16 and proof.get('hardware_uncertainty')==host.UNCERTAINTY,'FRESH_HOST_PROOF_REQUIRED')
    return value


def approve(plan,phase,review_ref,*,authorize_native=False):
    need(phase=='smoke','ONLY_SMOKE_ADMITTED_'+BLOCKER)
    need(authorize_native is True and type(review_ref) is str and bool(review_ref.strip()),'SEPARATE_EXPLICIT_OWNER_NATIVE_AUTHORIZATION_REQUIRED')
    revalidate(plan)
    need(plan['policy']['local_build_attestation_accepted'] is True and plan['policy']['publisher_license_reference_accepted'] is True,'EXPLICIT_LOCAL_BUILD_AND_PUBLISHER_POLICY_ACCEPTANCE_REQUIRED')
    binding=build.health(plan)['host_supervision']['binding'];qualified=load_receipt(plan,'namespace',binding)
    value={'version':VERSION,'phase':phase,'plan_sha256':host.digest(plan),'argv_sha256':host.digest(phase_argv(plan,phase)),
           'binding':binding,'qualification_sha256':host.digest(qualified),'review_ref':review_ref,'native_authorized':True,'inference_authorized':False,
           'one_attempt':True,'created_at':time.time(),'expires_at':time.time()+120,'nonce':secrets.token_hex(32)}
    root=Path(plan['job']);build.new_json(root/'smoke-approval.json',value)
    build.new_json(root/'smoke-approval-pin.json',{'sha256':host.digest(value)})
    return {'operation':'OWNER_ONE_SHOT_SMOKE_APPROVAL_RECORDED','approval_sha256':host.digest(value),'gates':GATES}


def execute(plan,phase,*,expected_plan_sha,owner_execute=False):
    need(phase in ('namespace','smoke'),'NATIVE_TOKENIZATION_AND_INFERENCE_HOLD:'+BLOCKER)
    need(expected_plan_sha==host.digest(plan),'EXACT_REVIEWED_PLAN_REQUIRED')
    need(owner_execute is True,'EXPLICIT_OWNER_LOCAL_EXECUTION_REQUIRED')
    revalidate(plan);root=Path(plan['job']);binding=build.health(plan)['host_supervision']['binding'];argv=phase_argv(plan,phase)
    if phase=='smoke':
        approval,_=old.read_record(root/'smoke-approval.json');pin,_=old.read_record(root/'smoke-approval-pin.json');qualified=load_receipt(plan,'namespace',binding)
        need(set(approval)=={'version','phase','plan_sha256','argv_sha256','binding','qualification_sha256','review_ref','native_authorized','inference_authorized','one_attempt','created_at','expires_at','nonce'},'APPROVAL_FIELDS')
        age(approval['created_at'],120,'APPROVAL_EXPIRED');need(type(approval['expires_at']) in (int,float) and 0<approval['expires_at']-time.time()<=120,'APPROVAL_EXPIRED')
        need(pin=={'sha256':host.digest(approval)} and approval['version']==VERSION and approval['phase']=='smoke'
             and approval['plan_sha256']==host.digest(plan) and approval['argv_sha256']==host.digest(argv) and approval['binding']==binding
             and approval['qualification_sha256']==host.digest(qualified) and approval['native_authorized'] is True
             and approval['inference_authorized'] is False and approval['one_attempt'] is True,'APPROVAL_SCOPE_OR_FORGERY')
        need(plan['policy']['local_build_attestation_accepted'] is True and plan['policy']['publisher_license_reference_accepted'] is True,'OWNER_PROVENANCE_POLICY_HOLD')
    result={'version':VERSION,'phase':phase,'plan_sha256':host.digest(plan),'binding':binding,'argv_sha256':host.digest(argv),'created_at':time.time(),'gates':GATES,'operation':'FAIL'}
    with build.single_executor(plan['config']['cgroup_parent']):
        need(not any(stopped(root/(phase+suffix)) for suffix in ('-attempt.json','-result.json')),'ONE_SHOT_SPENT')
        build.new_json(root/(phase+'-attempt.json'),{'phase':phase,'plan_sha256':host.digest(plan),'binding':binding,'created_at':time.time()})
        raw={'stdout':b'','stderr':b''};receipt={}
        def phase_guard():
            guard(plan,binding)
            if phase=='smoke':
                age(qualified['created_at'],plan['qualification_lifetime_seconds'],'QUALIFICATION_EXPIRED_DURING_SMOKE')
                need(time.time()<approval['expires_at'],'APPROVAL_EXPIRED_DURING_SMOKE')
        try:
            if phase=='namespace':
                result['host_proof']=host.prove(plan,seconds=16)
                need(result['host_proof']['binding']==binding,'HOST_CHANGED_DURING_QUALIFICATION_PROOF')
            with old.RuntimeCgroup(plan['config']['cgroup_parent']) as group:
                group_metrics(group)
                raw,receipt=capture(argv,root,group,phase_guard)
                phase_guard()
                if phase=='namespace':need(raw['stdout']==b'RUNTIME_NAMESPACE_040_PASS\n' and raw['stderr']==b'','NAMESPACE_PROBE_FAILURE')
                else:need(bool(raw['stdout'] or raw['stderr']),'SMOKE_EMPTY_VERSION_EVIDENCE')
            result['operation']='PASS'
        except (ValueError,OSError) as exc:
            raw=getattr(exc,'captures',raw);receipt=getattr(exc,'receipt',receipt);result['reason']=str(exc)
        result['measurement']=measurement(phase,raw,receipt)
        m=result['measurement']
        if not m['measurement_complete'] or m['error'] is not None or m['exit_code']!=0 or m['direct_child_reaped'] is not True or m['cgroup_empty'] is not True:
            result['operation']='FAIL';result.setdefault('reason','MEASUREMENT_INCOMPLETE_OR_UNCLEAN')
        for stream,data in raw.items():
            with os.fdopen(os.open(root/'evidence'/(phase+'.'+stream),os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(data)
        if phase=='namespace' and result['operation']=='PASS':result['checks']={'exact_runtime_file_ro_mounts':True,'isolated_net_pid_and_credentials':True,'probe_overlay_only':True}
        build.new_json(root/(phase+'-result.json'),result)
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action');parser.set_defaults(action='status')
    sub.add_parser('status')
    q=sub.add_parser('prepare')
    for key in ('build-job','model','job','host-directory','review-ref'):q.add_argument('--'+key,required=True)
    q.add_argument('--accept-local-build',action='store_true');q.add_argument('--accept-publisher',action='store_true');q.add_argument('--apply',action='store_true')
    for name in ('approve','execute'):
        q=sub.add_parser(name);q.add_argument('--plan',required=True);q.add_argument('--phase',choices=PHASES,required=True)
        if name=='approve':q.add_argument('--review-ref',required=True);q.add_argument('--authorize-native',action='store_true')
        else:q.add_argument('--expected-plan-sha',required=True);q.add_argument('--owner-execute',action='store_true')
    args=parser.parse_args(argv)
    try:
        if args.action=='status':result={'operation':'REAL_NOT_RUN','native_execution':'HOLD_SEPARATE_OWNER_APPROVAL_REQUIRED','blocked_model_phases':BLOCKER,'gates':GATES}
        elif args.action=='prepare':result=prepare(args.build_job,args.model,args.job,args.host_directory,args.review_ref,accept_local_build=args.accept_local_build,accept_publisher=args.accept_publisher,apply=args.apply)
        else:
            plan,_=old.read_record(args.plan);need(str(Path(args.plan))==str(Path(plan['job'])/'plan.json'),'EXACT_PLAN_PATH')
            result=approve(plan,args.phase,args.review_ref,authorize_native=args.authorize_native) if args.action=='approve' else execute(plan,args.phase,expected_plan_sha=args.expected_plan_sha,owner_execute=args.owner_execute)
        print(json.dumps(result,indent=2,sort_keys=True));return 2 if result.get('operation')=='FAIL' else 0
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(json.dumps({'operation':'REFUSED','reason':str(exc),'gates':GATES},sort_keys=True));return 2

if __name__=='__main__':raise SystemExit(main())
