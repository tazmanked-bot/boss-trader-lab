"""Offline-only Build3 protocol adapter and fresh-scope admission contract.

Native execution is unconditionally disabled. A new HTTP client/listener or ABI
loader would require separately reviewed changes; none is added by this module.
"""
import argparse
import json
from pathlib import Path
import secrets
import time
from research import native_protocol_041 as protocol, runtime_activation_040 as base

VERSION='native-adapter-041-v1'
PHASES=('tokenization','first-response')
GATES=dict(base.GATES)
CHANGES=['NEW_NATIVE_LISTENER_OR_ABI_ENTRY_NOT_ADMITTED','CLIENT_PROCESS_AND_FILE_ONLY_LOADER_MOUNTS_NOT_ADMITTED',
         'EXACT_ENDPOINT_AND_LOOPBACK_NAMESPACE_PROOF_REQUIRED','NATIVE_COUNT_AND_STOP_CAPTURE_NOT_AUTHENTICATED',
         'OWNER_ONE_SHOT_AUTHORIZATION_REQUIRED_FOR_EACH_MODEL_PHASE']


def code_pins():
    return {path.name:base.old.hashed(path)['sha256'] for path in (Path(__file__),Path(protocol.__file__))}


def inventory(build_job,model):
    """Exact existing inspector; no executable discovery by running --help/ldd."""
    snapshot=base.old.inspect_inputs(build_job,model,base.RESULT_SHA)
    base.need(snapshot['build_plan_file']['sha256']==base.PLAN_FILE_SHA,'BUILD3_PLAN_FILE_PIN')
    return {'version':VERSION,'operation':'PASSIVE_INVENTORY_NATIVE_HOLD','attestation':'LOCAL_BUILD_NOT_INDEPENDENT_REPRODUCTION',
            'build_result_sha256':snapshot['build_result_file']['sha256'],'model_sha256':snapshot['model']['sha256'],
            'files':{name:{key:entry[key] for key in ('sha256','size','needed','soname','interpreter')} for name,entry in snapshot['artifacts']['local'].items()},
            'aliases':snapshot['raw_aliases'],'system_files':snapshot['artifacts']['explicit_system_mounts'],
            'loader_destinations':snapshot['artifacts']['runtime_system_mount_contract'],
            'standalone_server_present':'bin/llama-server' in snapshot['artifacts']['local'],
            'standalone_tokenizer_present':'bin/llama-tokenize' in snapshot['artifacts']['local'],
            'dynamic_export_symbols':'UNVERIFIED_NO_ABI_LOADING_OR_NEW_SYMBOL_PARSER','gates':GATES}


def contract(parent):
    """Binds the unchanged040 fresh plan; adds no command/mount/listener authority."""
    base.need(parent['version']==base.VERSION and parent['limits']==base.LIMITS and parent['gates']==GATES,'PARENT_PLAN_POLICY')
    base.need(parent['qualification_lifetime_seconds']==600 and parent['plan_lifetime_seconds']==1800,'PARENT_FRESHNESS_POLICY')
    return {'version':VERSION,'parent_plan_sha256':base.host.digest(parent),'codes':code_pins(),'limits':dict(base.LIMITS),
            'boot':parent['host']['boot_id'],'requests':{phase:protocol.request(phase) for phase in PHASES},
            'phase_argv':{phase:None for phase in PHASES},'native_execution':'TECHNICALLY_DISABLED','gates':dict(GATES),
            'model_sha256':parent['snapshot']['model']['sha256'],'artifacts_sha256':base.host.digest(parent['snapshot']['artifacts']),
            'loader_mounts_sha256':base.host.digest(base.ro_mounts(base.phase_argv(parent,'smoke'))),
            'created_at':parent['created_at'],'plan_lifetime_seconds':1800,'qualification_lifetime_seconds':600,
            'approval_lifetime_seconds':120,'heartbeat_ttl_seconds':15,'proposed_changes_only':list(CHANGES)}


def admission_context(parent,adapter_contract):
    """Read-only design check. Even PASS returns native HOLD, never an approval."""
    base.revalidate(parent);base.need(adapter_contract==contract(parent),'ADAPTER_CONTRACT_DRIFT')
    health=base.build.health(parent);binding=health['host_supervision']['binding']
    namespace=base.load_receipt(parent,'namespace',binding);smoke=base.load_receipt(parent,'smoke',binding)
    return {'operation':'CONTEXT_CHECKED_NATIVE_STILL_HOLD','contract_sha256':base.host.digest(adapter_contract),
            'parent_plan_sha256':base.host.digest(parent),'binding':binding,'boot':parent['host']['boot_id'],
            'namespace_receipt_sha256':base.host.digest(namespace),'smoke_receipt_sha256':base.host.digest(smoke),
            'new_model_phase_qualification':'HOLD_NO_ADMITTED_TRANSPORT','gates':GATES}


def proposal(build_job,model,job,host_directory,review_ref):
    prepared=base.prepare(build_job,model,job,host_directory,review_ref,accept_local_build=True,accept_publisher=True,apply=False)
    parent=prepared['plan'];value=contract(parent)
    return {'operation':'DRY_RUN_ADAPTER_PROPOSAL','writes':0,'parent_plan_proposal':parent,'adapter_contract':value,
            'scope':'NO_NATIVE_APPROVAL_OR_EXECUTION','gates':GATES}


def execute_native(*args,**kwargs):raise base.Refused('CODEX041_NATIVE_TOKENIZATION_AND_INFERENCE_HOLD_NO_LAUNCH_PATH')


class OfflineSession:
    """One-shot synthetic state machine for testing admission/accounting/cleanup.

    Callbacks are synthetic dependencies, not proof of target safeguards. No
    approval from this class is accepted by040 or authorizes native execution.
    """
    def __init__(self,scope,*,current,cleanup,clock=time.time,mono=time.monotonic):
        base.need(type(scope) is dict and scope.get('mode')=='SYNTHETIC_SCOPE_NOT_TARGET','SYNTHETIC_SCOPE_REQUIRED')
        self.scope=json.loads(base.host.canonical(scope));self.scope_sha=base.host.digest(self.scope);self.current=current;self.cleanup=cleanup
        self.clock=clock;self.mono=mono;self.approvals={};self.attempts=set();self.results={}
    def guard(self):
        value=self.current();base.need(value==self.scope,'STALE_FOREIGN_BOOT_BINDING_STOP_OR_DRIFT')
        base.need(0<=self.clock()-self.scope['plan_created_at']<=1800,'PLAN_EXPIRED')
        base.need(0<=self.clock()-self.scope['namespace_created_at']<=600,'QUALIFICATION_EXPIRED')
    def approve_synthetic(self,phase):
        base.need(phase in PHASES,'PHASE');self.guard();base.need(phase not in self.approvals,'SYNTHETIC_APPROVAL_ONE_SHOT')
        value={'mode':'SYNTHETIC_AUTHORIZATION_NOT_NATIVE','phase':phase,'scope_sha256':self.scope_sha,
               'request_sha256':base.host.digest(protocol.request(phase)),'created_at':self.clock(),'expires_at':self.clock()+120,
               'nonce':secrets.token_hex(32),'native_authorized':False}
        self.approvals[phase]=json.loads(base.host.canonical(value));return value
    def evaluate(self,phase,approval,captures,*,stderr=b'',eof=True,status=200,content_type=None):
        base.need(phase in PHASES,'PHASE');self.guard()
        base.need(phase in self.approvals and approval==self.approvals[phase],'SYNTHETIC_APPROVAL_FORGED_OR_PHASE')
        base.need(phase not in self.attempts,'SYNTHETIC_ATTEMPT_SPENT')
        base.need(0<=self.clock()-approval['created_at']<=120 and self.clock()<approval['expires_at'],'APPROVAL_EXPIRED')
        if phase=='first-response':
            base.need('tokenization' in self.results,'TOKENIZER_PHASE_REQUIRED')
            base.need(0<=self.clock()-self.results['tokenization']['created_at']<=120,'TOKENIZER_RECEIPT_EXPIRED')
        self.attempts.add(phase);budget=protocol.Budget();started=self.mono();started_at=self.clock();result=None
        def check():
            self.guard();base.need(self.clock()<approval['expires_at'],'APPROVAL_EXPIRED')
            base.need(0<=self.mono()-started<30,'WALL_TIMEOUT')
        try:
            budget.take(stderr)
            if phase=='tokenization':
                raw=bytearray()
                for part in captures:check();budget.take(part);raw.extend(part)
                base.need(eof is True,'INCOMPLETE_TOKENIZER_CAPTURE')
                # Already accounted response+stderr once; parser receives its own stricter cap too.
                result=protocol.tokenizer(bytes(raw),status=status,content_type='application/json' if content_type is None else content_type)
            else:
                decoder=protocol.Completion(self.results['tokenization']['value'],budget=budget,clock=self.mono,check=check)
                for part in captures:decoder.feed(part)
                result=decoder.finish(eof=eof,status=status,content_type='text/event-stream' if content_type is None else content_type)
            check()
        finally:
            evidence=self.cleanup();base.need(type(evidence) is dict and set(evidence)=={'mode','exit_code','direct_child_reaped','cgroup_empty'}
                and evidence['mode']=='SYNTHETIC_CLEANUP_NOT_KERNEL_MEASUREMENT' and type(evidence['exit_code']) is int and evidence['exit_code']==0
                and evidence['direct_child_reaped'] is True and evidence['cgroup_empty'] is True,'CLEANUP_OR_EXIT_UNVERIFIED')
        receipt={'mode':'SYNTHETIC_ONLY_NOT_GENUINE_AI','phase':phase,'scope_sha256':self.scope_sha,'request_sha256':approval['request_sha256'],
                 'created_at':started_at,'value':result,'combined_bytes':budget.used,'native_execution_count':0,'gates':dict(GATES)}
        self.results[phase]=json.loads(base.host.canonical(receipt));return receipt


def demo():
    """Repository-owned synthetic wire fixtures only; no target reads."""
    directory=Path(__file__).resolve().parents[1]/'tests/fixtures/native_041'
    def fixture(name):
        with (directory/name).open('rb') as stream:raw=stream.read(8193)
        base.need(len(raw)<=8192,'FIXTURE_LIMIT');return raw
    now=time.time();scope={'mode':'SYNTHETIC_SCOPE_NOT_TARGET','contract_sha256':base.sha(b'fixture contract'),
        'parent_plan_sha256':base.sha(b'fixture parent'),'boot':'SYNTHETIC_NOT_TARGET','binding':{'host':'SYNTHETIC','observer':'SYNTHETIC'},
        'namespace_sha256':base.sha(b'fixture namespace'),'smoke_sha256':base.sha(b'fixture smoke'),'plan_created_at':now,'namespace_created_at':now}
    session=OfflineSession(scope,current=lambda:scope,cleanup=lambda:{'mode':'SYNTHETIC_CLEANUP_NOT_KERNEL_MEASUREMENT','exit_code':0,'direct_child_reaped':True,'cgroup_empty':True})
    token=session.evaluate('tokenization',session.approve_synthetic('tokenization'),[fixture('tokenize.json')])
    answer=session.evaluate('first-response',session.approve_synthetic('first-response'),[fixture('completion.sse')])
    return {'operation':'OFFLINE_SYNTHETIC_PROTOCOL_PASS','tokenization':token,'first_response':answer,'native_execution_count':0,
            'model_loaded':False,'counts':'SYNTHETIC_SOURCE_SHAPED_NOT_QWEN_MEASUREMENT','gates':dict(GATES)}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action');parser.set_defaults(action='status');sub.add_parser('status');sub.add_parser('demo')
    for action in ('inventory','proposal'):
        q=sub.add_parser(action);q.add_argument('--build-job',required=True);q.add_argument('--model',required=True)
        if action=='proposal':
            for flag in ('job','host-directory','review-ref'):q.add_argument('--'+flag,required=True)
    args=parser.parse_args(argv)
    try:
        if args.action=='status':value={'operation':'REAL_NOT_RUN','native_execution':'TECHNICALLY_DISABLED','gates':dict(GATES),'proposed_changes_only':list(CHANGES)}
        elif args.action=='demo':value=demo()
        elif args.action=='inventory':value=inventory(args.build_job,args.model)
        else:value=proposal(args.build_job,args.model,args.job,args.host_directory,args.review_ref)
        print(json.dumps(value,indent=2,sort_keys=True));return 0
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(json.dumps({'operation':'REFUSED','reason':str(exc),'gates':GATES},sort_keys=True));return 2

if __name__=='__main__':raise SystemExit(main())
