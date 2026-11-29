"""Concrete ctypes marshalling, by-value structs, callbacks and buffer ownership.

No native import/loading occurs in this module. The same implementations are
exercised using an owned pure-Python ctypes facade, never real ctypes.
"""
from research.abi_042 import definitions as abi
from .types import need,native_hold,facade_allowed,bind_symbols
from .phases import ALLOWED
from research.abi_042 import worker as bounds
import math

class Bridge:
    def __init__(self,c,providers,*,phase='response',check=lambda:None):
        check();facade_allowed(c);need(phase in ALLOWED and phase!='ffi','BRIDGE_STAGE');self.phase=phase;self.c=c;self.types,self.api=bind_symbols(c,providers);self.check=check
        self.children={};self.callbacks=[];self.callback_errors=[];self.backing=[];self.backing_tokens=0
        self.owned={'model':[],'context':[],'sampler':[]};self.backend=False;self.poisoned=False
        self.closed=False;self.context_freed=False;self.mode='SYNTHETIC_CTYPES_DOUBLE_NOT_NATIVE'
    def _guard(self):need(not self.closed,'BRIDGE_CLOSED');self.check();need(not self.callback_errors,'CALLBACK_FAILED')
    def _callback(self,kind,fn):
        if fn is None:return self.types[kind]()
        def wrapped(*args):
            try:
                self.check();value=fn(*args);need(type(value) is bool,'CALLBACK_BOOL_RETURN');return value
            except BaseException as exc:
                self.callback_errors.append(type(exc).__name__+':'+str(exc));return kind=='abort'
        cb=self.types[kind](wrapped);self.callbacks.extend((fn,wrapped,cb));return cb
    def _struct(self,kind,values):
        need(type(values) is dict and set(values)=={n for n,_ in abi.STRUCTS[kind]},'STRUCT_FIELD_SET:'+kind)
        result=self.types[kind]()
        for name,tag in abi.STRUCTS[kind]:
            value=values[name]
            if tag in abi.CALLBACKS:value=self._callback(tag,value)
            elif tag=='bool':need(type(value) is bool,'STRUCT_BOOL:'+name)
            elif tag in ('i32','enum'):need(type(value) is int and -2**31<=value<2**31,'STRUCT_INT32:'+name)
            elif tag=='u32':need(type(value) is int and 0<=value<2**32,'STRUCT_UINT32:'+name)
            elif tag=='float':need(type(value) in (int,float) and math.isfinite(value) and abs(value)<=3.4028234663852886e38,'STRUCT_FLOAT:'+name)
            elif tag=='size':need(type(value) is int and 0<=value<2**64,'STRUCT_SIZE:'+name)
            elif tag in abi.POINTERS:need(value is None,'UNREVIEWED_STRUCT_POINTER:'+name)
            setattr(result,name,value)
        self.backing.append(result);return result
    def _defaults(self,kind,value):
        need(isinstance(value,self.types[kind]),'BY_VALUE_STRUCT_RETURN:'+kind)
        # Pointer/callback defaults are never reused as opaque live addresses.
        # They are explicitly overridden to NULL or owned callbacks by the runner.
        out={}
        for name,tag in abi.STRUCTS[kind]:
            field=getattr(value,name)
            if tag in abi.POINTERS:need(not field,'NON_NULL_DEFAULT_POINTER:'+name);field=None
            out[name]=field
        return out
    def _invoke(self,name,*args):
        self._guard();need(name in self.api,'UNBOUND_SYMBOL')
        if name=='llama_sampler_chain_add':need(args[0] in self.owned['sampler'] and args[1] in self.owned['sampler'] and args[0]!=args[1],'SAMPLER_OWNERSHIP')
        value=self.api[name](*args)
        # Adopt resources and ownership transfer BEFORE any post-call guard can
        # raise, otherwise a successful allocation/chain_add could be leaked or
        # double-freed on STOP at exactly this boundary.
        kind={'llama_model_load_from_file':'model','llama_init_from_model':'context','llama_sampler_chain_init':'sampler','llama_sampler_init_grammar':'sampler','llama_sampler_init_greedy':'sampler'}.get(name)
        if kind and value:
            need(type(value) is int and value>0 and all(value not in x for x in self.owned.values()),'INVALID_OR_ALIASED_OWNED_HANDLE')
            self.owned[kind].append(value)
        if name=='llama_sampler_chain_add':self.children.setdefault(args[0],[]).append(args[1]);self.owned['sampler'].remove(args[1])
        if name=='llama_backend_init':self.backend=True
        self.check();need(not self.callback_errors,'CALLBACK_FAILED');return value
    def call(self,name,*args):
        self._guard();need(name in abi.SIGNATURES and name in ALLOWED[self.phase],'PHASE_SYMBOL_ALLOWLIST')
        if name in ('llama_model_default_params','llama_context_default_params','llama_sampler_chain_default_params'):
            kind={'llama_model_default_params':'ModelParams','llama_context_default_params':'ContextParams','llama_sampler_chain_default_params':'ChainParams'}[name]
            return self._defaults(kind,self._invoke(name))
        if name in ('llama_model_load_from_file','llama_init_from_model','llama_sampler_chain_init'):
            kind={'llama_model_load_from_file':'ModelParams','llama_init_from_model':'ContextParams','llama_sampler_chain_init':'ChainParams'}[name]
            if name=='llama_model_load_from_file':
                need(args[0]==b'/model/model.gguf' and args[-1]['vocab_only'] is (self.phase=='vocabulary') and args[-1]['n_gpu_layers']==0 and args[-1]['load_mode']==1 and args[-1]['lazy_mode']==0,'MODEL_PHASE_PATH_POLICY')
            if name=='llama_init_from_model':
                need(all(args[-1][k]==v for k,v in {'n_ctx':2048,'n_batch':64,'n_ubatch':64,'n_threads':1,'n_threads_batch':1,'offload_kqv':False,'op_offload':False,'n_samplers':0}.items()),'CONTEXT_LIMIT_POLICY')
            converted=(*args[:-1],self._struct(kind,args[-1]));return self._invoke(name,*converted)
        if name=='llama_tokenize':
            vocab,text,length,out,capacity,add,parse=args
            need(type(text) is bytes and text==bounds.PROMPT.encode() and length==len(text) and type(capacity) is int and 0<capacity<=1984 and len(out)==capacity,'TOKEN_BUFFER_ARGUMENTS')
            array=(self.c.c_int32*capacity)(*out);self.backing.append((text,array))
            count=self._invoke(name,vocab,text,length,array,capacity,add,parse)
            need(type(count) is int and -2**31<=count<2**31,'TOKEN_COUNT_TYPE')
            if count>=0:
                need(count<=capacity,'TOKEN_BUFFER_OVERRUN');out[:count]=[array[i] for i in range(count)]
            return count
        if name=='llama_token_to_piece':
            vocab,token,out,capacity,lstrip,special=args
            need(type(out) is bytearray and type(capacity) is int and 0<capacity<=8192 and len(out)==capacity,'PIECE_BUFFER_ARGUMENTS')
            buffer=self.c.create_string_buffer(capacity);self.backing.append(buffer)
            count=self._invoke(name,vocab,token,buffer,capacity,lstrip,special)
            need(type(count) is int and -2**31<=count<2**31,'PIECE_COUNT_TYPE')
            if count>=0:need(count<=capacity,'PIECE_BUFFER_OVERRUN');out[:count]=buffer.raw[:count]
            return count
        if name=='llama_batch_get_one':
            tokens,n=args;need(type(tokens) is list and type(n) is int and n==len(tokens) and 0<n<=64,'BATCH_BUFFER_BOUNDS')
            need(all(type(t) is int and 0<=t<2**31 for t in tokens),'BATCH_TOKEN_TYPE')
            need(self.backing_tokens+n<=2048,'BACKING_TOKEN_BUDGET')
            array=(self.c.c_int32*n)(*tokens);self.backing.append(array);batch=self._invoke(name,array,n)
            need(isinstance(batch,self.types['Batch']) and batch.n_tokens==n,'BATCH_BY_VALUE_RETURN')
            self.backing.append(batch);self.backing_tokens+=n;return batch
        if name=='llama_sampler_init_grammar':
            need(args[1:]==(bounds.GRAMMAR.encode(),b'root'),'FIXED_COMPACT_GRAMMAR')
        if name=='llama_backend_init':
            need(self._invoke('ggml_backend_reg_count')==1,'CPU_REGISTRY_REQUIRED_BEFORE_BACKEND_INIT')
            reg=self._invoke('ggml_backend_reg_get',0);need(reg and self._invoke('ggml_backend_reg_name',reg)==b'CPU','CPU_REGISTRY_REQUIRED_BEFORE_BACKEND_INIT')
            count=self._invoke('ggml_backend_dev_count');need(type(count) is int and 0<count<=16,'CPU_DEVICE_COUNT')
            for index in range(count):
                device=self._invoke('ggml_backend_dev_get',index);kind=self._invoke('ggml_backend_dev_type',device);need(type(kind) is int and kind==0,'CPU_ONLY_DEVICE')
        if name=='llama_decode':
            need(isinstance(args[1],self.types['Batch']),'BATCH_BY_VALUE_ARGUMENT');return self._invoke(name,*args)
        if name=='llama_set_abort_callback':return self._invoke(name,args[0],self._callback('abort',args[1]),args[2])
        if name in ('llama_batch_init','llama_batch_free','llama_sampler_accept'):raise ValueError('UNUSED_OR_DOUBLE_OWNERSHIP_API_FORBIDDEN')
        need(name not in ('llama_sampler_free','llama_free','llama_model_free','llama_backend_free'),'CLEANUP_ONLY_API')
        return self._invoke(name,*args)
    def cleanup_all(self):
        errors=[]
        # Attached samplers are absent from the owned list: chain free owns them.
        for kind,name in (('sampler','llama_sampler_free'),('context','llama_free')):
            for handle in list(reversed(self.owned[kind])):
                try:self.api[name](handle);self.owned[kind].remove(handle)
                except BaseException as exc:errors.append(type(exc).__name__+':'+str(exc))
        if not errors:
            for handle in list(reversed(self.owned['model'])):
                try:self.api['llama_model_free'](handle);self.owned['model'].remove(handle)
                except BaseException as exc:errors.append(type(exc).__name__+':'+str(exc))
        if not errors and self.backend:
            try:self.api['llama_backend_free']();self.backend=False
            except BaseException as exc:errors.append(type(exc).__name__+':'+str(exc))
        if errors:
            self.poisoned=True
            # Keep backing arrays/callbacks and parent model/backend if context
            # cleanup was uncertain. A qualified parent must terminate the child.
            raise ValueError('BRIDGE_CLEANUP_UNVERIFIED:'+','.join(errors))
        self.children.clear();self.backing.clear();self.callbacks.clear();self.closed=True
        return {'owned_handles_empty':True,'backing_released_after_native_free':True,'synthetic':True}


def load_pinned_libraries(c,closure):
    # Deliberately blocks even a forged approval or injected ctypes module. Only
    # separately reviewed code can replace this gate after phase qualifications.
    native_hold()
    # Real loader source, unreachable in CODEX043: explicit reviewed paths only,
    # RTLD_NOW|RTLD_LOCAL, no CDLL(None), no find_library or directory discovery.
    handles={}
    def verify_namespace_file(record):
        path=record['namespace_path'];need(path.startswith('/runtime/lib/') and '..' not in path.split('/'),'EXACT_NAMESPACE_LIBRARY_PATH')
        with open(path,'rb') as source:
            data=source.read(64*1024**2+1)
        need(len(data)==record['size'] and abi.hashlib.sha256(data).hexdigest()==record['sha256'],'NAMESPACE_LIBRARY_PIN')
    for record in closure['native_libraries']:
        verify_namespace_file(record)
        handles[record['path']]=c.CDLL(record['namespace_path'],mode=2|0)
    return handles
