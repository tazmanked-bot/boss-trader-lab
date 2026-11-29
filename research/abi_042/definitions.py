"""Pinned source-derived x86-64 SysV LP64 ABI. Never imports ctypes or loads a DSO.

Computed layouts are conditional ABI predictions, not independently measured C
layouts. The generated declaration factory is review material, never executed here.
"""
import hashlib
import json

COMMIT='0978a6e9022fb9bd6874b86154ee304e81929b9f'
TREE='5e472b707005dec79feedd0942c3814fb88b9a6d'
LIB_SHA='e452a9e7d4095775d767c02bab54bb48ac30384ce093c68cf130d8473b5de40b'
HEADER_BLOBS={'include/llama.h':'3877b69e2d1e8559e4614ba61a7dcc0e4dc2343e','ggml/include/ggml.h':'3ed4181408fbc6d409a470e1a8ee9b4db379daea','ggml/include/ggml-backend.h':'afb86338aac80da7c663b23bb5faf585f61a46b8'}
PROFILE={'name':'x86_64-sysv-lp64-source-derived','pointer_bytes':8,'size_t_bytes':8,'int32_bytes':4,'enum_bytes':4,'bool_bytes':1,'float_bytes':4,'packing':'native-no-pack','target_measured':False}
STRUCTS={
 'TensorBuftOverride':[('pattern','charp'),('buft','ptr')],
 'ModelParams':[('devices','ptrptr'),('tensor_buft_overrides','ptr'),('n_gpu_layers','i32'),('split_mode','enum'),('load_mode','enum'),('lazy_mode','enum'),('main_gpu','i32'),('tensor_split','floatp'),('progress_callback','progress'),('progress_callback_user_data','ptr'),('kv_overrides','ptr')]+[(n,'bool') for n in ('vocab_only','check_tensors','use_extra_bufts','no_host','no_alloc','load_mtp')],
 'SamplerSeqConfig':[('seq_id','i32'),('sampler','ptr')],
 'ContextParams':[(n,'u32') for n in ('n_ctx','n_batch','n_ubatch','n_seq_max','n_rs_seq','n_outputs_max','n_outputs_max_per_seq')]+[(n,'i32') for n in ('n_threads','n_threads_batch')]+[(n,'enum') for n in ('ctx_type','rope_scaling_type','pooling_type','attention_type','flash_attn_type')]+[(n,'float') for n in ('rope_freq_base','rope_freq_scale','yarn_ext_factor','yarn_attn_factor','yarn_beta_fast','yarn_beta_slow')]+[('yarn_orig_ctx','u32'),('defrag_thold','float'),('cb_eval','eval'),('cb_eval_user_data','ptr'),('type_k','enum'),('type_v','enum'),('moe_cache_size','size'),('abort_callback','abort'),('abort_callback_data','ptr')]+[(n,'bool') for n in ('embeddings','offload_kqv','no_perf','op_offload','swa_full','kv_unified')]+[('samplers','ptr'),('n_samplers','size'),('ctx_other','ptr')],
 'Batch':[('n_tokens','i32'),('token','i32p'),('embd','floatp'),('pos','i32p'),('n_seq_id','i32p'),('seq_id','i32pp'),('logits','i8p')],
 'ChainParams':[('no_perf','bool')],
}
PRIMITIVES={'i32':(4,4),'u32':(4,4),'enum':(4,4),'float':(4,4),'bool':(1,1),'size':(8,8)}
POINTERS={'ptr','ptrptr','charp','floatp','i32p','i32pp','i8p','progress','abort','eval'}
CALLBACKS={'progress':('bool',['float','ptr']),'abort':('bool',['ptr']),'eval':('bool',['ptr','bool','ptr'])}
SIGNATURES={
 'llama_backend_init':('void',[]),'llama_backend_free':('void',[]),
 'llama_model_default_params':('ModelParams',[]),'llama_model_load_from_file':('ptr',['charp','ModelParams']),
 'llama_model_free':('void',['ptr']),'llama_model_get_vocab':('ptr',['ptr']),'llama_vocab_n_tokens':('i32',['ptr']),
 'llama_tokenize':('i32',['ptr','charp','i32','i32p','i32','bool','bool']),
 'llama_context_default_params':('ContextParams',[]),'llama_init_from_model':('ptr',['ptr','ContextParams']),
 'llama_free':('void',['ptr']),'llama_n_ctx':('u32',['ptr']),'llama_n_batch':('u32',['ptr']),'llama_n_ubatch':('u32',['ptr']),
 'llama_set_abort_callback':('void',['ptr','abort','ptr']),
 'llama_batch_get_one':('Batch',['i32p','i32']),'llama_batch_init':('Batch',['i32','i32','i32']),'llama_batch_free':('void',['Batch']),
 'llama_decode':('i32',['ptr','Batch']),
 'llama_sampler_chain_default_params':('ChainParams',[]),'llama_sampler_chain_init':('ptr',['ChainParams']),
 'llama_sampler_init_grammar':('ptr',['ptr','charp','charp']),'llama_sampler_init_greedy':('ptr',[]),
 'llama_sampler_chain_add':('void',['ptr','ptr']),'llama_sampler_sample':('i32',['ptr','ptr','i32']),
 'llama_sampler_accept':('void',['ptr','i32']),'llama_sampler_free':('void',['ptr']),
 'llama_vocab_is_eog':('bool',['ptr','i32']),'llama_token_to_piece':('i32',['ptr','i32','charbuf','i32','i32','bool']),
 'ggml_backend_reg_count':('size',[]),'ggml_backend_reg_get':('ptr',['size']),'ggml_backend_reg_name':('charp',['ptr']),
 'ggml_backend_dev_count':('size',[]),'ggml_backend_dev_get':('ptr',['size']),'ggml_backend_dev_type':('enum',['ptr']),
}
OBSERVED=set(SIGNATURES)-{'llama_n_ctx','llama_n_batch','llama_n_ubatch','ggml_backend_reg_count','ggml_backend_reg_get','ggml_backend_reg_name','ggml_backend_dev_count','ggml_backend_dev_get','ggml_backend_dev_type'}
# batch_init/free and sampler_accept are declared for audit completeness but NOT
# called: borrowed batch_get_one buffers and sample's automatic accept are used.


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(value):return hashlib.sha256(canonical(value).encode()).hexdigest()
def layout(fields):
    offset=0;alignment=1;out=[]
    for name,kind in fields:
        size,align=(8,8) if kind in POINTERS else PRIMITIVES[kind]
        start=(offset+align-1)//align*align;out.append({'name':name,'type':kind,'offset':start,'size':size,'padding_before':start-offset});offset=start+size;alignment=max(alignment,align)
    size=(offset+alignment-1)//alignment*alignment
    return {'size':size,'alignment':alignment,'tail_padding':size-offset,'fields':out}

def manifest():
    result = {'source_commit':COMMIT,'source_tree':TREE,'header_blobs':dict(HEADER_BLOBS),'profile':dict(PROFILE),
            'layouts':{name:layout(fields) for name,fields in STRUCTS.items()},'callbacks':CALLBACKS,'signatures':SIGNATURES,
            'additional_passive_exports_required':sorted(set(SIGNATURES)-OBSERVED),'library_sha256':LIB_SHA,'native_call_abi':'HOLD_NOT_TARGET_MEASURED'}
    return json.loads(canonical(result))

def declarations():
    types={'i32':'c.c_int32','u32':'c.c_uint32','enum':'c.c_int','float':'c.c_float','bool':'c.c_bool','size':'c.c_size_t','ptr':'c.c_void_p',
           'ptrptr':'c.POINTER(c.c_void_p)','charp':'c.c_char_p','charbuf':'c.POINTER(c.c_char)','floatp':'c.POINTER(c.c_float)',
           'i32p':'c.POINTER(c.c_int32)','i32pp':'c.POINTER(c.POINTER(c.c_int32))','i8p':'c.POINTER(c.c_int8)','void':'None'}
    lines=['# REVIEW ONLY. No loader/import. Never executed by CODEX042.','def declare(c, api):',
           '    assert c.sizeof(c.c_void_p) == 8 and c.sizeof(c.c_size_t) == 8',
           '    assert c.sizeof(c.c_int) == 4 and c.sizeof(c.c_bool) == 1 and c.sizeof(c.c_float) == 4']
    for name,(result,args) in CALLBACKS.items():
        lines.append('    '+name+' = c.CFUNCTYPE('+', '.join(types[x] for x in [result,*args])+')');types[name]=name
    for name,fields in STRUCTS.items():
        lines+=['    class '+name+'(c.Structure):','        _fields_ = ['+', '.join('('+repr(n)+', '+types[k]+')' for n,k in fields)+']'];types[name]=name
        expected=layout(fields)
        lines.append('    assert c.sizeof('+name+') == '+str(expected['size'])+' and c.alignment('+name+') == '+str(expected['alignment']))
        for f in expected['fields']:lines.append('    assert '+name+'.'+f['name']+'.offset == '+str(f['offset']))
    for name,(result,args) in SIGNATURES.items():
        lines+=['    api['+repr(name)+'].argtypes = ['+', '.join(types[t] for t in args)+']','    api['+repr(name)+'].restype = '+types[result]]
    lines.append('    return {"ModelParams": ModelParams, "ContextParams": ContextParams, "Batch": Batch, "ChainParams": ChainParams}')
    return '\n'.join(lines)+'\n'
