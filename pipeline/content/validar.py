"""Valida el contenido del atlas. Uso: uv run --no-project python validar.py [za.json]."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys
import unicodedata

BASE = Path(__file__).resolve().parent
FUENTE = BASE.parents[1] / "work" / "za.json"
# Permite comprobar el inventario también en un checkout sin la exportación 3D.
HUELLA = "ffdc26144c667329a25ba5d2caa84beacdb433aa44db30e7100e8d5c387acc45"
SISTEMAS = set("""
hueso diente cartilago ligamento articulacion musculo tendon fascia arteria vena
corazon linfatico nervio cerebro ojo oido respiratorio digestivo urinario
reproductor endocrino piel pelo una
""".split())
PARCIALES = {"arteria", "vena", "ligamento", "linfatico", "cerebro", "fascia", "tendon"}
CAMPOS = {"musculo": "doina", "arteria": "dr", "vena": "dr", "nervio": "df"}
# Dos grafías por segmento vascular, y dos mallas del conducto medular.
ALIAS = (
    {"Insular branches of middle cerebral artery (M2)",
     "Insular branches of middle cerebral artery (M2-segment)"},
    {"Middle cerebral artery (M3 segment)", "Middle cerebral artery (M3-segment)"},
    {"Central canal", "Central canal'"},
)
PRINCIPALES = set("""Anterior cruciate ligament
Posterior cruciate ligament
Anterior longitudinal ligament
Inguinal ligament
Anterior talofibular ligament
Abdominal aorta
Ascending aorta
Brachial artery
Coeliac trunk
Coronary sinus
External carotid artery
Femoral artery
Femoral vein
Great saphenous vein
Hepatic portal vein
Inferior vena cava (abdominal part)
Internal carotid artery
Internal jugular vein
Left coronary artery
Left pulmonary artery
Middle cerebral artery (M1-segment)
Anterior cerebral artery
Posterior cerebral artery
Pulmonary trunk
Radial artery
Right coronary artery
Superior mesenteric artery
Superior vena cava
Ulnar artery
Vertebral artery
Left lobe of thymus
Right lobe of thymus
Palatine tonsil
Spleen
Angular gyrus
Central sulcus
Corpus callosum
Flocculus
Hippocampus
Hypothalamus
Medulla oblongata
Midbrain
Pons
Postcentral gyrus
Precentral gyrus
Thalamus""".splitlines())
ERRORES = re.compile(
    r"\b(?:musculos?|cartilagos?|vertebras?|capsulas?|claviculas?|escapulas?|"
    r"humero|femur|fibulas?|biceps|triceps|olecranon|rotula|cuadriceps|"
    r"articulacion|flexion|extension|rotacion|aduccion|abduccion|supinacion|"
    r"insercion|inervacion|contraccion|tendon|region|angulo|angulos|linea|"
    r"iliac[oa]s?|ciatic[oa]s?|toracic[oa]s?|hepatica[s]?|carotidas?|"
    r"glute[oa]s?|optico|oidos?|corazon|valvulas?|ventriculos?|aortic[oa]s?|"
    r"medula|encefalo|nucleos?|lobulos?|glandulas?|higado|esofago|estomago|"
    r"pulmon|traquea|pancreas|riñon|ureter|masétero|longísmo|farínge|fibularo)\b",
    re.IGNORECASE,
)


def sin_repetidas(pares):
    resultado = {}
    for clave, valor in pares:
        if clave in resultado:
            raise ValueError(f"Clave JSON repetida: {clave!r}")
        resultado[clave] = valor
    return resultado


def leer(ruta):
    datos = json.loads(ruta.read_text(encoding="utf-8"), object_pairs_hook=sin_repetidas)
    if not isinstance(datos, dict):
        raise ValueError(f"{ruta.name} debe contener un objeto JSON")
    return datos


def inventario(ruta):
    claves, laterales, obligatorias = set(), set(), set()
    for obj in leer(ruta)["objs"]:
        nombre = obj["name"].strip()
        cols = set(obj["cols"])
        if "2: Muscular insertions" in cols or re.search(r"\.[oe]", nombre):
            continue
        clave = re.sub(r"\.[lr]$", "", nombre)
        if clave in {"????????", "?x"}:
            continue
        claves.add(clave)
        if nombre != clave:
            laterales.add(clave)
        if cols.intersection({"1: Skeletal system", "8: Visceral systems",
                              "9: Regions of human body", "Heart"}):
            obligatorias.add(clave)
    return claves, laterales, obligatorias


def validar(nombres, textos, fuente):
    fallos = []
    necesarias = PRINCIPALES.copy()
    laterales = set()
    if fuente is not None:
        claves, laterales, extras = inventario(fuente)
        necesarias.update(extras)
        for k in sorted(claves - nombres.keys()):
            fallos.append(f"Falta el nombre de {k}")
        for k in sorted(nombres.keys() - claves):
            fallos.append(f"Nombre ajeno al atlas: {k}")
    else:
        huella = hashlib.sha256("\n".join(sorted(nombres)).encode()).hexdigest()
        if huella != HUELLA:
            fallos.append("Cambió el inventario. Compruébalo con la exportación za.json")
    if len(textos) < 900:
        fallos.append("Hay menos de 900 fichas")
    for k in sorted(textos.keys() - nombres.keys()):
        fallos.append(f"Ficha huérfana: {k}")
    indices = defaultdict(set)
    totales, cobertura = Counter(), Counter()
    pares = set()

    def cadena(k, campo, valor):
        if not isinstance(valor, str) or not valor.strip():
            fallos.append(f"{k}.{campo}: se esperaba texto no vacío")
            return False
        if (valor.strip() != valor or re.search(r"\s{2,}|[\x00-\x1f�]", valor)
                or unicodedata.normalize("NFC", valor) != valor):
            fallos.append(f"{k}.{campo}: espaciado o codificación incorrectos")
        if campo != "la":
            for error in ERRORES.finditer(valor):
                fallos.append(f"{k}.{campo}: revisa {error.group()!r}")
        if campo in ("es", "la", "d"):
            indices[campo, valor.casefold()].add(k)
        return True

    for k, n in nombres.items():
        if not isinstance(n, dict) or n.keys() != {"es", "la", "sexo", "sis"}:
            fallos.append(f"{k}: campos de nombre incorrectos")
            continue
        sistema = n["sis"]
        if not isinstance(sistema, str) or sistema not in SISTEMAS:
            fallos.append(f"{k}: sistema desconocido")
            continue
        totales[sistema] += 1
        if sistema not in PARCIALES:
            necesarias.add(k)
        if n["sexo"] not in ("m", "f", "mp", "fp"):
            fallos.append(f"{k}: género o número no admitido")
        if cadena(k, "es", n["es"]):
            if not n["es"][0].isupper() or re.search(r"[?*]|\.([lr])$", n["es"]):
                fallos.append(f"{k}: nombre español sin normalizar")
            if k in laterales and re.search(r"\b(?:izquierd|derech)[ao]s?\b", n["es"]):
                fallos.append(f"{k}: lado redundante en el nombre")
        cadena(k, "la", n["la"])
        if k not in textos:
            continue
        ficha = textos[k]
        if not isinstance(ficha, dict) or ficha.keys() != set(CAMPOS.get(sistema, "d")):
            fallos.append(f"{k}: campos de ficha incorrectos para {sistema}")
            continue
        cobertura[sistema] += 1
        par = re.search(r" nerve \(([IVX]+)\)$", k)
        if sistema == "nervio" and par:
            pares.add(par.group(1))
        for campo, valor in ficha.items():
            if not cadena(k, campo, valor):
                continue
            if campo == "d":
                if not 120 <= len(valor) <= 320:
                    fallos.append(f"{k}: descripción de {len(valor)} caracteres")
                if not valor.endswith(".") or not 1 <= valor.count(".") <= 3:
                    fallos.append(f"{k}: se esperan de una a tres frases completas")
            elif len(valor) > 110 or valor.endswith("."):
                fallos.append(f"{k}.{campo}: más de 110 caracteres o punto final")
    for k in sorted(necesarias - textos.keys()):
        fallos.append(f"Falta ficha obligatoria: {k}")
    if pares != set("I II III IV V VI VII VIII IX X XI XII".split()):
        fallos.append("Faltan fichas de pares craneales")
    for sistema in SISTEMAS - totales.keys():
        fallos.append(f"Falta el sistema {sistema}")
    for (campo, _), grupo in indices.items():
        if len(grupo) > 1 and (campo == "d" or grupo not in ALIAS):
            fallos.append(f"{campo} duplicado: {sorted(grupo)}")
    for grupo in ALIAS:
        if grupo <= nombres.keys() and len({str(nombres[k].get("es")) for k in grupo
                                           if isinstance(nombres[k], dict)}) > 1:
            fallos.append(f"Nombres discordantes para la misma estructura: {sorted(grupo)}")
    return fallos, totales, cobertura


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("atlas", nargs="?", type=Path, default=FUENTE if FUENTE.exists() else None)
    args = cli.parse_args()
    try:
        nombres = leer(BASE / "nombres.json")
        textos = leer(BASE / "textos.json")
        fallos, totales, cobertura = validar(nombres, textos, args.atlas)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"No se pudo validar: {exc}", file=sys.stderr)
        return 1
    for sistema in sorted(totales):
        print(f"{sistema:15} {cobertura[sistema]:4} / {totales[sistema]}")
    print(f"{len(textos)} fichas, {len(nombres)} nombres, {len(fallos)} errores")
    for fallo in fallos:
        print(fallo, file=sys.stderr)
    return int(bool(fallos))


if __name__ == "__main__":
    raise SystemExit(main())
