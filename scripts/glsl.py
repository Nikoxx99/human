"""Reúne app/glsl/*.glsl en app/glsl_*.blood. `//@ nombre` incluye otro archivo."""
import os, re
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'); G = os.path.join(D, 'glsl')
leer = lambda n: open(os.path.join(G, n + '.glsl'), encoding='utf8').read()
def armar(n):
    s = leer(n)
    return re.sub(r'^//@ (\w+)$', lambda m: armar(m[1]).rstrip(), s, flags=re.M)
def limpio(s):
    s = re.sub(r'[ \t]+//(?!@).*$', '', s, flags=re.M); s = re.sub(r'^//.*\n', '', s, flags=re.M); return s
# luz_f se genera dos veces: la versión ligera compila en un segundo y dibuja mientras termina la completa
VARIAS = {'luz_ligera_f': ('luz_f', '#define LIGERA\n')}
P = ['geo_v', 'lleno_v', 'geo_f', 'sombra_f', 'liso_f', 'pelo_v', 'pelo_f', 'toque_f', 'luz_f', 'luz_ligera_f', 'fantasma_f', 'acumular_f', 'brillo_f', 'final_f']
o = '/// Generado por scripts/glsl.py a partir de app/glsl. No editar.\nnamespace hum_app\n'
for n in P:
    de, pre = VARIAS.get(n, (n, '')); s = '#version 300 es\n' + pre + limpio(armar(de)); assert '$' not in s and '\\' not in s and '"""' not in s
    o += f'\npub fn glsl_{n}() -> str {{\n    """\n' + ''.join(('    ' + l if l.strip() else '') + '\n' for l in s.rstrip().split('\n')) + '    """\n}\n'
f = os.path.join(D, 'glsl.blood')
if not os.path.exists(f) or open(f, encoding='utf8').read() != o:
    t = f'{f}.{os.getpid()}'; open(t, 'w', encoding='utf8', newline='\n').write(o); os.replace(t, f)
print(len(o))
