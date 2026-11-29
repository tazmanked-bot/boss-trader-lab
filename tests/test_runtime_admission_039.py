"""Inert ELF/GGUF fixtures plus fixed Python substitute; never native/model execution."""
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from research import runtime_admission_039 as a, gguf_inspection_039 as g
from research import controlled_build_037 as b, portable_runtime_036 as r

ROOT=Path(__file__).resolve().parents[1]

def gguf(*,arch='qwen2',ftype=15,context=32768,offset=0,kind=12,duplicate=False):
    string=lambda x:struct.pack('<Q',len(x.encode()))+x.encode()
    items=[('general.architecture',8,string(arch)),('general.file_type',4,struct.pack('<I',ftype)),
           ('qwen2.context_length',4,struct.pack('<I',context))]
    if duplicate:items.append(items[0])
    data=b'GGUF'+struct.pack('<IQQ',3,1,len(items))
    for key,t,value in items:data+=string(key)+struct.pack('<I',t)+value
    data+=string('synthetic.weight')+struct.pack('<IQIQ',1,256,kind,offset)
    data+=b'\0'*((-len(data))%32)
    return data+b'\0'*(offset+144)

class GGUFTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.path=Path(self.temp.name)/'m'
    def check(self,data):self.path.write_bytes(data);return g.inspect_gguf(self.path)
    def test_positive_passive_layout(self):
        value=self.check(gguf());self.assertEqual(value['tensor_types'],[12]);self.assertEqual(value['native_compatibility'],'UNVERIFIED')
    def test_wrong_magic_version_truncated_and_wrong_candidate(self):
        for raw in (b'GGUF',b'NOTF'+gguf()[4:],gguf()[:4]+struct.pack('<I',2)+gguf()[8:],gguf(arch='llama'),gguf(ftype=2),gguf(context=512),gguf()[:-1]):
            with self.subTest(size=len(raw)),self.assertRaises((ValueError,UnicodeError,struct.error)):self.check(raw)
    def test_tensor_offset_alignment_and_unknown_type(self):
        for raw in (gguf(offset=1),gguf(kind=99)):
            with self.assertRaises(ValueError):self.check(raw)
    def test_duplicate_metadata_and_counts(self):
        data=gguf();huge=data[:16]+struct.pack('<Q',2**63)+data[24:]
        with self.assertRaises(ValueError):self.check(huge)
        with self.assertRaisesRegex(ValueError,'DUPLICATE_KEY'):self.check(gguf(duplicate=True))

    def test_metadata_inspection_deadline(self):
        self.path.write_bytes(gguf())
        with patch.object(g.time,'monotonic',side_effect=[0,31]):
            with self.assertRaisesRegex(ValueError,'INSPECTION_TIMEOUT'):g.inspect_gguf(self.path)


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        old=os.umask(0o077);self.addCleanup(os.umask,old)
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'tests');self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name).resolve()
        self.job=self.root/'build3';self.job.mkdir(mode=0o700);self.stage=self.job/'stage';self.stage.mkdir(mode=0o700)
        for name in ('bin','lib'):(self.stage/name).mkdir(mode=0o700)
        spec=importlib.util.spec_from_file_location('inert_039',ROOT/'tests/test_portable_runtime_036.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        self.sysdir=self.root/'system';self.sysdir.mkdir(mode=0o700);self.system=[]
        for name in ('ld-inert.so','libc-inert.so','libm-inert.so','libstdc-inert.so','libgcc-inert.so'):
            f=self.sysdir/name;f.write_bytes(mod.inert(soname=name));f.chmod(0o400)
            self.system.append({'name':name,'path':str(f),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'version':'SYNTHETIC','license':'INERT','license_ref':'TEST'})
        self.trusted={e['name']:e for e in self.system}
        cli=self.stage/'bin/llama-cli';cli.write_bytes(mod.inert(('libfake.so.1',),('$ORIGIN/../lib',),interpreter=str(self.sysdir/'ld-inert.so')));cli.chmod(0o500)
        for i in range(8):
            name='libfake.so.1.0' if i==0 else 'libextra'+str(i)+'.so'
            f=self.stage/'lib'/name;f.write_bytes(mod.inert(soname='libfake.so.1' if i==0 else name));f.chmod(0o400)
        (self.stage/'lib/libfake.so.1').symlink_to('libfake.so.1.0')
        for i in range(11):(self.stage/'lib'/('alias'+str(i)+'.so')).symlink_to('libextra'+str(i%7+1)+'.so')
        self.model=self.root/'model.gguf';self.model.write_bytes(gguf());self.model.chmod(0o400)
        self.cpu={'synthetic':True};self.tools={'bwrap':{'resolved':'/usr/bin/bwrap','sha256':'a'*64}}
        self.stack=contextlib.ExitStack();self.addCleanup(self.stack.close)
        for name,value in [('CLI_SHA',hashlib.sha256(cli.read_bytes()).hexdigest()),('CLI_BYTES',cli.stat().st_size),
                           ('MODEL_SHA',hashlib.sha256(self.model.read_bytes()).hexdigest()),('MODEL_BYTES',self.model.stat().st_size)]:
            self.stack.enter_context(patch.object(a,name,value))
        self.stack.enter_context(patch.object(b,'tools_inventory',return_value=self.tools))
        self.stack.enter_context(patch.object(b,'validate_system',return_value=self.trusted))
        self.stack.enter_context(patch.object(r,'compatibility',return_value=self.cpu))
        self.stack.enter_context(patch.object(b.memory,'snapshot',return_value={'status':'PASS','available_bytes':6*1024**3}))
        self.old={'job':str(self.job),'source':{'commit':r.COMMIT,'tree':r.TREE},'commands':b.commands(),'tools':self.tools,
                  'limits':b.LIMITS,'environment':b.ENVIRONMENT,'system_libraries':{'entries':self.system},
                  'config':{'job':str(self.job),'protected_roots':[str(self.root/'recorder')],'cgroup_parent':str(self.root),
                            'host_supervision':{'fixture':True}}}
        self.stack.enter_context(patch.object(a,'BUILD_SHA',r.digest(self.old)))
        b.new_json(self.job/'plan.json',self.old)
        artifacts=b.verify_runtime(self.stage,self.old['system_libraries'])
        self.result={'gates':b.GATES,'elapsed_seconds':1.0,'operation':'LOCAL_BUILD_PASS_INFERENCE_HOLD','plan_sha256':a.BUILD_SHA,'artifacts':artifacts,
                     'steps':[{'exit_code':0,'direct_child_reaped':True,'cgroup_empty':True} for _ in range(2)]}
        b.new_json(self.job/'result.json',self.result);self.pin=a.hashed(self.job/'result.json')['sha256']
        self.new=self.root/'runtime';self.binding={'synthetic_session':'ONE'}
        self.stack.enter_context(patch.object(b,'health',return_value={'host_supervision':{'binding':self.binding}}))
        class Group:
            start_cpu=0
            def __init__(self,*args):pass
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def attach(self,pid):pass
            def cpu_seconds(self):return 0
            def kill(self):pass
            def empty(self):return True
        self.stack.enter_context(patch.object(a,'RuntimeCgroup',Group))
    def inspect(self):return a.inspect_inputs(self.job,self.model,self.pin)
    def prepare(self):
        a.prepare(self.job,self.model,self.pin,self.new,apply=True)
        return a.read_record(self.new/'plan.json')[0]
    def test_inspection_runs_actual_passive_elf_verifier_without_executing_it(self):
        with patch.object(b.subprocess,'Popen',side_effect=AssertionError('NO EXECUTION')):
            value=self.inspect()
        self.assertEqual(len(value['artifacts']['local']),9);self.assertEqual(len(value['raw_aliases']),12)
        self.assertEqual(value['runtime_provenance'],'EXACT_LOCAL_BUILD_ATTESTATION_NOT_INDEPENDENT_REPRODUCTION')
        self.assertFalse(value['publisher_reference']['matches_candidate']) # fixture never becomes official Qwen evidence
    def test_result_pin_wrong_plan_and_failed_or_unclean_build_refuse(self):
        with self.assertRaisesRegex(ValueError,'RESULT_HASH'):a.inspect_inputs(self.job,self.model,'0'*64)
        for key,value in (('operation','BUILD_FAILED'),('plan_sha256','0'*64),('steps',[])):
            altered=copy.deepcopy(self.result);altered[key]=value;(self.job/'result.json').write_text(json.dumps(altered))
            with self.subTest(key=key),self.assertRaises(ValueError):a.inspect_inputs(self.job,self.model)
    def test_missing_changed_extra_artifact_or_alias_refuses(self):
        for mode in ('change','extra','alias','escape'):
            with self.subTest(mode=mode):
                f=self.stage/'lib/libextra1.so';original=f.read_bytes()
                if mode=='change':f.chmod(0o600);f.write_bytes(original+b'x');f.chmod(0o400)
                elif mode=='extra':(self.stage/'lib/extra.so').write_bytes(original)
                elif mode=='alias':(self.stage/'lib/alias0.so').unlink()
                else:(self.stage/'lib/alias0.so').unlink();(self.stage/'lib/alias0.so').symlink_to(self.model)
                with self.assertRaises((ValueError,OSError)):self.inspect()
                if mode=='change':f.chmod(0o600);f.write_bytes(original);f.chmod(0o400)
                elif mode=='extra':(self.stage/'lib/extra.so').unlink()
                else:
                    if (self.stage/'lib/alias0.so').is_symlink():(self.stage/'lib/alias0.so').unlink()
                    (self.stage/'lib/alias0.so').symlink_to('libextra1.so')
    def test_model_hash_and_symlink_replacement_refuse(self):
        old=self.model.read_bytes();self.model.chmod(0o600);self.model.write_bytes(old+b'x');self.model.chmod(0o400)
        with self.assertRaisesRegex(ValueError,'MODEL_LOCAL_PIN'):self.inspect()
        self.model.chmod(0o600);self.model.write_bytes(old);self.model.chmod(0o400);link=self.root/'model-link';link.symlink_to(self.model)
        with self.assertRaisesRegex(ValueError,'SYMLINK'):a.inspect_inputs(self.job,link,self.pin)
    def test_loader_closure_and_system_byte_pin_refuse(self):
        cli=self.result['artifacts']['local']['bin/llama-cli'];cli['needed'].append('unreviewed.so')
        (self.job/'result.json').write_text(json.dumps(self.result))
        with self.assertRaisesRegex(ValueError,'ARTIFACT_OR_LOADER'):a.inspect_inputs(self.job,self.model)
    def test_dry_run_no_writes_then_immutable_native_hold_plan(self):
        dry=a.prepare(self.job,self.model,self.pin,self.new)
        self.assertEqual(dry['writes'],0);self.assertFalse(self.new.exists())
        plan=self.prepare();a.revalidate(plan)
        self.assertEqual((self.new/'plan.json').stat().st_mode&0o777,0o400)
        self.assertEqual(plan['gates']['inference'],'HOLD')
        with self.assertRaises(ValueError):a.prepare(self.job,self.model,self.pin,self.new)
    def test_file_only_loader_and_stage_mounts(self):
        plan=self.prepare();argv=plan['native_blueprint']
        for i,arg in enumerate(argv):
            if arg=='--ro-bind':self.assertTrue(Path(argv[i+1]).is_file());self.assertNotEqual(argv[i+1],'/usr')
        self.assertIn('--unshare-all',argv);self.assertNotIn('--share-net',argv);self.assertIn('--clearenv',argv)
        self.assertEqual(argv[-1],'/input/prompt.txt')
        self.assertNotIn('--no-perf',argv);self.assertNotIn('--log-disable',argv)
    def test_cpu_model_code_args_budget_prompt_or_stage_drift_refuses(self):
        plan=self.prepare()
        for change in ('cpu','argv','budget','prompt','code'):
            value=copy.deepcopy(plan)
            if change=='cpu':value['cpu']={'foreign':True}
            elif change=='argv':value['native_blueprint'].append('--version')
            elif change=='budget':value['limits']['wall_seconds']=31
            elif change=='prompt':value['prompt']='BUY'
            else:value['codes']={}
            with self.subTest(change=change),self.assertRaises(ValueError):a.revalidate(value)
        f=self.stage/'bin/llama-cli';raw=f.read_bytes();f.unlink();f.write_bytes(raw);f.chmod(0o500)
        with self.assertRaisesRegex(ValueError,'REPLACED'):a.revalidate(plan)
    def test_synthetic_one_shot_outputs_not_native_or_ai(self):
        plan=self.prepare();approval=a.synthetic_approval(plan,'SYNTHETIC_REVIEW',self.new/'approval.json')
        value=a.run_synthetic(plan,approval)
        self.assertEqual(value['operation'],'SYNTHETIC_ONLY_PASS');self.assertFalse(value['native_qualified'])
        self.assertEqual(value['inference_count'],0);self.assertIsNone(value['model_tokens'])
        self.assertTrue(value['process']['direct_child_reaped'])
        with self.assertRaisesRegex(ValueError,'ONE_SHOT'):a.run_synthetic(plan,approval)
    def test_approval_scope_expiry_and_session_changes_no_spawn(self):
        plan=self.prepare();approval=a.synthetic_approval(plan,'SYNTHETIC_REVIEW',self.new/'approval.json')
        for key,value in (('mode','NATIVE'),('plan_sha256','0'*64),('expires_at',0),('one_attempt',False),('binding',{})):
            with self.subTest(key=key),patch.object(b.subprocess,'Popen',side_effect=AssertionError('NO SPAWN')):
                with self.assertRaises(ValueError):a.run_synthetic(plan,dict(approval,**{key:value}))
        self.assertFalse((self.new/'attempt.json').exists())
    def test_stop_and_ram_headroom_fail_closed(self):
        plan=self.prepare();(self.new/'STOP').touch()
        with self.assertRaisesRegex(ValueError,'OWNER_STOP'):a.revalidate(plan)
        (self.new/'STOP').unlink()
        with patch.object(b.memory,'snapshot',return_value={'status':'PASS','available_bytes':1}):
            with self.assertRaisesRegex(ValueError,'RAM_HEADROOM'):a.revalidate(plan)
    def test_output_and_wall_budget_failure_spends_attempt_and_reaps(self):
        plan=self.prepare();approval=a.synthetic_approval(plan,'SYNTHETIC_REVIEW',self.new/'approval.json')
        real=b.supervise
        def controlled(argv,cwd,**kwargs):
            # Harmless test substitution ONLY; the production dispatcher cannot accept argv.
            kwargs['wall']=.15
            return real([sys.executable,'-I','-S','-B','-c','import time;time.sleep(10)'],cwd,**kwargs)
        with patch.object(b,'supervise',side_effect=controlled):value=a.run_synthetic(plan,approval)
        self.assertEqual(value['operation'],'SYNTHETIC_ONLY_FAILED');self.assertTrue(value['process']['direct_child_reaped'])
        with self.assertRaisesRegex(ValueError,'ONE_SHOT'):a.run_synthetic(plan,approval)
    def test_current_system_hash_failure_propagates_without_loader_execution(self):
        with patch.object(b,'validate_system',side_effect=ValueError('SYSTEM_HASH')),patch.object(b.subprocess,'Popen',side_effect=AssertionError('NO LOADER')):
            with self.assertRaisesRegex(ValueError,'SYSTEM_HASH'):self.inspect()
    def test_fresh_cpu_topology_and_model_identity_replacement_refuse(self):
        plan=self.prepare()
        with patch.object(r,'compatibility',return_value={'foreign_cpu':True}):
            with self.assertRaisesRegex(ValueError,'DRIFT'):a.revalidate(plan)
        raw=self.model.read_bytes();self.model.unlink();self.model.write_bytes(raw);self.model.chmod(0o400)
        with self.assertRaisesRegex(ValueError,'REPLACED'):a.revalidate(plan)
    def test_nonzero_and_overflow_substitutes_fail_closed_and_spend_attempt(self):
        plan=self.prepare();approval=a.synthetic_approval(plan,'SYNTHETIC_REVIEW',self.new/'approval.json')
        real=b.supervise
        def controlled(argv,cwd,**kwargs):
            return real([sys.executable,'-I','-S','-B','-c',"import os;os.write(1,b'x'*100000)"],cwd,**kwargs)
        with patch.object(b,'supervise',side_effect=controlled):value=a.run_synthetic(plan,approval)
        self.assertEqual(value['operation'],'SYNTHETIC_ONLY_FAILED');self.assertEqual(value['reason'],'OUTPUT_LIMIT')
        self.assertLessEqual(value['process']['bytes'],a.LIMITS['output_max_bytes'])
        self.assertTrue(value['process']['direct_child_reaped'])
        with self.assertRaisesRegex(ValueError,'ONE_SHOT'):a.run_synthetic(plan,approval)
    def test_host_observer_loss_aborts_harmless_worker(self):
        plan=self.prepare();approval=a.synthetic_approval(plan,'SYNTHETIC_REVIEW',self.new/'approval.json')
        real=b.supervise;start=time.monotonic()
        def health(_):
            if time.monotonic()-start>.1:raise ValueError('HOST_SUPERVISION_LOST')
            return {'host_supervision':{'binding':self.binding}}
        def controlled(argv,cwd,**kwargs):
            return real([sys.executable,'-I','-S','-B','-c','import time;time.sleep(10)'],cwd,**kwargs)
        with patch.object(b,'health',side_effect=health),patch.object(b,'supervise',side_effect=controlled):value=a.run_synthetic(plan,approval)
        self.assertEqual(value['operation'],'SYNTHETIC_ONLY_FAILED')
        self.assertEqual(value['reason'],'HOST_SUPERVISION_LOST');self.assertTrue(value['process']['direct_child_reaped'])
    def test_approval_path_and_extra_go_fields_are_refused(self):
        plan=self.prepare()
        with self.assertRaisesRegex(ValueError,'OWN_JOB'):a.synthetic_approval(plan,'SYNTHETIC_REVIEW',self.root/'outside.json')
        approval=a.synthetic_approval(plan,'SYNTHETIC_REVIEW',self.new/'approval.json')
        with self.assertRaisesRegex(ValueError,'FIELDS'):a.run_synthetic(plan,dict(approval,native_go=True))

    def test_unexpected_result_fields_and_boolean_exit_are_not_success(self):
        for kind in ('extra','bool','steps'):
            value=copy.deepcopy(self.result)
            if kind=='extra':value['native_go']=True
            elif kind=='bool':value['steps'][0]['exit_code']=False
            else:value['steps']=['bad','bad']
            (self.job/'result.json').write_text(json.dumps(value))
            with self.subTest(kind=kind),self.assertRaises(ValueError):a.inspect_inputs(self.job,self.model)
    def test_nonzero_substitute_fails_and_reaps(self):
        plan=self.prepare();approval=a.synthetic_approval(plan,'SYNTHETIC_REVIEW',self.new/'approval.json');real=b.supervise
        def controlled(argv,cwd,**kwargs):return real([sys.executable,'-I','-S','-B','-c','raise SystemExit(7)'],cwd,**kwargs)
        with patch.object(b,'supervise',side_effect=controlled):value=a.run_synthetic(plan,approval)
        self.assertEqual(value['operation'],'SYNTHETIC_ONLY_FAILED');self.assertEqual(value['process']['exit_code'],7)
        self.assertTrue(value['process']['direct_child_reaped'])
    def test_cleanup_failure_cannot_publish_synthetic_pass(self):
        plan=self.prepare();approval=a.synthetic_approval(plan,'SYNTHETIC_REVIEW',self.new/'approval.json')
        class FailedCleanup:
            start_cpu=0
            def __init__(self,*args):pass
            def __enter__(self):return self
            def __exit__(self,*args):raise ValueError('SYNTHETIC_CLEANUP_UNVERIFIED')
            def attach(self,pid):pass
            def cpu_seconds(self):return 0
            def kill(self):pass
            def empty(self):return True
        with patch.object(a,'RuntimeCgroup',FailedCleanup):value=a.run_synthetic(plan,approval)
        self.assertEqual(value['operation'],'SYNTHETIC_ONLY_FAILED');self.assertIn('CLEANUP',value['reason'])
        self.assertEqual(a.read_record(self.new/'synthetic-result.json')[0]['operation'],'SYNTHETIC_ONLY_FAILED')
    def test_operational_snapshot_refuses_unknown_cleanup_and_stale_recorder(self):
        value=self.inspect()
        with patch.object(a.recorder,'collect',side_effect=ValueError('RECORDER_COLLECTION_STALE')):
            report=a.operational_observation(value)
        self.assertEqual(report['native_admission'],'HOLD')
        self.assertEqual(report['recorder']['status'],'HOLD');self.assertEqual(report['cleanup']['status'],'UNVERIFIED')

    def test_native_never_dispatches_even_with_forged_go(self):
        with patch.object(b.subprocess,'Popen',side_effect=AssertionError('NO NATIVE')):
            with self.assertRaisesRegex(ValueError,'HOLD'):a.execute_native({'approved':True},owner_go=True)
    def test_default_status_has_no_io_or_process(self):
        out=io.StringIO()
        with patch.object(Path,'open',side_effect=AssertionError('NO IO')),patch.object(b.subprocess,'Popen',side_effect=AssertionError('NO PROCESS')),contextlib.redirect_stdout(out):
            self.assertEqual(a.main([]),0)
        self.assertEqual(json.loads(out.getvalue())['operation'],'REAL_NOT_RUN')

if __name__=='__main__':unittest.main()
