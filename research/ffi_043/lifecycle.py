"""Concrete-bridge lifecycle;042 algorithm and bounds retained, no fake API dispatch."""
import json
import math
from research.abi_042 import definitions as abi, worker as reviewed
from .bridge import Bridge
from .types import ABI_SHA
need=reviewed.need
integer=reviewed.integer
defaults=reviewed.defaults
tokenize=reviewed.tokenize
piece=reviewed.piece
PROMPT=reviewed.PROMPT
GRAMMAR=reviewed.GRAMMAR
MODEL_SHA=reviewed.MODEL_SHA
Refused=reviewed.Refused

def run(api,phase,*,prior=None,check=lambda:None,diagnostic_bytes=0):
    need(type(api) is Bridge,'CONCRETE_BRIDGE_REQUIRED');need(phase in ('tokenization','first-response'),'PHASE')
    need(abi.digest(abi.manifest())==ABI_SHA,'ABI_DRIFT');integer(diagnostic_bytes,0,8192,'DIAGNOSTIC_BOUND')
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
        result={'mode':'SYNTHETIC_CTYPES_BRIDGE_NOT_NATIVE','abi_sha256':ABI_SHA,'model_sha256':MODEL_SHA,'prompt_sha256':abi.hashlib.sha256(PROMPT.encode()).hexdigest(),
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
        api.cleanup_all()
