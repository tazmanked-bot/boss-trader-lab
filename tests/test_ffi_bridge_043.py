"""Concrete bridge with pure-Python ctypes/C-function doubles. No FFI qualification."""
import ast
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch
from research.ffi_043 import bridge,types as abi_types,synthetic,lifecycle,closure,control,namespace,child
from research.abi_042 import definitions as abi,worker as reviewed

ROOT=Path(__file__).resolve().parents[1]
MEASURE={'mode':'INJECTED_NOT_KERNEL','exit_code':0,'cpu_seconds':1,'memory_peak_bytes':1024,'stderr_bytes':0,'direct_child_reaped':True,'cgroup_empty':True}

def make_bridge(phase='response',check=lambda:None,**kwargs):
    backend=synthetic.NativeDouble(**kwargs);value=bridge.Bridge(synthetic.CtypesDouble(),backend.functions,phase=phase,check=check);return value,backend

def tokenizer():
    value,_=make_bridge('vocabulary');return lifecycle.run(value,'tokenization')

def response(value=None):
    prior=tokenizer()
    if value is None:value,_=make_bridge()
    return lifecycle.run(value,'first-response',prior=prior)


class MarshallingTests(unittest.TestCase):
    def test_real_bridge_buffers_and_byvalue_struct_signatures(self):
        value,backend=make_bridge();out=response(value)
        self.assertEqual(out['output'],json.loads(reviewed.OUTPUT));self.assertTrue(value.closed);self.assertEqual(out['reported_generated_tokens'],3)
        self.assertIs(backend.functions['llama_model_default_params'].restype,value.types['ModelParams'])
        self.assertIs(backend.functions['llama_decode'].argtypes[1],value.types['Batch'])
        self.assertEqual(backend.fixture.accepted,[20,21,99])
    def test_model_struct_marshalled_not_dictionary(self):
        value,backend=make_bridge('vocabulary');captured=[];original=backend.functions['llama_model_load_from_file']
        def observe(path,params):
            captured.append(params);return 0x200
        original.override=observe;lifecycle.run(value,'tokenization')
        params=captured[0];self.assertIsInstance(params,value.types['ModelParams']);self.assertTrue(params.vocab_only);self.assertEqual(params.n_gpu_layers,0)
        self.assertFalse(value.backing);self.assertFalse(value.callbacks)
    def test_vocab_stage_cannot_call_decode_context_sampler_or_wrong_model_mode(self):
        value,_=make_bridge('vocabulary')
        for name in ('llama_decode','llama_init_from_model','llama_sampler_init_greedy'):
            with self.assertRaisesRegex(ValueError,'ALLOWLIST'):value.call(name)
        values=reviewed.defaults('ModelParams');values.update(vocab_only=False,n_gpu_layers=0,load_mode=1,lazy_mode=0)
        with self.assertRaisesRegex(ValueError,'MODEL_PHASE'):value.call('llama_model_load_from_file',b'/model/model.gguf',values)
    def test_library_phase_forbids_all_model_and_tokenizer_calls(self):
        value,_=make_bridge('library')
        for name in ('llama_model_load_from_file','llama_tokenize','llama_init_from_model','llama_decode'):
            with self.assertRaisesRegex(ValueError,'ALLOWLIST'):value.call(name)
    def test_phase1_qualifier_uses_only_doubles_no_library(self):
        self.assertFalse(child.qualify_ffi(synthetic.CtypesDouble())['libllama_loaded'])
        with self.assertRaisesRegex(ValueError,'HOLD'):abi_types.define_types(object())
    def test_phase2_queries_and_default_struct_probes_no_model(self):
        value,backend=make_bridge('library');result=child.qualify_library(value)
        self.assertFalse(result['model_loaded']);self.assertFalse(any(name=='llama_model_load_from_file' for name,_ in backend.fixture.calls));self.assertTrue(value.closed)
    def test_wrong_layout_or_symbol_catalog_refuses(self):
        c=synthetic.CtypesDouble()
        with patch.object(c,'sizeof',return_value=7):
            with self.assertRaisesRegex(ValueError,'ABI_PRIMITIVE'):abi_types.define_types(c)
        with self.assertRaisesRegex(ValueError,'SYMBOL_CATALOG'):bridge.Bridge(c,{})
    def test_byvalue_return_type_drift_refuses(self):
        value,backend=make_bridge('vocabulary');backend.functions['llama_model_default_params'].override={}
        with self.assertRaisesRegex(ValueError,'BY_VALUE'):lifecycle.run(value,'tokenization')
    def test_invalid_int_and_bool_struct_types_cannot_wrap(self):
        value,_=make_bridge();fields=reviewed.defaults('ModelParams')
        fields['n_gpu_layers']=2**32
        with self.assertRaisesRegex(ValueError,'INT32'):value._struct('ModelParams',fields)
        fields['n_gpu_layers']=0;fields['vocab_only']=1
        with self.assertRaisesRegex(ValueError,'BOOL'):value._struct('ModelParams',fields)
    def test_invalid_float_and_pointer_struct_values_refuse(self):
        value,_=make_bridge();fields=reviewed.defaults('ContextParams');fields['rope_freq_base']=float('nan')
        with self.assertRaisesRegex(ValueError,'FLOAT'):value._struct('ContextParams',fields)
        fields['rope_freq_base']=0.;fields['ctx_other']=123
        with self.assertRaisesRegex(ValueError,'POINTER'):value._struct('ContextParams',fields)
    def test_finite_python_float_that_overflows_c_float_refuses(self):
        value,_=make_bridge();fields=reviewed.defaults('ContextParams');fields['rope_freq_base']=1e300
        with self.assertRaisesRegex(ValueError,'FLOAT'):value._struct('ContextParams',fields)
    def test_capacity_negative_size_and_integer_buffer_copyback(self):
        value,_=make_bridge('vocabulary',ids=[10]*100);result=lifecycle.run(value,'tokenization');self.assertEqual(result['ids'],[10]*100)
    def test_invalid_native_count_cannot_read_beyond_array(self):
        value,backend=make_bridge('vocabulary');backend.functions['llama_tokenize'].override=65
        with self.assertRaisesRegex(ValueError,'OVERRUN'):lifecycle.run(value,'tokenization')
    def test_piece_uses_writable_array_not_charp_and_handles_long_piece(self):
        value,backend=make_bridge(pieces={20:b' '*300+reviewed.OUTPUT},samples=[20,99]);result=response(value)
        self.assertEqual(result['output'],json.loads(reviewed.OUTPUT));self.assertEqual(backend.functions['llama_token_to_piece'].argtypes[2]._kind,'ptr')
    def test_piece_overflow_invalid_utf8_and_missing_eog_refuse(self):
        for kwargs in ({'pieces':{20:b'\xff'},'samples':[20,99]},{'samples':[20]*64}):
            value,_=make_bridge(**kwargs)
            with self.assertRaises(ValueError):response(value)
        value,backend=make_bridge();backend.functions['llama_token_to_piece'].override=9000
        with self.assertRaisesRegex(ValueError,'OVERRUN'):response(value)
    def test_fixed_prompt_path_and_grammar_only(self):
        value,_=make_bridge()
        with self.assertRaisesRegex(ValueError,'TOKEN_BUFFER'):value.call('llama_tokenize',1,b'foreign',7,[0]*64,64,True,True)
        with self.assertRaisesRegex(ValueError,'GRAMMAR'):value.call('llama_sampler_init_grammar',1,b'root ::= "BUY"',b'root')
    def test_decode_nonzero_no_retry_and_cleanup(self):
        for code in (1,2,-1,-9):
            value,backend=make_bridge();backend.functions['llama_decode'].override=code
            with self.subTest(code=code),self.assertRaisesRegex(ValueError,'DECODE_NONZERO'):response(value)
            self.assertTrue(value.closed)
    def test_sampler_ownership_no_double_accept_or_borrowed_free(self):
        value,backend=make_bridge();response(value);names=[name for name,_ in backend.fixture.calls]
        self.assertNotIn('llama_sampler_accept',names);self.assertNotIn('llama_batch_free',names)
        self.assertEqual([args[0] for name,args in backend.fixture.calls if name=='llama_sampler_free'],['chain'])
    def test_callback_errors_converted_to_correct_abort_polarity(self):
        value,_=make_bridge();bad=lambda *_:(_ for _ in ()).throw(ValueError('GUARD_LOSS'))
        self.assertFalse(value._callback('progress',bad)(.5,None));self.assertTrue(value._callback('abort',bad)(None));self.assertEqual(len(value.callback_errors),2)
    def test_borrowed_backing_retained_until_context_free(self):
        value,backend=make_bridge();observed=[];fn=backend.functions['llama_free']
        def free(ctx):observed.append((bool(value.backing),bool(value.callbacks)));return None
        fn.override=free;response(value)
        self.assertEqual(observed,[(True,True)]);self.assertFalse(value.backing)
    def test_allocation_is_adopted_before_postcall_stop(self):
        stop=[False]
        def check():
            if stop[0]:raise ValueError('STOP_AFTER_ALLOC')
        value,backend=make_bridge('vocabulary',check=check)
        def alloc(path,params):stop[0]=True;return 0x200
        backend.functions['llama_model_load_from_file'].override=alloc
        with self.assertRaisesRegex(ValueError,'STOP_AFTER_ALLOC'):lifecycle.run(value,'tokenization',check=check)
        self.assertIn('llama_model_free',[name for name,_ in backend.fixture.calls]);self.assertTrue(value.closed)
    def test_chain_transfer_recorded_before_postcall_stop(self):
        stop=[False]
        def check():
            if stop[0]:raise ValueError('STOP_AFTER_TRANSFER')
        value,backend=make_bridge(check=check);fn=backend.functions['llama_sampler_chain_add']
        def add(chain,child):
            backend.fixture.call('llama_sampler_chain_add',backend.reverse[chain],backend.reverse[child]);stop[0]=True
        fn.override=add
        with self.assertRaisesRegex(ValueError,'STOP_AFTER_TRANSFER'):lifecycle.run(value,'first-response',prior=tokenizer(),check=check)
        self.assertEqual([args[0] for name,args in backend.fixture.calls if name=='llama_sampler_free'],['chain'])
    def test_failed_context_free_does_not_release_model_or_backing(self):
        value,backend=make_bridge();backend.functions['llama_free'].override=ValueError('SYNTHETIC_FREE_FAILURE')
        with self.assertRaisesRegex(ValueError,'CLEANUP_UNVERIFIED'):response(value)
        self.assertTrue(value.backing);self.assertTrue(value.callbacks);self.assertTrue(value.poisoned)
        self.assertNotIn('llama_model_free',[name for name,_ in backend.fixture.calls])
    def test_loader_unconditionally_holds_before_CDLL(self):
        with self.assertRaisesRegex(ValueError,'NATIVE_FFI'):bridge.load_pinned_libraries(synthetic.CtypesDouble(),{})
    def test_child_entry_holds_before_any_input_or_ctypes(self):
        with patch.object(Path,'open',side_effect=AssertionError('NO FILE ACCESS')),patch('sys.stdout',io.StringIO()):self.assertEqual(child.main(['--phase','ffi','--input','/secret']),2)
        tree=ast.parse((ROOT/'research/ffi_043/child.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='native_phase')
        self.assertEqual(fn.body[0].value.func.id,'native_hold');self.assertTrue(any(isinstance(n,ast.Import) and n.names[0].name=='ctypes' for n in fn.body[1:]))
    def test_fresh_process_demo_imports_no_ctypes_or_ctypes_extension(self):
        code='import sys;sys.path.insert(0,'+repr(str(ROOT))+');from research.ffi_043.control import main;main(["demo"]);assert "ctypes" not in sys.modules and "_ctypes" not in sys.modules'
        result=subprocess.run([sys.executable,'-I','-S','-B','-c',code],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
        self.assertEqual(result.returncode,0,result.stderr)


class ClosureFixture:
    def __init__(self,test):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'tests');test.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name).resolve();self.stage=self.root/'stage';(self.stage/'lib').mkdir(parents=True);(self.stage/'bin').mkdir()
        self.stack=contextlib.ExitStack();test.addCleanup(self.stack.close)
        def record(path,raw):path.write_bytes(raw);return {'path':str(path),'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
        candidates={}
        for n in range(138):
            path=self.root/('candidate'+str(n));candidates[str(path)]=record(path,b'candidate fixture')
        self.py=next(iter(candidates));staged={}
        for n in range(9):
            name='lib/libllama.so.0.8.0' if n==0 else 'bin/llama-cli' if n==1 else 'lib/libfake'+str(n)+'.so'
            staged[name]=record(self.stage/name,b'\x7fELFFAKE_LLAMA' if n==0 else b'fixture-stage')
        for n in range(12):(self.stage/'lib'/('alias'+str(n)+'.so')).symlink_to('libllama.so.0.8.0')
        self.old={'operation':'PASSIVE_CPYTHON_AND_EXPORT_INVENTORY','ctypes_imported':False,'model_library_loaded':False,'native_abi_measured':False,'missing_required_exports':[],
            'candidate_files':candidates,'stage_files':staged,'executable':self.py,'loader_edges':[],'python':'SYNTHETIC_NOT_OWNER'}
        self.build={'operation':'LOCAL_BUILD_PASS_INFERENCE_HOLD','artifacts':{'local':{name:{'sha256':value['sha256']} for name,value in staged.items()},'explicit_system_mounts':[]}}
        self.evidence=self.root/'passive.json';self.evidence.write_text(closure.canonical(self.old));self.buildfile=self.root/'build.json';self.buildfile.write_text(closure.canonical(self.build))
        self.ehash=hashlib.sha256(self.evidence.read_bytes()).hexdigest();self.bhash=hashlib.sha256(self.buildfile.read_bytes()).hexdigest();self.bundle=self.root/'code.pyz'
        for name,value in [('EVIDENCE_SHA',self.ehash),('BUILD_SHA',self.bhash),('LIB_SHA',staged['lib/libllama.so.0.8.0']['sha256'])]:self.stack.enter_context(patch.object(closure,name,value))
        fakesys=types.SimpleNamespace(platform='linux',version_info=(3,13),executable=self.py,modules={},builtin_module_names=())
        self.stack.enter_context(patch.object(closure,'sys',fakesys))
        helper=types.SimpleNamespace(elf=lambda data,required:{'needed':[],'required_defined_global_functions':sorted(required),'machine':'SYNTHETIC'})
        self.stack.enter_context(patch.object(closure,'_passive_parser',return_value=helper));self.stack.enter_context(patch.object(closure,'audit_elf',return_value={'interpreter':None,'debug_sections':[],'dwarf_layout_measured':False}))
        self.stack.enter_context(patch.object(closure,'static_modules',return_value={'files':{},'builtin_frozen':{},'missing':[],'dynamic_import_sites':[],'profile':'SYNTHETIC'}))
    def extract(self):
        profile,bundle=closure.extract(self.evidence,self.buildfile,self.stage,self.bundle,expected_evidence=self.ehash,expected_build=self.bhash)
        self.bundle.write_bytes(bundle);return profile


class ClosureTests(unittest.TestCase):
    def test_exponent_nonfinite_json_refuses(self):
        with self.assertRaisesRegex(ValueError,'NONFINITE_JSON'):closure.strict(b'{"nested":[1e999]}')
    def setUp(self):self.fixture=ClosureFixture(self)
    def test_exact_evidence_binding_hashes_current_files_and_seals(self):
        profile=self.fixture.extract();self.assertEqual(profile['source_evidence_sha256'],self.fixture.ehash);self.assertFalse(profile['native_enabled'])
        closure.validate(profile);self.assertFalse(profile['dwarf_layout_measured']);self.assertIn('HOLD',profile['qualification'])
    def test_wrong_private_evidence_hash_refuses_without_guessing(self):
        f=self.fixture
        with self.assertRaisesRegex(ValueError,'EXACT_PRIVATE'):closure.extract(f.evidence,f.buildfile,f.stage,f.bundle,expected_evidence='0'*64,expected_build=f.bhash)
    def test_current_candidate_dependency_drift_refuses(self):
        f=self.fixture;Path(f.py).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'PIN_DRIFT'):f.extract()
    def test_stage_alias_escape_or_missing_alias_refuses(self):
        f=self.fixture;link=f.stage/'lib/alias0.so';link.unlink();link.symlink_to(f.py)
        with self.assertRaisesRegex(ValueError,'ALIAS_ESCAPE'):f.extract()
    def test_bundle_is_deterministic_stored_archive_with_exact_members(self):
        one,names=closure.bundle_bytes();two,_=closure.bundle_bytes();self.assertEqual(one,two);self.assertIn('__main__.py',names)
        import zipfile
        with zipfile.ZipFile(io.BytesIO(one)) as archive:self.assertTrue(all(x.compress_type==zipfile.ZIP_STORED for x in archive.infolist()))
    def test_manifest_digest_or_bundle_drift_refuses(self):
        profile=self.fixture.extract();profile['files'].clear()
        with self.assertRaisesRegex(ValueError,'MANIFEST_DRIFT'):closure.validate(profile)
        profile=self.fixture.extract();self.fixture.bundle.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'PIN_DRIFT'):closure.validate(profile)
    def test_file_identity_and_permissions_cannot_change_silently(self):
        f=self.fixture;profile=f.extract();path=Path(next(iter(profile['files'])));raw=path.read_bytes();path.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'IDENTITY_DRIFT'):closure.validate(profile)
        path.chmod(0o666)
        with self.assertRaisesRegex(ValueError,'UNSAFE'):closure.pin(path)
    def test_empty_python_package_file_can_be_pinned(self):
        path=self.fixture.root/'empty.py';path.write_bytes(b'');raw,record=closure.pin(path);self.assertEqual(raw,b'');self.assertEqual(record['size'],0)
    def test_platform_branch_static_parser_never_executes_import(self):
        data=b'if sys.platform == "win32":\n import nt\nelse:\n import json\ndef f():\n import ctypes\n'
        names,sites=closure.source_imports(data,'fixture',False,include_functions=False)
        self.assertEqual(names,{'json'});self.assertTrue(any('ctypes' in x['call'] for x in sites))
    def test_duplicate_json_and_output_overwrite_refuse(self):
        with self.assertRaisesRegex(ValueError,'DUPLICATE'):closure.strict(b'{"a":1,"a":2}')
        path=self.fixture.root/'output';closure.write_new(path,b'KEEP')
        with self.assertRaises(OSError):closure.write_new(path,b'CHANGE')
        self.assertEqual(path.read_bytes(),b'KEEP')


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.fixture=ClosureFixture(self);self.profile=self.fixture.extract();self.time=time.time();self.clock=patch.object(control.time,'time',return_value=self.time);self.clock.start();self.addCleanup(self.clock.stop)
        f=self.fixture;parent={'version':'runtime-activation-040-v1','limits':copy.deepcopy(control.LIMITS),'created_at':self.time,'qualification_lifetime_seconds':600,'plan_lifetime_seconds':1800,
            'job':str(f.root/'parent'),'config':{'job':str(f.root/'parent'),'health_file':str(f.root/'old-health'),'protected_roots':[],
            'host_supervision':{'directory':str(f.root/'old-host')}},'tools':{'bwrap':{'resolved':'/usr/bin/bwrap'}},'host':{'boot_id':'SYNTHETIC_BOOT'},'cpu':{'synthetic':True},
            'snapshot':{'model':{'sha256':reviewed.MODEL_SHA},'model_path':str(f.root/'model'),'artifacts':{}}}
        self.scope=control.plan(parent,self.profile,f.root/'scope',f.root/'host');self.directory=f.root/'ledger';self.directory.mkdir(mode=0o700)
        self.context={'mode':'SYNTHETIC_CONTEXT_NOT_NATIVE_PROOF','scope_sha256':self.scope['sha256'],'boot':self.scope['boot'],
            'closure_sha256':self.profile['sha256'],'bundle_sha256':self.profile['bundle_sha256'],'integrity':True,'stop':False,'cpu':self.scope['cpu'],
            'available_ram_bytes':6*1024**3,'heartbeat_at':self.time,'qualified_profiles':{p['profile_sha256']:self.time for p in self.scope['phases'].values()},'binding':{'host':'SYNTHETIC','observer':'SYNTHETIC'}}
        self.ledger=control.Ledger(self.directory,self.scope,lambda:self.context)
    def run_phase(self,phase):
        self.ledger.approve_test(phase,'SYNTHETIC_REVIEW');return self.ledger.evaluate_test(phase,lambda check:(check() or {'test_only':True},copy.deepcopy(MEASURE)))
    def test_all_four_persistent_one_shot_stages_and_no_native_authority(self):
        for phase in control.STAGES:self.assertEqual(self.run_phase(phase)['operation'],'SYNTHETIC_ONLY_PASS')
        self.assertFalse(control.read(self.directory/'response-approval.json')['native_authorized'])
        self.assertEqual(len(list(self.directory.glob('*-attempt.json'))),4)
    def test_persistent_replay_refuses_even_new_ledger_object(self):
        self.run_phase('ffi');other=control.Ledger(self.directory,self.scope,lambda:self.context)
        with self.assertRaises(OSError):other.evaluate_test('ffi',lambda check:({},MEASURE))
    def test_wrong_phase_missing_prerequisite_or_forged_approval_refuses(self):
        self.ledger.approve_test('library','review')
        with self.assertRaises(OSError):self.ledger.evaluate_test('library',lambda check:({},MEASURE))
        self.ledger.approve_test('ffi','review');path=self.directory/'ffi-approval.json';v=control.read(path);v['argv_sha256']='bad';path.write_text(closure.canonical(v))
        with self.assertRaisesRegex(ValueError,'FORGERY'):self.ledger.evaluate_test('ffi',lambda check:({},MEASURE))
    def test_scope_code_phase_argv_or_limit_drift_refuses(self):
        changed=copy.deepcopy(self.scope);changed['limits']['pids_max']=999
        with self.assertRaisesRegex(ValueError,'DIGEST'):control.validate_plan(changed)
        changed['sha256']=closure.digest({k:v for k,v in changed.items() if k!='sha256'})
        with self.assertRaisesRegex(ValueError,'POLICY'):control.validate_plan(changed)
    def test_stop_binding_cpu_closure_or_boot_loss_midphase_spends_attempt(self):
        self.ledger.approve_test('ffi','review')
        def run(check):self.context['stop']=True;check();return {},MEASURE
        value=self.ledger.evaluate_test('ffi',run);self.assertEqual(value['operation'],'FAIL')
        self.assertTrue((self.directory/'ffi-attempt.json').exists())
    def test_heartbeat_15_qualification600_approval120_plan1800(self):
        self.ledger.approve_test('ffi','review')
        with patch.object(control.time,'time',return_value=self.time+120.001):
            self.context['heartbeat_at']=self.time+120
            with self.assertRaisesRegex(ValueError,'APPROVAL_EXPIRED'):self.ledger.evaluate_test('ffi',lambda check:({},MEASURE))
        with patch.object(control.time,'time',return_value=self.time+600.001):
            self.context['heartbeat_at']=self.time+600
            with self.assertRaisesRegex(ValueError,'QUALIFICATION'):self.ledger.guard(phase='ffi')
        with patch.object(control.time,'time',return_value=self.time+1800.001):
            with self.assertRaisesRegex(ValueError,'PLAN_EXPIRED'):self.ledger.guard(phase='ffi')
        with patch.object(control.time,'time',return_value=self.time+15.001):
            self.context['heartbeat_at']=self.time
            with self.assertRaisesRegex(ValueError,'STALE'):self.ledger.guard(phase='ffi')
    def test_other_phase_receipts_do_not_inherit600(self):
        self.run_phase('ffi');self.run_phase('library');self.context['heartbeat_at']=self.time+121
        with patch.object(control.time,'time',return_value=self.time+121):
            self.ledger.approve_test('vocabulary','review')
            with self.assertRaisesRegex(ValueError,'PREREQUISITE_EXPIRED'):self.ledger.evaluate_test('vocabulary',lambda check:({},MEASURE))
    def test_wrong_namespace_profile_or_low_ram_refuses(self):
        self.context['qualified_profiles']={}
        with self.assertRaisesRegex(ValueError,'NAMESPACE_PROFILE'):self.ledger.approve_test('ffi','review')
        self.context['qualified_profiles']={p['profile_sha256']:self.time for p in self.scope['phases'].values()};self.context['available_ram_bytes']=3*1024**3
        with self.assertRaisesRegex(ValueError,'HEADROOM'):self.ledger.approve_test('ffi','review')
    def test_cleanup_exit_cpu_memory_output_failures_cannot_pass(self):
        for phase,bad in zip(control.STAGES,[{'exit_code':-11},{'cpu_seconds':21},{'memory_peak_bytes':4*1024**3},{'cgroup_empty':False}]):
            # Independent scope/ledger for each failure, no fabricated predecessor.
            root=self.fixture.root/('case-'+phase);root.mkdir(mode=0o700);ledger=control.Ledger(root,self.scope,lambda:self.context)
            ledger.approve_test('ffi','review');m=dict(MEASURE,**bad);value=ledger.evaluate_test('ffi',lambda check:({},m));self.assertEqual(value['operation'],'FAIL')
    def test_phase_profiles_and_namespace_are_file_only_model_free_first(self):
        argv=namespace.argv(self.scope,'ffi',self.profile);self.assertNotIn('/runtime/',str(argv));self.assertNotIn('/model/model.gguf',argv)
        for phase in control.STAGES:
            args=namespace.argv(self.scope,phase,self.profile)
            self.assertIn('--unshare-all',args);self.assertIn('--clearenv',args);self.assertNotIn('--share-net',args)
            for i,part in enumerate(args):
                if part=='--ro-bind':self.assertNotIn(args[i+1],('/usr','/lib','/home'))
        self.assertFalse(self.scope['phases']['ffi']['model']);self.assertFalse(self.scope['phases']['library']['model']);self.assertTrue(self.scope['phases']['vocabulary']['model'])
    def test_native_cli_paths_hold_without_reading_scope_or_approval(self):
        for action in ('qualify-ffi','qualify-library','vocabulary','response'):
            with patch.object(Path,'open',side_effect=AssertionError('NO FILE')),patch('sys.stdout',io.StringIO()):self.assertEqual(control.main([action,'--scope','/absent','--approval','/absent']),2)

if __name__=='__main__':unittest.main()
