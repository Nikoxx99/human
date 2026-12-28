# lee los archivos de BodyParts3D 4.0 (carpeta HUMAN_BP) y escribe un npz
import os, zipfile, numpy as np, re
B=os.environ['HUMAN_BP'].rstrip('/')+'/'; z=zipfile.ZipFile(B+'isa99.zip')
el={}
for l in open(B+'isa_element_parts.txt',encoding='utf8').read().split('\n')[1:]:
    p=l.split('\t')
    if len(p)==3: el.setdefault(p[1],[]).append(p[2])
want=['right kidney','left kidney','first lumbar vertebra','second lumbar vertebra','third lumbar vertebra','twelfth thoracic vertebra','left twelfth rib','right twelfth rib','left eleventh rib']
out={}
for w in want:
    V=[];F=[];k=0
    for e in el.get(w,[]):
        for l in z.read(f'isa_BP3D_4.0_obj_99/{e}.obj').decode('latin1').split('\n'):
            if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
            elif l.startswith('f '): F.append([int(x.split('/')[0])-1+k for x in l.split()[1:4]])
        k=len(V)
    V=np.array(V);F=np.array(F); print(w,el.get(w),V.shape,F.shape,V.min(0).round(1) if len(V) else '',V.max(0).round(1) if len(V) else '')
    if len(V): out[w.replace(' ','_')+'_v']=V; out[w.replace(' ','_')+'_f']=F
np.savez('/mnt/f/dev/human/work/bp.npz',**out)
