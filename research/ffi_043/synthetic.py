"""Owned pure-Python ctypes and C-function doubles. No ctypes/_ctypes import."""
from research.abi_042 import worker as fixture

class TypeMeta(type):
    def __mul__(cls,n):
        if type(n) is not int or not 0<=n<=8192:raise ValueError('SYNTHETIC_ARRAY_BOUND')
        return type('Array'+str(n),(Array,),{'element':cls,'count':n,'_size':cls._size*n,'_alignment':cls._alignment})

class Scalar(metaclass=TypeMeta):_size=0;_alignment=1;_kind='int'
def scalar(name,size,alignment,kind='int'):return type(name,(Scalar,),{'_size':size,'_alignment':alignment,'_kind':kind})
class Array(metaclass=TypeMeta):
    def __init__(self,*values):self.values=list(values)+[0]*(self.count-len(values))
    def __len__(self):return self.count
    def __getitem__(self,key):return self.values[key]
    def __setitem__(self,key,value):self.values[key]=value
    @property
    def raw(self):return bytes(self.values)

class Field:
    def __init__(self,name,kind,offset):self.name=name;self.kind=kind;self.offset=offset
    def __get__(self,obj,owner):
        if obj is None:return self
        if self.name in obj.values:return obj.values[self.name]
        if getattr(self.kind,'_callback',False):return self.kind()
        return {'bool':False,'float':0.0,'ptr':None,'int':0}[self.kind._kind]
    def __set__(self,obj,value):
        if self.kind._kind=='float':value=float(value)
        obj.values[self.name]=value

class StructMeta(TypeMeta):
    def __new__(meta,name,bases,attrs):
        cls=super().__new__(meta,name,bases,attrs);offset=0;align=1
        for field,kind in attrs.get('_fields_',[]):
            offset=(offset+kind._alignment-1)//kind._alignment*kind._alignment
            setattr(cls,field,Field(field,kind,offset));offset+=kind._size;align=max(align,kind._alignment)
        cls._size=(offset+align-1)//align*align;cls._alignment=align;return cls
class Structure(metaclass=StructMeta):
    def __init__(self,**values):self.values={};[setattr(self,n,v) for n,v in values.items()]

class CtypesDouble:
    Structure=Structure
    c_int32=scalar('i32',4,4);c_uint32=scalar('u32',4,4);c_int=scalar('enum',4,4);c_float=scalar('float',4,4,'float')
    c_bool=scalar('bool',1,1,'bool');c_size_t=scalar('size',8,8);c_void_p=scalar('ptr',8,8,'ptr');c_char_p=scalar('charp',8,8,'ptr')
    c_char=scalar('char',1,1);c_int8=scalar('i8',1,1)
    @staticmethod
    def sizeof(kind):return kind._size
    @staticmethod
    def alignment(kind):return kind._alignment
    @staticmethod
    def POINTER(kind):return scalar('P'+kind.__name__,8,8,'ptr')
    @staticmethod
    def CFUNCTYPE(restype,*args):
        class Callback(Scalar):
            _size=8;_alignment=8;_kind='ptr';_callback=True
            def __init__(self,fn=None):self.fn=fn
            def __bool__(self):return self.fn is not None
            def __call__(self,*values):return self.fn(*values)
        Callback._restype_=restype;Callback._argtypes_=args;return Callback
    def create_string_buffer(self,n):return (self.c_char*n)()
    @staticmethod
    def CDLL(*args,**kwargs):raise AssertionError('SYNTHETIC_FACADE_MUST_NOT_LOAD_LIBRARIES')

class FunctionDouble:
    def __init__(self,name,backend):self.name=name;self.backend=backend;self.argtypes=None;self.restype=None;self.override=None
    def __call__(self,*args):
        if self.override is not None:
            if isinstance(self.override,BaseException):raise self.override
            return self.override(*args) if callable(self.override) else self.override
        values=[]
        for index,value in enumerate(args):
            if isinstance(value,Structure):value={field:getattr(value,field) for field,_ in value._fields_}
            elif type(value) is int and getattr(self.argtypes[index],'_kind',None)=='ptr' and value in self.backend.reverse:value=self.backend.reverse[value]
            values.append(value)
        if self.name=='llama_decode':values[1]={'n_tokens':values[1]['n_tokens'],'tokens':values[1]['token'],'borrowed':True}
        result=self.backend.fixture.call(self.name,*values)
        if self.name=='llama_model_default_params':result.update(n_gpu_layers=-1,split_mode=1,load_mode=-1,lazy_mode=1,use_extra_bufts=True)
        if self.name=='llama_context_default_params':result.update(n_ctx=512,n_batch=2048,n_ubatch=512,n_seq_max=1,n_outputs_max_per_seq=1,n_threads=4,n_threads_batch=4,rope_scaling_type=-1,pooling_type=-1,attention_type=-1,flash_attn_type=-1,no_perf=True,offload_kqv=True,op_offload=True,swa_full=True)
        if isinstance(self.restype,type) and issubclass(self.restype,Structure):
            if self.name=='llama_batch_get_one':return self.restype(n_tokens=result['n_tokens'],token=result['tokens'])
            return self.restype(**result)
        if type(result) is str and result in self.backend.handles:return self.backend.handles[result]
        return result

class NativeDouble:
    def __init__(self,**kwargs):
        self.fixture=fixture.FakeABI(**kwargs)
        self.handles={'cpu-reg':0x100,'cpu-dev':0x101,'vocab':0x102,'model':0x200,'context':0x300,'chain':0x400,'grammar':0x401,'greedy':0x402}
        self.reverse={v:k for k,v in self.handles.items()}
        from research.abi_042 import definitions
        self.functions={name:FunctionDouble(name,self) for name in definitions.SIGNATURES}
