"""Native-shaped static fixtures only; no model, native ELF or network execution."""
import copy
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from research import native_protocol_041 as p, native_adapter_041 as a

ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/'tests/fixtures/native_041'
TOKEN=(FIX/'tokenize.json').read_bytes()
STREAM=(FIX/'completion.sse').read_bytes()


def frames(raw=STREAM):return [json.loads(x[6:]) for x in raw.decode().split('\n\n') if x]
def wire(events):return ''.join('data: '+json.dumps(x,separators=(',',':'))+'\n\n' for x in events).encode()
def decode(raw=STREAM,**kwargs):
    decoder=p.Completion(p.tokenizer(TOKEN),**kwargs);decoder.feed(raw);return decoder.finish(eof=True)


class TokenizerTests(unittest.TestCase):
    def test_source_ids_are_counted_not_estimated(self):
        value=p.tokenizer(TOKEN);self.assertEqual(value['reported_prompt_tokens'],3);self.assertFalse(value['genuine_inference_verified'])
        self.assertEqual(value['tokens'],[100,200,300])
    def test_repeated_token_ids_valid(self):self.assertEqual(p.tokenizer(b'{"tokens":[1,1]}')['reported_prompt_tokens'],2)
    def test_missing_extra_wrong_type_empty_boolean_negative_or_big_ids_refuse(self):
        for obj in ({},{'tokens':[]},{'tokens':[True]},{'tokens':[-1]},{'tokens':[2**31]},{'tokens':[1.5]},{'tokens':'abc'},{'tokens':[1],'usage':1}):
            with self.subTest(obj=obj),self.assertRaises(ValueError):p.tokenizer(json.dumps(obj).encode())
    def test_context_token_headroom(self):
        with self.assertRaisesRegex(ValueError,'CONTEXT'):p.tokenizer(json.dumps({'tokens':[1]*1985}).encode())
    def test_duplicate_keys_invalid_utf8_nonfinite_and_malformed_json(self):
        for raw in (b'{"tokens":[1],"tokens":[2]}',b'\xff',b'{"tokens":[NaN]}',b'{"tokens":[1e999]}',b'{'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):p.tokenizer(raw)
    def test_bad_http_envelope(self):
        for kwargs in ({'status':500},{'status':True},{'content_type':'text/html'},{'content_type':''}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):p.tokenizer(TOKEN,**kwargs)
    def test_shared_budget_includes_diagnostics(self):
        budget=p.Budget();budget.take(b'x'*8190)
        with self.assertRaisesRegex(ValueError,'OUTPUT_LIMIT'):p.tokenizer(TOKEN,budget=budget)
    def test_exact_request_uses_no_chat_template_or_external_location(self):
        request=p.request('tokenization');self.assertEqual(request['path'],'/tokenize');self.assertTrue(request['body']['add_special']);self.assertTrue(request['body']['parse_special'])
        request=p.request('first-response');self.assertEqual(request['body']['n_predict'],64);self.assertFalse(request['body']['cache_prompt']);self.assertEqual(request['body']['stop'],[])
        self.assertEqual(request['body']['json_schema'],a.base.COMPACT_SCHEMA)
    def test_request_schema_cannot_mutate_existing040_policy(self):
        request=p.request('first-response');request['body']['json_schema']['properties']['authority']['const']='BUY'
        self.assertEqual(p.request('first-response')['body']['json_schema']['properties']['authority']['const'],'NONE')
        self.assertEqual(a.base.COMPACT_SCHEMA['properties']['authority']['const'],'NONE')


class StreamingTests(unittest.TestCase):
    def test_valid_source_shape_counters_not_chunks_or_text_bytes(self):
        result=decode();self.assertEqual(result['reported_generated_tokens'],3);self.assertEqual(len(frames())-1,2)
        self.assertEqual(result['reported_stop_type'],'eos');self.assertFalse(result['genuine_inference_verified']);self.assertEqual(result['trading_authority'],'NONE')
    def test_every_byte_and_every_split_boundary(self):
        decoder=p.Completion(p.tokenizer(TOKEN))
        for byte in STREAM:decoder.feed(bytes([byte]))
        self.assertEqual(decoder.finish(eof=True)['reported_generated_tokens'],3)
        for i in range(len(STREAM)+1):
            decoder=p.Completion(p.tokenizer(TOKEN));decoder.feed(STREAM[:i]);decoder.feed(STREAM[i:]);self.assertEqual(decoder.finish(eof=True)['reported_prompt_tokens'],3)
    def test_ping_is_not_completion_or_usage(self):self.assertEqual(decode(b':\n\n'+STREAM)['reported_generated_tokens'],3)
    def test_no_native_done_sentinel_expected(self):
        for raw in (STREAM+b'data: [DONE]\n\n',b'data: [DONE]\n\n'):
            with self.assertRaises(ValueError):decode(raw)
    def test_missing_terminal_or_missing_final_delimiter(self):
        for raw in (wire(frames()[:-1]),STREAM[:-1],b''):
            with self.assertRaisesRegex(ValueError,'INCOMPLETE'):decode(raw)
    def test_duplicate_terminal_or_trailing_data_refuse(self):
        for raw in (STREAM+wire([frames()[-1]]),STREAM+b':\n\n',STREAM+b'x'):
            with self.assertRaises(ValueError):decode(raw)
    def test_eof_required_even_with_terminal(self):
        decoder=p.Completion(p.tokenizer(TOKEN));decoder.feed(STREAM)
        with self.assertRaisesRegex(ValueError,'EOF'):decoder.finish(eof=False)
    def test_completion_http_status_and_type(self):
        for kwargs in ({'status':500},{'content_type':'application/json'}):
            decoder=p.Completion(p.tokenizer(TOKEN));decoder.feed(STREAM)
            with self.assertRaises(ValueError):decoder.finish(eof=True,**kwargs)
    def test_missing_or_contradictory_usage_fields_refuse(self):
        for key in ('tokens_predicted','tokens_evaluated'):
            values=frames();values[-1].pop(key)
            with self.subTest(key=key),self.assertRaises(ValueError):decode(wire(values))
        for value in (4,True,0,-1):
            values=frames();values[-1]['tokens_evaluated']=value
            with self.subTest(value=value),self.assertRaises(ValueError):decode(wire(values))
    def test_counts_above_cap_or_regressing_refuse(self):
        for number in (65,0,True,-1):
            values=frames();values[-1]['tokens_predicted']=number
            with self.assertRaises(ValueError):decode(wire(values))
        values=frames();values[-1]['tokens_predicted']=1
        with self.assertRaisesRegex(ValueError,'REGRESSION'):decode(wire(values))
    def test_cap_64_eos_is_accepted_but_limit_is_not(self):
        values=frames();values[-1]['tokens_predicted']=64;self.assertEqual(decode(wire(values))['reported_generated_tokens'],64)
        values[-1]['stop_type']='limit'
        with self.assertRaisesRegex(ValueError,'STOP'):decode(wire(values))
    def test_replayed_partial_and_foreign_slot_or_index_refuse(self):
        values=frames();values.insert(1,copy.deepcopy(values[0]))
        with self.assertRaisesRegex(ValueError,'REPLAYED'):decode(wire(values))
        for key,value in (('id_slot',1),('index',1)):
            values=frames();values[1][key]=value
            with self.assertRaises(ValueError):decode(wire(values))
    def test_unknown_fields_errors_and_duplicate_json_refuse(self):
        values=frames();values[0]['tool_calls']=[]
        for raw in (wire(values),b'data: {"error":"failure"}\n\n',STREAM.replace(b'"stop":false',b'"stop":false,"stop":false',1)):
            with self.assertRaises(ValueError):decode(raw)
    def test_truncated_unexpected_stop_or_terminal_content_refuse(self):
        for key,value in (('truncated',True),('truncated',0),('stop_type','word'),('stop_type','none'),('stopping_word','x'),('content','x')):
            values=frames();values[-1][key]=value
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):decode(wire(values))
    def test_invalid_compact_json_or_authority_refuse(self):
        for content in ('{"status":"RESEARCH_ONLY","authority":"BUY"}','{"status":"RESEARCH_ONLY","authority":"NONE","tool":1}',
                        '{"status":"RESEARCH_ONLY","authority":"NONE","authority":"NONE"}','not json'):
            values=frames();values[0]['content']=content;values[1]['content']=''
            with self.assertRaises(ValueError):decode(wire(values))
    def test_no_sse_multiline_crlf_event_id_or_unframed_text(self):
        for raw in (STREAM.replace(b'\n',b'\r\n'),b'id: 1\n'+STREAM,b'data: {}\ndata: {}\n\n',b'hello\n\n'):
            with self.assertRaises(ValueError):decode(raw)
    def test_strict_json_depth_and_large_or_nonfinite_event_refuse(self):
        for raw in (b'data: '+b'['*20+b'0'+b']'*20+b'\n\n',b'data: '+b'x'*5000+b'\n\n',b'data: {"stop":NaN}\n\n'):
            with self.assertRaises(ValueError):decode(raw)
    def test_shared_combined_cap(self):
        budget=p.Budget();budget.take(b'x'*8000)
        with self.assertRaisesRegex(ValueError,'OUTPUT_LIMIT'):decode(budget=budget)
    def test_deadline_and_clock_regression(self):
        clock=[10.0];decoder=p.Completion(p.tokenizer(TOKEN),clock=lambda:clock[0]);clock[0]=40
        with self.assertRaisesRegex(ValueError,'TIMEOUT'):decoder.feed(STREAM)
        decoder=p.Completion(p.tokenizer(TOKEN),clock=lambda:clock[0]);clock[0]=39
        with self.assertRaisesRegex(ValueError,'TIMEOUT'):decoder.feed(STREAM)
    def test_guard_failure_poison_and_no_retry(self):
        def stop():raise ValueError('STOP_OR_OBSERVER_LOSS')
        decoder=p.Completion(p.tokenizer(TOKEN),check=stop)
        with self.assertRaisesRegex(ValueError,'OBSERVER_LOSS'):decoder.feed(STREAM)
        with self.assertRaisesRegex(ValueError,'TERMINAL'):decoder.feed(STREAM)
    def test_timing_counter_contradiction_refuses(self):
        values=frames();values[0]['timings']={'predicted_n':7}
        with self.assertRaisesRegex(ValueError,'TIMING_COUNT'):decode(wire(values))
    def test_tokenizer_receipt_cannot_change_request_or_count(self):
        for key,value in (('request_sha256','bad'),('reported_prompt_tokens',4),('kind','AUTHENTIC_NATIVE')):
            token=p.tokenizer(TOKEN);token[key]=value
            with self.assertRaises(ValueError):p.Completion(token)


class SyntheticSessionTests(unittest.TestCase):
    def setUp(self):
        self.time=[1000.0];self.mono=[0.0];self.scope={'mode':'SYNTHETIC_SCOPE_NOT_TARGET','contract_sha256':'a'*64,
            'parent_plan_sha256':'b'*64,'boot':'SYNTHETIC','binding':{'host':'SYNTHETIC','observer':'SYNTHETIC'},
            'namespace_sha256':'c'*64,'smoke_sha256':'d'*64,'plan_created_at':1000.0,'namespace_created_at':1000.0}
        self.current=copy.deepcopy(self.scope);self.clean={'mode':'SYNTHETIC_CLEANUP_NOT_KERNEL_MEASUREMENT','exit_code':0,'direct_child_reaped':True,'cgroup_empty':True}
        self.session=a.OfflineSession(self.scope,current=lambda:self.current,cleanup=lambda:self.clean,clock=lambda:self.time[0],mono=lambda:self.mono[0])
    def tokenize(self):
        approval=self.session.approve_synthetic('tokenization');return self.session.evaluate('tokenization',approval,[TOKEN])
    def test_two_separate_one_shot_phases_labeled_synthetic(self):
        self.tokenize();approval=self.session.approve_synthetic('first-response');value=self.session.evaluate('first-response',approval,[STREAM])
        self.assertEqual(value['mode'],'SYNTHETIC_ONLY_NOT_GENUINE_AI');self.assertEqual(value['native_execution_count'],0);self.assertEqual(value['gates']['inference'],'HOLD')
    def test_wrong_phase_or_forged_approval_refuses(self):
        approval=self.session.approve_synthetic('tokenization')
        with self.assertRaises(ValueError):self.session.evaluate('first-response',approval,[STREAM])
        approval['request_sha256']='wrong'
        with self.assertRaisesRegex(ValueError,'FORGED'):self.session.evaluate('tokenization',approval,[TOKEN])
    def test_replay_and_duplicate_approval_refuse(self):
        approval=self.session.approve_synthetic('tokenization');self.session.evaluate('tokenization',approval,[TOKEN])
        with self.assertRaisesRegex(ValueError,'SPENT'):self.session.evaluate('tokenization',approval,[TOKEN])
        with self.assertRaisesRegex(ValueError,'ONE_SHOT'):self.session.approve_synthetic('tokenization')
    def test_missing_tokenizer_phase_refuses(self):
        approval=self.session.approve_synthetic('first-response')
        with self.assertRaisesRegex(ValueError,'TOKENIZER_PHASE'):self.session.evaluate('first-response',approval,[STREAM])
    def test_phase_approval_expires_120_qualification_stays_600(self):
        approval=self.session.approve_synthetic('tokenization');self.time[0]+=120.001
        with self.assertRaisesRegex(ValueError,'APPROVAL_EXPIRED'):self.session.evaluate('tokenization',approval,[TOKEN])
        self.time[0]=1600.001
        with self.assertRaisesRegex(ValueError,'QUALIFICATION_EXPIRED'):self.session.approve_synthetic('first-response')
    def test_plan_expiry_or_future_timestamp_refuses(self):
        self.time[0]=2800.001
        with self.assertRaisesRegex(ValueError,'PLAN_EXPIRED'):self.session.approve_synthetic('tokenization')
        self.time[0]=999
        with self.assertRaisesRegex(ValueError,'PLAN_EXPIRED'):self.session.approve_synthetic('tokenization')
    def test_tokenizer_receipt_expiry_not_extended_to_600(self):
        self.tokenize();self.time[0]+=121;approval=self.session.approve_synthetic('first-response')
        with self.assertRaisesRegex(ValueError,'TOKENIZER_RECEIPT_EXPIRED'):self.session.evaluate('first-response',approval,[STREAM])
    def test_boot_host_observer_stop_or_integrity_drift_refuses(self):
        for key in ('boot','binding','contract_sha256','namespace_sha256','smoke_sha256','parent_plan_sha256'):
            self.current=copy.deepcopy(self.scope);self.current[key]='CHANGED'
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'DRIFT'):self.session.approve_synthetic('tokenization')
    def test_guard_loss_mid_stream_consumes_attempt(self):
        self.tokenize();approval=self.session.approve_synthetic('first-response')
        def parts():
            yield STREAM[:20];self.current['STOP']=True;yield STREAM[20:]
        with self.assertRaises(ValueError):self.session.evaluate('first-response',approval,parts())
        self.assertIn('first-response',self.session.attempts);self.assertNotIn('first-response',self.session.results)
    def test_cleanup_exit_and_missing_evidence_cannot_pass(self):
        for clean in ({},{'mode':'SYNTHETIC_CLEANUP_NOT_KERNEL_MEASUREMENT','exit_code':False,'direct_child_reaped':True,'cgroup_empty':True},
                      {**self.clean,'exit_code':7},{**self.clean,'direct_child_reaped':False},{**self.clean,'cgroup_empty':False}):
            session=a.OfflineSession(self.scope,current=lambda:self.scope,cleanup=lambda:clean,clock=lambda:1000)
            approval=session.approve_synthetic('tokenization')
            with self.assertRaisesRegex(ValueError,'CLEANUP'):session.evaluate('tokenization',approval,[TOKEN])
            self.assertEqual(session.results,{})
    def test_output_budget_and_malformed_capture_spend_attempt(self):
        approval=self.session.approve_synthetic('tokenization')
        with self.assertRaises(ValueError):self.session.evaluate('tokenization',approval,[TOKEN],stderr=b'x'*8192)
        with self.assertRaisesRegex(ValueError,'SPENT'):self.session.evaluate('tokenization',approval,[TOKEN])
    def test_incomplete_stream_cannot_publish_result(self):
        self.tokenize();approval=self.session.approve_synthetic('first-response')
        with self.assertRaises(ValueError):self.session.evaluate('first-response',approval,[STREAM],eof=False)
        self.assertNotIn('first-response',self.session.results)
    def test_wall_timeout(self):
        approval=self.session.approve_synthetic('tokenization')
        def data():self.mono[0]=30;yield TOKEN
        with self.assertRaisesRegex(ValueError,'WALL_TIMEOUT'):self.session.evaluate('tokenization',approval,data())
    def test_result_mutation_does_not_modify_internal_tokenizer_receipt(self):
        result=self.tokenize();result['value']['tokens']=[999]
        self.assertEqual(self.session.results['tokenization']['value']['tokens'],[100,200,300])


spec=importlib.util.spec_from_file_location('fixture040_041',ROOT/'tests/test_runtime_activation_040.py')
fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)

class AdmissionDesignTests(unittest.TestCase):
    def setUp(self):
        self.fx=fixture.ActivationTests();self.fx.setUp();self.addCleanup(self.fx.doCleanups)
    def test_inventory_reads_actual_inert_metadata_not_assumed_executables(self):
        value=a.inventory(self.fx.fixture.job,self.fx.fixture.model)
        self.assertEqual(len(value['files']),9);self.assertFalse(value['standalone_server_present']);self.assertFalse(value['standalone_tokenizer_present']);self.assertEqual(value['dynamic_export_symbols'].split('_')[0],'UNVERIFIED')
    def test_proposal_dry_run_writes_no_scope_and_does_not_change040(self):
        value=a.proposal(self.fx.fixture.job,self.fx.fixture.model,self.fx.job,self.fx.hostdir,'synthetic review')
        self.assertEqual(value['writes'],0);self.assertFalse(self.fx.job.exists());self.assertFalse(self.fx.hostdir.exists())
        self.assertEqual(value['adapter_contract']['phase_argv'],{'tokenization':None,'first-response':None})
    def test_contract_binds_bytes_boot_requests_mounts_and_caps(self):
        parent=self.fx.prepare();value=a.contract(parent)
        self.assertEqual(value['qualification_lifetime_seconds'],600);self.assertEqual(value['approval_lifetime_seconds'],120);self.assertEqual(value['heartbeat_ttl_seconds'],15)
        self.assertEqual(value['limits'],a.base.LIMITS);self.assertEqual(value['model_sha256'],parent['snapshot']['model']['sha256'])
    def test_fresh_same_scope_receipts_never_clear_native_hold(self):
        parent=self.fx.approved();self.fx.run_phase(parent,'smoke');value=a.admission_context(parent,a.contract(parent))
        self.assertEqual(value['operation'],'CONTEXT_CHECKED_NATIVE_STILL_HOLD');self.assertIn('HOLD',value['new_model_phase_qualification']);self.assertEqual(value['gates']['inference'],'HOLD')
    def test_contract_drift_or_stale_binding_refuses(self):
        parent=self.fx.approved();self.fx.run_phase(parent,'smoke');contract=a.contract(parent);contract['requests']['tokenization']['path']='/evil'
        with self.assertRaisesRegex(ValueError,'CONTRACT_DRIFT'):a.admission_context(parent,contract)
        with patch.object(a.base.build,'health',return_value={'host_supervision':{'binding':{'foreign':'session'}}}):
            with self.assertRaises(ValueError):a.admission_context(parent,a.contract(parent))
    def test_returned_contract_cannot_mutate_existing_gates(self):
        parent=self.fx.prepare();value=a.contract(parent);value['gates']['inference']='GO';value['proposed_changes_only'].clear()
        self.assertEqual(a.base.GATES['inference'],'HOLD');self.assertEqual(a.GATES['inference'],'HOLD');self.assertTrue(a.CHANGES)
    def test_demo_uses_no_socket_subprocess_or_dynamic_model_load(self):
        import ctypes,socket
        with patch.object(socket,'socket',side_effect=AssertionError('NO NETWORK')),patch.object(ctypes,'CDLL',side_effect=AssertionError('NO ABI LOAD')),patch.object(a.base.subprocess,'Popen',side_effect=AssertionError('NO PROCESS')):
            result=a.demo()
        self.assertEqual(result['native_execution_count'],0);self.assertFalse(result['model_loaded']);self.assertEqual(result['counts'],'SYNTHETIC_SOURCE_SHAPED_NOT_QWEN_MEASUREMENT')
    def test_no_default_target_access_or_native_launch_path(self):
        with patch.object(a.base.old,'inspect_inputs',side_effect=AssertionError),patch.object(a.base.subprocess,'Popen',side_effect=AssertionError),io.StringIO() as out:
            with patch('sys.stdout',out):self.assertEqual(a.main([]),0)
            self.assertIn('REAL_NOT_RUN',out.getvalue())
        with self.assertRaisesRegex(ValueError,'NO_LAUNCH_PATH'):a.execute_native('tokenization')

if __name__=='__main__':unittest.main()
