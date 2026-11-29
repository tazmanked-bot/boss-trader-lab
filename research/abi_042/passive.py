"""Standalone passive target inventory. Run with system Python -I -S -B.

Does NOT import ctypes/_ctypes, use CDLL/dlopen, spawn readelf, or load libllama.
ELF/export inspection is file parsing only. Candidate pins are not a qualified
Python import/loader closure. Optional output is a NEW private evidence file.
"""
import argparse
import hashlib
import importlib.machinery
import json
import os
from pathlib import Path
import stat
import struct
import sys

CAP=64*1024**2
class Refused(ValueError):pass
def need(ok,reason):
    if not ok:raise Refused(reason)
def file_data(path):
    path=Path(path).resolve(strict=True)
    need(path.is_relative_to('/usr') or path.is_relative_to('/workspace') or path.is_relative_to('/home') or path.is_relative_to('/tmp'),'PASSIVE_PATH')
    for part in [path,*path.parents]:
        s=part.stat();need(not s.st_mode&0o022 and s.st_uid in (os.stat('/').st_uid,os.getuid()),'PASSIVE_UNSAFE_PATH')
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as stream:
        before=os.fstat(stream.fileno());need(stat.S_ISREG(before.st_mode) and 0<before.st_size<=CAP,'PASSIVE_FILE_BOUND');data=stream.read(CAP+1);after=os.fstat(stream.fileno())
    ident=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    need(ident(before)==ident(after)==ident(path.stat()) and len(data)==before.st_size,'PASSIVE_FILE_CHANGED')
    return data,{'path':str(path),'sha256':hashlib.sha256(data).hexdigest(),'size':len(data)}

def elf(data,required):
    n=len(data)
    def bounds(offset,length):need(type(offset) is int and 0<=offset<=n and 0<=length<=n-offset,'ELF_FILE_BOUND')
    def unpack(fmt,offset):bounds(offset,struct.calcsize(fmt));return struct.unpack_from(fmt,data,offset)
    need(data[:7]==b'\x7fELF\x02\x01\x01','ELF64_LE_REQUIRED')
    h=unpack('<HHIQQQIHHHHHH',16);need(h[0] in (2,3) and h[1]==62 and h[7]==64 and h[8]==56 and 0<h[9]<=256 and h[10]==64 and 0<h[11]<=4096,'ELF_AMD64_HEADERS')
    bounds(h[4],h[8]*h[9]);bounds(h[5],h[10]*h[11]);loads=[];dynamic=[]
    for i in range(h[9]):
        kind,flags,off,addr,physical,fs,ms,align=unpack('<IIQQQQQQ',h[4]+i*56);bounds(off,fs)
        need(fs<=ms and addr+ms<2**64 and (align in (0,1) or align&(align-1)==0),'ELF_SEGMENT')
        if kind==1:loads.append((addr,off,fs))
        if kind==2:
            need(fs<=65536 and fs%16==0,'ELF_DYNAMIC_BOUND')
            for j in range(0,fs,16):
                tag,value=unpack('<qQ',off+j)
                if tag==0:break
                dynamic.append((tag,value))
            else:raise Refused('ELF_DYNAMIC_TERMINATOR')
    def mapped(addr,size):
        candidates=[off+addr-va for va,off,fs in loads if va<=addr and size<=fs-(addr-va)]
        need(len(candidates)==1,'ELF_AMBIGUOUS_MAPPING');bounds(candidates[0],size);return candidates[0]
    needed=[];exports=set();dt={}
    for tag,value in dynamic:
        if tag in (5,10):need(tag not in dt,'ELF_DUPLICATE_STRTAB');dt[tag]=value
    def string(table,index):
        need(0<=index<len(table),'ELF_STRING_INDEX');end=table.find(b'\0',index);need(end!=-1,'ELF_STRING_TERMINATOR');return table[index:end].decode('utf-8')
    if dynamic:
        need(5 in dt and 10 in dt and 0<dt[10]<=1024**2,'ELF_STRTAB_BOUND');off=mapped(dt[5],dt[10]);table=data[off:off+dt[10]]
        needed=[string(table,value) for tag,value in dynamic if tag==1]
        need(all(name and '/' not in name and name not in ('.','..') for name in needed),'ELF_NEEDED_NAME')
    sections=[unpack('<IIQQQQIIQQ',h[5]+i*64) for i in range(h[11])]
    for s in sections:
        if s[1]!=8:bounds(s[4],s[5])
        if s[1]!=11:continue
        need(s[9]==24 and s[5]%24==0 and s[5]//24<=65536 and s[6]<len(sections),'ELF_DYNSYM_BOUND')
        strings=sections[s[6]];need(strings[1]==3 and 0<strings[5]<=1024**2,'ELF_DYNSYM_STRINGS');bounds(strings[4],strings[5]);table=data[strings[4]:strings[4]+strings[5]]
        for off in range(s[4],s[4]+s[5],24):
            name,info,other,index,value,size=unpack('<IBBHQQ',off)
            if info>>4==1 and info&15==2 and index!=0 and other&3==0:
                need(index<len(sections),'ELF_SYMBOL_SECTION');text=string(table,name)
                if text in required:exports.add(text)
    return {'needed':needed,'required_defined_global_functions':sorted(exports),'machine':'ELF64_AMD64','inspection':'PASSIVE_FILE_ONLY'}

def discover(name):
    spec=importlib.machinery.PathFinder.find_spec(name)
    return str(Path(spec.origin).resolve()) if spec and spec.origin and Path(spec.origin).is_file() else None

def inventory(stage=None):
    need('ctypes' not in sys.modules and '_ctypes' not in sys.modules,'CTYPES_ALREADY_IMPORTED_PASSIVE_REFUSED')
    definition=json.loads(Path(__file__).with_name('source-abi.json').read_text())
    need(definition['source_commit']=='0978a6e9022fb9bd6874b86154ee304e81929b9f' and definition['profile']['target_measured'] is False,'PINNED_ABI_MANIFEST')
    required=set(definition['signatures']);records={};queue=[];candidates={};loader_edges=[]
    def add(path):
        data,pin=file_data(path)
        if pin['path'] in records:return
        record=dict(pin)
        if data.startswith(b'\x7fELF'):
            record['elf']=elf(data,required)
            for needed in record['elf']['needed']:
                paths=[Path(d)/needed for d in ('/usr/lib/x86_64-linux-gnu','/lib/x86_64-linux-gnu')]
                found={str(p.resolve()) for p in paths if p.is_file()}
                need(len(found)==1,'DEPENDENCY_MISSING_OR_AMBIGUOUS:'+needed);queue.extend(found)
                loader_edges.append({'needed':needed,'resolved':next(iter(found)),'aliases':[{'path':str(p),'raw_target':os.readlink(p) if p.is_symlink() else None} for p in paths if p.is_file()]})
        records[pin['path']]=record
    queue.append(str(Path(sys.executable).resolve()))
    for name in ('ctypes','_ctypes','_struct','_json','_hashlib','encodings','math'):
        if name in sys.builtin_module_names:candidates[name]='BUILTIN_IN_PINNED_INTERPRETER';continue
        path=discover(name);candidates[name]=path
        if path:
            queue.append(path)
            if name in ('ctypes','encodings'):
                files=list(Path(path).parent.glob('*.py'));need(len(files)<=256,'STDLIB_CANDIDATE_BOUND');queue.extend(str(p) for p in files)
    stage_exports={}
    if stage is not None:
        stage=Path(stage).resolve(strict=True);files=[p for p in stage.rglob('*') if p.is_file() and not p.is_symlink()]
        need(len(files)==9 and (stage/'lib/libllama.so.0.8.0').is_file(),'EXACT_BUILD3_STAGE_REQUIRED')
        for path in files:
            raw,pin=file_data(path)
            if path.name=='libllama.so.0.8.0':need(pin['sha256']==definition['library_sha256'],'LIBLLAMA_PIN')
            metadata=elf(raw,required);stage_exports[str(path.relative_to(stage))]=dict(pin,elf=metadata)
    while queue:
        need(len(records)<=512 and len(queue)<=2048,'CANDIDATE_CLOSURE_BOUND');add(queue.pop())
    found=set().union(*(set(e['elf']['required_defined_global_functions']) for e in stage_exports.values())) if stage_exports else set()
    need('ctypes' not in sys.modules and '_ctypes' not in sys.modules,'FORBIDDEN_TARGET_IMPORT')
    return {'operation':'PASSIVE_CPYTHON_AND_EXPORT_INVENTORY','python':sys.version,'executable':str(Path(sys.executable).resolve()),'pointer_bits':struct.calcsize('P')*8,
            'ctypes_imported':False,'model_library_loaded':False,'candidates':candidates,'loader_edges':loader_edges,'candidate_files':records,'stage_files':stage_exports,
            'missing_required_exports':sorted(required-found),'native_abi_measured':False,'final_worker_import_loader_closure':'HOLD_CANDIDATE_FILES_ONLY_NOT_QUALIFIED',
            'native_execution':'HOLD','note':'System Python evidence only; no assumptions from AEP runtime.'}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--stage');parser.add_argument('--output');args=parser.parse_args(argv)
    try:
        result=inventory(args.stage);raw=(json.dumps(result,indent=2,sort_keys=True)+'\n').encode()
        if args.output:
            path=Path(args.output);need(path.is_absolute() and path.parent==path.parent.resolve() and path.parent.stat().st_uid==os.getuid() and not path.parent.stat().st_mode&0o022,'PRIVATE_OUTPUT_PARENT')
            with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(raw)
        summary={k:result[k] for k in ('operation','python','executable','ctypes_imported','model_library_loaded','candidates','native_abi_measured','final_worker_import_loader_closure','native_execution','missing_required_exports')}
        summary.update(candidate_files_count=len(result['candidate_files']),stage_files_count=len(result['stage_files']),evidence_sha256=hashlib.sha256(raw).hexdigest(),output=args.output)
        print(json.dumps(summary,indent=2,sort_keys=True));return 0
    except (OSError,ValueError,KeyError,UnicodeError) as exc:
        print(json.dumps({'operation':'HOLD','reason':str(exc),'native_execution':'HOLD'}));return 2

if __name__=='__main__':raise SystemExit(main())
