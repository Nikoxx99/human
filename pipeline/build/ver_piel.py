import pickle, numpy as np, seleccion as S
z = np.load(S.D + 'piel_densa.npz'); n = len(z['v'])
g = lambda q: np.clip(q, 0, 1)
pickle.dump([dict(name='piel', capa='piel', tej='piel', espejo=True, v=z['v'], f0=z['f'], n=z['n'], q=np.stack([z['vena'], z['rosa'], z['pl']], 1), t=z['n'], ten=z['ten'], ao=g(1 - z['vena'] * .6) )], open(S.D + 'piel_prueba.pkl', 'wb'))
