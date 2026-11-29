"""Defensible C-API lifecycle exercised ONLY against an exact pure-Python FakeABI.

No ctypes import, CDLL/dlopen, model I/O, network or native launch path. Native
crashes cannot be caught here: a future qualified parent must kill/reap the child.
"""
import copy
import json
import math
from . import definitions as abi

PROMPT='Offline synthetic protocol test. No tools, market data or trading authority. Return only {"status":"RESEARCH_ONLY","authority":"NONE"}.'
OUTPUT=b'{"status":"RESEARCH_ONLY","authority":"NONE"}'
GRAMMAR='root ::= '+json.dumps(OUTPUT.decode('ascii'))+'\n'
MODEL_SHA='6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'

class Refused(ValueError):pass
def need(ok,reason):
    if not ok:raise Refused(reason)
def integer(x,low,high,reason):need(type(x) is int and low<=x<=high,reason);return x

def load_native(*args,**kwargs):raise Refused('NATIVE_LOADING_AND_EXECUTION_HOLD_BEFORE_CTYPES_IMPORT')


def defaults(struct):return {name:False if kind=='bool' else 0 if kind in abi.PRIMITIVES else None for name,kind in abi.STRUCTS[struct]}


class FakeABI:
    """Arbitrary fake IDs/pieces, never a vocabulary or actual sampled output."""
    def __init__(self,*,ids=None,pieces=None,samples=None,fail=None):
        self.abi_sha=abi.digest(abi.manifest());self.ids=[10,11,12] if ids is None else ids
        self.pieces={20:OUTPUT[:23],21:OUTPUT[23:]} if pieces is None else pieces
        self.samples=[20,21,99] if samples is None else samples;self.fail=fail or {};self.calls=[];self.children={};self.sample_cursor=0;self.accepted=[]
    def call(self,name,*args):
        need(name in abi.SIGNATURES,'UNKNOWN_FAKE_SYMBOL');self.calls.append((name,args))
        if name in self.fail:
            value=self.fail[name]
            if isinstance(value,Exception):raise value
            if callable(value):return value(*args)
            return value
        if name=='ggml_backend_reg_count':return 1
        if name=='ggml_backend_reg_get':return 'cpu-reg'
        if name=='ggml_backend_reg_name':return b'CPU'
        if name=='ggml_backend_dev_count':return 1
        if name=='ggml_backend_dev_get':return 'cpu-dev'
        if name=='ggml_backend_dev_type':return 0
        if name=='llama_model_default_params':return defaults('ModelParams')
        if name=='llama_context_default_params':return defaults('ContextParams')
        if name=='llama_sampler_chain_default_params':return {'no_perf':True}
        if name=='llama_model_load_from_file':
            need(args[0]==b'/model/model.gguf','FAKE_MODEL_PATH');self.model_params=copy.copy(args[1]);return 'model'
        if name=='llama_model_get_vocab':return 'vocab'
        if name=='llama_vocab_n_tokens':return 128
        if name=='llama_tokenize':
            vocab,text,length,out,capacity,add,parse=args
            need(length==len(text) and add is True and parse is True,'FAKE_TOKENIZE_ARGUMENTS')
            if capacity<len(self.ids):return -len(self.ids)
            out[:len(self.ids)]=self.ids;return len(self.ids)
        if name=='llama_init_from_model':self.context_params=copy.copy(args[1]);return 'context'
        if name=='llama_n_ctx':return 2048
        if name in ('llama_n_batch','llama_n_ubatch'):return 64
        if name=='llama_sampler_chain_init':return 'chain'
        if name=='llama_sampler_init_grammar':need(args[1]==GRAMMAR.encode() and args[2]==b'root','FAKE_GRAMMAR');return 'grammar'
        if name=='llama_sampler_init_greedy':return 'greedy'
        if name=='llama_sampler_chain_add':self.children.setdefault(args[0],[]).append(args[1]);return None
        if name=='llama_batch_get_one':return {'tokens':args[0],'n_tokens':args[1],'borrowed':True}
        if name=='llama_decode':need(0<args[1]['n_tokens']<=64,'FAKE_BATCH_BOUNDS');return 0
        if name=='llama_sampler_sample':
            need(self.sample_cursor<len(self.samples),'FAKE_SAMPLE_EXHAUSTED');token=self.samples[self.sample_cursor];self.sample_cursor+=1
            self.accepted.append(token) # pinned sample() automatically accepts exactly once
            return token
        if name=='llama_sampler_accept':raise Refused('DOUBLE_ACCEPT_FORBIDDEN')
        if name=='llama_vocab_is_eog':return args[1]==99
        if name=='llama_token_to_piece':
            _,token,out,capacity,lstrip,special=args;need(lstrip==0 and special is False,'PIECE_ARGUMENTS');piece=self.pieces.get(token,b'')
            if capacity<len(piece):return -len(piece)
            out[:len(piece)]=piece;return len(piece)
        if name=='llama_sampler_free':self.children.pop(args[0],None);return None
        if name in ('llama_backend_init','llama_backend_free','llama_model_free','llama_free','llama_set_abort_callback'):return None
        raise Refused('FAKE_CALL_NOT_IMPLEMENTED:'+name)


def tokenize(api,vocab,check):
    text=PROMPT.encode('utf-8');capacity=64
    for attempt in range(2):
        check();out=[0]*capacity
        count=api.call('llama_tokenize',vocab,text,len(text),out,capacity,True,True)
        integer(count,-2**31,2**31-1,'TOKENIZE_RETURN_TYPE')
        need(count!=-2**31,'TOKENIZE_INT32_MIN')
        if count<0:
            need(attempt==0 and capacity<-count<=1984,'TOKENIZE_REQUIRED_CAPACITY');capacity=-count;continue
        need(0<count<=capacity,'TOKENIZE_RETURN_BOUNDS');return out[:count]
    raise Refused('TOKENIZE_CAPACITY_NEGOTIATION_FAILED')


def piece(api,vocab,token,remaining,check):
    capacity=min(256,remaining);need(capacity>0,'COMBINED_OUTPUT_LIMIT')
    for attempt in range(2):
        check();out=bytearray(capacity);count=api.call('llama_token_to_piece',vocab,token,out,capacity,0,False)
        integer(count,-2**31,2**31-1,'PIECE_RETURN_TYPE');need(count!=-2**31,'PIECE_INT32_MIN')
        if count<0:
            need(attempt==0 and capacity<-count<=remaining,'PIECE_REQUIRED_CAPACITY');capacity=-count;continue
        need(count<=capacity,'PIECE_RETURN_BOUNDS');return bytes(out[:count])
    raise Refused('PIECE_CAPACITY_NEGOTIATION_FAILED')


def run_fake(api,phase,*,prior=None,check=lambda:None,diagnostic_bytes=0):
    need(type(api) is FakeABI,'EXACT_FAKE_ABI_ONLY_NATIVE_DISABLED');need(phase in ('tokenization','first-response'),'PHASE')
    need(api.abi_sha==abi.digest(abi.manifest()),'ABI_DRIFT');integer(diagnostic_bytes,0,8192,'DIAGNOSTIC_BOUND')
    check();model=context=chain=None;owned=[];backend=False;callback_errors=[];callbacks=[]
    def progress(_fraction,_user):
        try:
            need(type(_fraction) in (int,float) and math.isfinite(_fraction) and 0<=_fraction<=1,'PROGRESS_VALUE');check();return True
        except Exception as exc:callback_errors.append(str(exc));return False
    def abort(_user):
        try:check();return False
        except Exception as exc:callback_errors.append(str(exc));return True
    callbacks.extend((progress,abort)) # keep alive until context/model frees
    try:
        # No llama_backend_init until static CPU registration is established:
        # pinned init calls load_all if registry is empty.
        count=integer(api.call('ggml_backend_reg_count'),1,16,'CPU_REGISTRATION_REQUIRED')
        need(count==1,'CPU_ONLY_REGISTRY_REQUIRED')
        reg=api.call('ggml_backend_reg_get',0);need(reg and api.call('ggml_backend_reg_name',reg)==b'CPU','CPU_ONLY_REGISTRY_REQUIRED')
        ndev=integer(api.call('ggml_backend_dev_count'),1,16,'CPU_DEVICE_COUNT')
        for n in range(ndev):
            dev=api.call('ggml_backend_dev_get',n);need(dev,'CPU_ONLY_DEVICE_REQUIRED');integer(api.call('ggml_backend_dev_type',dev),0,0,'CPU_ONLY_DEVICE_REQUIRED')
        api.call('llama_backend_init');backend=True;check()
        params=api.call('llama_model_default_params');need(type(params) is dict and set(params)==set(defaults('ModelParams')),'MODEL_PARAMS_ABI')
        params.update(n_gpu_layers=0,split_mode=0,load_mode=1,lazy_mode=0,main_gpu=0,devices=None,tensor_buft_overrides=None,tensor_split=None,
            progress_callback=progress,progress_callback_user_data=None,kv_overrides=None,vocab_only=phase=='tokenization',check_tensors=False,
            use_extra_bufts=False,no_host=False,no_alloc=False,load_mtp=False)
        model=api.call('llama_model_load_from_file',b'/model/model.gguf',params);need(model,'MODEL_NULL');check();need(not callback_errors,'MODEL_LOAD_ABORTED')
        vocab=api.call('llama_model_get_vocab',model);need(vocab,'VOCAB_NULL');n_vocab=integer(api.call('llama_vocab_n_tokens',vocab),1,2**20,'VOCAB_SIZE')
        ids=tokenize(api,vocab,check)
        for token in ids:integer(token,0,n_vocab-1,'TOKEN_ID_OUTSIDE_VOCAB')
        result={'mode':'FAKE_ABI_ONLY_NOT_NATIVE','abi_sha256':api.abi_sha,'model_sha256':MODEL_SHA,'prompt_sha256':abi.hashlib.sha256(PROMPT.encode()).hexdigest(),
                'ids':ids,'reported_prompt_tokens':len(ids),'reported_generated_tokens':0,'native_execution_count':0,'target_abi_verified':False}
        if phase=='tokenization':
            need(len(abi.canonical(result).encode())+diagnostic_bytes+1<=8192,'COMBINED_OUTPUT_LIMIT');check();return result
        need(type(prior) is dict and type(prior.get('reported_prompt_tokens')) is int and type(prior.get('ids')) is list and all(type(t) is int for t in prior['ids']) and all(prior.get(k)==result[k] for k in ('mode','abi_sha256','model_sha256','prompt_sha256','ids','reported_prompt_tokens')),'TOKENIZATION_CONSISTENCY')
        cp=api.call('llama_context_default_params');need(type(cp) is dict and set(cp)==set(defaults('ContextParams')),'CONTEXT_PARAMS_ABI')
        cp.update(n_ctx=2048,n_batch=64,n_ubatch=64,n_seq_max=1,n_rs_seq=0,n_outputs_max=1,n_outputs_max_per_seq=1,n_threads=1,n_threads_batch=1,
            ctx_type=0,rope_scaling_type=-1,pooling_type=-1,attention_type=0,flash_attn_type=0,rope_freq_base=0.0,rope_freq_scale=0.0,
            yarn_ext_factor=-1.0,yarn_attn_factor=-1.0,yarn_beta_fast=-1.0,yarn_beta_slow=-1.0,yarn_orig_ctx=0,defrag_thold=-1.0,
            cb_eval=None,cb_eval_user_data=None,type_k=1,type_v=1,moe_cache_size=0,abort_callback=abort,abort_callback_data=None,
            embeddings=False,offload_kqv=False,no_perf=True,op_offload=False,swa_full=True,kv_unified=False,samplers=None,n_samplers=0,ctx_other=None)
        context=api.call('llama_init_from_model',model,cp);need(context,'CONTEXT_NULL');api.call('llama_set_abort_callback',context,abort,None)
        need(api.call('llama_n_ctx',context)==2048 and api.call('llama_n_batch',context)==64 and api.call('llama_n_ubatch',context)==64,'ACTUAL_CONTEXT_LIMITS')
        chain_params=api.call('llama_sampler_chain_default_params');need(type(chain_params) is dict and set(chain_params)=={'no_perf'},'CHAIN_PARAMS_ABI');chain_params['no_perf']=True
        chain=api.call('llama_sampler_chain_init',chain_params);need(chain,'CHAIN_NULL')
        for name,args in (('llama_sampler_init_grammar',(vocab,GRAMMAR.encode(),b'root')),('llama_sampler_init_greedy',())):
            child=api.call(name,*args);need(child and child!=chain and child not in api.children.get(chain,[]),'SAMPLER_NULL_OR_ALIAS');owned.append(child)
            api.call('llama_sampler_chain_add',chain,child);owned.remove(child) # ownership transferred exactly once
        def decode(tokens):
            check();batch=api.call('llama_batch_get_one',tokens,len(tokens))
            # Borrowed token arrays remain live for the synchronous fake call. A
            # real wrapper must retain them through native synchronization/free.
            code=api.call('llama_decode',context,batch);need(type(code) is int and code==0,'DECODE_NONZERO_NO_RETRY:'+str(code))
            check();need(not callback_errors,'DECODE_ABORTED')
        for start in range(0,len(ids),64):decode(ids[start:start+64])
        raw=bytearray();sampled=[]
        for _ in range(64):
            check();token=api.call('llama_sampler_sample',chain,context,-1);integer(token,0,n_vocab-1,'SAMPLED_TOKEN_OUTSIDE_VOCAB');sampled.append(token)
            eog=api.call('llama_vocab_is_eog',vocab,token);need(type(eog) is bool,'EOG_RETURN_TYPE')
            if eog:
                text=bytes(raw).decode('utf-8','strict')
                def unique(pairs):
                    obj={}
                    for k,v in pairs:need(k not in obj,'DUPLICATE_JSON');obj[k]=v
                    return obj
                value=json.loads(text,object_pairs_hook=unique)
                need(value=={'status':'RESEARCH_ONLY','authority':'NONE'} and type(value) is dict,'COMPACT_SCHEMA_OR_JSON')
                result.update(output=value,sampled_ids=sampled,reported_generated_tokens=len(sampled),stop_type='eog',truncated=False)
                need(len(abi.canonical(result).encode())+len(raw)+diagnostic_bytes+1<=8192,'COMBINED_OUTPUT_LIMIT');check();return result
            raw.extend(piece(api,vocab,token,8192-diagnostic_bytes-len(raw),check));need(len(raw)+diagnostic_bytes<=8192,'COMBINED_OUTPUT_LIMIT')
            decode([token])
        raise Refused('GENERATED_LIMIT_NO_EOG_NO_RETRY')
    finally:
        failures=[]
        # Chain owns grammar/greedy; unattached sampler must be freed separately.
        for name,handle in [('llama_sampler_free',x) for x in reversed(owned)]+[('llama_sampler_free',chain),('llama_free',context),('llama_model_free',model)]:
            if handle:
                try:api.call(name,handle)
                except Exception as exc:failures.append(str(exc))
        if backend:
            try:api.call('llama_backend_free')
            except Exception as exc:failures.append(str(exc))
        need(not failures,'CLEANUP_FAILED:'+','.join(failures))
