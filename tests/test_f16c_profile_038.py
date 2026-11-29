"""Synthetic Linux capability/plan fixtures; no XGETBV, compiler or model execution."""
import copy
import importlib.util
import inspect
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from research import portable_runtime_036 as r, controlled_build_037 as b

FEATURES='avx avx2 fma f16c xsave'

def cpuinfo(features=(FEATURES,FEATURES)):
    return '\n\n'.join('processor : '+str(i)+'\nflags : '+flags for i,flags in enumerate(features))+'\n'

class GuestCapabilityTests(unittest.TestCase):
    def test_all_online_and_eligible_cpus_positive(self):
        value=r.cpu_features(cpuinfo(),{0,1},{1})
        self.assertEqual([row['cpu'] for row in value],[0,1])
        self.assertEqual(set(value[0]['required_features']),set(FEATURES.split()))
    def test_missing_each_required_feature_any_online_cpu_holds(self):
        for flag in FEATURES.split():
            bad=' '.join(x for x in FEATURES.split() if x!=flag)
            for first in (True,False):
                features=(bad,FEATURES) if first else (FEATURES,bad)
                with self.subTest(flag=flag,first=first),self.assertRaisesRegex(ValueError,'GUEST_USABLE'):
                    r.cpu_features(cpuinfo(features),{0,1},{0})
    def test_first_vcpu_only_never_covers_both_online(self):
        with self.assertRaisesRegex(ValueError,'ONLINE_MISMATCH'):r.cpu_features(cpuinfo((FEATURES,)),{0,1},{0,1})
    def test_duplicate_processors_and_fields_refused(self):
        for raw in (cpuinfo()+cpuinfo((FEATURES,)),cpuinfo().rstrip()+ '\nflags : '+FEATURES):
            with self.assertRaisesRegex(ValueError,'DUPLICATE'):r.cpu_features(raw,{0,1},{0})
    def test_malformed_missing_flags_or_scope_refused(self):
        for raw in ('','processor : -1\nflags : '+FEATURES,'processor : 0','flags : '+FEATURES):
            with self.subTest(raw=raw),self.assertRaises(ValueError):r.cpu_features(raw,{0},{0})
        for online,eligible in ((set(),{0}),({0},set()),({0},{1})):
            with self.assertRaisesRegex(ValueError,'SCOPE'):r.cpu_features(cpuinfo((FEATURES,)),online,eligible)
    def test_bounded_cpu_list_parser(self):
        self.assertEqual(r.cpu_ids('0-2,7\n'),{0,1,2,7})
        for value in ('','-1','2-1','0,0','0-2,1','0-99999','0-4096','0,','0;cat','1.0'):
            with self.subTest(value=value),self.assertRaises(ValueError):r.cpu_ids(value)
    def test_input_size_cap(self):
        with self.assertRaisesRegex(ValueError,'LIMIT'):r.cpu_features('x'*(1024**2+1),{0},{0})
    def snapshot(self,online=('0-1','0-1'),affinity=({0,1},{0,1}),boot='synthetic-boot'):
        original=Path.read_text
        readings=iter(online)
        def read(path,*args,**kwargs):
            if str(path)=='/sys/devices/system/cpu/online':return next(readings)
            if str(path)=='/proc/sys/kernel/random/boot_id':return boot
            return original(path,*args,**kwargs)
        from io import StringIO
        with patch.object(r.platform,'system',return_value='Linux'),patch.object(r.platform,'machine',return_value='x86_64'),\
             patch.object(r.platform,'release',return_value='SYNTHETIC_KERNEL'),patch.object(Path,'read_text',read),\
             patch.object(Path,'open',return_value=StringIO(cpuinfo())),patch.object(r.os,'sched_getaffinity',side_effect=affinity):
            return r.compatibility()
    def test_snapshot_no_native_execution_or_direct_xcr0_claim(self):
        snap=self.snapshot()
        self.assertEqual(snap['boot_id'],'synthetic-boot');self.assertEqual(snap['online_cpus'],[0,1])
        self.assertEqual(snap['direct_xcr0_measurement'],'NOT_PERFORMED')
        self.assertEqual(snap['real_instruction_execution'],'NOT_TESTED')
    def test_topology_or_affinity_race_refuses(self):
        with self.assertRaisesRegex(ValueError,'SCOPE_CHANGED'):self.snapshot(online=('0-1','0'))
        with self.assertRaisesRegex(ValueError,'SCOPE_CHANGED'):self.snapshot(affinity=({0,1},{0}))
    def test_unreadable_kernel_source_does_not_fallback(self):
        with patch.object(Path,'read_text',side_effect=PermissionError('SYNTHETIC')):
            with self.assertRaises(PermissionError):r.compatibility()
    def test_host_leaf_d_is_not_xcr0_or_guest_evidence(self):
        # Owner historical registers are decoded, not newly measured.
        ecx=int('7ed8320b',16);ebx=int('209c01a9',16)
        self.assertTrue(all(ecx & (1<<bit) for bit in (12,26,27,28,29)));self.assertTrue(ebx&(1<<5))
        # A supported mask of 7 is not used as a runtime capability input.
        with self.assertRaises(ValueError):r.cpu_features('leaf_d : 7',{0},{0})

class BindingAndProfileTests(unittest.TestCase):
    def test_only_f16c_flag_changes_relative_to_hotfix3_parent(self):
        before=json.loads((Path(__file__).parent/'fixtures/f16c_profile_038/parent_flags.json').read_text())
        after=dict(before,GGML_F16C='ON');self.assertEqual(r.FLAGS,after)
        self.assertEqual(before['GGML_F16C'],'OFF')
        self.assertEqual((r.COMMIT,r.TREE),('0978a6e9022fb9bd6874b86154ee304e81929b9f','5e472b707005dec79feedd0942c3814fb88b9a6d'))
    def test_recipe_cache_exactness_and_no_other_isa_enabling(self):
        configure,_=b.commands();self.assertIn('-DGGML_F16C=ON',configure)
        self.assertNotIn('-DGGML_NATIVE=ON',configure);self.assertNotIn('-DGGML_AVX512=ON',configure)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'build').mkdir();cache=root/'build/CMakeCache.txt'
            for value in ('OFF','ON',''):
                cache.write_text('\n'.join(k+':STRING='+v for k,v in dict(r.FLAGS,GGML_F16C=value).items()))
                if value=='ON':b.cache_check(root)
                else:
                    with self.assertRaisesRegex(ValueError,'CACHE_FLAG_MISMATCH:GGML_F16C'):b.cache_check(root)
    def test_old_plan_recipe_cannot_be_reused(self):
        commands=copy.deepcopy(b.commands());commands[0]=[x.replace('GGML_F16C=ON','GGML_F16C=OFF') for x in commands[0]]
        plan={'version':'controlled-build-037-v1','base':b.BASE,'commands':commands,'source':{'commit':r.COMMIT,'tree':r.TREE}}
        with self.assertRaisesRegex(ValueError,'PLAN_SCOPE'):b.revalidate(plan)
    def test_stale_foreign_missing_or_different_cpu_binding_refuses_before_other_inputs(self):
        live={'boot_id':'LIVE','online_cpus':[0,1],'eligible_cpus':[0,1]}
        base={'version':'controlled-build-037-v1','base':b.BASE,'commands':b.commands(),'source':{'commit':r.COMMIT,'tree':r.TREE}}
        for saved in (None,dict(live,boot_id='OLD'),dict(live,online_cpus=[0]),dict(live,eligible_cpus=[0]),dict(live,kernel_release='foreign')):
            with patch.object(r,'compatibility',return_value=live),patch.object(b.subprocess,'Popen',side_effect=AssertionError('NO SPAWN')):
                with self.assertRaisesRegex(ValueError,'CPU_PLAN_SCOPE_CHANGED'):b.revalidate(dict(base,cpu_compatibility=saved))
    def test_saved_cpu_evidence_cannot_skip_fresh_measurement(self):
        base={'version':'controlled-build-037-v1','base':b.BASE,'commands':b.commands(),'source':{'commit':r.COMMIT,'tree':r.TREE},'cpu_compatibility':{'cached':True}}
        with patch.object(r,'compatibility',side_effect=ValueError('CURRENT_CPU_HOLD')):
            with self.assertRaisesRegex(ValueError,'CURRENT_CPU_HOLD'):b.revalidate(base)
    def test_runtime_admission_checks_current_guest_before_elf(self):
        with patch.object(r,'compatibility',side_effect=ValueError('F16C_HOLD')),patch.object(b,'validate_system',side_effect=AssertionError('NO LOADER')):
            with self.assertRaisesRegex(ValueError,'F16C_HOLD'):b.verify_runtime('/not/accessed',{})
        self.assertIn('cpu = compatibility()',inspect.getsource(r.inventory))
        self.assertIn('report = inventory(root, manifest)',inspect.getsource(r.handoff))
    def test_cpu_binding_is_covered_by_plan_digest(self):
        one={'cpu_compatibility':{'boot_id':'ONE','cpus':[0,1]}}
        self.assertNotEqual(r.digest(one),r.digest({'cpu_compatibility':{'boot_id':'TWO','cpus':[0,1]}}))
    def test_harmless_workload_refuses_changed_cpu_and_consumes_attempt(self):
        spec=importlib.util.spec_from_file_location('f16c_inert_fixture',Path(__file__).with_name('test_controlled_build_037.py'))
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        case=mod.OneShotTests();case.setUp();self.addCleanup(case.doCleanups)
        with patch.object(r,'compatibility',return_value={'foreign':True}):result=b.execute(case.plan,case.approval)
        self.assertEqual(result['operation'],'BUILD_FAILED');self.assertEqual(result['blocker'],'CPU_PLAN_SCOPE_CHANGED')
        self.assertEqual(result['steps'],[])
        with self.assertRaisesRegex(ValueError,'ONE_SHOT'):b.execute(case.plan,case.approval)

    def test_explicit_read_only_cpu_command_reports_capability_without_activation(self):
        import contextlib,io
        out=io.StringIO()
        with patch.object(r,'compatibility',return_value={'synthetic':True}),contextlib.redirect_stdout(out):
            self.assertEqual(r.main(['cpu-check']),0)
        value=json.loads(out.getvalue());self.assertEqual(value['cpu_compatibility'],{'synthetic':True})
        self.assertEqual(value['gates']['inference'],'HOLD')

    def test_harmless_running_worker_aborts_on_lost_cpu_capability(self):
        import sys,time
        spec=importlib.util.spec_from_file_location('f16c_running_fixture',Path(__file__).with_name('test_controlled_build_037.py'))
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        case=mod.OneShotTests();case.setUp();self.addCleanup(case.doCleanups)
        start=time.monotonic()
        def live():
            if time.monotonic()-start>.15:raise ValueError('F16C_GUEST_USABLE_FEATURES_HOLD')
            return {'synthetic':True}
        with patch.object(r,'compatibility',side_effect=live),patch.object(b,'sandbox',return_value=[sys.executable,'-I','-S','-B','-c','import time;time.sleep(20)']):
            result=b.execute(case.plan,case.approval)
        self.assertEqual(result['operation'],'BUILD_FAILED')
        self.assertEqual(result['blocker'],'F16C_GUEST_USABLE_FEATURES_HOLD')
        self.assertTrue(result['failure_process']['direct_child_reaped'])
        self.assertLess(time.monotonic()-start,4)

if __name__=='__main__':unittest.main()
