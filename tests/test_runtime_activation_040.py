"""Controlled inert fixtures and harmless Python children, never native runtime/model."""
import contextlib
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest
from unittest.mock import patch
from research import runtime_activation_040 as a

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('fixtures039',ROOT/'tests/test_runtime_admission_039.py')
fixtures=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixtures)


class ActivationTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.AdmissionTests();self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        f=self.fixture;self.root=f.root;self.job=self.root/'new040';self.hostdir=self.root/'host040';self.stack=f.stack
        f.tools['python']={'path':str(Path(sys.executable).resolve()),'sha256':a.old.hashed(Path(sys.executable).resolve())['sha256']}
        f.tools['bwrap']['resolved']=str(Path(sys.executable).resolve())
        oldhost=self.root/'old-host';oldhost.mkdir(mode=0o700);(oldhost/'STOP').write_text('KEEP')
        f.old['config'].update(source=str(self.root/'source'),health_file=str(self.root/'health.json'),recorder_id='synthetic',collection_cadence_seconds=900,
            host_supervision={'policy':a.host.POLICY,'directory':str(oldhost),'vm_uuid':'00000000-0000-0000-0000-000000000001','ssh_peer':'127.0.0.1','review_ref':'synthetic'})
        (f.job/'plan.json').write_text(json.dumps(f.old));self.stack.enter_context(patch.object(a.old,'BUILD_SHA',a.host.digest(f.old)))
        f.result['plan_sha256']=a.old.BUILD_SHA;(f.job/'result.json').write_text(json.dumps(f.result))
        self.stack.enter_context(patch.object(a,'RESULT_SHA',a.old.hashed(f.job/'result.json')['sha256']))
        self.stack.enter_context(patch.object(a,'PLAN_FILE_SHA',a.old.hashed(f.job/'plan.json')['sha256']))
        original=a.old.inspect_inputs
        def injected(*args):
            v=original(*args);v['publisher_reference']['matches_candidate']=True # explicitly inert test injection only
            return v
        self.stack.enter_context(patch.object(a.old,'inspect_inputs',side_effect=injected))
        pin=a.old.hashed(Path(sys.executable).resolve())
        self.probes={name:{'path':str(Path(sys.executable).resolve()),'pin':pin} for name in ('dash','readlink')}
        self.stack.enter_context(patch.object(a,'probe_tools',return_value=self.probes))
        self.stack.enter_context(patch.object(a.host,'policy',side_effect=lambda config:config['host_supervision']))
        self.groupdir=self.root/'fake-cgroup';self.groupdir.mkdir()
        for name,value in {'memory.max':str(3*1024**3),'memory.swap.max':'0','pids.max':'8','cpu.max':'100000 100000','memory.oom.group':'1',
                           'memory.peak':'12345','memory.events':'max 0\noom 0\noom_kill 0\n'}.items():(self.groupdir/name).write_text(value)
        groupdir=self.groupdir
        class Group:
            start_cpu=0
            def __init__(self,*_):self.path=groupdir
            def __enter__(self):return self
            def __exit__(self,*_):pass
            def attach(self,pid):pass
            def kill(self):pass
            def empty(self):return True
            def cpu_seconds(self):return .01
        self.Group=Group;self.stack.enter_context(patch.object(a.old,'RuntimeCgroup',Group))
        self.argvs=[]
        self.stack.enter_context(patch.object(a.host,'prove',return_value={'binding':f.binding,'unique_heartbeats':3,'seconds':16,'hardware_uncertainty':a.host.UNCERTAINTY}))
    def prepare(self,accept=True):
        a.prepare(self.fixture.job,self.fixture.model,self.job,self.hostdir,'SYNTHETIC OWNER REVIEW',accept_local_build=accept,accept_publisher=accept,apply=True)
        return a.old.read_record(self.job/'plan.json')[0]
    def receipt(self):return {'exit_code':0,'elapsed_seconds':.1,'direct_child_reaped':True,'cgroup_empty':True,'error':None,'metrics':{'cpu_seconds':.01,'memory_peak_bytes':12345}}
    def fake_capture(self,argv,*args,**kwargs):
        self.argvs.append(argv)
        return {'stdout':b'RUNTIME_NAMESPACE_040_PASS\n' if '/probe/check.sh' in argv else b'version: SYNTHETIC NOT NATIVE\n','stderr':b''},self.receipt()
    def run_phase(self,plan,phase):
        with patch.object(a,'capture',side_effect=self.fake_capture):return a.execute(plan,phase,expected_plan_sha=a.host.digest(plan),owner_execute=True)
    def qualified(self):
        plan=self.prepare();self.assertEqual(self.run_phase(plan,'namespace')['operation'],'PASS');return plan
    def approved(self):
        plan=self.qualified();a.approve(plan,'smoke','later synthetic approval',authorize_native=True);return plan
    def test_default_status_has_no_files_processes_or_native_activity(self):
        with patch.object(a.old,'inspect_inputs',side_effect=AssertionError),patch.object(a.subprocess,'Popen',side_effect=AssertionError),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(a.main([]),0)
        self.assertIn('REAL_NOT_RUN',out.getvalue())
    def test_dry_run_writes_nothing(self):
        value=a.prepare(self.fixture.job,self.fixture.model,self.job,self.hostdir,'review')
        self.assertEqual(value['writes'],0);self.assertFalse(self.job.exists());self.assertFalse(self.hostdir.exists())
    def test_fresh_scope_preserves_historical_stop_and_model(self):
        before=a.old.hashed(self.fixture.model);plan=self.prepare();a.revalidate(plan)
        self.assertEqual(before,a.old.hashed(self.fixture.model));self.assertEqual((self.root/'old-host/STOP').read_text(),'KEEP')
        self.assertEqual(plan['config']['host_supervision']['directory'],str(self.hostdir));self.assertNotEqual(plan['config']['host_supervision']['directory'],plan['snapshot']['config']['host_supervision']['directory'])
    def test_private_immutable_inputs_and_unchanged_limits(self):
        plan=self.prepare();self.assertEqual(plan['limits'],a.old.LIMITS)
        for path in (self.job,self.hostdir,self.job/'evidence'):self.assertEqual(path.stat().st_mode&0o777,0o700)
        for name in ('plan.json','prompt.txt','schema.json','observer-config.json'):self.assertEqual((self.job/name).stat().st_mode&0o777,0o400)
    def test_exact_file_ro_namespace_and_only_three_probe_overlay_files(self):
        plan=self.prepare();native=a.phase_argv(plan,'smoke');probe=a.phase_argv(plan,'namespace');base=a.ro_mounts(native)
        self.assertEqual(a.ro_mounts(probe)[:len(base)],base);self.assertEqual(len(a.ro_mounts(probe))-len(base),3)
        for source,dest in a.ro_mounts(probe):self.assertTrue(Path(source).is_file());self.assertNotIn(source,('/usr','/lib','/home'))
        for option in ('--unshare-all','--cap-drop','--clearenv','--die-with-parent'):self.assertIn(option,probe)
        self.assertEqual(native[-2:],['/runtime/bin/llama-cli','--version']);self.assertNotIn('--share-net',probe)
    def test_compact_milestone_not_a_changed_analyst_schema(self):
        plan=self.prepare();self.assertLess(len(plan['prompt']),200);self.assertEqual(plan['schema'],a.COMPACT_SCHEMA)
        self.assertEqual(a.old.synthetic_prompt()[1]['properties']['version']['const'],'analyst-v1')
    def test_model_phases_cannot_be_approved_or_executed(self):
        plan=self.prepare()
        for phase in ('tokenization','first-response'):
            with self.subTest(phase=phase),self.assertRaisesRegex(ValueError,'HOLD'):a.phase_argv(plan,phase)
            with self.assertRaises(ValueError):a.approve(plan,phase,'review',authorize_native=True)
            with self.assertRaisesRegex(ValueError,'HOLD'):a.execute(plan,phase,expected_plan_sha=a.host.digest(plan),owner_execute=True)
    def test_no_execution_without_explicit_owner_local_flag(self):
        plan=self.prepare()
        with self.assertRaisesRegex(ValueError,'OWNER_LOCAL'):a.execute(plan,'namespace',expected_plan_sha=a.host.digest(plan))
    def test_wrong_expected_plan_refuses(self):
        plan=self.prepare()
        with self.assertRaisesRegex(ValueError,'EXACT_REVIEWED'):a.execute(plan,'namespace',expected_plan_sha='0'*64,owner_execute=True)
    def test_smoke_requires_qualification_and_separate_explicit_approval(self):
        plan=self.prepare()
        with self.assertRaises(ValueError):a.approve(plan,'smoke','review')
        with self.assertRaises(OSError):a.approve(plan,'smoke','review',authorize_native=True)
        with self.assertRaises(OSError):self.run_phase(plan,'smoke')
        self.assertFalse((self.job/'smoke-attempt.json').exists())
    def test_policy_acceptance_not_silently_inferred(self):
        plan=self.prepare(False);self.run_phase(plan,'namespace')
        with self.assertRaisesRegex(ValueError,'POLICY_ACCEPTANCE'):a.approve(plan,'smoke','review',authorize_native=True)
    def test_complete_phase_separation_flow_is_explicitly_synthetic(self):
        plan=self.approved();value=self.run_phase(plan,'smoke')
        self.assertEqual(value['operation'],'PASS');self.assertIsNone(value['measurement']['actual_generated_tokens']);self.assertEqual(value['gates']['inference'],'HOLD')
        self.assertEqual(self.argvs[-1][-1],'--version');self.assertEqual(len(self.argvs),2)
    def test_namespace_one_shot_replay(self):
        plan=self.qualified()
        with self.assertRaisesRegex(ValueError,'ONE_SHOT'):self.run_phase(plan,'namespace')
    def test_smoke_one_shot_replay(self):
        plan=self.approved();self.run_phase(plan,'smoke')
        with self.assertRaisesRegex(ValueError,'ONE_SHOT'):self.run_phase(plan,'smoke')
    def test_forged_approval_fields_are_refused(self):
        plan=self.approved();path=self.job/'smoke-approval.json';value=json.loads(path.read_text());value['argv_sha256']='0'*64;path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,'FORGERY'):self.run_phase(plan,'smoke')
    def test_approval_extra_fields_refused(self):
        plan=self.approved();path=self.job/'smoke-approval.json';value=json.loads(path.read_text());value['inference']=True;path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,'APPROVAL_FIELDS'):self.run_phase(plan,'smoke')
    def test_stale_approval_refuses(self):
        plan=self.approved()
        with patch.object(a.time,'time',return_value=time.time()+121):
            with self.assertRaisesRegex(ValueError,'EXPIRED'):self.run_phase(plan,'smoke')
    def namespace_created(self):
        return json.loads((self.job/'namespace-result.json').read_text())['created_at']
    def test_namespace_qualification_boundaries_preserve_original_start_timestamp(self):
        plan=self.qualified();created=self.namespace_created();before=(self.job/'namespace-result.json').read_bytes()
        self.assertEqual(plan['qualification_lifetime_seconds'],600)
        for seconds in (120.001,599.999,600):
            with self.subTest(age=seconds),patch.object(a.time,'time',return_value=created+seconds):
                a.load_receipt(plan,'namespace',self.fixture.binding)
        self.assertEqual(before,(self.job/'namespace-result.json').read_bytes())
        for seconds in (600.001,-.001):
            with self.subTest(age=seconds),patch.object(a.time,'time',return_value=created+seconds):
                with self.assertRaisesRegex(ValueError,'QUALIFICATION_OR_PHASE_RECEIPT_EXPIRED'):a.load_receipt(plan,'namespace',self.fixture.binding)
    def test_namespace_older_than_120_accepts_fresh_smoke_approval_and_guard(self):
        plan=self.qualified();created=self.namespace_created()
        with patch.object(a.time,'time',return_value=created+599):
            a.approve(plan,'smoke','fresh separate approval',authorize_native=True)
            value=self.run_phase(plan,'smoke')
        self.assertEqual(value['operation'],'PASS');self.assertEqual(self.namespace_created(),created)
    def test_old_120_policy_plan_is_rejected(self):
        plan=self.prepare();plan['qualification_lifetime_seconds']=120
        with self.assertRaisesRegex(ValueError,'RUNTIME_FRESHNESS_DRIFT'):a.revalidate(plan)
    def test_smoke_approval_older_than_120_expires_inside_valid_namespace(self):
        plan=self.approved();approval=json.loads((self.job/'smoke-approval.json').read_text())
        with patch.object(a.time,'time',return_value=approval['created_at']+120.001):
            a.load_receipt(plan,'namespace',self.fixture.binding)
            with self.assertRaisesRegex(ValueError,'APPROVAL_EXPIRED'):self.run_phase(plan,'smoke')
        self.assertFalse((self.job/'smoke-attempt.json').exists())
    def test_smoke_guard_namespace_expiry_after_600_with_fresh_approval(self):
        plan=self.qualified();created=self.namespace_created()
        def expire(argv,root,group,check):
            with patch.object(a.time,'time',return_value=created+600.001):check()
            raise AssertionError('Expired qualification must refuse')
        with patch.object(a.time,'time',return_value=created+599):
            a.approve(plan,'smoke','fresh approval',authorize_native=True)
            with patch.object(a,'capture',side_effect=expire):value=a.execute(plan,'smoke',expected_plan_sha=a.host.digest(plan),owner_execute=True)
        self.assertEqual(value['operation'],'FAIL');self.assertEqual(value['reason'],'QUALIFICATION_EXPIRED_DURING_SMOKE')
    def test_smoke_guard_approval_expiry_unchanged_inside_600(self):
        plan=self.approved();approval=json.loads((self.job/'smoke-approval.json').read_text())
        def expire(argv,root,group,check):
            with patch.object(a.time,'time',return_value=approval['created_at']+120.001):check()
            raise AssertionError('Expired approval must refuse')
        with patch.object(a,'capture',side_effect=expire):value=a.execute(plan,'smoke',expected_plan_sha=a.host.digest(plan),owner_execute=True)
        self.assertEqual(value['operation'],'FAIL');self.assertEqual(value['reason'],'APPROVAL_EXPIRED_DURING_SMOKE')
    def test_other_phase_receipt_validity_stays_120(self):
        plan=self.approved();self.run_phase(plan,'smoke');record=json.loads((self.job/'smoke-result.json').read_text())
        with patch.object(a.time,'time',return_value=record['created_at']+120.001):
            with self.assertRaisesRegex(ValueError,'QUALIFICATION_OR_PHASE_RECEIPT_EXPIRED'):a.load_receipt(plan,'smoke',self.fixture.binding)
    def test_restarted_host_or_stale_observer_refuses_older_qualification(self):
        plan=self.qualified();created=self.namespace_created()
        with patch.object(a.time,'time',return_value=created+200):
            with patch.object(a.build,'health',return_value={'host_supervision':{'binding':{'restarted':'observer-or-host'}}}):
                with self.assertRaisesRegex(ValueError,'PHASE_RECEIPT_SCOPE'):a.approve(plan,'smoke','review',authorize_native=True)
            with patch.object(a.build,'health',side_effect=ValueError('HOST_HEARTBEAT_STALE_OR_RESUMED')):
                with self.assertRaisesRegex(ValueError,'HEARTBEAT_STALE'):a.approve(plan,'smoke','review',authorize_native=True)
        self.assertFalse((self.job/'smoke-approval.json').exists())
    def test_stale_foreign_or_missing_qualification_refuses(self):
        plan=self.qualified();path=self.job/'namespace-result.json';original=path.read_text()
        for key,value in (('created_at',time.time()-601),('binding',{'foreign':'session'}),('operation','FAIL')):
            v=json.loads(original);v[key]=value;path.write_text(json.dumps(v))
            with self.subTest(key=key),self.assertRaises(ValueError):a.approve(plan,'smoke','review',authorize_native=True)
    def test_missing_measurement_refuses(self):
        plan=self.qualified();path=self.job/'namespace-result.json';v=json.loads(path.read_text());v['measurement']['measurement_complete']=False;path.write_text(json.dumps(v))
        with self.assertRaisesRegex(ValueError,'MEASUREMENTS'):a.approve(plan,'smoke','review',authorize_native=True)
    def test_missing_namespace_check_refuses(self):
        plan=self.qualified();path=self.job/'namespace-result.json';v=json.loads(path.read_text());v['checks'].pop('probe_overlay_only');path.write_text(json.dumps(v))
        with self.assertRaisesRegex(ValueError,'INCOMPLETE'):a.approve(plan,'smoke','review',authorize_native=True)
    def test_fresh_host_binding_cannot_reuse_old_qualification(self):
        plan=self.qualified()
        with patch.object(a.build,'health',return_value={'host_supervision':{'binding':{'new':'host'}}}):
            with self.assertRaisesRegex(ValueError,'RECEIPT_SCOPE'):a.approve(plan,'smoke','review',authorize_native=True)
    def test_stop_refuses_without_reusing_old_stop(self):
        plan=self.prepare();(self.job/'STOP').write_text('STOP')
        with self.assertRaisesRegex(ValueError,'RUNTIME_STOP'):self.run_phase(plan,'namespace')
    def test_model_replacement_refuses(self):
        plan=self.prepare();self.fixture.model.chmod(0o600);self.fixture.model.write_bytes(b'bad');self.fixture.model.chmod(0o400)
        with self.assertRaises(ValueError):self.run_phase(plan,'namespace')
    def test_loader_alias_escape_refuses(self):
        plan=self.prepare();link=self.fixture.stage/'lib/alias0.so';link.unlink();link.symlink_to(self.fixture.model)
        with self.assertRaises(ValueError):self.run_phase(plan,'namespace')
    def test_current_headroom_loss_refuses(self):
        plan=self.prepare()
        with patch.object(a.build.memory,'snapshot',return_value={'status':'PASS','available_bytes':3*1024**3}):
            with self.assertRaisesRegex(ValueError,'HEADROOM'):self.run_phase(plan,'namespace')
    def test_code_drift_refuses(self):
        plan=self.prepare()
        with patch.object(a,'codes',return_value={}):
            with self.assertRaisesRegex(ValueError,'DRIFT'):a.revalidate(plan)
    def test_wrong_argv_limits_cpu_boot_prompt_or_config_refuses(self):
        plan=self.prepare()
        for key in ('commands','limits','cpu','host','prompt','config'):
            changed=copy.deepcopy(plan);changed[key]={} if type(plan[key]) is dict else 'changed'
            with self.subTest(key=key),self.assertRaises((ValueError,KeyError)):a.revalidate(changed)
    def test_cleanup_failure_cannot_publish_success(self):
        plan=self.prepare();base=self.Group
        class Bad(base):
            def __exit__(self,*args):raise ValueError('CLEANUP_FAILURE')
        with patch.object(a.old,'RuntimeCgroup',Bad):value=self.run_phase(plan,'namespace')
        self.assertEqual(value['operation'],'FAIL');self.assertIn('CLEANUP_FAILURE',value['reason'])
    def test_malformed_namespace_output_consumes_attempt_but_fails(self):
        plan=self.prepare()
        with patch.object(a,'capture',return_value=({'stdout':b'fake','stderr':b''},self.receipt())):value=a.execute(plan,'namespace',expected_plan_sha=a.host.digest(plan),owner_execute=True)
        self.assertEqual(value['operation'],'FAIL');self.assertTrue((self.job/'namespace-attempt.json').exists())
    def test_missing_measurements_cannot_produce_pass(self):
        plan=self.prepare();receipt=self.receipt();receipt['metrics']=None
        with patch.object(a,'capture',return_value=({'stdout':b'RUNTIME_NAMESPACE_040_PASS\n','stderr':b''},receipt)):value=a.execute(plan,'namespace',expected_plan_sha=a.host.digest(plan),owner_execute=True)
        self.assertEqual(value['operation'],'FAIL')
    def test_actual_group_limits_and_missing_metrics_refuse(self):
        (self.groupdir/'pids.max').write_text('64')
        with self.assertRaisesRegex(ValueError,'LIMIT_DRIFT'):a.group_metrics(self.Group())
        (self.groupdir/'pids.max').write_text('8');(self.groupdir/'memory.peak').unlink()
        with self.assertRaises(OSError):a.group_metrics(self.Group())
    def test_host_existing_protocol_accepts_new_exact_plan_shape(self):
        plan=self.prepare();health={'observer':{'pid':1,'start_ticks':'1','boot_id':'boot','session':'session','code_sha256':'a'*64}}
        scope={'plan_sha256':a.host.digest(plan),'guest_boot':'boot','observer':a.host.observer_scope(health),'vm_uuid':plan['config']['host_supervision']['vm_uuid'],'scripts':{}}
        protocol=a.host.Protocol(scope);self.assertEqual(protocol.envelope()['plan_sha256'],a.host.digest(plan))
        self.assertEqual(a.host.POLICY,'windows-operational-supervision-038-v1')
    def test_plan_expires_without_automatic_refresh_or_retry(self):
        plan=self.prepare()
        with patch.object(a.time,'time',return_value=plan['created_at']+1801):
            with self.assertRaisesRegex(ValueError,'PLAN_EXPIRED'):a.revalidate(plan)

    def test_host_proof_failure_spends_attempt_without_launch(self):
        plan=self.prepare()
        with patch.object(a.host,'prove',side_effect=ValueError('HOST_THREE_HEARTBEATS_REQUIRED')),patch.object(a,'capture',side_effect=AssertionError):
            result=a.execute(plan,'namespace',expected_plan_sha=a.host.digest(plan),owner_execute=True)
        self.assertEqual(result['operation'],'FAIL');self.assertTrue((self.job/'namespace-attempt.json').exists())
    def test_foreign_host_proof_cannot_authorize_smoke(self):
        plan=self.qualified();path=self.job/'namespace-result.json';value=json.loads(path.read_text());value['host_proof']['binding']={'foreign':'session'};path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,'HOST_PROOF'):a.approve(plan,'smoke','review',authorize_native=True)
    def test_new_observer_config_is_private_and_does_not_reuse_old_evidence(self):
        plan=self.prepare();self.assertEqual(plan['config']['health_file'],str(self.job/'evidence/recorder-health.json'))
        self.assertFalse(Path(plan['config']['health_file']).exists())
        self.assertNotEqual(plan['config']['health_file'],plan['snapshot']['config']['health_file'])
        path=self.job/'observer-config.json';path.chmod(0o600);path.write_text('{}');path.chmod(0o400)
        with self.assertRaisesRegex(ValueError,'OBSERVER_CONFIG_DRIFT'):a.revalidate(plan)
    def test_captured_output_drift_invalidates_qualification(self):
        plan=self.qualified();(self.job/'evidence/namespace.stdout').write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError,'CAPTURE_CHANGED'):a.approve(plan,'smoke','review',authorize_native=True)
    def test_malformed_receipt_numeric_fields_refused(self):
        plan=self.qualified();path=self.job/'namespace-result.json';original=path.read_text()
        for key,value in (('cpu_seconds',False),('wall_seconds',31),('memory_peak_bytes',4*1024**3)):
            obj=json.loads(original);obj['measurement'][key]=value;path.write_text(json.dumps(obj))
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'MEASUREMENT_BOUND'):a.approve(plan,'smoke','review',authorize_native=True)
    def test_false_cleanup_values_cannot_produce_pass(self):
        plan=self.prepare();receipt=self.receipt();receipt['cgroup_empty']=False
        with patch.object(a,'capture',return_value=({'stdout':b'RUNTIME_NAMESPACE_040_PASS\n','stderr':b''},receipt)):
            value=a.execute(plan,'namespace',expected_plan_sha=a.host.digest(plan),owner_execute=True)
        self.assertEqual(value['operation'],'FAIL')
    def test_forged_approval_binding_refused_even_if_pin_recomputed(self):
        plan=self.approved();path=self.job/'smoke-approval.json';value=json.loads(path.read_text());value['binding']={'foreign':'session'}
        path.write_text(json.dumps(value));(self.job/'smoke-approval-pin.json').write_text(json.dumps({'sha256':a.host.digest(value)}))
        with self.assertRaisesRegex(ValueError,'FORGERY'):self.run_phase(plan,'smoke')
    def test_unreadable_or_unhealthy_observer_prevents_launch(self):
        plan=self.prepare()
        with patch.object(a.build,'health',side_effect=ValueError('RECORDER_STALE_OR_OBSERVER_LOST')),patch.object(a,'capture',side_effect=AssertionError('MUST NOT LAUNCH')):
            with self.assertRaisesRegex(ValueError,'OBSERVER_LOST'):a.execute(plan,'namespace',expected_plan_sha=a.host.digest(plan),owner_execute=True)
    def test_new_session_directory_cannot_overlap_historical_job(self):
        with self.assertRaisesRegex(ValueError,'OVERLAP'):a.prepare(self.fixture.job,self.fixture.model,self.fixture.job/'new040',self.hostdir,'review')
    def test_pinned_system_interpreter_required(self):
        plan=self.prepare()
        with patch.object(a.sys,'executable','/usr/bin/false'):
            with self.assertRaisesRegex(ValueError,'SYSTEM_PYTHON'):a.revalidate(plan)


class CaptureTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def run_child(self,code,**kwargs):return a.capture([sys.executable,'-I','-S','-B','-c',code],self.root,None,lambda:None,**kwargs)
    def test_actual_separate_stdout_stderr_and_hashes(self):
        raw,receipt=self.run_child("import sys;print('SYNTHETIC');print('DIAGNOSTIC',file=sys.stderr)")
        self.assertEqual(raw,{'stdout':b'SYNTHETIC\n','stderr':b'DIAGNOSTIC\n'});self.assertTrue(receipt['direct_child_reaped'])
        m=a.measurement('first-response',raw,receipt,synthetic=True);self.assertIsNone(m['actual_generated_tokens']);self.assertFalse(m['measurement_complete']);self.assertIsNone(m['truncated'])
    def test_actual_wall_timeout_reaps_child(self):
        with self.assertRaisesRegex(ValueError,'WALL_TIMEOUT') as error:self.run_child('import time;time.sleep(10)',wall=.15)
        self.assertTrue(error.exception.receipt['direct_child_reaped'])
    def test_actual_combined_output_limit(self):
        with self.assertRaisesRegex(ValueError,'OUTPUT_LIMIT'):self.run_child("import sys;sys.stdout.write('x'*5000);sys.stdout.flush();sys.stderr.write('y'*5000)")
    def test_actual_nonzero_exit(self):
        with self.assertRaisesRegex(ValueError,'NONZERO') as error:self.run_child('raise SystemExit(7)')
        self.assertEqual(error.exception.receipt['exit_code'],7)
    def test_actual_stop_or_observer_loss_mid_child_reaps(self):
        calls=[0]
        def check():
            calls[0]+=1
            if calls[0]>2:raise ValueError('HOST_OR_OBSERVER_LOST')
        with self.assertRaisesRegex(ValueError,'OBSERVER_LOST') as error:a.capture([sys.executable,'-c','import time;time.sleep(10)'],self.root,None,check)
        self.assertTrue(error.exception.receipt['direct_child_reaped'])
    def test_actual_worker_nice_affinity_and_file_size_limit(self):
        raw,_=self.run_child("import os,resource,json;print(json.dumps([os.getpriority(os.PRIO_PROCESS,0),len(os.sched_getaffinity(0)),resource.getrlimit(resource.RLIMIT_FSIZE)[0]]))")
        self.assertEqual(json.loads(raw['stdout']),[10,1,0])
    def test_no_budget_increase(self):
        for kwargs in ({'wall':31},{'cpu':21},{'cap':8193}):
            with self.subTest(kwargs=kwargs),self.assertRaisesRegex(ValueError,'BUDGET'):self.run_child('pass',**kwargs)
    def test_invalid_measurement_never_converted_to_token_counts(self):
        raw={'stdout':b'prompt: 10 tokens\n','stderr':b''}
        receipt={'elapsed_seconds':float('nan')}
        with self.assertRaisesRegex(ValueError,'INVALID_MEASUREMENT'):a.measurement('tokenization',raw,receipt)
        value=a.measurement('tokenization',raw,{});self.assertIsNone(value['actual_prompt_tokens']);self.assertFalse(value['measurement_complete'])
    def test_actual_cpu_budget_guard_reaps(self):
        class Group:
            start_cpu=0;path=Path('/injected-not-a-real-cgroup')
            def attach(self,pid):pass
            def cpu_seconds(self):return 21
            def kill(self):pass
            def empty(self):return True
        with patch.object(a,'group_metrics',return_value={'cpu_seconds':21,'memory_peak_bytes':1,'memory_events':{'max':0,'oom':0,'oom_kill':0}}):
            with self.assertRaisesRegex(ValueError,'CPU_BUDGET') as error:a.capture([sys.executable,'-c','while True: pass'],self.root,Group(),lambda:None)
        self.assertTrue(error.exception.receipt['direct_child_reaped'])
    def test_memory_limit_event_fails_even_with_zero_exit(self):
        class Group:
            start_cpu=0;path=Path('/injected-not-a-real-cgroup')
            def attach(self,pid):pass
            def cpu_seconds(self):return 0
            def kill(self):pass
            def empty(self):return True
        with patch.object(a,'group_metrics',return_value={'cpu_seconds':.01,'memory_peak_bytes':1,'memory_events':{'max':1,'oom':0,'oom_kill':0}}):
            with self.assertRaisesRegex(ValueError,'MEMORY_BUDGET_EVENT'):a.capture([sys.executable,'-c','pass'],self.root,Group(),lambda:None)
    def test_unavailable_native_tokens_keep_measurement_incomplete(self):
        receipt={'exit_code':0,'elapsed_seconds':.1,'direct_child_reaped':True,'cgroup_empty':True,'metrics':{'cpu_seconds':.01,'memory_peak_bytes':1}}
        for phase in ('tokenization','first-response'):
            m=a.measurement(phase,{'stdout':b'12 tokens','stderr':b''},receipt)
            self.assertFalse(m['measurement_complete']);self.assertIsNone(m['actual_prompt_tokens'])
    def test_missing_capture_stream_refuses(self):
        with self.assertRaisesRegex(ValueError,'CAPTURE_SCHEMA'):a.measurement('smoke',{'stdout':b''},{})

class ShellProbeLogicTests(unittest.TestCase):
    """Real shell, synthetic procfs text; never genuine namespace qualification."""
    def setUp(self):
        import tempfile
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.target=self.root/'inert-input';self.target.write_text('UNCHANGED SYNTHETIC');self.target.chmod(0o400)
        self.net=self.root/'net';self.net.write_text('Inter-| header\n    lo: 0 0\n')
        self.mounts=self.root/'mountinfo';self.mounts.write_text('1 0 0:1 / '+str(self.target)+' ro,nosuid - fixture none ro\n')
        self.hidden=self.root/'host-credentials-not-mounted'
        self.link=self.root/'readlink';self.link.write_text('#!/usr/bin/dash\ncase "$1" in */net) printf "net:child\\n";; */pid) printf "pid:child\\n";; esac\n');self.link.chmod(0o500)
        body=a.PROBE.read_text().replace('/probe/readlink',str(self.link)).replace('/probe/dash','/usr/bin/dash')
        body=body.replace('/proc/net/dev',str(self.net)).replace('/proc/self/mountinfo',str(self.mounts))
        body=body.replace('/home /root /etc/shadow /etc/ssh /run/user /sys/fs/cgroup',str(self.hidden))
        self.script=self.root/'probe-fixture.sh';self.script.write_text(body)
    def run_probe(self,net='net:parent'):
        return subprocess.run(['/usr/bin/dash',str(self.script),net,'pid:parent',str(self.target),str(self.target)],
            cwd=self.root,env={'PATH':'/nonexistent','HOME':'/work/home'},stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=2)
    def test_synthetic_mount_table_and_private_paths_accept(self):
        result=self.run_probe();self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(result.stdout,b'RUNTIME_NAMESPACE_040_PASS\n')
    def test_same_network_namespace_refuses(self):
        result=self.run_probe('net:child');self.assertNotEqual(result.returncode,0);self.assertIn(b'NETWORK_NAMESPACE',result.stderr)
    def test_writable_input_mount_refuses_without_modifying_input(self):
        self.mounts.write_text(self.mounts.read_text().replace(' ro,',' rw,'));result=self.run_probe()
        self.assertNotEqual(result.returncode,0);self.assertIn(b'WRITABLE_INPUT_MOUNT',result.stderr);self.assertEqual(self.target.read_text(),'UNCHANGED SYNTHETIC')
    def test_missing_input_mount_refuses(self):
        self.mounts.write_text('');result=self.run_probe();self.assertNotEqual(result.returncode,0);self.assertIn(b'MISSING_INPUT_MOUNT',result.stderr)
    def test_host_credentials_or_extra_network_interface_refuse(self):
        self.hidden.mkdir();result=self.run_probe();self.assertIn(b'CREDENTIAL_OR_HOST_TREE',result.stderr);self.hidden.rmdir()
        self.net.write_text(' eth0: 0 0\n');result=self.run_probe();self.assertIn(b'NON_LOOPBACK_INTERFACE',result.stderr)

if __name__=='__main__':unittest.main()
