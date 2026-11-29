"""CODEX042 offline direct-C-API design; native loading is technically disabled."""
import argparse
import json
from pathlib import Path
import time
from research.abi_042 import definitions as abi, worker

GATES={'native_runtime':'HOLD','tokenization':'HOLD','inference':'HOLD','AEP_Gate_B':'HOLD','buy_authorization':'NONE'}
LIMITS={'context':2048,'output_tokens':64,'threads':1,'batch':64,'wall_seconds':30,'cpu_seconds':20,'memory_max_bytes':3*1024**3,
        'swap_max_bytes':0,'pids_max':8,'cpu_quota_percent':100,'nice':10,'output_max_bytes':8192,'available_ram_min_bytes':4*1024**3}


def code_pins():
    root=Path(__file__).parent
    paths=[Path(__file__),root/'abi_042/definitions.py',root/'abi_042/worker.py',root/'abi_042/passive.py',root/'abi_042/source-abi.json']
    return {str(p.relative_to(root)):abi.hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def contract(parent):
    worker.need(parent.get('version')=='runtime-activation-040-v1' and parent.get('limits')==LIMITS,'PARENT_040_LIMITS')
    worker.need(parent.get('qualification_lifetime_seconds')==600 and parent.get('plan_lifetime_seconds')==1800,'PARENT_040_FRESHNESS')
    worker.need(type(parent.get('created_at')) in (int,float) and 0<=time.time()-parent['created_at']<=1800,'FRESH_PARENT_SCOPE_REQUIRED')
    worker.need(parent['snapshot']['model']['sha256']==worker.MODEL_SHA,'PRIVATE_MODEL_PIN')
    library=parent['snapshot']['artifacts']['local'].get('lib/libllama.so.0.8.0')
    worker.need(library and library['sha256']==abi.LIB_SHA,'EXACT_LIBLLAMA_PIN')
    return {'version':'direct-capi-042-v1','parent_plan_sha256':abi.digest(parent),'abi_sha256':abi.digest(abi.manifest()),'codes':code_pins(),
            'source_commit':abi.COMMIT,'library_sha256':abi.LIB_SHA,'model_sha256':worker.MODEL_SHA,'boot':parent['host']['boot_id'],
            'artifact_and_loader_sha256':abi.digest(parent['snapshot']['artifacts']),'limits':dict(LIMITS),'gates':dict(GATES),
            'qualification_lifetime_seconds':600,'approval_lifetime_seconds':120,'other_phase_receipt_seconds':120,'plan_lifetime_seconds':1800,'heartbeat_ttl_seconds':15,
            'phases':{'tokenization':{'vocab_only':True,'context_or_decode':False,'native_argv':None},'first-response':{'vocab_only':False,'fresh_model_and_context':True,'native_argv':None}},
            'prompt_sha256':abi.hashlib.sha256(worker.PROMPT.encode()).hexdigest(),'grammar_sha256':abi.hashlib.sha256(worker.GRAMMAR.encode()).hexdigest(),
            'native_loading':'TECHNICALLY_DISABLED','target_abi_measured':False,'new_behaviors_proposal_only':['Python interpreter/stdlib/_ctypes/libffi exact-file mounts and aliases',
            'In-child explicit-local symbol binding, callbacks and model mmap','Phase-specific Python and FFI namespace qualification','Parent kill/reap for native crash, continuous040 guards and kernel measurements'],
            'admission':'HOLD_MISSING_TARGET_ABI_PYTHON_CLOSURE_AND_NEW_QUALIFICATION'}


def demo():
    vocab=worker.FakeABI();token=worker.run_fake(vocab,'tokenization')
    model=worker.FakeABI();response=worker.run_fake(model,'first-response',prior=token)
    return {'operation':'FAKE_C_API_LIFECYCLE_PASS','tokenization':token,'first_response':response,'sample_accept_count':len(model.accepted),
            'sampled_count_includes_eog':True,'explicit_accept_calls':sum(n=='llama_sampler_accept' for n,_ in model.calls),
            'borrowed_batch_free_calls':sum(n=='llama_batch_free' for n,_ in model.calls),'model_loaded':False,'native_execution_count':0,'target_abi_verified':False,
            'phase_call_names':{'tokenization':[n for n,_ in vocab.calls],'first-response':[n for n,_ in model.calls]},'gates':dict(GATES)}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action');parser.set_defaults(action='status')
    for name in ('status','demo','abi','declarations'):sub.add_parser(name)
    q=sub.add_parser('contract');q.add_argument('--parent-plan',required=True)
    args=parser.parse_args(argv)
    try:
        if args.action=='status':result={'operation':'REAL_NOT_RUN','native_loading':'TECHNICALLY_DISABLED_BEFORE_CTYPES_IMPORT','gates':GATES}
        elif args.action=='demo':result=demo()
        elif args.action=='abi':result=abi.manifest()
        elif args.action=='declarations':print(abi.declarations());return 0
        else:
            with Path(args.parent_plan).open('rb') as f:raw=f.read(8*1024**2+1)
            worker.need(len(raw)<=8*1024**2,'PLAN_SIZE');result=contract(json.loads(raw))
        print(json.dumps(result,indent=2,sort_keys=True));return 0
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(json.dumps({'operation':'REFUSED','reason':str(exc),'gates':GATES}));return 2

if __name__=='__main__':raise SystemExit(main())
