"""Fixed model-free child. Only future parent-authorized --ffi imports ctypes."""
import json
import os
import sys
from . import data


def need(ok,reason):
    if not ok:raise ValueError(reason)


def qualify(c):
    # No symbol binding, library loading, model, caller functions or dynamic code.
    kinds={'i32':c.c_int32,'u32':c.c_uint32,'enum':c.c_int,'float':c.c_float,'bool':c.c_bool,'size':c.c_size_t,
           'ptr':c.c_void_p,'ptrptr':c.POINTER(c.c_void_p),'charp':c.c_char_p,'floatp':c.POINTER(c.c_float),
           'i32p':c.POINTER(c.c_int32),'i32pp':c.POINTER(c.POINTER(c.c_int32)),'i8p':c.POINTER(c.c_int8)}
    for name,size,align in [('i32',4,4),('u32',4,4),('enum',4,4),('float',4,4),('bool',1,1),('size',8,8),('ptr',8,8)]:
        need(c.sizeof(kinds[name])==size and c.alignment(kinds[name])==align,'PRIMITIVE_LAYOUT')
    for name,(ret,args) in data.CALLBACKS.items():kinds[name]=c.CFUNCTYPE(kinds[ret],*(kinds[a] for a in args))
    measured={}
    for name,fields in data.STRUCTS.items():
        cls=type(name,(c.Structure,),{'_fields_':[(field,kinds[kind]) for field,kind in fields]})
        expected=data.LAYOUTS[name]
        need(c.sizeof(cls)==expected['size'] and c.alignment(cls)==expected['alignment'],'STRUCT_SIZE_ALIGNMENT')
        offsets={field:getattr(cls,field).offset for field,_ in fields}
        need(offsets=={f['name']:f['offset'] for f in expected['fields']},'STRUCT_FIELD_OFFSET')
        measured[name]={'size':c.sizeof(cls),'alignment':c.alignment(cls),'offsets':offsets}
    calls=[]
    # Fixed callbacks, strongly referenced until every roundtrip completes. No
    # caller-defined functions. False progress / true abort are STOP polarities.
    def progress(value,user):calls.append(('progress',value,user));return value==0.5 and user is None
    def abort(user):calls.append(('abort',user));return user is None
    def evaluate(tensor,ask,user):calls.append(('eval',tensor,ask,user));return bool(ask) and tensor is None and user is None
    callbacks=(kinds['progress'](progress),kinds['abort'](abort),kinds['eval'](evaluate))
    need(callbacks[0](0.5,None) is True and callbacks[0](0.0,None) is False,'PROGRESS_ROUNDTRIP')
    need(callbacks[1](None) is True and callbacks[1](1) is False,'ABORT_ROUNDTRIP')
    need(callbacks[2](None,True,None) is True and callbacks[2](None,False,None) is False,'EVAL_ROUNDTRIP')
    need(len(calls)==6,'CALLBACK_COUNT')
    return {'operation':'STAGE_A_PYTHON_FFI_PASS','abi_sha256':data.ABI_SHA,'layouts':measured,'callback_roundtrips':6,
            'compiled_C_ABI_verified':False,'libllama_loaded':False,'model_loaded':False,'tokenization':False,'inference':False}


def inspect_namespace(launch):
    need(sys.flags.isolated==1 and sys.flags.no_site==1 and sys.dont_write_bytecode,'ISOLATED_PYTHON_FLAGS')
    need(sys.version_info[:2]==(3,13) and sys.platform=='linux','TARGET_PYTHON313_LINUX')
    need(os.readlink('/proc/self/ns/net')!=launch['parent_net'] and os.readlink('/proc/self/ns/pid')!=launch['parent_pid'],'NAMESPACE_IDENTITY')
    need(all(not os.path.exists(p) for p in ('/runtime','/model','/home','/root','/etc/shadow','/etc/ssh','/run/user','/sys/fs/cgroup')),'HOST_OR_MODEL_ACCESS')
    need(os.environ=={'HOME':'/work/home','TMPDIR':'/work/tmp','PATH':'/nonexistent','LC_ALL':'C','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'},'CLEARED_ENVIRONMENT')
    with open('/proc/net/dev') as f:
        interfaces=[line.split(':',1)[0].strip() for line in f if ':' in line]
    need(set(interfaces)<={'lo'},'EXTERNAL_INTERFACE')
    with open('/proc/self/mountinfo') as f:mounts={line.split()[4]:line.split()[5].split(',') for line in f}
    need(all('ro' in mounts.get(p,[]) and os.path.isfile(p) for p in launch['ro_files']),'EXACT_RO_FILES')
    # Parent wrapper enforces these before exec. Check kernel-reported child view.
    limits={}
    with open('/proc/self/limits') as f:
        for line in f:
            for name in ('Max cpu time','Max file size','Max open files','Max core file size'):
                if line.startswith(name):limits[name]=line[len(name):].split()[:2]
    need(limits=={'Max cpu time':['20','20'],'Max file size':['0','0'],'Max open files':['64','64'],'Max core file size':['0','0']},'CHILD_RLIMITS')
    need(os.getpriority(os.PRIO_PROCESS,0)==10 and len(os.sched_getaffinity(0))==1,'CHILD_CPU_NICE')
    return {'net_pid_isolated':True,'exact_ro_files':True,'no_credentials_model_llama':True,'rlimits_verified':True,'single_cpu_nice10':True}


def main():
    try:
        need(sys.argv[1:] in (['--namespace'],['--ffi']),'FIXED_CHILD_ARGV')
        # Input exists only after an exclusive parent attempt and approval.
        with open('/input/launch.json','rb') as f:raw=f.read(16385)
        need(len(raw)<=16384,'LAUNCH_BOUND');launch=json.loads(raw)
        mode='namespace' if sys.argv[1]=='--namespace' else 'ffi'
        need(launch['mode']==mode and launch['one_shot'] is True and len(launch['nonce'])==64 and launch['abi_sha256']==data.ABI_SHA,'PARENT_LAUNCH_SCOPE')
        checks=inspect_namespace(launch)
        if mode=='namespace':
            need('ctypes' not in sys.modules and '_ctypes' not in sys.modules,'HARMLESS_NO_CTYPES')
            result={'operation':'STAGE_A_NAMESPACE_PASS','checks':checks,'ctypes_imported':False}
        else:
            import ctypes
            result=qualify(ctypes);result['checks']=checks
        print(json.dumps(result,sort_keys=True,separators=(',',':')));return 0
    except BaseException as exc:
        # Sanitized category only: do not leak private paths/full import trace.
        reason=str(exc) if type(exc) is ValueError else type(exc).__name__
        if isinstance(exc,ModuleNotFoundError):reason='MISSING_MODULE:'+str(exc.name)
        print(json.dumps({'operation':'FAIL','reason':reason[:128]}));return 2

if __name__=='__main__':raise SystemExit(main())
