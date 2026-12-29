"""Decide qué piezas del atlas entran, con qué tejido y en qué capa."""
import json, os, re, numpy as np
D = os.environ.get('HUMAN_D', os.path.expanduser('~/human-geo/d/'))
MUJER = os.environ.get('HUMAN_CUERPO') == 'f'
# tejidos
T = {n: i for i, n in enumerate('hueso cartilago diente ligamento musculo tendon fascia arteria vena nervio corteza blanca nucleo pulmon higado corazon visceral mucosa glandula grasa bazo rinon vesicula vejiga bronquio linfa piel una esclera iris cornea pelo tela liquido encia lengua bursa valvula'.split())}
# capas, de adentro hacia afuera
C = {n: i for i, n in enumerate('esqueleto articulaciones nervios vasos linfa organos profundos superficiales fascias piel cabello'.split())}


def clasificar(o):
    n, c, m = o['name'], o['cols'], (o['mats'] or [''])[0]
    s = c[0][0]; b = re.sub(r'\.[lr]$', '', n)
    if '????' in n or n.startswith('?x') or 'x.l' == n: return None
    if s in '29': return None
    if s == '1':
        if 'cells of ethmoid' in n or n.startswith('Sinus of'): return None
        return ('diente' if 'tooth' in n or 'incisor' in n or 'canine' in n or 'premolar' in n else 'cartilago' if m == 'Cartilage' else 'hueso', 'esqueleto')
    if s == '3':
        return ({'Cartilage': 'cartilago', 'Fat': 'grasa', 'Articular capsule': 'fascia'}.get(m, 'ligamento'), 'articulaciones')
    if s == '4':
        if m == 'Bursa' or m == 'Articular capsule': return ('bursa', 'fascias')
        if m == 'Fascia': return ('fascia', 'fascias')
        if m in ('Tendon', 'Ligament', 'Cartilage'): return ('tendon', 'superficiales')
        return ('musculo', 'superficiales')
    if s == '5':
        if m == 'Trapezius': return ('corazon', 'vasos')
        if 'leaflet' in n: return ('valvula', 'vasos')
        return ({'Artery': 'arteria', 'Vein': 'vena', 'Pulmonary artery': 'vena', 'Pulmonary vein': 'arteria'}[m], 'vasos')
    if s == '6':
        if 'thymus' in n: return ('glandula', 'organos')
        if 'Spleen' in n: return ('bazo', 'organos')
        return ('linfa', 'linfa')
    if s == '7':
        if b in ('Cochlea', 'Vestibule', 'Zonular fibres', 'Suspensory ligament of eyeball', 'Tympanic membrane', 'Ampulla of lacrimal canaliculus', 'Lacrimal canaliculus',
                 'Anterior chamber of eyeball', 'Posterior segment of eyeball', 'Anterior segment of eyeball', 'Vitreous body', 'Lens', 'Retina', "Central canal'"): return None
        if b in ('Sclera',): return ('esclera', 'piel')
        if b == 'Iris': return ('iris', 'piel')
        if b == 'Cornea': return ('cornea', 'piel')
        if m == 'Mucosa': return ('mucosa', 'organos')
        if m == 'Gland': return ('glandula', 'organos')
        if m == 'LCR': return ('liquido', 'nervios')
        if m == 'Artery': return ('arteria', 'nervios')
        if m == 'Fascia' or m == 'Cartilage': return ('fascia', 'fascias') if b != 'Auditory tube' else ('cartilago', 'organos')
        if len(o['mats']) > 1 and ('lobe' in m or 'sulci' in m or 'Insula' in m) or m == 'Cerebellum': return ('corteza', 'nervios')
        if m.startswith('Nerve') or m == 'Bone-4': return ('nervio', 'nervios')
        if m.startswith('Nucleus') or m == 'Brain-Inner': return ('nucleo', 'nervios')
        return ('blanca', 'nervios')
    if s == '8':
        if re.search(r'segment of liver', n) or b.startswith('Kidney') or b == 'Renal pelvis': return None
        if b == 'Pleura' or m == 'Peritoneum' or b == 'Meso-appendix': return ('grasa' if 'omentum' in n else 'fascia', 'fascias')
        t = {'Gland': 'glandula', 'Mucosa': 'mucosa', 'Intestine': 'visceral', 'Ductus': 'visceral', 'Ligament': 'visceral', 'Nucleus': 'glandula',
             'Gallbladder': 'vesicula', 'Lung-base': 'pulmon', 'Organ': 'higado', 'Cartilage': 'cartilago', 'Mucosa of stomach': 'mucosa'}.get(m)
        if m.startswith('Bronchi'): t = 'bronquio'
        if b == 'Urinary bladder': t = 'vejiga'
        if b == 'Tongue': t = 'lengua'
        if b == 'Gingiva': t = 'encia'
        return (t, 'organos')


def forma(p):
    """Lleva puntos del atlas de origen al cuerpo que se está armando."""
    if not MUJER: return p
    global _campo
    if '_campo' not in globals(): import cuerpo; _campo = cuerpo.abrir()
    return _campo(p)


def cargar():
    z = np.load(D + 'za.npz')
    J = json.load(open(D + 'za.json', encoding='utf8'))['objs']
    return z['v'].astype(np.float64), z['f'].astype(np.int64), z['m'], J


def piezas(V, J):
    """Lista de piezas. Las parejas exactas se guardan una vez con espejo=True."""
    N = {o['name']: o for o in J}; out = []
    for o in J:
        k = clasificar(o)
        if not k or o['fn'] == 0: continue
        n = o['name']; esp = False
        if n.endswith('.r'):
            l = N.get(n[:-1] + 'l')
            if l and l['vn'] == o['vn'] and np.abs(V[l['v0']:l['v0'] + l['vn']] * [-1, 1, 1] - V[o['v0']:o['v0'] + o['vn']]).max() < 1.2e-2: continue
        elif n.endswith('.l'):
            r = N.get(n[:-1] + 'r')
            esp = bool(r and r['vn'] == o['vn'] and np.abs(V[o['v0']:o['v0'] + o['vn']] * [-1, 1, 1] - V[r['v0']:r['v0'] + r['vn']]).max() < 1.2e-2)
        out.append(dict(name=n, base=re.sub(r'\.[lr]$', '', n).strip(), lado=n[-1] if n[-2:] in ('.l', '.r') else '', espejo=esp, tej=k[0], capa=k[1], o=o))
    return out


if __name__ == '__main__':
    import collections
    V, F, M, J = cargar(); P = piezas(V, J)
    print(len(P), sum(p['espejo'] for p in P))
    c = collections.Counter(); t = collections.Counter()
    for p in P: c[p['capa'], p['tej']] += p['o']['fn']; t[p['capa'], p['tej']] += 1
    for k, x in sorted(c.items()): print(k, t[k], x)
    s = [o for o in J if o['cols'][0][0] == '9']
    a = collections.Counter()
    for o in s:
        for i, q in zip(*np.unique(M[o['f0']:o['f0'] + o['fn']], return_counts=True)): a[o['mats'][i] if i < len(o['mats']) else '?'] += q
    print(a)
