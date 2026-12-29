"""Índice de la app: nombres, fichas, búsqueda y datos por pieza, uno por idioma: assets/datos/indice_{en,es}.gz.bin. Con `f`, los del cuerpo femenino en assets/datos/f/."""
import gzip, io, json, re, struct, sys, unicodedata
from pathlib import Path
R = Path(__file__).resolve().parent.parent; leer = lambda p: json.loads((R / p).read_text(encoding='utf8'))
sys.stdout.reconfigure(encoding='utf8')
MUJER = 'f' in sys.argv[1:]; meta = leer('work/meta_f.json' if MUJER else 'work/meta.json'); nom = leer('pipeline/content/nombres.json'); tex = leer('pipeline/content/textos.json')
MICRO = ['musculo', 'hueso', 'piel', 'nervio', 'arteria', 'alveolo']; micro = [leer(f'work/micro/{n}.json') for n in MICRO]
EN = {k: v for n in (1, 2, 3) if (R / f'pipeline/content/en/parte_{n}.json').exists() for k, v in leer(f'pipeline/content/en/parte_{n}.json').items()}
micro_en = leer('pipeline/content/en/micro.json') if (R / 'pipeline/content/en/micro.json').exists() else {}
SIS = {'arteria': ('arteries', 'arterias'), 'musculo': ('muscles', 'músculos'), 'cerebro': ('brain and spinal cord', 'cerebro y médula'), 'ligamento': ('ligaments', 'ligamentos'), 'vena': ('veins', 'venas'), 'nervio': ('nerves', 'nervios'),
       'hueso': ('bones', 'huesos'), 'piel': ('skin', 'piel'), 'linfatico': ('lymphatic system', 'sistema linfático'), 'articulacion': ('joints', 'articulaciones'), 'tendon': ('tendons and bursae', 'tendones y bolsas'),
       'respiratorio': ('respiratory system', 'sistema respiratorio'), 'fascia': ('fasciae', 'fascias'), 'digestivo': ('digestive system', 'sistema digestivo'), 'ojo': ('eye', 'ojo'), 'cartilago': ('cartilages', 'cartílagos'),
       'corazon': ('heart', 'corazón'), 'diente': ('teeth', 'dientes'), 'reproductor': ('reproductive system', 'sistema reproductor'), 'endocrino': ('endocrine system', 'sistema endocrino'), 'urinario': ('urinary system', 'sistema urinario'),
       'oido': ('ear', 'oído'), 'pelo': ('hair', 'pelo'), 'una': ('nails', 'uñas'), 'micro': ('microscope', 'microscopio'), 'conjunto': ('whole', 'conjunto')}
if MUJER:
    for k, x in leer('pipeline/content/femenino.json').items(): nom[k] = {c: x[c] for c in ('es', 'la', 'sexo', 'sis')}; tex[k] = x['t']['es']; EN[k] = {'en': x['en'], 't': x['t']['en']}
nom.setdefault('Eyeball', {'es': 'Globo ocular', 'la': 'Bulbus oculi', 'sexo': 'm', 'sis': 'ojo'})
tex.setdefault('Eyeball', {'d': 'Esfera de unos 24 milímetros que enfoca la luz sobre la retina. Seis músculos la mueven y el párpado la limpia con cada parpadeo.'})
EN.setdefault('Eyeball', {'en': 'Eyeball', 't': {'d': 'A sphere about 24 millimeters across that focuses light on the retina. Six muscles move it, and the eyelid wipes it clean with every blink.'}})
PELO = [('Hair', 'Cabello', 'Capilli', 'mp', 'About one hundred thousand strands grow roughly a centimeter a month. They shield the skull from the sun and hold in heat.', 'Cerca de cien mil hebras crecen alrededor de un centímetro al mes. Protegen el cráneo del sol y conservan el calor.', 1.66),
        ('Eyebrows', 'Cejas', 'Supercilia', 'fp', 'They steer sweat and rain away from the eye. Their movement takes part in almost every facial expression.', 'Desvían el sudor y la lluvia para que no lleguen al ojo. Su movimiento participa en casi todos los gestos de la cara.', 1.61),
        ('Eyelashes', 'Pestañas', 'Cilia', 'fp', 'Their follicles sense the lightest touch and trigger the eyelid to close.', 'Sus folículos detectan el roce más leve y disparan el cierre del párpado.', 1.59),
        ('Body hair', 'Vello corporal', 'Pili', 'm', 'Each hair grows from a follicle with nerve endings and a tiny muscle that raises it in the cold.', 'Cada vello nace de un folículo con terminaciones nerviosas y un músculo diminuto que lo eriza con el frío.', 1.1)]
llano = lambda s: ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if not unicodedata.combining(c))
SEXO = {'m': 0, 'f': 1, 'mp': 2, 'fp': 3}
q = lambda v, o: max(0, min(65535, round((v + o) / 1.77 * 65535)))
usadas = sorted({x['base'] for x in meta if x and x['base'] != 'Prenda'})
faltan = [b for b in usadas if b not in EN]; print('sin inglés:', len(faltan), faltan[:6])


sis = lambda x: nom[x['base']]['sis'] if x['base'] in nom else ''
es_ = lambda *s: lambda x: sis(x) in s
dice = lambda r: lambda x: re.search(r, x['base']) is not None
VERT = r'^(Vertebra |Atlas|Axis|Sacrum|Coccyx|Intervertebral disc|(First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth|Eleventh|Twelfth) (cervical|thoracic|lumbar) vertebra)'
# conjuntos que se buscan por su nombre corriente: título, latín, género, textos y piezas
CONJ = [('Heart', 'Corazón', 'Cor', 'm', 'A muscular pump about the size of a fist. It beats around one hundred thousand times a day and moves some five liters of blood every minute.', 'Bomba muscular del tamaño aproximado de un puño. Late unas cien mil veces al día y mueve cerca de cinco litros de sangre por minuto.', lambda x: es_('corazon')(x) or dice(r'(?i)coronary artery|cardiac vein|coronary sinus|interventricular (artery|branch|vein)|vein of left ventricle')(x)),
        ('Brain', 'Encéfalo', 'Encephalon', 'm', 'About 86 billion neurons in 1.4 kilograms. It uses close to a fifth of the energy the body spends at rest.', 'Unos 86 mil millones de neuronas en 1,4 kilos. Consume cerca de una quinta parte de la energía que el cuerpo gasta en reposo.', lambda x: es_('cerebro')(x) and x['c'][2] - x['r'] > 1.44 and not dice('(?i)spinal cord|dura')(x)),
        ('Lungs', 'Pulmones', 'Pulmones', 'mp', 'Air travels down more than twenty generations of branching tubes to some 480 million alveoli, where blood takes up oxygen.', 'El aire recorre más de veinte generaciones de ramas hasta unos 480 millones de alvéolos, donde la sangre toma oxígeno.', dice('(?i)of (left|right) lung|bronchus|^Trachea')),
        ('Eye', 'Ojo', 'Oculus', 'm', 'The eyeball with the muscles that aim it and the gland that keeps it moist.', 'El globo ocular con los músculos que lo dirigen y la glándula que lo humedece.', lambda x: x['lado'] != 'r' and x['capa'] in (5, 6, 2, 3) and x['r'] < .032 and sum((a - b) ** 2 for a, b in zip(x['c'], (.0305, -.05, 1.592))) < .023 ** 2),
        ('Skull', 'Cráneo', 'Cranium', 'm', 'Twenty-two bones, most of them locked by sutures. Only the jaw moves freely.', 'Veintidós huesos, casi todos trabados por suturas. Solo la mandíbula se mueve con libertad.', lambda x: es_('hueso', 'diente')(x) and x['c'][2] > 1.5 and not dice(VERT + '|Hyoid')(x)),
        ('Teeth', 'Dientes', 'Dentes', 'mp', 'Enamel is the hardest tissue in the body. Adults have up to 32 teeth.', 'El esmalte es el tejido más duro del cuerpo. Un adulto tiene hasta 32 dientes.', es_('diente')),
        ('Spine', 'Columna vertebral', 'Columna vertebralis', 'f', 'Thirty-three vertebrae stacked in four curves. They carry the head and trunk and protect the spinal cord.', 'Treinta y tres vértebras apiladas en cuatro curvas. Sostienen la cabeza y el tronco y protegen la médula espinal.', dice(VERT)),
        ('Rib cage', 'Caja torácica', 'Cavea thoracis', 'f', 'Twelve pairs of ribs, the sternum and the thoracic vertebrae. It protects the heart and lungs and expands with every breath.', 'Doce pares de costillas, el esternón y las vértebras torácicas. Protege el corazón y los pulmones y se expande en cada respiración.', lambda x: es_('hueso', 'cartilago')(x) and dice(r'(?i)\brib\b|sternum|xiphoid|costal cartilage|^Vertebra T')(x)),
        ('Hand', 'Mano', 'Manus', 'f', 'Twenty-seven bones moved by muscles in the palm and by long tendons that come down from the forearm.', 'Veintisiete huesos movidos por músculos de la palma y por tendones largos que bajan del antebrazo.', lambda x: x['c'][0] > .2 and x['capa'] <= 7 and x['c'][2] - x['r'] < .82 and x['c'][2] < .85 and x['r'] < .09),
        ('Foot', 'Pie', 'Pes', 'm', 'Twenty-six bones form springy arches that absorb each step and give it back as push.', 'Veintiséis huesos forman arcos elásticos que amortiguan cada paso y lo devuelven como impulso.', lambda x: x['c'][0] > .02 and x['capa'] <= 7 and x['c'][2] < .085 and x['r'] < .15),
        ('Digestive system', 'Sistema digestivo', 'Systema digestorium', 'm', 'From mouth to rectum, some nine meters of tube plus the glands that empty into it.', 'Desde la boca hasta el recto, unos nueve metros de tubo más las glándulas que vierten en él.', lambda x: es_('digestivo')(x) and not dice('(?i)omentum')(x)),
        ('Urinary system', 'Sistema urinario', 'Systema urinarium', 'm', 'The kidneys filter about 180 liters of plasma a day and return almost all of it to the blood.', 'Los riñones filtran unos 180 litros de plasma al día y devuelven casi todo a la sangre.', es_('urinario'))]

if MUJER: CONJ.append(('Reproductive system', 'Sistema reproductor', 'Systema genitale femininum', 'm', 'Ovaries, uterine tubes, uterus and vagina, with the ligaments that hold them in the pelvis.', 'Ovarios, trompas, útero y vagina, con los ligamentos que los sostienen en la pelvis.', lambda x: es_('reproductor')(x) and x['c'][2] < .92))


def generar(L):
    """L = 0 inglés, 1 español. La numeración de nombres y piezas es la misma en los dos."""
    texto = bytearray(); visto = {}; bases = []; num = {}

    def ref(s):
        b = s.encode(); k = visto.get(b)
        if k is None: k = len(texto); visto[b] = k; texto.extend(b)
        return struct.pack('<IHH', k, len(b), 0)

    def base(nombre, la, d, sis, sexo, extra=('',) * 6, otro='', clave=None):
        sn = SIS[sis][L] if sis else ''; c = clave if clave is not None else ' ' + llano(f'{nombre} {la} {otro} {sn}')
        bases.append(b''.join(ref(x) for x in (nombre, la, d, sn, c, *extra)) + struct.pack('<I', SEXO[sexo])); return len(bases) - 1
    base('', '', '', '', 'm', clave='')
    for b in usadas:
        n = nom[b]; e = EN.get(b, {'en': b, 't': tex.get(b, {})}); t = tex.get(b, {}) if L else e.get('t', {}); a = (e['en'], n['es'])
        num[b] = base(a[L], n['la'], t.get('d', ''), n['sis'], n['sexo'], tuple(t.get(k, '') for k in 'oinarf'), a[1 - L])
    n = 3200; filas = [bytes(22)] * (n + 4)
    for x in meta:
        if x: filas[x['id']] = struct.pack('<HBBBBHHHHHHHH', num.get(x['base'], 0), {'': 0, 'l': 1, 'r': 2}[x['lado']], x['tej'], x['capa'], x['yaw'], q(x['c'][0], .36), q(x['c'][1], .17), q(x['c'][2], .004), min(65535, round(x['r'] * 20000)), q(x['p'][0], .36), q(x['p'][1], .17), q(x['p'][2], .004), x['pitch'])
    for k, p in enumerate(PELO): filas[n + k] = struct.pack('<HBBBBHHHHHHHH', base(p[L], p[2], p[4 + L], 'pelo', p[3], otro=p[1 - L]), 0, 31, 10, 0, q(0, .36), q(-.02, .17), q(p[6], .004), round((.13 if k < 3 else .9) * 20000), q(0, .36), q((-.08, -.093, -.088, -.12)[k], .17), q((1.70, 1.615, 1.6, 1.25)[k], .004), 0)
    mt = b''
    for c, m in zip(MICRO, micro):
        x = m if L else micro_en.get(c, m); i = base(x['titulo'], '', x.get('texto', ''), 'micro', 'm', clave='')
        for p in x['partes']: base(p['nombre'], p.get('latin', ''), p['texto'], 'micro', 'm', clave='')
        assert len(x['partes']) == len(m['partes']); mt += struct.pack('<HHI', i, len(m['partes']), round(m['escala_um']))
    gr = b''
    for c in CONJ:
        ids = [x['id'] for x in meta if x and x['base'] != 'Prenda' and c[6](x)]; b = base(c[L], c[2], c[4 + L], 'conjunto', c[3], otro=c[1 - L]); gr += struct.pack(f'<HH{len(ids)}H', b, len(ids), *ids)
        if L == 0: print('  ', c[0], len(ids))
    crudo = struct.pack('<8I', 0x58495548, len(filas), len(bases), len(micro), n, len(texto), len(CONJ), 0) + b''.join(filas) + b''.join(bases) + mt + bytes(texto) + gr; s = io.BytesIO()
    with gzip.GzipFile(fileobj=s, mode='wb', compresslevel=9, mtime=0) as g: g.write(crudo)
    (R / f'assets/datos/{"f/" if MUJER else ""}indice_{("en", "es")[L]}.gz.bin').write_bytes(s.getvalue()); print(len(filas), 'piezas', len(bases), 'nombres', len(crudo), '→', len(s.getvalue()), 'B; pelo desde', n)


generar(0); generar(1)
