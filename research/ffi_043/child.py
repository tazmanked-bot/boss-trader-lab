"""Actual phase bodies and disabled isolated child entry. No import of ctypes now."""
import json
import sys
from .types import define_types,native_hold,need


def qualify_ffi(c):
    types=define_types(c)
    # Model-free declaration/callback exercise. Actual ctypes/libffi execution is
    # blocked by define_types' current authorization gate; tests use pure doubles.
    progress=types['progress'](lambda value,user: value==0.5)
    abort=types['abort'](lambda user:True)
    need(progress(0.5,None) is True and abort(None) is True,'FFI_CALLBACK_POLARITY')
    return {'operation':'SYNTHETIC_FFI_SHAPE_CHECK','compiled_C_layout_measured':False,'libllama_loaded':False}


def qualify_library(bridge):
    from .lifecycle import integer
    try:
        need(integer(bridge.call('ggml_backend_reg_count'),1,16,'CPU_REGISTRY')==1,'CPU_ONLY')
        reg=bridge.call('ggml_backend_reg_get',0);need(reg and bridge.call('ggml_backend_reg_name',reg)==b'CPU','CPU_ONLY')
        count=integer(bridge.call('ggml_backend_dev_count'),1,16,'CPU_DEVICES')
        for index in range(count):
            dev=bridge.call('ggml_backend_dev_get',index);integer(bridge.call('ggml_backend_dev_type',dev),0,0,'CPU_ONLY')
        model=bridge.call('llama_model_default_params');context=bridge.call('llama_context_default_params');chain=bridge.call('llama_sampler_chain_default_params')
        # Known source defaults are consistency probes, not independent sizeof C.
        need(model['n_gpu_layers']==-1 and model['load_mode']==-1 and model['lazy_mode']==1,'MODEL_DEFAULT_PROBE')
        need(context['n_ctx']==512 and context['n_batch']==2048 and context['n_ubatch']==512 and context['n_threads']>0,'CONTEXT_DEFAULT_PROBE')
        need(chain=={'no_perf':True},'CHAIN_DEFAULT_PROBE')
        bridge.call('llama_backend_init')
        return {'operation':'SYNTHETIC_LIBRARY_DEFAULT_PROBE','model_loaded':False,'compiled_C_layout_measured':False}
    finally:bridge.cleanup_all()


def native_phase(scope,approval):
    native_hold() # Not configurable by flags, receipts, environment or input.
    # Concrete future child dispatch source; never reached under this issue.
    import ctypes
    from .bridge import Bridge,load_pinned_libraries
    if scope['phase']=='ffi':return qualify_ffi(ctypes)
    handles=load_pinned_libraries(ctypes,scope['closure'])
    providers={name:getattr(handles[path],name) for name,path in scope['symbol_providers'].items()}
    bridge=Bridge(ctypes,providers,phase=scope['phase'],check=scope['continuous_guard'])
    if scope['phase']=='library':return qualify_library(bridge)
    from .lifecycle import run
    return run(bridge,'tokenization' if scope['phase']=='vocabulary' else 'first-response',prior=scope.get('tokenizer_receipt'),check=scope['continuous_guard'])


def main(argv=None):
    args=sys.argv[1:] if argv is None else argv
    # Do not read any scope/approval/model path before the unconditional gate.
    try:native_hold()
    except ValueError as exc:
        print(json.dumps({'operation':'HOLD','reason':str(exc),'native_execution_count':0,'phase_arguments':args[:2]}));return 2

if __name__=='__main__':raise SystemExit(main())
