"""Synthetic CMake text/cache/harmless-child tests. Never invoke CMake/compiler."""
import copy
import importlib.util
import inspect
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from research import controlled_build_037 as b, portable_runtime_036 as r

FIXTURES=Path(__file__).parent/'fixtures/cmake_hotfix_038'
REMOVED={'FETCHCONTENT_FULLY_DISCONNECTED','FETCHCONTENT_UPDATES_DISCONNECTED'}
OWNER=(FIXTURES/'owner_warning_excerpt.txt').read_bytes()
CORRECTED=OWNER.split(b'CMake Warning:\n  Manually-specified')[0]

class CmakeProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);(self.root/'build').mkdir();self.cache=self.root/'build/CMakeCache.txt'
    def write_cache(self,values=None):
        values=r.FLAGS if values is None else values
        self.cache.write_text('\n'.join(k+':STRING='+v for k,v in values.items()))
    def test_only_two_flags_removed_from_reviewed_parent(self):
        old=json.loads((FIXTURES/'parent_flags.json').read_text())
        self.assertEqual(set(old)-set(r.FLAGS),REMOVED)
        expected={k:v for k,v in old.items() if k not in REMOVED};expected['GGML_F16C']='ON'  # authorized Hotfix3B
        self.assertEqual(r.FLAGS,expected)
    def test_commands_and_target_preserve_profile_and_no_suppression(self):
        configure,build=b.commands()
        self.assertFalse(any(flag in arg for flag in REMOVED for arg in configure))
        self.assertFalse(any('no-warn' in arg.lower() or 'WARN_UNUSED' in arg for arg in configure))
        self.assertEqual(build,['/usr/bin/cmake','--build','/job/build','--target','llama-cli','--parallel','1'])
        for key,value in r.FLAGS.items():self.assertIn('-D'+key+'='+value,configure)
    def test_exact_reported_unused_warning_is_still_rejected(self):
        with self.assertRaisesRegex(ValueError,'CONFIGURE_UNUSED_SECURITY_FLAG_OR_FALLBACK'):b.warnings_check(OWNER)
    def test_corrected_synthetic_log_without_unused_block_keeps_export_warnings(self):
        self.assertIn(b'Git repository not found',CORRECTED)
        b.warnings_check(CORRECTED)
    def test_unknown_unused_flags_are_not_allowlisted(self):
        for name in ('UNREVIEWED_OPTION','GGML_CPU_KLEIDIAI','CMAKE_SKIP_RPATH'):
            with self.subTest(name=name),self.assertRaises(ValueError):
                b.warnings_check(b'CMake Warning:\n  Manually-specified variables were not used by the project:\n\n    '+name.encode()+b'\n')
    def test_mixed_and_separate_unused_warning_blocks_remain_refusals(self):
        for raw in (OWNER+b'    UNREVIEWED_OPTION\n',CORRECTED+OWNER,
                    CORRECTED+b'CMake Warning:\n  Manually-specified variables were not used by the project:\n\n    OTHER\n'+OWNER):
            with self.subTest(raw=raw[-60:]),self.assertRaises(ValueError):b.warnings_check(raw)
    def test_all_existing_download_update_and_fallback_refusals_unchanged(self):
        for marker in (b'Downloading file',b'Performing download step',b'Fetching dependency',
                       b'Performing update step',b'Falling back to alternate source',b'UI: provisioning failed; embedding stale assets'):
            with self.subTest(marker=marker),self.assertRaises(ValueError):b.warnings_check(CORRECTED+marker)
    def test_cache_accepts_only_matching_current_required_flags(self):
        self.write_cache();b.cache_check(self.root)
        for key in r.FLAGS:
            values=dict(r.FLAGS);values.pop(key);self.write_cache(values)
            with self.subTest(missing=key),self.assertRaisesRegex(ValueError,'CACHE_FLAG_MISMATCH'):b.cache_check(self.root)
    def test_old_disconnected_cache_entries_are_refused_even_if_on(self):
        for key in REMOVED:
            for value in ('ON','OFF'):
                self.write_cache(dict(r.FLAGS,**{key:value}))
                with self.subTest(key=key,value=value),self.assertRaisesRegex(ValueError,'CACHE_OBSOLETE_FETCHCONTENT_FLAG'):b.cache_check(self.root)
    def test_changed_dependency_feature_profile_refused(self):
        keys=('GGML_CPU_KLEIDIAI','GGML_CUDA','GGML_VULKAN','GGML_VIRTGPU','GGML_ZENDNN','GGML_HEXAGON',
              'GGML_OPENMP_FETCH','GGML_OPENCL','GGML_WEBGPU','LLAMA_BUILD_BORINGSSL','LLAMA_BUILD_LIBRESSL',
              'LLAMA_LLGUIDANCE','LLAMA_BUILD_UI','LLAMA_USE_PREBUILT_UI','LLAMA_CONNECT','LLAMA_BUILD_EXAMPLES','LLAMA_BUILD_TESTS')
        for key in keys:
            self.write_cache(dict(r.FLAGS,**{key:'ON'}))
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'CACHE_FLAG_MISMATCH:'+key):b.cache_check(self.root)
    def test_changed_source_or_old_recipe_fails_before_process_start(self):
        plan={'version':'controlled-build-037-v1','base':b.BASE,'commands':b.commands(),
              'source':{'commit':r.COMMIT,'tree':r.TREE}}
        for kind in ('commit','tree','old_flags','feature'):
            value=copy.deepcopy(plan)
            if kind in ('commit','tree'):value['source'][kind]='0'*40
            elif kind=='old_flags':value['commands'][0]+=['-D'+key+'=ON' for key in sorted(REMOVED)]
            else:value['commands'][0].append('-DGGML_CPU_KLEIDIAI=ON')
            with self.subTest(kind=kind),patch.object(b.subprocess,'Popen',side_effect=AssertionError('NO PROCESS')):
                with self.assertRaisesRegex(ValueError,'PLAN_SCOPE'):b.revalidate(value)
    def test_pinned_source_identity_stays_exact(self):
        self.assertEqual(r.COMMIT,'0978a6e9022fb9bd6874b86154ee304e81929b9f')
        self.assertEqual(r.TREE,'5e472b707005dec79feedd0942c3814fb88b9a6d')
    def test_namespace_limits_and_hold_gates_unchanged(self):
        source=inspect.getsource(b.sandbox)
        self.assertIn('--unshare-all',source);self.assertNotIn('--share-net',source)
        for key,value in {'available_ram_min_bytes':4*1024**3,'memory_max_bytes':3*1024**3,'swap_max_bytes':0,
                          'pids_max':64,'jobs':1,'nice':10,'cpu_quota_percent':100,'wall_seconds':7200,'cpu_seconds':5400}.items():
            self.assertEqual(b.LIMITS[key],value)
        self.assertEqual(b.GATES['inference'],'HOLD');self.assertEqual(b.GATES['AEP_Gate_B'],'HOLD')
        self.assertEqual(b.GATES['buy_authorization'],'NONE')

class HarmlessAttemptTests(unittest.TestCase):
    def fixture(self):
        spec=importlib.util.spec_from_file_location('cmake_harmless_fixture037',Path(__file__).with_name('test_controlled_build_037.py'))
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        case=module.OneShotTests();case.setUp();self.addCleanup(case.doCleanups);return case
    def test_owner_warning_stops_before_second_step_and_preserves_consumed_evidence(self):
        case=self.fixture()
        with patch.object(b,'sandbox',return_value=[sys.executable,'-I','-S','-B','-c','print('+repr(OWNER.decode())+',end="")']):
            result=b.execute(case.plan,case.approval)
        self.assertEqual(result['operation'],'BUILD_FAILED');self.assertEqual(len(result['steps']),1)
        self.assertEqual((case.root/'evidence/configure.log').read_bytes(),OWNER)
        self.assertEqual(result['blocker'],'CONFIGURE_UNUSED_SECURITY_FLAG_OR_FALLBACK')
        before={name:(case.root/name).read_bytes() for name in ('attempt.json','result.json','evidence/configure.log')}
        with self.assertRaisesRegex(ValueError,'ONE_SHOT'):b.execute(case.plan,case.approval)
        self.assertEqual(before,{name:(case.root/name).read_bytes() for name in before})
    def test_corrected_synthetic_attempt_proceeds_once_without_any_compiler(self):
        case=self.fixture();original=b.sandbox
        def workload(plan,argv):
            actual=original(plan,argv)
            if argv[0]=='synthetic-configure':actual[-1]+=';print('+repr(CORRECTED.decode())+',end="")'
            return actual
        with patch.object(b,'sandbox',side_effect=workload):result=b.execute(case.plan,case.approval)
        self.assertEqual(result['operation'],'LOCAL_BUILD_PASS_INFERENCE_HOLD')
        self.assertEqual(len(result['steps']),2)
        self.assertTrue(all(step['direct_child_reaped'] for step in result['steps']))
        with self.assertRaisesRegex(ValueError,'ONE_SHOT'):b.execute(case.plan,case.approval)

if __name__=='__main__':unittest.main()
