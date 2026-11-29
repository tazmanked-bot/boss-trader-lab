"""Concrete ctypes type construction from the exact042 ABI; never exec generated code."""
from research.abi_042 import definitions as abi

ABI_SHA='55d8174a15c16f0b2b2f9bb46734d3a92f41f46c9309789e9a9487fff55cebd1'
class Hold(ValueError):pass
def need(ok,reason):
    if not ok:raise Hold(reason)
def native_hold():raise Hold('CODEX043_NATIVE_FFI_LOADING_AND_EXECUTION_HOLD')

def facade_allowed(c):
    # Actual ctypes is unreachable under this authorization; tests use only the
    # owned pure-Python facade. A CLI flag or forged receipt cannot enable native.
    from .synthetic import CtypesDouble
    if type(c) is not CtypesDouble:native_hold()

def define_types(c):
    facade_allowed(c);need(abi.digest(abi.manifest())==ABI_SHA,'PINNED_ABI_MANIFEST_DRIFT')
    for typ,size in ((c.c_void_p,8),(c.c_size_t,8),(c.c_int,4),(c.c_bool,1),(c.c_float,4)):
        need(c.sizeof(typ)==size,'ABI_PRIMITIVE_SIZE')
    types={'i32':c.c_int32,'u32':c.c_uint32,'enum':c.c_int,'float':c.c_float,'bool':c.c_bool,'size':c.c_size_t,
           'ptr':c.c_void_p,'ptrptr':c.POINTER(c.c_void_p),'charp':c.c_char_p,'charbuf':c.POINTER(c.c_char),
           'floatp':c.POINTER(c.c_float),'i32p':c.POINTER(c.c_int32),'i32pp':c.POINTER(c.POINTER(c.c_int32)),'i8p':c.POINTER(c.c_int8),'void':None}
    for name,(ret,args) in abi.CALLBACKS.items():types[name]=c.CFUNCTYPE(types[ret],*(types[x] for x in args))
    for name,fields in abi.STRUCTS.items():
        cls=type(name,(c.Structure,),{'_fields_':[(field,types[kind]) for field,kind in fields]});types[name]=cls
        expected=abi.layout(fields)
        need(c.sizeof(cls)==expected['size'] and c.alignment(cls)==expected['alignment'],'ABI_STRUCT_SIZE_ALIGNMENT:'+name)
        for f in expected['fields']:need(getattr(cls,f['name']).offset==f['offset'],'ABI_FIELD_OFFSET:'+name+'.'+f['name'])
    return types

def bind_symbols(c,providers):
    types=define_types(c);need(set(providers)==set(abi.SIGNATURES),'EXACT_SYMBOL_CATALOG_REQUIRED');bound={}
    for name,(ret,args) in abi.SIGNATURES.items():
        fn=providers[name];need(callable(fn),'SYMBOL_NOT_CALLABLE:'+name)
        fn.argtypes=[types[x] for x in args];fn.restype=types[ret];bound[name]=fn
    return types,bound
