"""Exact-file Bubblewrap argv proposal only. Never creates/executes a namespace."""
from pathlib import Path
from .types import need
from . import closure


def argv(scope,phase,profile):
    need(phase in scope['phases'] and profile['sha256']==scope['closure_sha256'],'EXACT_PHASE_CLOSURE')
    item=scope['phases'][phase];job=Path(scope['job'])
    mounts=list(item['read_only_file_mounts'])+[
        {'source':profile['bundle_file']['path'],'destination':'/worker/bridge043.pyz'},
        {'source':str(job/(phase+'-input.json')),'destination':'/input/scope.json'}]
    need(all(Path(x['source']).is_absolute() and Path(x['destination']).is_absolute() for x in mounts),'ABSOLUTE_FILE_MOUNTS')
    need(len({x['destination'] for x in mounts})==len(mounts),'DUPLICATE_MOUNT_DESTINATION')
    directories={'/work','/work/home','/work/tmp','/worker','/input'}
    for mount in mounts:directories.update(str(p) for p in Path(mount['destination']).parents if str(p)!='/')
    aliases={}
    if phase!='ffi':
        sources={x['source'] for x in mounts}
        for name,target in profile['stage_aliases'].items():
            # Only recreate aliases whose final regular target is part of the
            # selected native DSO closure; no unused server/CLI libraries mounted.
            resolved=Path(name).parent/target;seen=set()
            while str(resolved) in profile['stage_aliases']:
                need(str(resolved) not in seen,'ALIAS_CYCLE');seen.add(str(resolved));resolved=resolved.parent/profile['stage_aliases'][str(resolved)]
            matching=[x for x in mounts if x['destination']=='/runtime/'+str(resolved)]
            if matching:aliases['/runtime/'+name]=target;directories.add(str((Path('/runtime')/name).parent))
    result=[scope['tools']['bwrap']['resolved'],'--unshare-all','--die-with-parent','--new-session','--cap-drop','ALL','--clearenv']
    for directory in sorted(directories,key=lambda x:(len(Path(x).parts),x)):result+=['--dir',directory]
    result+=['--proc','/proc','--dev','/dev']
    for mount in mounts:result+=['--ro-bind',mount['source'],mount['destination']]
    for name,target in sorted(aliases.items()):result+=['--symlink',target,name]
    for directory in ('home','tmp'):result+=['--bind',str(job/directory),'/work/'+directory]
    for name,value in {'HOME':'/work/home','TMPDIR':'/work/tmp','PATH':'/nonexistent','LC_ALL':'C','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}.items():result+=['--setenv',name,value]
    return result+['--chdir','/work','--',*item['argv']]
