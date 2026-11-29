"""Pure fake ABI, symbolic layouts and passive ELF bytes. No target library load."""
import ast
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from research.abi_042 import definitions as d, worker as w, passive as p
from research import direct_capi_042 as a

ROOT=Path(__file__).resolve().parents[1]

def success(api=None):
    token=w.run_fake(w.FakeABI(),'tokenization');api=w.FakeABI() if api is None else api
    return w.run_fake(api,'first-response',prior=token)

def inert_symbol(name=b'llama_tokenize',info=0x12,index=1,other=0):
    data=bytearray(1024);data[:16]=b'\x7fELF\x02\x01\x01'+b'\0'*9
    struct.pack_into('<HHIQQQIHHHHHH',data,16,3,62,1,0,64,256,0,64,56,1,64,3,0)
    struct.pack_into('<IIQQQQQQ',data,64,1,4,0,0,0,1024,1024,4096)
    strings=b'\0'+name+b'\0';data[512:512+len(strings)]=strings
    struct.pack_into('<IIQQQQIIQQ',data,320,0,3,0,0,512,len(strings),0,0,1,0)
    struct.pack_into('<IIQQQQIIQQ',data,384,0,11,0,0,600,48,1,0,8,24)
    struct.pack_into('<IBBHQQ',data,624,1,info,other,index,128,0)
    return bytes(data)


class ABITests(unittest.TestCase):
    def test_exact_source_and_committed_manifest_no_latest_header(self):
        manifest=json.loads((ROOT/'research/abi_042/source-abi.json').read_text());self.assertEqual(manifest,d.manifest())
        self.assertEqual(manifest['source_commit'],'0978a6e9022fb9bd6874b86154ee304e81929b9f');self.assertFalse(manifest['profile']['target_measured'])
    def test_source_derived_sizes_and_alignment(self):
        expected={'ModelParams':80,'ContextParams':168,'Batch':56,'ChainParams':1,'TensorBuftOverride':16,'SamplerSeqConfig':16}
        for name,size in expected.items():self.assertEqual(d.layout(d.STRUCTS[name])['size'],size)
    def test_critical_field_offsets_and_boolean_tail_padding(self):
        def offsets(name):return {f['name']:f['offset'] for f in d.layout(d.STRUCTS[name])['fields']}
        m=offsets('ModelParams');self.assertEqual((m['n_gpu_layers'],m['load_mode'],m['tensor_split'],m['vocab_only'],m['load_mtp']),(16,24,40,72,77))
        c=offsets('ContextParams');self.assertEqual((c['n_outputs_max'],c['cb_eval'],c['type_k'],c['moe_cache_size'],c['abort_callback'],c['embeddings'],c['samplers'],c['ctx_other']),(20,88,104,112,120,136,144,160))
        b=offsets('Batch');self.assertEqual((b['n_tokens'],b['token'],b['logits']),(0,8,48))
    def test_field_order_drift_changes_layout_manifest(self):
        changed=copy.deepcopy(d.STRUCTS['ModelParams']);changed.insert(0,('invented','bool'))
        self.assertNotEqual(d.layout(changed),d.layout(d.STRUCTS['ModelParams']))
    def test_by_value_returns_and_batch_arguments_callbacks(self):
        self.assertEqual(d.SIGNATURES['llama_model_default_params'],('ModelParams',[]));self.assertEqual(d.SIGNATURES['llama_decode'],('i32',['ptr','Batch']))
        self.assertEqual(d.SIGNATURES['llama_sampler_chain_init'],('ptr',['ChainParams']));self.assertEqual(d.CALLBACKS['abort'],('bool',['ptr']))
        self.assertEqual(d.CALLBACKS['progress'],('bool',['float','ptr']));self.assertEqual(d.CALLBACKS['eval'],('bool',['ptr','bool','ptr']))
    def test_declaration_factory_parses_but_is_never_executed(self):
        source=d.declarations();tree=ast.parse(source)
        self.assertFalse(any(isinstance(n,(ast.Import,ast.ImportFrom)) for n in ast.walk(tree)));self.assertNotIn('CDLL',source);self.assertNotIn('_pack_',source)
        self.assertIn('restype = ModelParams',source);self.assertIn('restype = Batch',source);self.assertIn('c.CFUNCTYPE(c.c_bool, c.c_void_p)',source)
    def test_mutating_manifest_does_not_change_abi(self):
        original=d.digest(d.manifest());v=d.manifest();v['signatures'].clear();v['callbacks'].clear();self.assertEqual(d.digest(d.manifest()),original)
    def test_additional_required_symbols_are_passive_queries_only(self):
        extra=set(d.manifest()['additional_passive_exports_required']);self.assertEqual(len(extra),9)
        self.assertTrue({'llama_n_ctx','llama_n_batch','llama_n_ubatch','ggml_backend_reg_count','ggml_backend_dev_type'}<=extra)
        self.assertNotIn('ggml_backend_load_all',d.SIGNATURES)


class WorkerTests(unittest.TestCase):
    def test_vocab_only_has_no_context_decode_sampler_or_piece(self):
        api=w.FakeABI();value=w.run_fake(api,'tokenization');names=[n for n,_ in api.calls]
        self.assertTrue(api.model_params['vocab_only']);self.assertEqual(api.model_params['n_gpu_layers'],0)
        self.assertFalse(any('decode' in n or 'context' in n or 'sampler' in n or 'to_piece' in n for n in names));self.assertEqual(value['ids'],[10,11,12])
        self.assertEqual(names[-2:],['llama_model_free','llama_backend_free'])
    def test_grammar_greedy_ownership_no_double_accept_or_borrowed_free(self):
        api=w.FakeABI();value=success(api);names=[n for n,_ in api.calls]
        self.assertEqual(value['output'],json.loads(w.OUTPUT));self.assertEqual(value['reported_generated_tokens'],3);self.assertEqual(api.accepted,[20,21,99])
        self.assertNotIn('llama_sampler_accept',names);self.assertNotIn('llama_batch_init',names);self.assertNotIn('llama_batch_free',names)
        self.assertEqual(names[-4:],['llama_sampler_free','llama_free','llama_model_free','llama_backend_free'])
        self.assertEqual([args[0] for n,args in api.calls if n=='llama_sampler_free'],['chain'])
    def test_context_cpu_only_fixed_caps(self):
        api=w.FakeABI();success(api);cp=api.context_params
        self.assertEqual([cp[k] for k in ('n_ctx','n_batch','n_ubatch','n_threads','n_threads_batch')],[2048,64,64,1,1])
        self.assertFalse(cp['offload_kqv']);self.assertFalse(cp['op_offload']);self.assertEqual(cp['n_samplers'],0);self.assertIsNone(cp['samplers'])
        self.assertFalse(api.model_params['vocab_only']);self.assertEqual(api.model_params['load_mode'],1);self.assertEqual(api.model_params['lazy_mode'],0)
    def test_cpu_registry_refuses_before_backend_initialization(self):
        for key,value in (('ggml_backend_reg_count',0),('ggml_backend_reg_count',2),('ggml_backend_reg_name',b'CUDA'),('ggml_backend_dev_type',1)):
            api=w.FakeABI(fail={key:value})
            with self.subTest(key=key),self.assertRaises(ValueError):w.run_fake(api,'tokenization')
            self.assertNotIn('llama_backend_init',[n for n,_ in api.calls])
    def test_abi_drift_or_nonfake_object_refuses_without_calls(self):
        api=w.FakeABI();api.abi_sha='bad'
        with self.assertRaisesRegex(ValueError,'ABI_DRIFT'):w.run_fake(api,'tokenization')
        self.assertEqual(api.calls,[])
        with self.assertRaisesRegex(ValueError,'EXACT_FAKE'):w.run_fake(object(),'tokenization')
    def test_null_handles_and_invalid_vocab_size(self):
        for key,value in (('llama_model_load_from_file',None),('llama_model_get_vocab',None),('llama_vocab_n_tokens',0),('llama_vocab_n_tokens',True),('llama_init_from_model',None),('llama_sampler_chain_init',None),('llama_sampler_init_grammar',None)):
            with self.subTest(key=key),self.assertRaises(ValueError):success(w.FakeABI(fail={key:value}))
    def test_model_or_context_struct_drift_refuses(self):
        for key in ('llama_model_default_params','llama_context_default_params'):
            with self.assertRaisesRegex(ValueError,'PARAMS_ABI'):success(w.FakeABI(fail={key:{}}))
    def test_tokenizer_negative_size_negotiation_once(self):
        api=w.FakeABI(ids=[10]*65);value=w.run_fake(api,'tokenization');self.assertEqual(len(value['ids']),65)
        self.assertEqual(sum(n=='llama_tokenize' for n,_ in api.calls),2)
    def test_tokenize_invalid_required_sizes_and_returns(self):
        for value in (-2**31,-1985,-64,0,65,True,1.5):
            api=w.FakeABI(fail={'llama_tokenize':value})
            with self.subTest(value=value),self.assertRaises(ValueError):w.run_fake(api,'tokenization')
    def test_second_negative_capacity_refuses_no_retry(self):
        api=w.FakeABI(fail={'llama_tokenize':-100})
        with self.assertRaisesRegex(ValueError,'CAPACITY'):w.run_fake(api,'tokenization')
        self.assertEqual(sum(n=='llama_tokenize' for n,_ in api.calls),2)
    def test_ids_and_sampled_tokens_must_be_inside_vocabulary(self):
        for ids in ([128],[-1],[True]):
            with self.assertRaisesRegex(ValueError,'VOCAB'):w.run_fake(w.FakeABI(ids=ids),'tokenization')
        for sampled in ([-1],[128],[True]):
            with self.assertRaisesRegex(ValueError,'VOCAB'):success(w.FakeABI(samples=sampled))
    def test_prompt_id_model_and_abi_consistency_before_context(self):
        prior=w.run_fake(w.FakeABI(),'tokenization')
        for key in ('ids','model_sha256','abi_sha256','prompt_sha256'):
            changed=copy.deepcopy(prior);changed[key]='bad';api=w.FakeABI()
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'CONSISTENCY'):w.run_fake(api,'first-response',prior=changed)
            self.assertNotIn('llama_init_from_model',[n for n,_ in api.calls])
    def test_prior_float_ids_are_not_accepted_as_integer_receipt(self):
        prior=w.run_fake(w.FakeABI(),'tokenization');prior['ids']=[10.0,11.0,12.0]
        with self.assertRaisesRegex(ValueError,'CONSISTENCY'):w.run_fake(w.FakeABI(),'first-response',prior=prior)
    def test_decode_all_nonzero_returns_refused_no_retry(self):
        for code in (1,2,-1,-9,True):
            api=w.FakeABI(fail={'llama_decode':code})
            with self.subTest(code=code),self.assertRaisesRegex(ValueError,'DECODE_NONZERO'):success(api)
            self.assertEqual(sum(n=='llama_decode' for n,_ in api.calls),1)
    def test_actual_context_queries_refuse_changed_caps(self):
        for name,value in (('llama_n_ctx',4096),('llama_n_batch',128),('llama_n_ubatch',128)):
            with self.assertRaisesRegex(ValueError,'ACTUAL_CONTEXT'):success(w.FakeABI(fail={name:value}))
    def test_eog_64_includes_eog_but_no_eog_limit_refuses(self):
        samples=[20,21]+[22]*61+[99];value=success(w.FakeABI(samples=samples))
        self.assertEqual(value['reported_generated_tokens'],64)
        api=w.FakeABI(samples=[20,21]+[22]*62)
        with self.assertRaisesRegex(ValueError,'LIMIT_NO_EOG'):success(api)
        self.assertEqual(sum(n=='llama_sampler_sample' for n,_ in api.calls),64)
    def test_eog_before_json_complete_refuses(self):
        with self.assertRaises(ValueError):success(w.FakeABI(samples=[99]))
    def test_utf8_pieces_are_combined_before_decoding(self):
        api=w.FakeABI(pieces={20:b'\xc3',21:b'\xa9'},samples=[20,21,99])
        # UTF8 is valid across the split; output still correctly refuses non-JSON.
        with self.assertRaises(json.JSONDecodeError):success(api)
        with self.assertRaises(UnicodeError):success(w.FakeABI(pieces={20:b'\xff'},samples=[20,99]))
    def test_duplicate_extra_malformed_or_wrong_authority_json_refuses(self):
        for raw in (b'{}',b'{"status":"RESEARCH_ONLY","authority":"BUY"}',b'{"status":"RESEARCH_ONLY","authority":"NONE","x":0}',b'{"status":"RESEARCH_ONLY","authority":"NONE","authority":"NONE"}'):
            with self.assertRaises(ValueError):success(w.FakeABI(pieces={20:raw},samples=[20,99]))
    def test_piece_negative_capacity_negotiation(self):
        api=w.FakeABI(pieces={20:b' '*300+w.OUTPUT},samples=[20,99]);value=success(api)
        self.assertEqual(value['output'],json.loads(w.OUTPUT));self.assertEqual(sum(n=='llama_token_to_piece' for n,_ in api.calls),2)
    def test_piece_invalid_capacity_or_count_refuses(self):
        for value in (-2**31,-9000,-256,257,True):
            with self.subTest(value=value),self.assertRaises(ValueError):success(w.FakeABI(fail={'llama_token_to_piece':value}))
    def test_diagnostic_and_output_budget_refuse(self):
        with self.assertRaises(ValueError):w.run_fake(w.FakeABI(),'first-response',prior=w.run_fake(w.FakeABI(),'tokenization'),diagnostic_bytes=8192)
        with self.assertRaises(ValueError):w.run_fake(w.FakeABI(),'tokenization',diagnostic_bytes=8193)
    def test_tokenizer_receipt_output_budget_enforced_before_return(self):
        api=w.FakeABI(ids=[100]*1984)
        with self.assertRaisesRegex(ValueError,'COMBINED_OUTPUT_LIMIT'):w.run_fake(api,'tokenization')
        self.assertEqual(api.calls[-2][0],'llama_model_free')
    def test_callback_abort_polarity_and_guard_loss(self):
        api=w.FakeABI();w.run_fake(api,'tokenization');progress=api.model_params['progress_callback'];self.assertTrue(progress(.5,None));self.assertFalse(progress(float('nan'),None))
        api=w.FakeABI();success(api);abort=api.context_params['abort_callback'];self.assertFalse(abort(None))
        count=[0]
        def check():
            count[0]+=1
            if count[0]>3:raise ValueError('STOP_OR_BINDING_LOSS')
        with self.assertRaisesRegex(ValueError,'STOP_OR_BINDING'):w.run_fake(w.FakeABI(),'tokenization',check=check)
    def test_unattached_sampler_and_owned_chain_cleanup_on_add_failure(self):
        api=w.FakeABI(fail={'llama_sampler_chain_add':ValueError('ADD_FAILED')})
        with self.assertRaisesRegex(ValueError,'ADD_FAILED'):success(api)
        self.assertEqual([args[0] for n,args in api.calls if n=='llama_sampler_free'],['grammar','chain'])
    def test_cleanup_errors_cannot_return_success(self):
        for name in ('llama_sampler_free','llama_free','llama_model_free','llama_backend_free'):
            with self.assertRaisesRegex(ValueError,'CLEANUP_FAILED'):success(w.FakeABI(fail={name:ValueError('SYNTHETIC_CLEANUP_FAILURE')}))
    def test_progress_abort_is_recorded_and_rejects_fake_model_handle(self):
        api=w.FakeABI()
        def load(path,params):
            self.assertFalse(params['progress_callback'](float('nan'),None));return 'model'
        api.fail['llama_model_load_from_file']=load
        with self.assertRaisesRegex(ValueError,'MODEL_LOAD_ABORTED'):w.run_fake(api,'tokenization')
        self.assertEqual(api.calls[-2][0],'llama_model_free')
    def test_native_crash_is_not_claimed_catchable_as_python_exception(self):
        # Only a synthetic status value; no SIGSEGV or actual library invocation.
        from research import runtime_activation_040 as old
        raw={'stdout':b'','stderr':b''};receipt={'exit_code':-11,'elapsed_seconds':.1,'direct_child_reaped':True,'cgroup_empty':True,
            'error':'SYNTHETIC_SIGNAL_EXIT','metrics':{'cpu_seconds':.01,'memory_peak_bytes':1024}}
        value=old.measurement('smoke',raw,receipt,synthetic=True)
        self.assertEqual(value['exit_code'],-11);self.assertIsNotNone(value['error']);self.assertEqual(value['mode'],'SYNTHETIC_SUBSTITUTE')
    def test_model_load_exception_still_frees_backend(self):
        api=w.FakeABI(fail={'llama_model_load_from_file':ValueError('LOAD_FAILED')})
        with self.assertRaises(ValueError):w.run_fake(api,'tokenization')
        self.assertEqual(api.calls[-1][0],'llama_backend_free')
    def test_bounded_batches_and_borrowed_token_lifetime(self):
        ids=[10]*130;prior=w.run_fake(w.FakeABI(ids=ids),'tokenization');api=w.FakeABI(ids=ids);w.run_fake(api,'first-response',prior=prior)
        batches=[args[1]['n_tokens'] for name,args in api.calls if name=='llama_decode'];self.assertEqual(batches[:3],[64,64,2]);self.assertTrue(all(n<=64 for n in batches))


class PassiveTests(unittest.TestCase):
    def test_defined_global_function_export_only(self):
        value=p.elf(inert_symbol(),{'llama_tokenize'});self.assertEqual(value['required_defined_global_functions'],['llama_tokenize'])
        for kwargs in ({'info':0x22},{'info':0x11},{'index':0},{'other':2}):self.assertEqual(p.elf(inert_symbol(**kwargs),{'llama_tokenize'})['required_defined_global_functions'],[])
    def test_file_bounds_machine_string_index_and_segments(self):
        for kind in ('truncated','machine','segment','string','symbol_section'):
            data=bytearray(inert_symbol())
            if kind=='truncated':data=data[:400]
            elif kind=='machine':struct.pack_into('<H',data,18,183)
            elif kind=='segment':struct.pack_into('<Q',data,64+32,999999)
            elif kind=='symbol_section':struct.pack_into('<H',data,624+6,4095)
            else:struct.pack_into('<I',data,624,99999)
            with self.subTest(kind=kind),self.assertRaises(ValueError):p.elf(bytes(data),{'llama_tokenize'})
    def test_discovery_never_imports_ctypes(self):
        with patch.object(importlib.util,'module_from_spec',side_effect=AssertionError):
            name=p.discover('_ctypes');self.assertTrue(name is None or '_ctypes' in name)
    def test_new_private_evidence_never_overwrites(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as tmp:
            target=Path(tmp)/'evidence.json';target.write_text('KEEP')
            value={'operation':'PASSIVE_CPYTHON_AND_EXPORT_INVENTORY','python':'SYNTHETIC','executable':'SYNTHETIC','ctypes_imported':False,'model_library_loaded':False,'candidates':{},'native_abi_measured':False,'final_worker_import_loader_closure':'HOLD','native_execution':'HOLD','missing_required_exports':[],'candidate_files':{},'stage_files':{}}
            with patch.object(p,'inventory',return_value=value),patch('sys.stdout',io.StringIO()):self.assertEqual(p.main(['--output',str(target)]),2)
            self.assertEqual(target.read_text(),'KEEP')


class DesignTests(unittest.TestCase):
    def test_demo_has_no_native_loading_or_new_process(self):
        with patch.object(subprocess,'Popen',side_effect=AssertionError('NO PROCESS')):
            result=a.demo()
        self.assertEqual(result['native_execution_count'],0);self.assertFalse(result['model_loaded']);self.assertEqual(result['explicit_accept_calls'],0);self.assertFalse(result['target_abi_verified'])
    def test_native_factory_always_refuses_all_phases_before_import(self):
        for phase in ('tokenization','first-response','version'):
            with self.assertRaisesRegex(ValueError,'BEFORE_CTYPES_IMPORT'):w.load_native(phase)
    def test_cli_rejects_native_actions(self):
        with patch('sys.stderr',io.StringIO()):
            with self.assertRaises(SystemExit):a.main(['native'])
    def test_prompt_schema_reuses041_and040(self):
        from research import native_protocol_041 as prev
        self.assertEqual(w.PROMPT,prev.PROMPT);self.assertEqual(json.loads(w.OUTPUT),{'status':'RESEARCH_ONLY','authority':'NONE'})
        self.assertIn(json.dumps(w.OUTPUT.decode()),w.GRAMMAR)
    def test_abi_and_worker_import_do_not_import_ctypes_in_fresh_process(self):
        code="import sys;sys.path.insert(0,"+repr(str(ROOT))+");from research import direct_capi_042;direct_capi_042.demo();assert 'ctypes' not in sys.modules and '_ctypes' not in sys.modules;print('PURE_FAKE_ONLY')"
        result=subprocess.run([sys.executable,'-I','-S','-B','-c',code],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
        self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(result.stdout,b'PURE_FAKE_ONLY\n')
    def test_contract_retains_pins_and_all_freshness_and_resource_limits(self):
        import time
        parent={'version':'runtime-activation-040-v1','limits':dict(a.LIMITS),'qualification_lifetime_seconds':600,'plan_lifetime_seconds':1800,'created_at':time.time(),
            'snapshot':{'model':{'sha256':w.MODEL_SHA},'artifacts':{'local':{'lib/libllama.so.0.8.0':{'sha256':d.LIB_SHA}}}},'host':{'boot_id':'SYNTHETIC'}}
        value=a.contract(parent);self.assertEqual(value['approval_lifetime_seconds'],120);self.assertEqual(value['heartbeat_ttl_seconds'],15);self.assertEqual(value['other_phase_receipt_seconds'],120)
        self.assertIsNone(value['phases']['tokenization']['native_argv']);self.assertFalse(value['phases']['tokenization']['context_or_decode']);self.assertEqual(value['native_loading'],'TECHNICALLY_DISABLED')
        for key in ('qualification_lifetime_seconds','plan_lifetime_seconds'):
            changed=copy.deepcopy(parent);changed[key]=9999
            with self.assertRaises(ValueError):a.contract(changed)
        changed=copy.deepcopy(parent);changed['created_at']-=1801
        with self.assertRaisesRegex(ValueError,'FRESH_PARENT'):a.contract(changed)
        changed=copy.deepcopy(parent);changed['limits']['memory_max_bytes']*=2
        with self.assertRaisesRegex(ValueError,'LIMITS'):a.contract(changed)
    def test_stop_expiry_binding_and_replay_use_existing_synthetic_guard(self):
        from research import native_adapter_041 as prev
        now=[1000.0];scope={'mode':'SYNTHETIC_SCOPE_NOT_TARGET','plan_created_at':1000.0,'namespace_created_at':1000.0,'boot':'SYNTHETIC','binding':'SYNTHETIC'}
        current=copy.deepcopy(scope);session=prev.OfflineSession(scope,current=lambda:current,cleanup=lambda:{},clock=lambda:now[0])
        approval=session.approve_synthetic('tokenization');w.run_fake(w.FakeABI(),'tokenization',check=session.guard)
        current['STOP']=True
        with self.assertRaisesRegex(ValueError,'DRIFT'):w.run_fake(w.FakeABI(),'tokenization',check=session.guard)
        current.clear();current.update(scope);now[0]=1601
        with self.assertRaisesRegex(ValueError,'EXPIRED'):w.run_fake(w.FakeABI(),'tokenization',check=session.guard)
        # Existing041 approval ledger refuses re-issuance; it is never native authority.
        now[0]=1000
        with self.assertRaisesRegex(ValueError,'ONE_SHOT'):session.approve_synthetic('tokenization')

if __name__=='__main__':unittest.main()
