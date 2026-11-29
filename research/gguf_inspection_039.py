"""Bounded passive GGUF v3 candidate layout inspection; never loads tensors."""
import math
import os
import struct
import stat
import time
from pathlib import Path
from research.qualification_035.provision import need

HEADER_CAP=16*1024**2


def inspect_gguf(path):
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as stream:
        started=time.monotonic();before=os.fstat(stream.fileno());need(stat.S_ISREG(before.st_mode),'GGUF_REGULAR_FILE'); size=before.st_size; elements=[0]
        def read(n):
            need(time.monotonic()-started<=30,'GGUF_INSPECTION_TIMEOUT')
            need(type(n) is int and 0<=n and stream.tell()+n<=min(size,HEADER_CAP),'GGUF_HEADER_BOUND')
            value=stream.read(n);need(len(value)==n,'GGUF_TRUNCATED');return value
        def number(fmt):return struct.unpack('<'+fmt,read(struct.calcsize('<'+fmt)))[0]
        def string(*,keep=True):
            n=number('Q');need(n<=65536,'GGUF_STRING_LIMIT');raw=read(n)
            return raw.decode('utf-8') if keep else None
        fixed={0:('B',1),1:('b',1),2:('H',2),3:('h',2),4:('I',4),5:('i',4),6:('f',4),7:('?',1),10:('Q',8),11:('q',8),12:('d',8)}
        def value(kind,keep=False):
            if kind in fixed:
                result=number(fixed[kind][0]);need(not isinstance(result,float) or math.isfinite(result),'GGUF_NONFINITE');return result if keep else None
            if kind==8:return string(keep=keep)
            need(kind==9,'GGUF_UNKNOWN_TYPE');sub=number('I');count=number('Q')
            need(sub!=9 and sub in {*fixed,8} and count<=1000000,'GGUF_ARRAY_LIMIT')
            elements[0]+=count;need(elements[0]<=2000000,'GGUF_ELEMENT_LIMIT')
            for _ in range(count):value(sub)
            return None
        need(read(4)==b'GGUF' and number('I')==3,'GGUF_V3_REQUIRED')
        nt=number('Q');nk=number('Q');need(0<nt<=4096 and 0<nk<=4096,'GGUF_COUNTS')
        keys=set();meta={}
        wanted={'general.architecture','general.file_type','general.alignment','qwen2.context_length','qwen2.embedding_length','qwen2.block_count'}
        for _ in range(nk):
            key=string();need(key not in keys,'GGUF_DUPLICATE_KEY');keys.add(key)
            kind=number('I');v=value(kind,key in wanted)
            if key in wanted:meta[key]=v
        need(meta.get('general.architecture')=='qwen2' and type(meta.get('general.file_type')) is int and meta['general.file_type']==15,'GGUF_QWEN2_Q4_K_M_REQUIRED')
        need(type(meta.get('qwen2.context_length')) is int and meta['qwen2.context_length']>=2048,'GGUF_CONTEXT_HOLD')
        alignment=meta.get('general.alignment',32)
        need(type(alignment) is int and 0<alignment<=4096 and alignment&(alignment-1)==0,'GGUF_ALIGNMENT')
        names=set();tensors=[];blocks={0:(1,4),1:(1,2),12:(256,144),14:(256,210)}
        for _ in range(nt):
            name=string();need(name and len(name)<=256 and name not in names,'GGUF_TENSOR_NAME');names.add(name)
            nd=number('I');need(1<=nd<=4,'GGUF_DIMENSIONS');dims=[number('Q') for _ in range(nd)]
            need(all(0<n<=2**30 for n in dims),'GGUF_DIMENSIONS')
            kind=number('I');offset=number('Q');need(kind in blocks,'GGUF_TENSOR_TYPE_HOLD')
            block,width=blocks[kind];need(dims[0]%block==0 and offset%alignment==0,'GGUF_TENSOR_ALIGNMENT')
            length=math.prod(dims)//block*width;tensors.append((offset,length,kind))
        data_start=(stream.tell()+alignment-1)//alignment*alignment;end=0
        for offset,length,_ in sorted(tensors):
            need(offset>=end and data_start+offset+length<=size,'GGUF_TENSOR_BOUNDS_OR_OVERLAP');end=offset+length
        after=os.fstat(stream.fileno())
        identity=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
        need(identity(before)==identity(after)==identity(Path(path).stat()),'GGUF_CHANGED')
    return {'version':3,'metadata':meta,'tensor_count':nt,'tensor_types':sorted({t[2] for t in tensors}),
            'data_start':data_start,'layout':'PASSIVE_LAYOUT_ONLY','native_compatibility':'UNVERIFIED'}
