"""Read-only043 provenance validation and new minimal Stage A bundle/profile."""
import hashlib
import io
import json
import os
from pathlib import Path
import zipfile
from research.ffi_043 import closure as old
from . import safety
from . import data
from research.abi_042 import definitions as abi

ROOT=Path(__file__).resolve().parents[2]
CLOSURE_SHA='f54de0a03c968232e9c8a76f863cd1c2ed409b6dbd4b5840ff329fcd63ee6022'
FILES=('research/__init__.py','research/stage_a_044/__init__.py','research/stage_a_044/data.py','research/stage_a_044/worker.py')
need=old.need


def bundle():
    content={name:safety.pin(ROOT/name)[0] for name in FILES}
    content['__main__.py']=b'from research.stage_a_044.worker import main\nraise SystemExit(main())\n'
    output=io.BytesIO()
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_STORED) as z:
        for name,raw in sorted(content.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o100444<<16;z.writestr(info,raw)
    raw=output.getvalue();need(len(raw)<=65536,'STAGE_A_BUNDLE_BOUND')
    return raw,{name:hashlib.sha256(raw).hexdigest() for name,raw in content.items()}


def source_profile(path):
    raw,pin=safety.pin(Path(path));value=old.strict(raw)
    need(value['sha256']==CLOSURE_SHA and len(value['files'])==56,'EXACT_OWNER_043_CLOSURE_REQUIRED');old.validate(value)
    for file in value['files']:safety.secure(Path(file))
    need(value['missing_exports']==[] and value['modules']['missing']==[] and value['dwarf_layout_measured'] is False,'043_EVIDENCE_STATUS')
    need(value['bundle_members']==old.bundle_bytes()[1] and value['bundle_sha256']==hashlib.sha256(old.bundle_bytes()[0]).hexdigest(),'043_SOURCE_BUNDLE_BINDING')
    need(data.ABI_SHA==old.ABI_SHA==abi.digest(abi.manifest()) and data.STRUCTS==abi.STRUCTS and data.CALLBACKS==abi.CALLBACKS and data.LAYOUTS=={n:abi.layout(f) for n,f in abi.STRUCTS.items()},'ABI_SOURCE_BINDING')
    # Recheck raw aliases, including aliases of excluded libraries. Old evidence
    # is immutable provenance, not permission to mount its target libraries.
    roots={str(Path(r['path']).parents[1]) for r in value['native_libraries']}
    need(len(roots)==1,'043_STAGE_ROOT');stage=Path(next(iter(roots)))
    need(len(value['stage_aliases'])==12,'043_ALIAS_COUNT')
    for name,target in value['stage_aliases'].items():
        alias=stage/name
        need(alias.is_symlink() and os.readlink(alias)==target and alias.resolve().is_relative_to(stage),'043_ALIAS_DRIFT')
    need({str(p.relative_to(stage)):os.readlink(p) for p in stage.rglob('*') if p.is_symlink()}==value['stage_aliases'],'043_ALIAS_SET_DRIFT')
    return value,pin


def derive(path):
    source,pin=source_profile(path);raw,members=bundle()
    # No target bytes are assumed from the issue summary. Metadata-only static
    # resolution must match existing043 file pins; extra files require review.
    code={name:safety.pin(ROOT/name)[0] for name in FILES}
    modules=old.static_modules(['research.stage_a_044.worker','ctypes','encodings','encodings.utf_8'],code)
    need(not modules['missing'],'STAGE_A_STATIC_MISSING_MODULE')
    selected={};pending=[source['interpreter'],*[v['path'] for v in modules['files'].values()]]
    runtime_sources={m['source'] for m in source['read_only_file_mounts'] if m['destination'].startswith('/runtime/')}
    while pending:
        file=pending.pop()
        if file in selected:continue
        need(file in source['files'] and file not in runtime_sources and Path(file).is_relative_to('/usr'),'STAGE_A_EXTRA_OR_TARGET_FILE_REVIEW_REQUIRED')
        safety.pin(Path(file),source['files'][file]);selected[file]=source['files'][file]
        pending.extend(e['target'] for e in source['loader_edges'] if e['source']==file)
        # PT_INTERP is stored as an explicit canonical alias in043 mounts.
        if file==source['interpreter']:
            pending.extend(m['source'] for m in source['read_only_file_mounts'] if Path(m['destination']).name.startswith('ld-linux'))
    mounts=[m for m in source['read_only_file_mounts'] if m['source'] in selected]
    need(all(not m['destination'].startswith(('/runtime','/model')) and Path(m['destination']).is_relative_to('/usr') or
             (m['source'] in selected and m['destination'].startswith(('/lib/','/lib64/'))) for m in mounts),'MODEL_FREE_FILE_DESTINATIONS')
    value={'version':'stage-a-files-044-v1','source_closure_sha256':source['sha256'],'source_record':pin,
           'source_bundle':source['bundle_file'],'source_stage':str(Path(source['native_libraries'][0]['path']).parents[1]),'source_aliases':source['stage_aliases'],'files':selected,'read_only_file_mounts':mounts,'interpreter':source['interpreter'],
           'modules':modules,'worker_sha256':hashlib.sha256(raw).hexdigest(),'worker_members':members,'abi_sha256':data.ABI_SHA,
           'compiled_C_ABI_verified':False,'actual_imports_verified':False,'native_llama_enabled':False}
    value['sha256']=old.digest(value);return value,raw


def validate(value):
    need(value['sha256']==old.digest({k:v for k,v in value.items() if k!='sha256'}),'STAGE_A_PROFILE_DRIFT')
    expected,raw=derive(value['source_record']['path'])
    need(value==expected,'STAGE_A_SOURCE_OR_MOUNT_DRIFT');return raw


def argv(plan,phase):
    need(phase in ('namespace','ffi'),'STAGE_B_C_D_HOLD')
    profile=plan['profile'];job=Path(plan['job'])
    mounts=profile['read_only_file_mounts']+[
        {'source':str(job/'worker.pyz'),'destination':'/worker/stage-a.pyz'},
        {'source':str(job/(phase+'-launch.json')),'destination':'/input/launch.json'}]
    destinations=[m['destination'] for m in mounts]
    need(len(set(destinations))==len(destinations),'MOUNT_COLLISION')
    dirs={'/work','/work/home','/work/tmp','/worker','/input'}
    for dest in destinations:dirs.update(str(p) for p in Path(dest).parents if str(p)!='/')
    out=[plan['tools']['bwrap']['resolved'],'--unshare-all','--die-with-parent','--new-session','--cap-drop','ALL','--clearenv']
    for directory in sorted(dirs,key=lambda x:(len(Path(x).parts),x)):out+=['--dir',directory]
    out+=['--proc','/proc','--dev','/dev']
    for m in mounts:out+=['--ro-bind',m['source'],m['destination']]
    for folder in ('home','tmp'):out+=['--bind',str(job/folder),'/work/'+folder]
    env={'HOME':'/work/home','TMPDIR':'/work/tmp','PATH':'/nonexistent','LC_ALL':'C','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}
    for key,value in env.items():out+=['--setenv',key,value]
    return out+['--chdir','/work','--',profile['interpreter'],'-I','-S','-B','/worker/stage-a.pyz','--'+phase]
