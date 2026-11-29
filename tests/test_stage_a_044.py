"""Offline synthetic tests only. Never executes controller target/FFI/namespace."""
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
import unittest
from unittest.mock import patch
from research.stage_a_044 import controller as c,profile as p,worker as w,kernel as k
from research.ffi_043 import synthetic,closure

ROOT=Path(__file__).resolve().parents[1]
REAL_VALIDATE=c.validate
REAL_GUARD=c.guard

def receipt(raw):
    return {'exit_code':0,'elapsed_seconds':0.1,'direct_child_reaped':True,'cgroup_empty':True,'error':None,
            'stdout_bytes':len(raw['stdout']),'stderr_bytes':len(raw['stderr']),
            'metrics':{'cpu_seconds':0.01,'memory_peak_bytes':1024,'memory_events':{'max':0,'oom':0,'oom_kill':0},
                       'limits':{'memory.max':str(3*1024**3),'memory.swap.max':'0','pids.max':'8','cpu.max':'100000 100000','memory.oom.group':'1'}}}

def output(phase):
    value={'operation':'STAGE_A_NAMESPACE_PASS','checks':c.CHECKS,'ctypes_imported':False} if phase=='namespace' else dict(w.qualify(synthetic.CtypesDouble()),checks=c.CHECKS)
    return {'stdout':closure.canonical(value).encode()+b'\n','stderr':b''}

class WorkerTests(unittest.TestCase):
    def test_source_derived_layout_and_six_fixed_callback_roundtrips(self):
        result=w.qualify(synthetic.CtypesDouble());self.assertEqual(result['callback_roundtrips'],6);self.assertFalse(result['compiled_C_ABI_verified']);self.assertFalse(result['libllama_loaded']);self.assertEqual(result['layouts']['ContextParams']['size'],168)
    def test_wrong_primitive_size_fails(self):
        value=synthetic.CtypesDouble()
        with patch.object(value,'sizeof',return_value=7):
            with self.assertRaisesRegex(ValueError,'PRIMITIVE'):w.qualify(value)
    def test_wrong_struct_alignment_fails(self):
        value=synthetic.CtypesDouble();original=value.alignment
        with patch.object(value,'alignment',side_effect=lambda t:1 if getattr(t,'__name__','')=='ContextParams' else original(t)):
            with self.assertRaisesRegex(ValueError,'ALIGNMENT'):w.qualify(value)
    def test_wrong_field_offset_fails(self):
        changed=copy.deepcopy(p.data.LAYOUTS);changed['Batch']['fields'][0]['offset']=1
        with patch.object(p.data,'LAYOUTS',changed):
            with self.assertRaisesRegex(ValueError,'OFFSET'):w.qualify(synthetic.CtypesDouble())
    def test_wrong_callback_polarity_fails(self):
        value=synthetic.CtypesDouble();original=value.CFUNCTYPE
        def factory(*args):
            typ=original(*args)
            class Wrong(typ):
                def __call__(self,*a):return False
            return Wrong
        with patch.object(value,'CFUNCTYPE',side_effect=factory):
            with self.assertRaisesRegex(ValueError,'PROGRESS_ROUNDTRIP'):w.qualify(value)
    def test_parent_fresh_import_does_not_import_ctypes(self):
        raw=subprocess.check_output([sys.executable,'-B','-c',"import sys;from research.stage_a_044 import controller;assert 'ctypes' not in sys.modules and '_ctypes' not in sys.modules;print('MODEL_FREE_PARENT_IMPORT_PASS')"],cwd=ROOT)
        self.assertIn(b'PASS',raw)
    def test_child_ast_has_one_fixed_ctypes_import_only_in_ffi_branch(self):
        source=(ROOT/'research/stage_a_044/worker.py').read_text();tree=ast.parse(source)
        imports=[n for n in ast.walk(tree) if isinstance(n,ast.Import) and any(a.name=='ctypes' for a in n.names)]
        self.assertEqual(len(imports),1);self.assertNotIn('CDLL(',source);self.assertNotIn('find_library',source);self.assertNotIn('exec(',source);self.assertFalse(any(isinstance(n,ast.Name) and n.id.startswith('llama_') for n in ast.walk(tree)))
        self.assertLess(source.index("if mode=='namespace':"),source.index('import ctypes'))
    def test_original_native_dispatch_still_holds(self):
        from research.ffi_043 import child,bridge
        with self.assertRaisesRegex(ValueError,'HOLD'):child.native_phase({}, {})
        with self.assertRaisesRegex(ValueError,'HOLD'):bridge.load_pinned_libraries(None,{})
    def test_bundle_is_minimal_deterministic_no_generic_bridge(self):
        first,members=p.bundle();second,again=p.bundle();self.assertEqual(first,second);self.assertEqual(members,again)
        self.assertEqual(set(members),set(p.FILES)|{'__main__.py'});self.assertNotIn(b'llama_model_load',first);self.assertNotIn(b'ffi_043/bridge.py',first)
    def test_harmless_child_proof_cannot_assert_ctypes(self):
        raw=output('namespace');v=json.loads(raw['stdout']);v['ctypes_imported']=True;raw['stdout']=json.dumps(v).encode()
        with self.assertRaisesRegex(ValueError,'HARMLESS'):c.parse_child('namespace',raw)
    def test_wrong_layout_or_claimed_model_load_fails_parent(self):
        for key in ('compiled_C_ABI_verified','libllama_loaded','model_loaded','tokenization','inference'):
            raw=output('ffi');value=json.loads(raw['stdout']);value[key]=True;raw['stdout']=json.dumps(value).encode()
            with self.assertRaisesRegex(ValueError,'FORBIDDEN'):c.parse_child('ffi',raw)
        raw=output('ffi');value=json.loads(raw['stdout']);value['layouts']['Batch']['size']=1;raw['stdout']=json.dumps(value).encode()
        with self.assertRaisesRegex(ValueError,'LAYOUT'):c.parse_child('ffi',raw)

class ParentFixture(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT,prefix='.044-tests-');self.root=Path(self.tmp.name);self.root.chmod(0o700)
        self.job=self.root/'job';self.job.mkdir(mode=0o700)
        for name in ('home','tmp','evidence'):(self.job/name).mkdir(mode=0o700)
        bundle,members=p.bundle();closure.write_new(self.job/'worker.pyz',bundle);(self.job/'worker.pyz').chmod(0o400)
        self.parent={'snapshot':{'tools':{}},'tool_identities':{},'created_at':time.time()};c.write(self.root/'parent.json',self.parent)
        self.files={'sha256':'synthetic-closure','worker_sha256':hashlib.sha256(bundle).hexdigest(),'worker_members':members,'interpreter':'/usr/bin/python3.13','files':{},'source_aliases':{},
                    'source_stage':str(self.root),'source_record':closure.pin(self.root/'parent.json')[1],'source_bundle':closure.pin(self.job/'worker.pyz')[1],
                    'read_only_file_mounts':[{'source':'/usr/bin/python3.13','destination':'/usr/bin/python3.13'}]}
        self.plan={'version':c.VERSION,'parent_role':'CONFIGURATION_PROVENANCE_ONLY_NOT_AUTHORIZATION','phase':'STAGE_A_ONLY','job':str(self.job),'config':{'cgroup_parent':str(self.root)},'tools':{'bwrap':{'resolved':'/usr/bin/bwrap'}},
                   'profile':self.files,'parent_path':str(self.root/'parent.json'),'parent_pin':closure.pin(self.root/'parent.json')[1],'limits':dict(c.LIMITS),'gates':c.GATES,'cpu':{'test':True},'host':{'boot_id':'test-boot'},
                   'codes':c.codepins(),'created_at':time.time(),'qualification_seconds':600,'approval_seconds':120,'receipt_seconds':120,'plan_seconds':1800,'heartbeat_seconds':15}
        self.plan['commands']={phase:p.argv(self.plan,phase) for phase in c.PHASES};self.plan=c.seal(self.plan);self.binding={'session':'test-synthetic','scope_sha256':'not-authentic','producer':{'pid':123}}
        self.stack=contextlib.ExitStack();self.addCleanup(self.stack.close);self.addCleanup(self.tmp.cleanup)
        self.stack.enter_context(patch.object(c,'validate',return_value=self.binding))
        self.stack.enter_context(patch.object(c,'guard',side_effect=lambda plan,binding=None:self.binding))
        self.stack.enter_context(patch.object(k.build,'single_executor',side_effect=lambda _:contextlib.nullcontext()))
        self.stack.enter_context(patch.object(k.host,'prove',return_value={'binding':self.binding,'unique_heartbeats':4,'seconds':16,'hardware_uncertainty':k.host.UNCERTAINTY}))
        self.stack.enter_context(patch.object(k.old,'RuntimeCgroup',side_effect=lambda _:contextlib.nullcontext(object())))
        self.stack.enter_context(patch.object(k,'group_metrics',return_value={}))
        self.capture=self.stack.enter_context(patch.object(k,'capture',side_effect=self.fake_capture))
    def fake_capture(self,argv,root,group,check):
        check();phase=argv[-1][2:];raw=output(phase);return raw,receipt(raw)
    def authorize(self,phase):return c.approve(self.plan,phase,'SYNTHETIC_TEST_REVIEW',authorize=True)
    def execute(self,phase):return c.execute(self.plan,phase,self.plan['sha256'],owner_execute=True)
    def qualify(self):self.authorize('namespace');self.assertEqual(self.execute('namespace')['operation'],'PASS')

class ParentTests(ParentFixture):
    def test_real_parent_path_wired_to_collector_with_injected_doubles_only(self):
        self.qualify();self.authorize('ffi');result=self.execute('ffi');self.assertEqual(result['operation'],'PASS');self.assertEqual(self.capture.call_count,2)
        self.assertEqual(result['measurement']['metrics']['memory_peak_bytes'],1024);self.assertFalse(result['child']['model_loaded'])
        self.assertEqual((self.job/'ffi-attempt.json').stat().st_mode&0o777,0o400)
    def test_explicit_owner_flags_and_exact_head_required(self):
        for phase in c.PHASES:
            with self.assertRaisesRegex(ValueError,'EXPLICIT'):c.approve(self.plan,phase,'ref')
            with self.assertRaisesRegex(ValueError,'EXPLICIT'):c.execute(self.plan,phase,'wrong',owner_execute=True)
            with self.assertRaisesRegex(ValueError,'EXPLICIT'):c.execute(self.plan,phase,self.plan['sha256'])
        self.assertEqual(self.capture.call_count,0)
    def test_ffi_cannot_skip_harmless_qualification(self):
        with self.assertRaises(OSError):self.authorize('ffi')
        self.assertEqual(self.capture.call_count,0)
    def test_stages_b_c_d_not_admitted(self):
        for phase in ('library','vocabulary','response','smoke','first-response'):
            with self.assertRaisesRegex(ValueError,'HOLD'):c.execute(self.plan,phase,self.plan['sha256'],owner_execute=True)
    def test_persistent_one_shot_replay_refuses(self):
        self.qualify()
        with self.assertRaisesRegex(ValueError,'SPENT'):self.execute('namespace')
        with self.assertRaisesRegex(ValueError,'SPENT'):self.authorize('namespace')
    def test_wrong_phase_binding_forged_approval_refuses(self):
        self.authorize('namespace');path=self.job/'namespace-approval.json';value=c.read(path);value['phase']='ffi';path.chmod(0o600);path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,'FORGERY'):self.execute('namespace')
        self.assertFalse((self.job/'namespace-attempt.json').exists())
    def test_expired_approval_refuses_without_launch(self):
        self.authorize('namespace')
        with patch.object(c.time,'time',return_value=time.time()+121):
            with self.assertRaisesRegex(ValueError,'EXPIRED'):self.execute('namespace')
        self.assertEqual(self.capture.call_count,0)
    def test_expired_namespace600_refuses_stage_a(self):
        self.qualify()
        with patch.object(c.time,'time',return_value=time.time()+601):
            with self.assertRaisesRegex(ValueError,'EXPIRED'):self.authorize('ffi')
    def test_midflight_stop_failure_spends_attempt(self):
        self.authorize('namespace')
        def fail(argv,root,group,check):raise ValueError('STOP')
        self.capture.side_effect=fail;result=self.execute('namespace');self.assertEqual(result['operation'],'FAIL');self.assertTrue((self.job/'CLEANUP_POISON').exists())
        with self.assertRaisesRegex(ValueError,'SPENT'):self.execute('namespace')
    def test_crash_exit_and_missing_cleanup_cannot_pass(self):
        self.authorize('namespace')
        def fail(argv,root,group,check):
            raw=output('namespace');r=receipt(raw);r['exit_code']=-11;r['cgroup_empty']=False;return raw,r
        self.capture.side_effect=fail;result=self.execute('namespace');self.assertEqual(result['operation'],'FAIL');self.assertEqual(result['measurement']['exit_code'],-11)
    def test_collector_exception_preserves_actual_failure_measurement(self):
        self.authorize('namespace')
        def fail(*args):
            exc=ValueError('WALL_TIMEOUT');raw={'stdout':b'partial','stderr':b'error'};exc.captures=raw;exc.receipt=receipt(raw);exc.receipt['error']='WALL_TIMEOUT';raise exc
        self.capture.side_effect=fail;result=self.execute('namespace');self.assertEqual(result['operation'],'FAIL');self.assertEqual(result['measurement']['stdout_bytes'],7)
    def test_phase_launch_only_created_after_attempt_and_approval(self):
        self.authorize('namespace')
        def observe(argv,root,group,check):
            self.assertTrue((root/'namespace-attempt.json').exists());value=c.read(root/'namespace-launch.json');self.assertTrue(value['one_shot']);self.assertEqual(value['mode'],'namespace');return self.fake_capture(argv,root,group,check)
        self.capture.side_effect=observe;self.execute('namespace')
    def test_changed_capture_breaks_qualification(self):
        self.qualify();path=self.job/'evidence/namespace.stdout';path.chmod(0o600);path.write_bytes(b'forged')
        with self.assertRaisesRegex(ValueError,'DRIFT'):self.authorize('ffi')
    def test_wrong_scope_and_synthetic043_receipts_refuse(self):
        c.write(self.job/'namespace-result.json',{'mode':'SYNTHETIC_ONLY_PASS','operation':'PASS','created_at':time.time()})
        with self.assertRaises((ValueError,KeyError)):self.authorize('ffi')
    def test_file_only_model_free_namespace_both_phases(self):
        for phase in c.PHASES:
            argv=p.argv(self.plan,phase);self.assertIn('--unshare-all',argv);self.assertIn('--clearenv',argv);self.assertIn('-I',argv)
            ro=[(argv[i+1],argv[i+2]) for i,x in enumerate(argv) if x=='--ro-bind'];self.assertFalse(any(b.startswith(('/runtime','/model')) or a=='/usr' for a,b in ro));self.assertTrue(all(b!='/' for _,b in ro));self.assertEqual(argv[-1],'--'+phase)
    def test_measurement_invalid_values_refuse(self):
        raw=output('namespace');r=receipt(raw)
        mutations=[('exit_code',True),('elapsed_seconds',float('nan')),('cgroup_empty',None),('direct_child_reaped',False),('stdout_bytes',0)]
        for key,value in mutations:
            changed=copy.deepcopy(r);changed[key]=value
            with self.assertRaises(ValueError):c.complete_capture(raw,changed)
        for key,value in [('cpu_seconds',20),('memory_peak_bytes',0),('memory_peak_bytes',3*1024**3+1),('memory_events',{'max':0,'oom':False,'oom_kill':0}),('limits',{})]:
            changed=copy.deepcopy(r);changed['metrics'][key]=value
            with self.assertRaises(ValueError):c.complete_capture(raw,changed)
    def test_output_stderr_or_excess_combined_refuses(self):
        raw={'stdout':b'x'*8192,'stderr':b'x'}
        with self.assertRaisesRegex(ValueError,'LIMIT'):c.complete_capture(raw,receipt(raw))
        raw=output('namespace');raw['stderr']=b'unexpected'
        with self.assertRaisesRegex(ValueError,'STDERR'):c.parse_child('namespace',raw)

class BindingTests(unittest.TestCase):
    def test_owner_closure_digest_is_not_invented_pin(self):
        self.assertEqual(p.CLOSURE_SHA,'f54de0a03c968232e9c8a76f863cd1c2ed409b6dbd4b5840ff329fcd63ee6022')
        self.assertNotIn('worker_sha256',p.__dict__)
    def test_wrong_owner_closure_refuses_before_files(self):
        with patch.object(p.safety,'pin',return_value=(json.dumps({'sha256':'wrong','files':{}}).encode(),{})):
            with self.assertRaisesRegex(ValueError,'EXACT_OWNER'):p.source_profile('/no/target')
    def test_source_adapters_statically_preserve_reviewed_capture(self):
        def function(path,name):
            raw=path.read_text();node=next(n for n in ast.parse(raw).body if getattr(n,'name',None)==name);return ast.dump(node,include_attributes=False)
        self.assertEqual(function(ROOT/'research/runtime_activation_040.py','capture'),function(ROOT/'research/stage_a_044/kernel.py','capture'))
        self.assertEqual(function(ROOT/'research/runtime_activation_040.py','group_metrics'),function(ROOT/'research/stage_a_044/kernel.py','group_metrics'))
    def test_reused_producer_sources_are_exact_baseline_hashes(self):
        records=json.loads((ROOT/'research/stage_a_044/reuse-sources.json').read_text())
        for name,digest in records.items():self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest)
    def test_new_profile_digest_drift_refuses(self):
        with self.assertRaisesRegex(ValueError,'DRIFT'):p.validate({'sha256':'wrong','files':{}})
    def test_no_native_qualification_attempt_from_status(self):
        with patch.object(c,'execute',side_effect=AssertionError('must not execute')),contextlib.redirect_stdout(io.StringIO()):self.assertEqual(c.main(['status']),0)

class IntegrityTests(ParentFixture):
    def test_unsealed_mount_or_argv_or_code_drift_refuses(self):
        for key in ('commands','codes','profile'):
            changed=copy.deepcopy(self.plan);changed[key]={'wrong':'unsafe'}
            with self.assertRaisesRegex(ValueError,'DIGEST'):REAL_VALIDATE(changed)
    def test_limit_and_time_policy_cannot_be_resealed_to_relax(self):
        changed=copy.deepcopy(self.plan);changed.pop('sha256');changed['limits']['memory_max_bytes']+=1
        with self.assertRaisesRegex(ValueError,'POLICY'):REAL_VALIDATE(c.seal(changed))
        changed=copy.deepcopy(self.plan);changed.pop('sha256');changed['qualification_seconds']=601
        with self.assertRaisesRegex(ValueError,'TIME_POLICY'):REAL_VALIDATE(c.seal(changed))
    def test_continuous_stop_precedes_cpu_or_native_calls(self):
        (self.job/'STOP').touch()
        with self.assertRaisesRegex(ValueError,'STOP'):REAL_GUARD(self.plan)
    def test_expired1800_plan_refuses(self):
        changed=copy.deepcopy(self.plan);changed['created_at']=time.time()-1801
        with self.assertRaisesRegex(ValueError,'PLAN_EXPIRED'):REAL_GUARD(changed)
    def test_continuous_headroom_and_cpu_or_boot_checks(self):
        with patch.object(k.portable,'compatibility',return_value=self.plan['cpu']),patch.object(k.old.recorder,'boot_id',return_value='test-boot'),patch.object(k.build.memory,'snapshot',return_value={'status':'PASS','available_bytes':4*1024**3-1}):
            with self.assertRaisesRegex(ValueError,'HEADROOM'):REAL_GUARD(self.plan)
        with patch.object(k.portable,'compatibility',return_value={}):
            with self.assertRaisesRegex(ValueError,'CPU_OR_BOOT'):REAL_GUARD(self.plan)
    def test_real_guard_checks_fresh_bound_health(self):
        with patch.object(k.portable,'compatibility',return_value=self.plan['cpu']),patch.object(k.old.recorder,'boot_id',return_value='test-boot'),patch.object(k.build.memory,'snapshot',return_value={'status':'PASS','available_bytes':4*1024**3}),patch.object(k.build,'health',return_value={'host_supervision':{'binding':self.binding}}):
            self.assertEqual(REAL_GUARD(self.plan,self.binding),self.binding)
            with self.assertRaisesRegex(ValueError,'BINDING'):REAL_GUARD(self.plan,{'foreign':True})
    def test_original_source_evidence_and_worker_drift_refuse_continuously(self):
        with patch.object(k.portable,'compatibility',return_value=self.plan['cpu']),patch.object(k.old.recorder,'boot_id',return_value='test-boot'):
            path=self.job/'worker.pyz';path.chmod(0o600);path.write_bytes(b'drift')
            with self.assertRaisesRegex(ValueError,'DRIFT'):REAL_GUARD(self.plan)
    def test_exclusive_attempt_creation_cannot_overwrite_race(self):
        self.authorize('namespace');c.write(self.job/'namespace-attempt.json',{'other':'attempt'})
        with self.assertRaisesRegex(ValueError,'SPENT'):self.execute('namespace')
        self.assertEqual(c.read(self.job/'namespace-attempt.json'),{'other':'attempt'})

class ProfileDerivationTests(unittest.TestCase):
    def fixture(self):
        # All records/edges are synthetic. No real ELF bytes/imports/loader calls.
        files={n:{'path':n,'sha256':'synthetic','size':1,'identity':[1,2,1,4,5,0o644]} for n in ('/usr/bin/python3.13','/usr/lib/python3.13/ctypes/__init__.py','/usr/lib/libffi.so.8','/usr/lib/ld-linux-x86-64.so.2','/private/stage/lib/libllama.so.0.8.0')}
        mounts=[{'source':n,'destination':n if n.startswith('/usr') else '/runtime/lib/libllama.so.0.8.0'} for n in files]
        return {'sha256':p.CLOSURE_SHA,'interpreter':'/usr/bin/python3.13','files':files,'read_only_file_mounts':mounts,'native_libraries':[{'path':'/private/stage/lib/libllama.so.0.8.0'}],
                'stage_aliases':{'lib/libllama.so':'libllama.so.0.8.0'},'bundle_file':{'path':'/private/043.pyz','sha256':'not-owner-hash'},
                'loader_edges':[{'source':'/usr/bin/python3.13','target':'/usr/lib/ld-linux-x86-64.so.2'},{'source':'/usr/lib/python3.13/ctypes/__init__.py','target':'/usr/lib/libffi.so.8'}]}
    def derive(self,source,module='/usr/lib/python3.13/ctypes/__init__.py'):
        original=closure.pin
        def reader(path,*args):
            if str(path) in source['files']:return b'synthetic',source['files'][str(path)]
            return original(path,*args)
        modules={'files':{'synthetic_ctypes_source':{'path':module}},'missing':[],'dynamic_import_sites':[{'kind':'DEFERRED_IMPORT'}]}
        with patch.object(p,'source_profile',return_value=(source,{'path':'/private/synthetic-closure.json'})),patch.object(closure,'static_modules',return_value=modules),patch.object(p.safety,'pin',side_effect=reader):return p.derive('/private/synthetic-closure.json')
    def test_subset_closure_traces_existing_libffi_edges_excludes_llama(self):
        value,raw=self.derive(self.fixture());self.assertNotIn('/private/stage/lib/libllama.so.0.8.0',value['files']);self.assertIn('/usr/lib/libffi.so.8',value['files']);self.assertFalse(value['actual_imports_verified']);self.assertEqual(value['worker_sha256'],hashlib.sha256(raw).hexdigest())
    def test_extra_module_not_in_043_closure_requires_review(self):
        with self.assertRaisesRegex(ValueError,'EXTRA_OR_TARGET'):self.derive(self.fixture(),'/usr/lib/missing-extra.py')
    def test_transitive_edge_to_llama_refuses(self):
        value=self.fixture();value['loader_edges'].append({'source':'/usr/bin/python3.13','target':'/private/stage/lib/libllama.so.0.8.0'})
        with self.assertRaisesRegex(ValueError,'EXTRA_OR_TARGET'):self.derive(value)
    def test_missing_transitive_pin_refuses(self):
        value=self.fixture();value['loader_edges'].append({'source':'/usr/bin/python3.13','target':'/usr/lib/not-in-owner-closure.so'})
        with self.assertRaisesRegex(ValueError,'EXTRA_OR_TARGET'):self.derive(value)
    def test_original_bundle_not_repurposed(self):
        value,raw=self.derive(self.fixture());self.assertEqual(value['source_bundle']['sha256'],'not-owner-hash');self.assertNotEqual(value['worker_sha256'],value['source_bundle']['sha256'])

class PreparationTests(unittest.TestCase):
    def test_passive_prepare_new_private_scope_without_native_or_old_receipts(self):
        with tempfile.TemporaryDirectory(dir=ROOT,prefix='.044-prep-') as folder:
            root=Path(folder);root.chmod(0o700);job=root/'new-job';host=root/'new-host';raw,members=p.bundle()
            parent={'job':str(root/'old-job'),'snapshot':{'model_path':str(root/'protected/model.gguf'),'stage':str(root/'protected/stage')},
                    'config':{'job':str(root/'old-job'),'health_file':str(root/'old-job/evidence/health.json'),'source':str(root/'protected/source'),
                              'protected_roots':[str(root/'protected')],'host_supervision':{'directory':str(root/'old-host'),'review_ref':'old'}},
                    'tools':{'bwrap':{'resolved':'/usr/bin/bwrap'}},'host':{'boot_id':'synthetic'},'cpu':{'test':True},'created_at':time.time()-99999}
            path=root/'archived-parent.json';c.write(path,parent)
            proposal={'interpreter':str(Path(sys.executable).resolve()),'read_only_file_mounts':[],'worker_sha256':hashlib.sha256(raw).hexdigest(),'worker_members':members}
            with patch.object(k,'revalidate',return_value=parent),patch.object(p,'derive',return_value=(proposal,raw)),patch.object(k.host,'policy',return_value={}),patch.object(c,'execute',side_effect=AssertionError('no execution')):
                preview=c.prepare(path,root/'owner-closure',job,host,'synthetic-review');self.assertFalse(job.exists());self.assertEqual(preview['writes'],0)
                result=c.prepare(path,root/'owner-closure',job,host,'synthetic-review',apply=True)
                self.assertEqual(result['operation'],'PREPARED_EXECUTION_HOLD');plan=c.read(job/'plan.json');self.assertGreater(plan['created_at'],parent['created_at']);self.assertEqual(plan['parent_role'],'CONFIGURATION_PROVENANCE_ONLY_NOT_AUTHORIZATION');self.assertEqual(result['host_plan_sha256'],k.host.digest(plan));self.assertNotEqual(result['plan_sha256'],result['host_plan_sha256'])
                self.assertEqual(job.stat().st_mode&0o777,0o700);self.assertEqual((job/'worker.pyz').stat().st_mode&0o777,0o400);self.assertTrue(host.is_dir());self.assertFalse((job/'ffi-approval.json').exists());self.assertFalse((job/'namespace-result.json').exists())
                with self.assertRaisesRegex(ValueError,'FRESH_PRIVATE'):c.prepare(path,root/'owner-closure',job,root/'different-host','synthetic-review',apply=True)
    def test_default_acl_uncertainty_is_not_silently_accepted(self):
        from research.stage_a_044 import safety
        with patch.object(closure,'safe',side_effect=lambda path:path),patch.object(os,'listxattr',return_value=['system.posix_acl_default']):
            with self.assertRaisesRegex(ValueError,'ACL_REVIEW'):safety.secure(ROOT)
        with patch.object(closure,'safe',side_effect=lambda path:path),patch.object(os,'listxattr',side_effect=OSError('unavailable')):
            with self.assertRaisesRegex(ValueError,'UNAVAILABLE'):safety.secure(ROOT)
