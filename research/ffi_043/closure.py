"""Passive evidence extraction and deterministic exact-file closure proposal.

Standalone -I -S script. No ctypes/_ctypes import, FFI call, subprocess, network
or target-library loading. Actual private evidence is required; summary is not pins.
"""
import ast
import errno
import math
import hashlib
import importlib.machinery
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import struct
import sys
import zipfile

EVIDENCE_SHA='3d8929aa64fae384f5f56e14bbca371a5c6c60817a1811ae2f6fe107c84ed558'
BUILD_SHA='bbd963f9a5ef02407a25003f2dfaebb6d56b64edd38ccfae707cb7bbfc8449a2'
LIB_SHA='e452a9e7d4095775d767c02bab54bb48ac30384ce093c68cf130d8473b5de40b'
ABI_SHA='55d8174a15c16f0b2b2f9bb46734d3a92f41f46c9309789e9a9487fff55cebd1'
PASSIVE_SHA='10dc9338cff155b7d5aff24e1bdf25fceabf750a0db3e0872bba2f134745fbe7'
ROOT=Path(__file__).resolve().parents[2]
BUNDLE_FILES=('research/__init__.py','research/abi_042/__init__.py','research/abi_042/definitions.py','research/abi_042/worker.py',
 'research/ffi_043/__init__.py','research/ffi_043/types.py','research/ffi_043/bridge.py','research/ffi_043/lifecycle.py','research/ffi_043/phases.py','research/ffi_043/synthetic.py','research/ffi_043/child.py')
class Hold(ValueError):pass
def need(ok,reason):
    if not ok:raise Hold(reason)
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()

def strict(raw):
    def unique(pairs):
        out={}
        for k,v in pairs:need(k not in out,'DUPLICATE_JSON_KEY');out[k]=v
        return out
    def reject(_):raise Hold('NONFINITE_JSON')
    value=json.loads(raw,object_pairs_hook=unique,parse_constant=reject)
    def finite(item):
        if type(item) is float:need(math.isfinite(item),'NONFINITE_JSON')
        elif type(item) is dict:
            for v in item.values():finite(v)
        elif type(item) is list:
            for v in item:finite(v)
    finite(value);return value

def safe(path):
    path=Path(path);need(path.is_absolute(),'ABSOLUTE_PATH_REQUIRED')
    need(path==path.resolve(),'CANONICAL_FILE_REQUIRED')
    for item in (path,*path.parents):
        s=item.lstat();need(not stat.S_ISLNK(s.st_mode) and s.st_uid in (os.getuid(),Path('/').stat().st_uid) and not s.st_mode&0o022,'UNSAFE_PATH_OWNER_OR_MODE')
        try:os.getxattr(item,'system.posix_acl_access')
        except OSError as exc:
            need(exc.errno in (errno.ENODATA,errno.ENOTSUP,errno.EOPNOTSUPP),'ACL_STATUS_UNVERIFIED')
        else:raise Hold('ACL_REVIEW_REQUIRED')
    return path

def pin(path,expected=None):
    path=safe(path)
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as stream:
        a=os.fstat(stream.fileno());need(stat.S_ISREG(a.st_mode) and 0<=a.st_size<=64*1024**2,'FILE_BOUND');raw=stream.read(64*1024**2+1);b=os.fstat(stream.fileno())
    ident=lambda s:[s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,stat.S_IMODE(s.st_mode)]
    need(ident(a)==ident(b)==ident(path.stat()) and len(raw)==a.st_size,'FILE_CHANGED')
    result={'path':str(path),'sha256':hashlib.sha256(raw).hexdigest(),'size':len(raw),'identity':ident(a)}
    if expected:
        need(result['sha256']==expected.get('sha256') and ('size' not in expected or result['size']==expected['size']),'FILE_PIN_DRIFT:'+str(path))
        if 'identity' in expected:need(result['identity']==expected['identity'],'FILE_IDENTITY_DRIFT:'+str(path))
    return raw,result

def evidence(path,sha):
    raw,record=pin(Path(path));need(record['sha256']==sha,'EXACT_PRIVATE_EVIDENCE_SHA_REQUIRED');return strict(raw),record

def bundle_bytes(root=ROOT):
    data=io.BytesIO();members={}
    with zipfile.ZipFile(data,'w',compression=zipfile.ZIP_STORED) as archive:
        sources={name:pin((root/name).resolve())[0] for name in BUNDLE_FILES}
        sources['__main__.py']=b'from research.ffi_043.child import main\nraise SystemExit(main())\n'
        for name,raw in sorted(sources.items()):
            entry=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));entry.create_system=3;entry.external_attr=0o100444<<16;archive.writestr(entry,raw)
            members[name]=hashlib.sha256(raw).hexdigest()
    raw=data.getvalue();need(len(raw)<=256*1024,'BUNDLE_BOUND');return raw,members

def audit_elf(raw):
    need(raw[:7]==b'\x7fELF\x02\x01\x01','ELF64_LE')
    h=struct.unpack_from('<HHIQQQIHHHHHH',raw,16);need(h[1]==62 and h[8]==56 and h[10]==64 and 0<h[9]<=256 and 0<h[11]<=4096,'ELF_HEADERS')
    def window(off,n):need(0<=off<=len(raw) and 0<=n<=len(raw)-off,'ELF_FILE_BOUND');return raw[off:off+n]
    interp=None
    for i in range(h[9]):
        values=struct.unpack('<IIQQQQQQ',window(h[4]+i*56,56))
        if values[0]==3:
            data=window(values[2],values[5]);need(0<len(data)<=4096 and data.endswith(b'\0') and interp is None,'ELF_INTERPRETER');interp=data[:-1].decode()
    sections=[struct.unpack('<IIQQQQIIQQ',window(h[5]+i*64,64)) for i in range(h[11])]
    need(h[12]<len(sections),'ELF_SHSTR_INDEX');s=sections[h[12]];need(s[5]<=1024**2,'ELF_SHSTR_BOUND');names=window(s[4],s[5]);debug=[]
    for section in sections:
        off=section[0];need(off<len(names),'ELF_SHSTR_OFFSET');end=names.find(b'\0',off);need(end>=off,'ELF_SHSTR_TERMINATOR');name=names[off:end].decode()
        if name.startswith('.debug_') or name=='.gnu_debuglink':debug.append(name)
    return {'interpreter':interp,'debug_sections':sorted(debug),'dwarf_layout_measured':False}

def _passive_parser():
    # Controlled import of ONE unchanged, hash-pinned pure-stdlib042 helper; no
    # sys.path mutation, arbitrary plugin discovery, ctypes or generated code.
    path=ROOT/'research/abi_042/passive.py';_,record=pin(path);need(record['sha256']==PASSIVE_SHA,'PASSIVE_HELPER_CODE_DRIFT')
    spec=importlib.util.spec_from_file_location('_boss_pinned_passive_042',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def _test_value(node):
    # Only platform branches with an independently fixed Linux/posix extraction
    # environment are pruned. Unknown conditions retain BOTH branches.
    values={'sys.platform':'linux','_sys.platform':'linux','os.name':'posix','_os.name':'posix'}
    def atom(n):
        if isinstance(n,ast.Constant):return n.value
        if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name):return values.get(n.value.id+'.'+n.attr,Ellipsis)
        return Ellipsis
    if isinstance(node,ast.Compare) and len(node.ops)==1 and len(node.comparators)==1:
        left,right=atom(node.left),atom(node.comparators[0])
        if left is not Ellipsis and right is not Ellipsis:
            if isinstance(node.ops[0],ast.Eq):return left==right
            if isinstance(node.ops[0],ast.NotEq):return left!=right
    return None

def source_imports(raw,module,is_package,*,include_functions=True):
    tree=ast.parse(raw);imports=set();dynamic=[]
    package=module if is_package else module.rpartition('.')[0]
    def walk(nodes):
        for node in nodes:
            if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and not include_functions:
                for child in ast.walk(node):
                    if isinstance(child,(ast.Import,ast.ImportFrom)):dynamic.append({'module':module,'line':child.lineno,'call':'DEFERRED_IMPORT:'+ast.unparse(child)})
                continue
            if isinstance(node,ast.If):
                decision=_test_value(node.test)
                if decision is not False:walk(node.body)
                if decision is not True:walk(node.orelse)
                continue
            if isinstance(node,ast.Import):imports.update(alias.name for alias in node.names)
            if isinstance(node,ast.ImportFrom):
                if node.level:
                    parts=package.split('.') if package else [];need(node.level<=len(parts)+1,'RELATIVE_IMPORT_ESCAPE')
                    head='.'.join(parts[:len(parts)-node.level+1]);base='.'.join(x for x in (head,node.module) if x)
                else:base=node.module or ''
                if base:imports.add(base)
                for alias in node.names:
                    if alias.name!='*' and base:imports.add('?'+base+'.'+alias.name) # only add if an actual child module exists
            if isinstance(node,ast.Call):
                text=ast.unparse(node.func)
                if text in ('__import__','importlib.import_module'):dynamic.append({'module':module,'line':node.lineno,'call':text})
            for _,value in ast.iter_fields(node):
                if isinstance(value,list):walk([x for x in value if isinstance(x,ast.AST)])
                elif isinstance(value,ast.AST):walk([value])
    walk(tree.body);return imports,dynamic

def static_modules(roots,code_members,reader=pin):
    code={name[:-3].replace('/','.') if not name.endswith('/__init__.py') else name[:-12].replace('/','.'):(raw,name.endswith('/__init__.py')) for name,raw in code_members.items() if name.endswith('.py') and name!='__main__.py'}
    selected={};special={};pending=list(roots);seen=set();missing=set();dynamic=[]
    def find(name):
        loaded=sys.modules.get(name);spec=getattr(loaded,'__spec__',None)
        if spec is not None and spec.origin=='frozen' and spec.loader is importlib.machinery.FrozenImporter:
            return 'frozen-alias:'+spec.name,None,bool(spec.submodule_search_locations)
        if name in sys.builtin_module_names:return 'builtin',None,False
        frozen=importlib.machinery.FrozenImporter.find_spec(name)
        if frozen:return 'frozen',None,bool(frozen.submodule_search_locations)
        paths=None;spec=None
        for i,part in enumerate(name.split('.')):
            full='.'.join(name.split('.')[:i+1]);spec=importlib.machinery.PathFinder.find_spec(full,paths)
            if spec is None:return None,None,False
            paths=spec.submodule_search_locations
            if i<len(name.split('.'))-1 and paths is None:return None,None,False
        return 'file',spec.origin,bool(spec.submodule_search_locations)
    while pending:
        need(len(seen)<=512,'STATIC_MODULE_BOUND');request=pending.pop();optional=request.startswith('?');name=request[1:] if optional else request
        if name in seen:continue
        if name in code:
            raw,pkg=code[name];seen.add(name);deps,sites=source_imports(raw,name,pkg);pending.extend(deps);dynamic.extend(sites);continue
        if name.startswith('research.') or name=='research':
            if not optional:missing.add(name)
            continue
        kind,path,pkg=find(name)
        if kind is None:
            if not optional:missing.add(name)
            continue
        seen.add(name)
        if kind!='file':special[name]=kind;continue
        need(path and Path(path).is_absolute() and Path(path).resolve().is_relative_to('/usr'),'STDLIB_SOURCE_OUTSIDE_USR:'+name+':'+str(path))
        raw,record=reader(Path(path).resolve());selected[name]=record
        if path.endswith('.py'):
            deps,sites=source_imports(raw,name,pkg,include_functions=False);pending.extend(deps);dynamic.extend(sites)
    return {'files':selected,'builtin_frozen':special,'missing':sorted(missing),'dynamic_import_sites':dynamic,'profile':'STATIC_SOURCE_CLOSURE_NOT_EXECUTED_IMPORT_PROOF'}

def extract(evidence_path,build_result_path,stage,bundle_path,*,expected_evidence=EVIDENCE_SHA,expected_build=BUILD_SHA):
    need('ctypes' not in sys.modules and '_ctypes' not in sys.modules,'PASSIVE_PROCESS_MUST_NOT_IMPORT_CTYPES')
    need(sys.platform=='linux' and sys.version_info[:2]==(3,13),'TARGET_SYSTEM_PYTHON313_LINUX_REQUIRED')
    old,old_pin=evidence(evidence_path,expected_evidence);build,build_pin=evidence(build_result_path,expected_build)
    need(old['operation']=='PASSIVE_CPYTHON_AND_EXPORT_INVENTORY' and old['ctypes_imported'] is False and old['model_library_loaded'] is False and old['native_abi_measured'] is False and old['missing_required_exports']==[],'PASSIVE_EVIDENCE_SCHEMA')
    need(len(old['candidate_files'])==138 and len(old['stage_files'])==9,'EXACT_PASSIVE_COUNTS')
    need(build['operation']=='LOCAL_BUILD_PASS_INFERENCE_HOLD','EXACT_BUILD3_RESULT')
    stage=safe(Path(stage));current={};total=0
    for record in [*old['candidate_files'].values(),*old['stage_files'].values()]:
        _,fresh=pin(Path(record['path']),record);total+=fresh['size'];need(total<=512*1024**2,'PASSIVE_TOTAL_BOUND');current[fresh['path']]=fresh
    interpreter=str(Path(sys.executable).resolve());need(interpreter==old['executable'] and interpreter in current,'EXACT_PASSIVE_INTERPRETER_REQUIRED')
    aliases={}
    for path in stage.rglob('*'):
        if not path.is_symlink():continue
        target=path.resolve(strict=True);raw=os.readlink(path)
        need(target.is_relative_to(stage) and str(target) in current and not Path(raw).is_absolute() and '/' not in raw,'STAGE_ALIAS_ESCAPE')
        aliases[str(path.relative_to(stage))]=raw
    need(len(aliases)==12,'EXACT_STAGE_ALIASES')
    need(current[str(stage/'lib/libllama.so.0.8.0')]['sha256']==LIB_SHA,'EXACT_LIBLLAMA_SHA')
    for name,record in old['stage_files'].items():
        need(str(stage/name)==record['path'] and build['artifacts']['local'][name]['sha256']==record['sha256'],'BUILD3_STAGE_BINDING')
    # Hash-pinned existing042 parser supplies ELF NEEDED data for any newly
    # selected extensions; core provenance remains the exact private evidence.
    helper=_passive_parser();required=set(json.loads((ROOT/'research/abi_042/source-abi.json').read_text())['signatures'])
    bundle,members=bundle_bytes();source={name:pin((ROOT/name).resolve())[0] for name in BUNDLE_FILES}
    need(all(hashlib.sha256(raw).hexdigest()==members[name] for name,raw in source.items()),'BUNDLE_SOURCE_CHANGED')
    modules=static_modules(['research.ffi_043.child','ctypes','encodings','encodings.utf_8'],source)
    files={};meta={};queue=[interpreter,*[r['path'] for r in modules['files'].values()],str(stage/'lib/libllama.so.0.8.0')]
    system={e['name']:e for e in build['artifacts']['explicit_system_mounts']}
    stage_names={Path(name).name:record['path'] for name,record in old['stage_files'].items()}
    for name,raw in aliases.items():stage_names[Path(name).name]=str((stage/Path(name).parent/raw).resolve())
    edge_by_name={}
    for edge in old['loader_edges']:edge_by_name.setdefault(edge['needed'],set()).add(edge['resolved'])
    edges=[];interpreters={};debug={}
    while queue:
        need(len(files)<=256,'EXACT_FILE_CLOSURE_BOUND');path=str(Path(queue.pop()).resolve())
        if path in files:continue
        raw,record=pin(Path(path),current.get(path));files[path]=record
        if not raw.startswith(b'\x7fELF'):continue
        info=helper.elf(raw,required);audit=audit_elf(raw);meta[path]=info
        if audit['debug_sections']:debug[path]=audit['debug_sections']
        if audit['interpreter']:
            target=str(Path(audit['interpreter']).resolve());queue.append(target);interpreters[audit['interpreter']]=target
        for name in info['needed']:
            candidates=set(edge_by_name.get(name,()))
            if name in system:candidates.add(system[name]['path'])
            if name in stage_names:candidates.add(stage_names[name])
            candidates={str(Path(p).resolve()) for p in candidates};need(len(candidates)==1,'LOADER_MISSING_OR_AMBIGUOUS:'+name)
            target=candidates.pop();queue.append(target);edges.append({'source':path,'needed':name,'target':target})
    # System files absent from the042 Python candidates are pinned against the
    # immutable Build3 result, never guessed or accepted by filename alone.
    for entry in system.values():
        if entry['path'] in files:need(files[entry['path']]['sha256']==entry['sha256'],'SYSTEM_LOADER_PIN')
    destinations={}
    for path,record in files.items():
        destination='/runtime/'+str(Path(path).relative_to(stage)) if Path(path).is_relative_to(stage) else path
        destinations[destination]=path
    for edge in edges:
        if Path(edge['target']).is_relative_to(stage):continue
        for directory in ('/usr/lib/x86_64-linux-gnu','/lib/x86_64-linux-gnu'):destinations[directory+'/'+edge['needed']]=edge['target']
    destinations.update(interpreters)
    exported=set().union(*(set(x['required_defined_global_functions']) for x in meta.values()))
    providers={}
    for name in required:
        matches=[path for path,m in meta.items() if name in m['required_defined_global_functions']]
        need(len(matches)<=1,'AMBIGUOUS_SYMBOL_PROVIDER:'+name)
        if matches:providers[name]=matches[0]
    native_libraries=[dict(files[path],namespace_path='/runtime/'+str(Path(path).relative_to(stage))) for path in sorted(meta) if Path(path).is_relative_to(stage)]
    profile={'version':'exact-file-closure-043-v1','source_evidence_sha256':old_pin['sha256'],'build_result_sha256':build_pin['sha256'],
        'python':old['python'],'interpreter':interpreter,'abi_sha256':ABI_SHA,'files':files,'elf':meta,'loader_edges':sorted(edges,key=canonical),'stage_aliases':aliases,
        'read_only_file_mounts':[{'source':source,'destination':dest} for dest,source in sorted(destinations.items())],
        'bundle_sha256':hashlib.sha256(bundle).hexdigest(),'bundle_file':{'path':str(Path(bundle_path)),'sha256':hashlib.sha256(bundle).hexdigest(),'size':len(bundle)},'bundle_members':members,'native_libraries':native_libraries,
        'modules':modules,'symbol_providers':providers,'debug_sections':debug,'dwarf_layout_measured':False,'missing_exports':sorted(required-exported),
        'native_enabled':False,'qualification':'HOLD_PENDING_MODEL_FREE_FFI_AND_CHANGED_NAMESPACE_MEASUREMENTS',
        'static_status':'MISSING_MODULES' if modules['missing'] else 'STATIC_IMPORT_FILES_PINNED_DEFERRED_BEHAVIOR_UNVERIFIED',
        'sys_path_policy':'PINNED_ZIP_PLUS_EMPTY_NAMESPACE_CANONICAL_STDLIB_FILES_NO_SITE_NO_USER_PATH'}
    need('ctypes' not in sys.modules and '_ctypes' not in sys.modules,'FORBIDDEN_PASSIVE_IMPORT');profile['sha256']=digest(profile);return profile,bundle

def validate(profile,*,read_files=True):
    saved=profile.get('sha256');value={k:v for k,v in profile.items() if k!='sha256'};need(saved==digest(value),'CLOSURE_MANIFEST_DRIFT')
    need(profile['native_enabled'] is False and profile['abi_sha256']==ABI_SHA,'CLOSURE_POLICY')
    need(profile['source_evidence_sha256']==EVIDENCE_SHA and profile['build_result_sha256']==BUILD_SHA,'SOURCE_EVIDENCE_BINDING')
    need(all(Path(m['source']).is_absolute() and Path(m['destination']).is_absolute() and m['source'] in profile['files'] for m in profile['read_only_file_mounts']),'FILE_ONLY_MOUNT_BINDING')
    need(len({m['destination'] for m in profile['read_only_file_mounts']})==len(profile['read_only_file_mounts']),'MOUNT_COLLISION')
    if read_files:
        for path,record in profile['files'].items():pin(Path(path),record)
        pin(Path(profile['bundle_file']['path']),profile['bundle_file'])
    return {'operation':'PINNED_FILES_VALID_NATIVE_STILL_HOLD','closure_sha256':saved,'native_enabled':False}

def write_new(path,data):
    path=Path(path);need(path.is_absolute() and path.parent==path.parent.resolve(),'NEW_PRIVATE_OUTPUT_PATH');safe(path.parent)
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as stream:stream.write(data)

def main(argv=None):
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--evidence',required=True);parser.add_argument('--build-result',required=True);parser.add_argument('--stage',required=True);parser.add_argument('--output',required=True);parser.add_argument('--bundle-output',required=True)
    args=parser.parse_args(argv)
    try:
        profile,bundle=extract(args.evidence,args.build_result,args.stage,args.bundle_output);write_new(args.bundle_output,bundle);write_new(args.output,(canonical(profile)+'\n').encode())
        print(json.dumps({'operation':'PASSIVE_EXACT_FILE_PROPOSAL','sha256':profile['sha256'],'files':len(profile['files']),'static_status':profile['static_status'],'missing_modules':profile['modules']['missing'],'missing_exports':profile['missing_exports'],'dwarf_layout_measured':False,'native_enabled':False,'qualification':profile['qualification']},sort_keys=True));return 0
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print(json.dumps({'operation':'HOLD','reason':str(exc),'native_enabled':False},sort_keys=True));return 2

if __name__=='__main__':raise SystemExit(main())
