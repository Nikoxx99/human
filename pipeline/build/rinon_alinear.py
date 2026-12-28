import os, numpy as np, json
D=os.environ.get('HUMAN_D', os.path.expanduser('~/human-geo/d/'))
from scipy.spatial import cKDTree
z=np.load(D+'za.npz'); V=z['v']; J={o['name']:o for o in json.load(open(D+'za.json',encoding='utf8'))['objs']}
b=np.load('/mnt/f/dev/human/work/bp.npz'); g=lambda n:V[J[n]['v0']:J[n]['v0']+J[n]['vn']]
P=[('first_lumbar_vertebra','Vertebra L1'),('second_lumbar_vertebra','Vertebra L2'),('third_lumbar_vertebra','Vertebra L3'),('twelfth_thoracic_vertebra','Vertebra T12')]
A=np.array([b[a+'_v'].mean(0) for a,_ in P])/1000; B=np.array([g(n).mean(0) for _,n in P]); print(A.round(3),B.round(3))
src=np.concatenate([b[a+'_v'] for a,_ in P])/1000; dst=cKDTree(np.concatenate([g(n) for _,n in P])); D=dst.data
s=1.;R=np.eye(3);t=B.mean(0)-A.mean(0)
for it in range(80):
    x=s*src@R.T+t; d,j=dst.query(x); k=d<np.percentile(d,85); X,Y=src[k],D[j[k]]; mx,my=X.mean(0),Y.mean(0); U,S,W=np.linalg.svd((Y-my).T@(X-mx)); E=np.diag([1,1,np.sign(np.linalg.det(U@W))]); R=U@E@W; s=(S*np.diag(E)).sum()/((X-mx)**2).sum(); t=my-s*R@mx
print('esc',s,'err',np.median(d),R.round(3),t)
np.savez(D+'rinones.npz',**{f'{l}_{q}':(s*(b[n+'_v']/1000)@R.T+t if q=='v' else b[n+'_f']) for l,n in (('l','left_kidney'),('r','right_kidney')) for q in 'vf'})
for l in 'lr':
    v=s*(b[('left' if l=='l' else 'right')+'_kidney_v']/1000)@R.T+t; print(l,v.min(0).round(3),v.max(0).round(3)); w=g(f'Suprarenal gland.{l}'); print(' supr',w.min(0).round(3),w.max(0).round(3)); w=g(f'Ureter.{l}'); i=w[:,2].argmax(); print(' ureter alto',w[i].round(3))
