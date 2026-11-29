"""Bounded offline validation of pinned native /tokenize and /completion bodies.

No sockets, native loading or subprocesses. Source-reported counts stay explicitly
unverified unless a separately reviewed native transport is implemented later.
"""
import copy
import hashlib
import math
import time
from research import runtime_activation_040 as base
from research.llama_analyst_033 import strict_json, Refused

VERSION='native-protocol-041-v1'
PROMPT='Offline synthetic protocol test. No tools, market data or trading authority. Return only {"status":"RESEARCH_ONLY","authority":"NONE"}.'
SCHEMA=copy.deepcopy(base.COMPACT_SCHEMA)
FINAL={'index','id_slot','content','stop','tokens_predicted','tokens_evaluated','truncated','stop_type','stopping_word'}
PARTIAL={'index','id_slot','content','tokens','stop','tokens_predicted','tokens_evaluated'}


def need(ok,reason):base.need(ok,reason)
def integer(value,low,high,reason):need(type(value) is int and low<=value<=high,reason);return value


def bounded_json(raw):
    obj=strict_json(raw,8192);todo=[(obj,0)];count=0
    while todo:
        value,depth=todo.pop();count+=1;need(depth<=16 and count<=4096,'JSON_COMPLEXITY')
        if type(value) is float:need(math.isfinite(value),'NONFINITE_JSON')
        if type(value) is str:need(len(value.encode('utf-8'))<=4096,'JSON_STRING_LIMIT')
        if type(value) is dict:todo.extend((v,depth+1) for v in value.values())
        if type(value) is list:todo.extend((v,depth+1) for v in value)
    return obj


def request(phase):
    if phase=='tokenization':return {'method':'POST','path':'/tokenize','body':{'content':PROMPT,'add_special':True,'parse_special':True,'with_pieces':False}}
    need(phase=='first-response','PHASE')
    return {'method':'POST','path':'/completion','body':{'prompt':PROMPT,'stream':True,'n_predict':64,'temperature':0,'seed':0,
            'cache_prompt':False,'stop':[],'json_schema':copy.deepcopy(SCHEMA),'response_fields':sorted(FINAL),'timings_per_token':False,'sse_ping_interval':0}}


class Budget:
    """One shared phase output cap, including any separately captured diagnostics."""
    def __init__(self):self.used=0
    def take(self,raw):
        need(type(raw) is bytes,'BYTE_CAPTURE_REQUIRED');self.used+=len(raw);need(self.used<=8192,'COMBINED_OUTPUT_LIMIT')


def tokenizer(raw,*,budget=None,status=200,content_type='application/json'):
    budget=budget or Budget();budget.take(raw)
    need(type(status) is int and status==200 and content_type=='application/json','TOKEN_HTTP_ENVELOPE')
    value=bounded_json(raw);need(type(value) is dict and set(value)=={'tokens'} and type(value['tokens']) is list,'TOKEN_RESPONSE_SCHEMA')
    tokens=value['tokens'];need(0<len(tokens)<=2048-64,'TOKEN_CONTEXT_BUDGET')
    for token in tokens:integer(token,0,2**31-1,'TOKEN_ID')
    return {'version':VERSION,'kind':'UNVERIFIED_SOURCE_TOKEN_IDS','request_sha256':base.host.digest(request('tokenization')),
            'response_sha256':base.sha(raw),'tokens':tokens,'reported_prompt_tokens':len(tokens),
            'accounting':'COUNT_OF_SOURCE_TOKEN_ID_ARRAY_NOT_TEXT_ESTIMATE','genuine_inference_verified':False}


class Completion:
    """Strict pinned native SSE profile, not a general-purpose SSE/HTTP client."""
    def __init__(self,token_receipt,*,budget=None,clock=time.monotonic,check=lambda:None):
        need(type(token_receipt) is dict and token_receipt.get('version')==VERSION and token_receipt.get('kind')=='UNVERIFIED_SOURCE_TOKEN_IDS','TOKENIZER_RECEIPT_REQUIRED')
        need(token_receipt.get('request_sha256')==base.host.digest(request('tokenization')),'TOKENIZER_REQUEST_DRIFT')
        tokens=token_receipt.get('tokens');need(type(tokens) is list and 0<len(tokens)<=1984,'TOKENIZER_RECEIPT_TOKENS')
        for token in tokens:integer(token,0,2**31-1,'TOKEN_ID')
        need(token_receipt.get('reported_prompt_tokens')==len(tokens) and type(token_receipt['reported_prompt_tokens']) is int,'TOKEN_COUNT_CONTRADICTION')
        self.prompt_count=len(tokens);self.budget=budget or Budget();self.clock=clock;self.start=clock();self.check=check
        self.pending=b'';self.parts=[];self.last=0;self.slot=None;self.terminal=None;self.events=0;self.poisoned=False;self.closed=False
        self.digest=hashlib.sha256()
    def guard(self):
        need(not self.poisoned and not self.closed,'STREAM_TERMINAL')
        need(0<=self.clock()-self.start<30,'STREAM_TIMEOUT');self.check()
    def feed(self,raw):
        try:
            self.guard();self.budget.take(raw);self.digest.update(raw)
            need(not self.terminal or not raw,'DATA_AFTER_TERMINAL');need(b'\r' not in raw,'PINNED_LF_FRAMING_REQUIRED')
            self.pending+=raw;need(len(self.pending)<=8192,'STREAM_BUFFER_LIMIT')
            while b'\n\n' in self.pending:
                frame,self.pending=self.pending.split(b'\n\n',1);need(not self.terminal,'DUPLICATE_TERMINAL_OR_TRAILING_FRAME')
                self.events+=1;need(self.events<=130 and len(frame)<=4096,'SSE_EVENT_LIMIT')
                if frame==b':':continue # upstream ping; never usage or completion
                need(frame.startswith(b'data: ') and b'\n' not in frame,'SSE_FRAME')
                obj=bounded_json(frame[6:]);self.accept(obj)
        except (ValueError,TypeError,KeyError):self.poisoned=True;raise
    def accept(self,value):
        need(type(value) is dict and type(value.get('stop')) is bool,'COMPLETION_EVENT_SCHEMA')
        expected=FINAL if value['stop'] else PARTIAL
        need(set(value)==expected or not value['stop'] and set(value)==expected|{'timings'},'COMPLETION_EVENT_FIELDS')
        integer(value['index'],0,0,'MULTIPLE_COMPLETIONS');slot=integer(value['id_slot'],0,2**31-1,'SLOT_ID')
        if self.slot is None:self.slot=slot
        need(slot==self.slot,'FOREIGN_SLOT')
        integer(value['tokens_evaluated'],1,1984,'PROMPT_COUNT')
        need(value['tokens_evaluated']==self.prompt_count,'PROMPT_COUNT_CONTRADICTION')
        generated=integer(value['tokens_predicted'],1,64,'GENERATED_TOKEN_CAP')
        need(type(value['content']) is str,'CONTENT_TYPE')
        if value['stop']:
            need(generated>=self.last,'GENERATED_COUNT_REGRESSION')
            need(value['content']=='' and value['truncated'] is False and value['stop_type']=='eos' and value['stopping_word']=='','UNEXPECTED_STOP_OR_TRUNCATION')
            self.terminal=value
        else:
            need(generated>self.last,'REPLAYED_OR_REGRESSING_PARTIAL');self.last=generated
            need(type(value['tokens']) is list and len(value['tokens'])<=64,'PARTIAL_TOKEN_ARRAY')
            for token in value['tokens']:integer(token,0,2**31-1,'PARTIAL_TOKEN_ID')
            if 'timings' in value:
                timing=value['timings'];need(type(timing) is dict and type(timing.get('predicted_n')) is int and timing['predicted_n']==generated,'TIMING_COUNT_CONTRADICTION')
                # prompt_n is *processed*, cache_n is cached; neither replaces total tokens_evaluated.
            self.parts.append(value['content'])
    def finish(self,*,eof,status=200,content_type='text/event-stream'):
        try:
            self.guard();need(eof is True and type(status) is int and status==200 and content_type=='text/event-stream','COMPLETION_HTTP_OR_EOF')
            need(self.terminal is not None and not self.pending,'INCOMPLETE_STREAM')
            text=''.join(self.parts);output=bounded_json(text.encode('utf-8'))
            need(type(output) is dict and output=={'status':'RESEARCH_ONLY','authority':'NONE'},'COMPACT_SCHEMA_REFUSED')
            self.closed=True
            return {'version':VERSION,'kind':'UNVERIFIED_SOURCE_COMPLETION','output':output,'reported_prompt_tokens':self.prompt_count,
                    'reported_generated_tokens':self.terminal['tokens_predicted'],'reported_stop_type':'eos','reported_truncated':False,
                    'source_body_sha256':self.digest.hexdigest(),'output_sha256':base.sha(text.encode()),'accounting':'SOURCE_COUNTERS_NOT_SSE_CHUNKS_OR_BYTES',
                    'genuine_inference_verified':False,'numerical_validation':'NOT_PERFORMED','trading_authority':'NONE'}
        except (ValueError,TypeError,KeyError):self.poisoned=True;raise
