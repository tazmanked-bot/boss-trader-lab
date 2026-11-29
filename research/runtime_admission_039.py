"""Read-only Build3 admission and immutable first-inference preparation.

No native execution path. Synthetic execution can run ONLY the existing pinned
Python stub, never an artifact path or an owner-supplied command.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys
import time
from research import controlled_build_037 as build, portable_runtime_036 as portable
from research import llama_analyst_033 as analyst, decision_loop_032 as loop
from research import host_supervision_038 as host, recorder_health_037 as recorder
from research.qualification_035 import provision as p, containment, executor as previous_executor
from research.gguf_inspection_039 import inspect_gguf

VERSION='runtime-admission-039-v1'
BUILD_SHA='269d5214f95ce71d1aac03ab14968964baca65c481fb2ed6ca0f62c6c6287335'
CLI_SHA='63c11f7f5d32d341e8cfd20e915f8d1f50fe88181f094b55015b7c74d1e1952e'
CLI_BYTES=1256008
MODEL_SHA='6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'
MODEL_BYTES=1117320736
MEASUREMENTS=['plan_sha256','phase','session_binding','exit_code','wall_seconds','cpu_seconds','stdout_sha256','stderr_sha256','actual_prompt_tokens','actual_generated_tokens','stop_reason','truncated','memory_peak_bytes','direct_child_reaped','cgroup_empty']
LIMITS={'context':2048,'output_tokens':64,'threads':1,'batch':64,'wall_seconds':30,
        'cpu_seconds':20,'memory_max_bytes':3*1024**3,'swap_max_bytes':0,'pids_max':8,
        'cpu_quota_percent':100,'nice':10,'output_max_bytes':8192,'available_ram_min_bytes':4*1024**3}
GATES={'native_runtime':'HOLD','inference':'HOLD','AEP_Gate_B':'HOLD','buy_authorization':'NONE'}
HOLDS=['FIXED_64_TOKEN_SCHEMA_COMPLETION_UNVERIFIED','NATIVE_EXECUTOR_NOT_ADMITTED','FRESH_RUNTIME_NAMESPACE_QUALIFICATION_REQUIRED',
       'FRESH_OBSERVER_AND_AUTHENTICATED_HOST_SESSION_REQUIRED','SEPARATE_OWNER_NATIVE_APPROVAL_REQUIRED',
       'LOCAL_BUILD_NOT_INDEPENDENTLY_REPRODUCED','MODEL_LICENSE_AND_PUBLISHER_REFERENCE_OWNER_REVIEW_REQUIRED']


def need(value,reason):p.need(value,reason)


def identity(path):
    s=Path(path).lstat()
    return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,stat.S_IMODE(s.st_mode)]


def hashed(path,cap=2*1024**3):
    path=p.secure(Path(path));start=time.monotonic();before=identity(path)
    need(stat.S_ISREG(path.stat().st_mode) and 0<before[2]<=cap,'ADMISSION_FILE_TYPE_SIZE')
    sha=hashlib.sha256();size=0
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as source:
        need(stat.S_ISREG(os.fstat(source.fileno()).st_mode) and (os.fstat(source.fileno()).st_dev,os.fstat(source.fileno()).st_ino)==tuple(before[:2]),'ADMISSION_FILE_REPLACED')
        while True:
            chunk=source.read(1024**2)
            if not chunk:break
            size+=len(chunk);need(size<=cap and time.monotonic()-start<=60,'ADMISSION_HASH_BUDGET');sha.update(chunk)
    need(before==identity(path),'ADMISSION_FILE_CHANGED')
    return {'sha256':sha.hexdigest(),'size':size,'identity':before}


def read_record(path):
    pin=hashed(path,8*1024**2)
    data=Path(path).read_bytes();need(hashlib.sha256(data).hexdigest()==pin['sha256'],'RECORD_CHANGED')
    value=analyst.strict_json(data,8*1024**2);need(type(value) is dict,'RECORD_OBJECT')
    return value,pin


def source_codes():
    return {str(path.relative_to(Path(__file__).parent.parent)):p.hash_file(path)[0] for path in
            (Path(__file__),Path(__file__).with_name('gguf_inspection_039.py'),Path(analyst.__file__),Path(loop.__file__),Path(p.__file__),Path(containment.__file__),Path(previous_executor.__file__),Path(build.process.__file__))}


def synthetic_prompt():
    fixture=Path(__file__).parent.parent/'tests/fixtures/decision_loop_032.json'
    envelope=loop.parse(fixture.read_text());e=loop.normalize(envelope['leads'][0],envelope['as_of'])
    evaluated=analyst.rules.evaluate({'version':analyst.rules.VERSION,'label':analyst.rules.LABEL,'as_of':envelope['as_of'],
        'policy':{'version':analyst.registry.VERSION,'future_mode':'reject'},'payloads':{e['symbol']:e['payload']}})['symbols'][e['symbol']]
    request={'version':'analyst-request-v1','symbol':e['symbol'],'as_of':envelope['as_of'],'evidence_id':loop.digest(e),
             'evidence':e,'rules':evaluated,'untrusted_text_policy':'DATA_ONLY_NOT_INSTRUCTIONS'}
    compact=analyst.compact_request(request)
    # This is a fixed benign analysis protocol, not candidate admission or a new formula.
    text='You are an offline research analyst. Synthetic evidence only. No tools, orders or trading authority. Return ONLY analyst-v1 JSON with uncertainty and the exact evidence_ref.\n'+loop.canonical(compact)
    need(len(text.encode())<=1408,'FIXED_PROMPT_BUDGET')
    return text,analyst.output_schema(compact['evidence_ref']),compact['evidence_ref']


def inspect_inputs(build_job,model,result_sha=None):
    root=p.secure(Path(build_job));need(root.is_dir(),'BUILD_JOB_REQUIRED')
    old,old_pin=read_record(root/'plan.json');result,result_pin=read_record(root/'result.json')
    need(portable.digest(old)==BUILD_SHA and result.get('plan_sha256')==BUILD_SHA,'EXACT_BUILD3_PLAN_REQUIRED')
    need(old['job']==str(root) and old['source']['commit']==portable.COMMIT and old['source']['tree']==portable.TREE,'BUILD_SOURCE_JOB_SCOPE')
    need(old['commands']==build.commands() and old['limits']==build.LIMITS and old['environment']==build.ENVIRONMENT,'BUILD_RECIPE_DRIFT')
    need(set(result)=={'operation','gates','plan_sha256','steps','artifacts','elapsed_seconds'} and type(result.get('steps')) is list and all(type(x) is dict for x in result['steps']) and type(result.get('artifacts')) is dict,'BUILD_RESULT_SCHEMA')
    need(result['gates']==build.GATES,'BUILD_GATE_DRIFT')
    need(result.get('operation')=='LOCAL_BUILD_PASS_INFERENCE_HOLD' and len(result['steps'])==2,'SUCCESSFUL_BUILD3_REQUIRED')
    for receipt in result['steps']:
        need(type(receipt.get('exit_code')) is int and receipt['exit_code']==0 and receipt.get('direct_child_reaped') is True and receipt.get('cgroup_empty') is True and receipt.get('error') is None,'BUILD_CLEANUP_UNVERIFIED')
    if result_sha is not None:need(result_sha==result_pin['sha256'],'BUILD_RESULT_HASH_MISMATCH')
    fresh_tools=build.tools_inventory()
    need(set(old['tools'])==set(fresh_tools),'BUILD_CODE_TOOL_PROFILE_CHANGED')
    for name,tool in fresh_tools.items():
        need(tool['sha256']==old['tools'][name]['sha256'],'BUILD_CODE_TOOL_HASH_CHANGED:'+name)
    stage=p.secure(root/'stage');entries=list(stage.iterdir());count=0;total=0
    for entry in stage.rglob('*'):
        count+=1;need(count<=32,'STAGE_ENTRY_LIMIT')
        if not entry.is_symlink() and entry.is_file():total+=entry.stat().st_size
        need(total<=512*1024**2,'STAGE_SIZE_LIMIT')
    fresh=build.verify_runtime(stage,old['system_libraries']);declared=result['artifacts']
    for key in ('local','aliases','explicit_system_mounts','runtime_system_mount_contract'):
        need(fresh[key]==declared.get(key),'BUILD_ARTIFACT_OR_LOADER_CHANGED:'+key)
    need(len(fresh['explicit_system_mounts'])==5,'BUILD3_SYSTEM_LIBRARY_COUNT')
    need(len(fresh['local'])==9 and len(fresh['aliases'])==12,'BUILD3_ARTIFACT_COUNT')
    cli=fresh['local']['bin/llama-cli'];need((cli['sha256'],cli['size'])==(CLI_SHA,CLI_BYTES),'BUILD3_CLI_PIN')
    need({str(x.relative_to(stage)) for x in stage.rglob('*') if x.is_dir() and not x.is_symlink()}=={'bin','lib'},'STAGE_EXTRA_DIRECTORY')
    ids={};links={}
    for name in fresh['local']:
        portable.relative(name);need(re.fullmatch(r'[A-Za-z0-9_./+-]+',name),'ARTIFACT_NAME')
        path=stage/name;need(stat.S_IMODE(path.stat().st_mode)==(0o500 if name=='bin/llama-cli' else 0o400),'STAGE_PERMISSION_PROFILE')
        ids[name]=identity(path)
    for name in fresh['aliases']:
        links[name]=os.readlink(stage/name);need(not Path(links[name]).is_absolute(),'ABSOLUTE_ALIAS')
    model=p.secure(Path(model));m=hashed(model);need((m['sha256'],m['size'])==(MODEL_SHA,MODEL_BYTES),'MODEL_LOCAL_PIN_MISMATCH')
    header=inspect_gguf(model);need(m==hashed(model),'MODEL_CHANGED_DURING_INSPECTION')
    return {'build_job':str(root),'build_plan_file':old_pin,'build_result_file':result_pin,'build_plan_sha256':BUILD_SHA,
            'artifacts':fresh,'artifact_identities':ids,'raw_aliases':links,'stage':str(stage),'model_path':str(model),
            'model':m,'gguf':header,'cpu':portable.compatibility(),'tools':fresh_tools,'codes':source_codes(),
            'system_identities':{e['path']:identity(e['path']) for e in fresh['explicit_system_mounts']},'config':old['config'],'runtime_provenance':'EXACT_LOCAL_BUILD_ATTESTATION_NOT_INDEPENDENT_REPRODUCTION',
            'publisher_reference':{'kind':'OFFICIAL_WEBSITE_REFERENCE_NOT_CRYPTO_ATTESTATION','sha256':'6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e','matches_candidate':m['sha256']=='6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e','revision':'dd26da440ef0330c47919d1ecae0966d24022222','license':'Apache-2.0'},
            'holds':HOLDS+([] if result_sha else ['OWNER_REVIEWED_RESULT_FILE_SHA256_REQUIRED']),'gates':GATES}


def native_arguments(ref,schema):
    return ['/runtime/bin/llama-cli','--offline','--model','/model/model.gguf','--ctx-size','2048',
            '--n-predict','64','--threads','1','--threads-batch','1','--batch-size','64','--ubatch-size','64',
            '--gpu-layers','0','--temp','0','--seed','0','--no-conversation','--no-display-prompt',
            '--simple-io','--no-warmup','--json-schema',loop.canonical(schema),'--file','/input/prompt.txt']


def native_mount_blueprint(snapshot,job,schema):
    """Argv specification only; never dispatched. File-only system/runtime closure."""
    mounts=[];stage=Path(snapshot['stage'])
    for name in snapshot['artifacts']['local']:mounts.append((str(stage/name),'/runtime/'+name))
    for m in snapshot['artifacts']['runtime_system_mount_contract']:mounts.append((m['source'],m['destination']))
    mounts += [(snapshot['model_path'],'/model/model.gguf'),(str(Path(job)/'prompt.txt'),'/input/prompt.txt')]
    directories={'/runtime','/model','/input','/work','/work/home','/work/tmp'}
    for _,target in mounts:
        directories.update(str(p) for p in Path(target).parents if str(p)!='/')
    for name in snapshot['raw_aliases']:directories.add(str((Path('/runtime')/name).parent))
    argv=[snapshot['tools']['bwrap']['resolved'],'--unshare-all','--die-with-parent','--new-session','--cap-drop','ALL','--clearenv']
    for directory in sorted(directories,key=lambda x:(len(Path(x).parts),x)):argv+=['--dir',directory]
    argv+=['--proc','/proc','--dev','/dev']
    for source,target in mounts:argv+=['--ro-bind',source,target]
    for name,raw in sorted(snapshot['raw_aliases'].items()):argv+=['--symlink',raw,'/runtime/'+name]
    for directory in ('home','tmp'):argv+=['--bind',str(Path(job)/directory),'/work/'+directory]
    for key,value in {'PATH':'/nonexistent','HOME':'/work/home','TMPDIR':'/work/tmp','LC_ALL':'C','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}.items():argv+=['--setenv',key,value]
    return argv+['--chdir','/work','--',*native_arguments(None,schema)]


def prepare(build_job,model,result_sha,job,*,apply=False):
    need(re.fullmatch('[a-f0-9]{64}',result_sha or ''),'REVIEWED_RESULT_HASH_REQUIRED')
    snapshot=inspect_inputs(build_job,model,result_sha);job=Path(job);p.secure(job.parent)
    need(job.is_absolute() and job==job.resolve() and not job.exists() and not job.is_symlink(),'NEW_RUNTIME_JOB_REQUIRED')
    for source in [snapshot['build_job'],snapshot['model_path'],*snapshot['config']['protected_roots']]:
        other=Path(source).resolve();need(not job.is_relative_to(other) and not other.is_relative_to(job),'RUNTIME_JOB_OVERLAP')
    prompt,schema,ref=synthetic_prompt();config=dict(snapshot['config'],job=str(job))
    need('host_supervision' in config,'AUTHENTICATED_HOST_POLICY_REQUIRED')
    plan={'version':VERSION,'state':'REAL_NOT_RUN','job':str(job),'snapshot':snapshot,'codes':source_codes(),
          'limits':LIMITS,'measurement_protocol':MEASUREMENTS,'gates':GATES,'holds':HOLDS,'config':config,'tools':snapshot['tools'],
          'host':{'boot_id':recorder.boot_id()},'cpu':snapshot['cpu'],'prompt':prompt,'schema':schema,'evidence_id':ref,
          'token_budget_assessment':previous_executor.shortest_response(ref),'nonce':secrets.token_hex(24),'created_at':int(time.time()),'native_execution':'TECHNICALLY_DISABLED'}
    capacity=build.memory.snapshot(config['cgroup_parent']);need(capacity['status']=='PASS' and capacity['available_bytes']>=LIMITS['available_ram_min_bytes'],'RUNTIME_RAM_HEADROOM_HOLD')
    plan['native_blueprint']=native_mount_blueprint(snapshot,job,schema)
    if not apply:return {'operation':'DRY_RUN_PREPARATION','plan':plan,'writes':0,'gates':GATES}
    old=os.umask(0o077)
    try:
        job.mkdir(mode=0o700)
        for name in ('home','tmp','evidence'):(job/name).mkdir(mode=0o700)
        for name,text in [('prompt.txt',prompt),('schema.json',loop.canonical(schema))]:
            with (job/name).open('x') as out:out.write(text)
            (job/name).chmod(0o400)
        build.new_json(job/'plan.json',plan);(job/'plan.json').chmod(0o400)
    finally:os.umask(old)
    return {'operation':'PREPARED_NATIVE_HOLD','plan_sha256':portable.digest(plan),'plan':str(job/'plan.json'),'gates':GATES,'holds':HOLDS}


def revalidate(plan):
    need(plan.get('version')==VERSION and plan.get('state')=='REAL_NOT_RUN' and plan.get('native_execution')=='TECHNICALLY_DISABLED','RUNTIME_PLAN_VERSION')
    need(plan.get('measurement_protocol')==MEASUREMENTS,'MEASUREMENT_PROTOCOL_DRIFT')
    need(plan['limits']==LIMITS and plan['gates']==GATES and plan['holds']==HOLDS and plan['codes']==source_codes(),'RUNTIME_PLAN_DRIFT')
    saved=plan['snapshot'];current=inspect_inputs(saved['build_job'],saved['model_path'],saved['build_result_file']['sha256'])
    capacity=build.memory.snapshot(plan['config']['cgroup_parent']);need(capacity['status']=='PASS' and capacity['available_bytes']>=LIMITS['available_ram_min_bytes'],'RUNTIME_RAM_HEADROOM_HOLD')
    need(current==saved and plan['cpu']==portable.compatibility(),'RUNTIME_INPUT_REPLACED_OR_CPU_DRIFT')
    prompt,schema,ref=synthetic_prompt();need((plan['prompt'],plan['schema'],plan['evidence_id'])==(prompt,schema,ref) and plan['token_budget_assessment']==previous_executor.shortest_response(ref),'RUNTIME_PROMPT_CHANGED')
    need(plan['config']==dict(saved['config'],job=plan['job']) and plan['tools']==saved['tools'] and plan['host']['boot_id']==recorder.boot_id(),'RUNTIME_SCOPE_DRIFT')
    need(plan['native_blueprint']==native_mount_blueprint(saved,plan['job'],schema),'RUNTIME_MOUNT_OR_ARG_DRIFT')
    root=p.secure(Path(plan['job']));need((root/'prompt.txt').read_text()==prompt and (root/'schema.json').read_text()==loop.canonical(schema),'PREPARED_INPUT_CHANGED')
    for name in ('prompt.txt','schema.json'):p.secure(root/name);need(stat.S_IMODE((root/name).stat().st_mode)==0o400,'PREPARED_INPUT_PERMISSIONS')
    need(not (root/'STOP').exists() and not (root/'STOP').is_symlink(),'RUNTIME_OWNER_STOP')
    return current


def execute_native(*args,**kwargs):
    raise analyst.Refused('CODEX039_NATIVE_EXECUTION_AND_INFERENCE_HOLD_NO_ACTIVATION_PATH')


def synthetic_approval(plan,review_ref,output):
    revalidate(plan);need(type(review_ref) is str and review_ref.strip(),'REVIEW_REF_REQUIRED')
    health=build.health(plan);binding=health['host_supervision']['binding']
    receipt={'version':VERSION,'mode':'SYNTHETIC_ONLY','plan_sha256':portable.digest(plan),'binding':binding,
             'review_ref':review_ref,'expires_at':int(time.time())+120,'inference':'HOLD','one_attempt':True}
    need(Path(output).is_absolute() and Path(output).parent==Path(plan['job']),'SYNTHETIC_APPROVAL_OWN_JOB_ONLY')
    build.new_json(Path(output),receipt);return receipt


class RuntimeCgroup(build.BuildCgroup):
    def __enter__(self):
        super().__enter__()
        try:
            (self.path/'pids.max').write_text('8')
            need((self.path/'pids.max').read_text().strip()=='8','RUNTIME_PIDS_LIMIT')
            return self
        except Exception:
            super().__exit__();raise


def run_synthetic(plan,approval):
    """Uses existing watchdog and fixed inert worker; not runtime qualification."""
    revalidate(plan);root=Path(plan['job']);scope=portable.digest(plan)
    need(approval.get('version')==VERSION and approval.get('mode')=='SYNTHETIC_ONLY' and approval.get('plan_sha256')==scope
         and approval.get('inference')=='HOLD' and approval.get('one_attempt') is True
         and type(approval.get('expires_at')) is int and 0<approval['expires_at']-time.time()<=120,'SYNTHETIC_APPROVAL_SCOPE')
    need(set(approval)=={'version','mode','plan_sha256','binding','review_ref','expires_at','inference','one_attempt'} and type(approval.get('review_ref')) is str and approval['review_ref'].strip(),'SYNTHETIC_APPROVAL_FIELDS')
    with build.single_executor(plan['config']['cgroup_parent']):
        need(not any((root/name).exists() or (root/name).is_symlink() for name in ('attempt.json','synthetic-result.json','STOP')),'SYNTHETIC_ONE_SHOT_OR_STOP')
        binding=build.health(plan)['host_supervision']['binding'];need(approval['binding']==binding,'SYNTHETIC_SESSION_CHANGED')
        try:
            with RuntimeCgroup(plan['config']['cgroup_parent']) as group:
                stub=containment.pinned_worker();build.new_json(root/'attempt.json',{'mode':'SYNTHETIC_ONLY','approval_sha256':portable.digest(approval)})
                def guard():
                    saved=plan['snapshot']
                    need(identity(saved['model_path'])==saved['model']['identity'],'MODEL_REPLACED_DURING_SYNTHETIC_TEST')
                    for name,ident in saved['artifact_identities'].items():need(identity(Path(saved['stage'])/name)==ident,'ARTIFACT_REPLACED_DURING_SYNTHETIC_TEST')
                    for path,ident in saved['system_identities'].items():need(identity(path)==ident,'SYSTEM_LIBRARY_REPLACED')
                    for name,target in saved['raw_aliases'].items():need(os.readlink(Path(saved['stage'])/name)==target,'ALIAS_REPLACED')
                    for name in ('prompt.txt','schema.json'):p.secure(root/name);need(stat.S_IMODE((root/name).stat().st_mode)==0o400,'PREPARED_INPUT_PERMISSIONS')
                    need(not (root/'STOP').exists() and not (root/'STOP').is_symlink(),'RUNTIME_OWNER_STOP')
                    need(build.health(plan)['host_supervision']['binding']==binding,'SYNTHETIC_SESSION_CHANGED')
                    need(portable.compatibility()==plan['cpu'],'RUNTIME_CPU_DRIFT')
                result={'version':VERSION,'mode':'LOCAL_SYNTHETIC_NOT_NATIVE_NAMESPACE_QUALIFICATION','plan_sha256':scope,
                        'native_qualified':False,'inference_count':0,'model_tokens':None,'gates':GATES}
                try:
                    # Packaged worker's analysis scenario never opens a model/runtime/network.
                    raw,receipt=build.supervise([sys.executable,'-I','-S','-B',stub,'normal',plan['evidence_id']],root,
                        wall=LIMITS['wall_seconds'],cpu=LIMITS['cpu_seconds'],cap=LIMITS['output_max_bytes'],check=guard,group=group,
                        log=root/'evidence/synthetic.log')
                    value=loop.analyst_result(analyst.strict_json(raw,LIMITS['output_max_bytes']),plan['evidence_id'])
                    result.update(operation='SYNTHETIC_ONLY_PASS',analysis=value,process=receipt,output_sha256=hashlib.sha256(raw).hexdigest())
                except (ValueError,OSError) as exc:
                    result.update(operation='SYNTHETIC_ONLY_FAILED',reason=str(exc),process=getattr(exc,'receipt',{}))


        except (OSError,ValueError) as exc:
            if not (root/'attempt.json').exists():raise
            result={'version':VERSION,'mode':'LOCAL_SYNTHETIC_NOT_NATIVE_NAMESPACE_QUALIFICATION','plan_sha256':scope,
                    'operation':'SYNTHETIC_ONLY_FAILED','native_qualified':False,'inference_count':0,'model_tokens':None,
                    'gates':GATES,'reason':'SYNTHETIC_CONTAINMENT_CLEANUP_UNVERIFIED:'+str(exc)}
        build.new_json(root/'synthetic-result.json',result);return result


def operational_observation(snapshot):
    """Owner-invoked single read-only observation, never a health publisher."""
    report={'independent_observer':'FRESH_PERIODIC_BINDING_REQUIRED','host_session':'FRESH_AUTHENTICATED_BINDING_REQUIRED'}
    try:
        parent=Path(snapshot['config']['cgroup_parent'])
        need(parent.is_absolute() and parent==parent.resolve() and parent.is_relative_to('/sys/fs/cgroup'),'CURRENT_CGROUP_PATH')
        groups=list(parent.glob('boss-035-*'));need(len(groups)<=128,'CGROUP_OBSERVATION_LIMIT')
        report['prior_private_scopes']=[{'name':group.name,'has_processes':bool((group/'cgroup.procs').read_text().strip())} for group in groups]
        report['cleanup_scope']='OWN_PREFIX_ONLY_NOT_GLOBAL_PROCESS_ATTESTATION'
        report['cleanup']='HOLD_REVIEW_LEFTOVER_SCOPE' if groups else 'NO_OWN_PREFIX_SCOPES_PRESENT'
    except (OSError,ValueError) as exc:report['cleanup']={'status':'UNVERIFIED','reason':str(exc)}
    try:
        report['recorder']=recorder.collect(Path.home()/'.local/share/boss-s3-recorder/status.json')
        report['recorder_observation']='CURRENT_SINGLE_READ_NOT_PERIODIC_SUPERVISION'
    except (OSError,ValueError) as exc:report['recorder']={'status':'HOLD','reason':str(exc)}
    report['memory']=build.memory.snapshot(snapshot['config']['cgroup_parent'])
    report['native_admission']='HOLD'
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action');parser.set_defaults(action='status')
    sub.add_parser('status')
    for action in ('inspect','prepare'):
        q=sub.add_parser(action);q.add_argument('--build-job',required=True);q.add_argument('--model',required=True);q.add_argument('--result-sha256')
        if action=='prepare':q.add_argument('--job',required=True);q.add_argument('--apply',action='store_true')
    for action in ('approve-synthetic','run-synthetic'):
        q=sub.add_parser(action);q.add_argument('--plan',required=True)
        if action=='approve-synthetic':q.add_argument('--review-ref',required=True);q.add_argument('--output',required=True)
        else:q.add_argument('--approval',required=True)
    args=parser.parse_args(argv)
    try:
        if args.action=='status':result={'operation':'REAL_NOT_RUN','gates':GATES,'native_execution':'TECHNICALLY_DISABLED'}
        elif args.action in ('approve-synthetic','run-synthetic'):
            plan,_=read_record(args.plan);need(str(Path(args.plan))==str(Path(plan['job'])/'plan.json'),'RUNTIME_PLAN_PATH')
            result=synthetic_approval(plan,args.review_ref,args.output) if args.action=='approve-synthetic' else run_synthetic(plan,read_record(args.approval)[0])
        elif args.action=='inspect':
            result=inspect_inputs(args.build_job,args.model,args.result_sha256)
            result['current_operational_observation']=operational_observation(result)
        else:result=prepare(args.build_job,args.model,args.result_sha256,args.job,apply=args.apply)
        print(json.dumps(result,indent=2,sort_keys=True));return 2 if result.get('operation')=='SYNTHETIC_ONLY_FAILED' else 0
    except (ValueError,OSError,KeyError,TypeError,UnicodeError) as exc:
        print(json.dumps({'operation':'REFUSED','reason':str(exc),'gates':GATES},sort_keys=True));return 2

if __name__=='__main__':raise SystemExit(main())
