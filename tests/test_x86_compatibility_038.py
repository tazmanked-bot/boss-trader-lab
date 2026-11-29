"""Offline source-review regressions. No compiler, upstream build or CPU instruction probe.

The candidate transform below is TEST ONLY, operates on a short text fixture in
memory, and is deliberately not connected to preparation, qualification or execution.
"""
import copy
import hashlib
import inspect
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from research import controlled_build_037 as b, portable_runtime_036 as r

ROOT=Path(__file__).resolve().parents[1]
FIX=Path(__file__).parent/'fixtures/cpu_profile_038'
META=json.loads((FIX/'candidate.json').read_text())
EVIDENCE=json.loads((ROOT/'docs/evidence/x86-compatibility-hotfix-038.json').read_text())
BEFORE=(FIX/'pinned_helpers.txt').read_text()

def fixture_preview(text):
    """Fail-closed illustration, not a full-file or production patch applier."""
    if hashlib.sha256(text.encode()).hexdigest()!=META['excerpt_before_sha256']:
        raise ValueError('EXACT_FIXTURE_BEFORE_HASH_REQUIRED')
    for old,new in META['replacements']:
        if text.count(old)!=1:raise ValueError('EXACT_ONE_CONTEXT_REQUIRED')
        text=text.replace(old,new)
    if hashlib.sha256(text.encode()).hexdigest()!=META['excerpt_after_sha256']:
        raise ValueError('EXACT_FIXTURE_AFTER_HASH_REQUIRED')
    return text

class SourceReviewTests(unittest.TestCase):
    def test_pinned_helpers_cover_all_mutable_avx_and_avx512_signatures(self):
        for signature in ('__avx_f32cx8_load(ggml_fp16_t *x)',
                          '__avx_repeat_f32cx8_load(ggml_fp16_t *x)',
                          '__avx_rearranged_f32cx8_load(ggml_fp16_t *x,',
                          '__avx512_f32cx8x2_load(ggml_fp16_t *x, ggml_fp16_t *y)'):
            self.assertIn(signature,BEFORE)
        self.assertIn('#if defined(__AVX__)\n#if defined(__F16C__)',BEFORE)
    def test_local_const_proposal_changes_only_four_signatures_five_qualifiers(self):
        after=fixture_preview(BEFORE)
        changed=[(a,z) for a,z in zip(BEFORE.splitlines(),after.splitlines()) if a!=z]
        self.assertEqual(len(changed),4)
        self.assertEqual(sum(z.count('const ')-a.count('const ') for a,z in changed),5)
        for old,new in changed:
            self.assertIn('static inline',old);self.assertEqual(new.replace('const ggml_fp16_t','ggml_fp16_t'),old)
        self.assertIn('__avx512_repeat_f32cx16_load(__m128i x)',after)
    def test_preview_is_repeat_refusing_and_input_immutable(self):
        original=BEFORE;after=fixture_preview(original)
        self.assertEqual(original,BEFORE)
        with self.assertRaisesRegex(ValueError,'BEFORE_HASH'):fixture_preview(after)
    def test_corrupt_partial_or_wrong_base_excerpt_refuses(self):
        for bad in ('',BEFORE+'\n',BEFORE.replace('tmp[8]','tmp[16]',1),BEFORE.replace(*META['replacements'][0])):
            with self.subTest(size=len(bad)),self.assertRaisesRegex(ValueError,'BEFORE_HASH'):fixture_preview(bad)
    def test_changed_expected_output_hash_refuses(self):
        with patch.dict(META,excerpt_after_sha256='0'*64):
            with self.assertRaisesRegex(ValueError,'AFTER_HASH'):fixture_preview(BEFORE)
    def test_duplicate_or_absent_context_refuses(self):
        for old in ('missing_signature', 'ggml_fp16_t'):
            with patch.dict(META,replacements=[[old,'do_not_apply']]):
                with self.assertRaisesRegex(ValueError,'ONE_CONTEXT'):fixture_preview(BEFORE)
    def test_patch_provenance_and_exact_patch_bytes_are_review_only(self):
        data=(ROOT/'docs/proposals/038-repack-const-candidate.diff').read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),META['patch_sha256'])
        self.assertFalse(META['upstream_fix_verified']);self.assertIn('REVIEW_ONLY',META['status'])
        self.assertEqual(META['before_git_blob'],'af1cebad131d17118c26634faccb9a6e0c08a6f9')
        self.assertEqual(META['before_sha256'],'c69735f83caf854172cac78eed2cbc022ef81c077e5f6aca55a49d3404a02331')
        self.assertNotEqual(META['before_sha256'],META['after_sha256'])
    def test_repack_off_does_not_remove_translation_unit_or_helper_guard(self):
        cmake=(FIX/'pinned_cmake_excerpt.txt').read_text()
        self.assertIn('ggml-cpu/arch/x86/repack.cpp',cmake)
        self.assertIn('if (GGML_CPU_REPACK)',cmake)
        self.assertIn('target_compile_definitions(${GGML_CPU_NAME} PRIVATE GGML_USE_CPU_REPACK)',cmake)
        self.assertNotIn('GGML_USE_CPU_REPACK',BEFORE)
        self.assertEqual(EVIDENCE['GGML_USE_CPU_REPACK_occurrences_in_x86_translation_unit'],0)
    def test_all_active_macro_sites_include_related_helpers_not_only_first_error(self):
        counts={k:len(v) for k,v in EVIDENCE['active_macro_calls'].items()}
        self.assertEqual(counts,{'GGML_F32Cx8_LOAD':12,'GGML_F32Cx8_REPEAT_LOAD':2,
                                'GGML_F32Cx8_REARRANGE_LOAD':3,'GGML_F32Cx8x2_LOAD':10,'GGML_F32Cx16_REPEAT_LOAD':2})
        locations={v['line'] for sites in EVIDENCE['active_macro_calls'].values() for v in sites}
        self.assertTrue({583,1258,1429,1527,1776}<=locations)
    def test_no_official_fix_or_authentic_cpu_capability_claim_from_fixtures(self):
        self.assertFalse(EVIDENCE['official_history']['const_correctness_fix_commit_verified'])
        self.assertTrue(EVIDENCE['official_history']['latest_path_file_byte_identical_to_pin'])
        for key in ('host_f16c','guest_f16c','host_xcr0_xmm_ymm','guest_xcr0_xmm_ymm'):
            self.assertEqual(EVIDENCE['capability'][key],'UNVERIFIED')

class ProfileBindingTests(unittest.TestCase):
    def test_3b_reviewed_cpu_profile_preserves_source_pin(self):
        expected={'GGML_NATIVE':'OFF','GGML_F16C':'ON','GGML_AVX':'ON','GGML_AVX2':'ON','GGML_FMA':'ON',
                  'GGML_SSE42':'OFF','GGML_BMI2':'OFF','GGML_AVX512':'OFF','GGML_CPU_ALL_VARIANTS':'OFF'}
        for k,v in expected.items():self.assertEqual(r.FLAGS[k],v)
        self.assertNotIn('GGML_CPU_REPACK',r.FLAGS) # upstream default remains; no ineffective toggle
        self.assertEqual((r.COMMIT,r.TREE),(META['upstream_commit'],META['upstream_tree']))
    def test_no_const_cast_permissive_or_native_workaround_in_recipe(self):
        args=' '.join(b.commands()[0])
        for token in ('-fpermissive','const_cast','-march=native','-Wno','GGML_AVX512=ON','GGML_CPU_REPACK=OFF'):
            self.assertNotIn(token,args)
    def test_feature_profile_changes_are_rejected_by_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'build').mkdir();cache=root/'build/CMakeCache.txt'
            cache.write_text('\n'.join(k+':STRING='+v for k,v in r.FLAGS.items()));b.cache_check(root)
            for key,value in (('GGML_F16C','OFF'),('GGML_NATIVE','ON'),('GGML_AVX2','OFF'),('GGML_FMA','OFF')):
                cache.write_text('\n'.join(k+':STRING='+v for k,v in dict(r.FLAGS,**{key:value}).items()))
                with self.subTest(key=key),self.assertRaisesRegex(ValueError,'CACHE_FLAG_MISMATCH'):b.cache_check(root)
    def test_modified_recipe_or_repin_refuses_before_spawn(self):
        plan={'version':'controlled-build-037-v1','base':b.BASE,'commands':b.commands(),
              'source':{'commit':r.COMMIT,'tree':r.TREE}}
        for kind in ('F16C','REPACK','revision'):
            value=copy.deepcopy(plan)
            if kind=='revision':value['source']['commit']='f'*40
            else:value['commands'][0].append('-DGGML_F16C=ON' if kind=='F16C' else '-DGGML_CPU_REPACK=OFF')
            with self.subTest(kind=kind),patch.object(b.subprocess,'Popen',side_effect=AssertionError('NO PROCESS')):
                with self.assertRaisesRegex(ValueError,'PLAN_SCOPE'):b.revalidate(value)
    def test_source_hash_changes_invalidate_plan_and_approval_digest(self):
        before={'commit':r.COMMIT,'tree':r.TREE,'entries':[{'path':META['path'],'sha256':META['before_sha256']}]}
        after=copy.deepcopy(before);after['entries'][0]['sha256']=META['after_sha256']
        self.assertNotEqual(r.digest({'source':before,'commands':b.commands()}),r.digest({'source':after,'commands':b.commands()}))
    def test_production_has_no_derived_export_or_patch_admission_path(self):
        self.assertNotIn('source_overlay',b.CONFIG_FIELDS);self.assertNotIn('patch',b.CONFIG_FIELDS)
        self.assertIn('DIRTY_TRACKED_SOURCE',inspect.getsource(b.source_inventory))
        self.assertIn('EXPORTED_SOURCE_CHANGED',inspect.getsource(b.revalidate))
        with self.assertRaisesRegex(ValueError,'CONFIG_FIELDS'):b.prepare({'source_overlay':META})
    def test_original_limits_and_inference_order_gates_unchanged(self):
        expected={'available_ram_min_bytes':4*1024**3,'memory_max_bytes':3*1024**3,'swap_max_bytes':0,
                  'pids_max':64,'jobs':1,'nice':10,'cpu_quota_percent':100,'wall_seconds':7200,'cpu_seconds':5400}
        for k,v in expected.items():self.assertEqual(b.LIMITS[k],v)
        self.assertEqual((b.GATES['inference'],b.GATES['AEP_Gate_B'],b.GATES['buy_authorization']),('HOLD','HOLD','NONE'))
    def test_patched_export_is_rejected_by_actual_revalidation_hash_check(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as directory:
            parent=Path(directory).resolve();root=parent/'job';root.mkdir(mode=0o700)
            for name in ('source','build','stage','home','tmp','evidence'):(root/name).mkdir(mode=0o700)
            exported=root/'source/helpers.txt';exported.write_text(fixture_preview(BEFORE));exported.chmod(0o400)
            evidence=parent/'tools.json';evidence.write_text('{}');evidence.chmod(0o600)
            config={'source':str(parent/'original'),'health_file':str(parent/'health'),'protected_roots':[str(parent/'recorder')],
                    'toolchain_evidence':str(evidence)}
            plan={'version':'controlled-build-037-v1','base':b.BASE,'commands':b.commands(),'job':str(root),
                  'source':{'commit':r.COMMIT,'tree':r.TREE,'entries':[{'path':'helpers.txt','sha256':META['excerpt_before_sha256']}]},
                  'limits':b.LIMITS,'environment':b.ENVIRONMENT,'tools':{'synthetic':True},'config':config,
                  'host':{'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'uid':os.getuid()},
                  'toolchain_evidence_sha256':hashlib.sha256(b'{}').hexdigest(),'system_libraries':{},'cpu_compatibility':{'synthetic':True}}
            with patch.object(b,'tools_inventory',return_value={'synthetic':True}),patch.object(b,'validate_system'),\
                 patch.object(b,'budget_check'),patch.object(b,'health'),patch.object(r,'compatibility',return_value={'synthetic':True}):
                with self.assertRaisesRegex(ValueError,'EXPORTED_SOURCE_CHANGED'):b.revalidate(plan)

if __name__=='__main__':unittest.main()
