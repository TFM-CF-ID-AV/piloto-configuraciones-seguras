"""Comprueba en ambos sentidos la correspondencia entre las citas de la memoria y su lista de referencias.

Uso: python herramientas/verificar_citas.py memoria.docx

Lee el .docx sin dependencias externas: las entradas son los parrafos con estilo de bibliografia y el
cuerpo es el texto anterior al titulo "Referencias bibliograficas" (sin indices). Informa de:
  - referencias que no se citan en el texto;
  - citas (autor y anio) que no tienen entrada en la lista (revisar los posibles falsos positivos).
Sale con codigo 1 si encuentra alguna discrepancia.
"""
import html, re, sys, unicodedata, zipfile

def parrafos(docx):
    x = zipfile.ZipFile(docx).read('word/document.xml').decode('utf-8')
    for p in re.findall(r'<w:p\b(?:[^>]*/>|[^>]*>.*?</w:p>)', x, re.S):
        est = re.search(r'<w:pStyle w:val="([^"]*)"', p)
        txt = ''.join(html.unescape(t) for t in re.findall(r'<w:t(?:\s[^>]*)?>([^<]*)</w:t>', p))
        yield (est.group(1) if est else ''), txt

def norm(s):
    return unicodedata.normalize('NFC', s)

ANIO = r'(?:(?:19|20)\d{2}[a-z]?|s\. f\.)'
IGNORAR = {'Windows Server', 'Server'}   # nombres de producto seguidos de un anio

def clave_ref(entrada):
    m = re.match(r'(.+?)\s\((' + ANIO + r')\)\.', entrada)
    if not m: return None
    autores, anio = m.group(1), m.group(2)
    if re.match(r'^[^,]+, [A-Z]', autores):              # persona: Apellido, I.
        return autores.split(',')[0].strip(), anio, False
    return re.sub(r'\.$', '', autores).strip(), anio, True   # autor institucional

def alias(cuerpo, nombre):
    """Siglas introducidas en el texto como 'Nombre [SIGLA]' o 'Nombre (SIGLA'."""
    out = {nombre}
    for m in re.finditer(re.escape(nombre) + r' [\[(]([A-Z][A-Za-z]+(?: e [A-Z]+)?)[\],]', cuerpo):
        out.add(m.group(1))
    partes = re.split(r' (?:y|e) ', nombre)
    if len(partes) > 1:
        out.add(partes[0]); siglas = []
        for parte in partes:
            m = re.search(re.escape(parte) + r' \[([A-Z][A-Za-z]+)\]', cuerpo)
            if m: siglas.append(m.group(1))
        if siglas:
            out.add(siglas[0])
            if len(siglas) == len(partes): out.update({' y '.join(siglas), ' e '.join(siglas)})
    return out

def citada(cuerpo, nombres, anio):
    for n in nombres:
        if re.search(re.escape(n) + r'[^()]{0,90}?\(?[^()]{0,60}?' + re.escape(anio) + r'(?!\w)', cuerpo):
            return True
    return False

def citas(cuerpo):
    out = set()
    for grupo in re.findall(r'\(([^()]*' + ANIO + r'[^()]*)\)', cuerpo):
        for trozo in grupo.split(';'):
            m = re.search(r"([A-ZÁÉÍÓÚÑ][\w’'\-]+(?:[ \-][\w’'\-.]+)*?)(?: et al\.)?,? (" + ANIO + r')\b', trozo.strip())
            if m: out.add((m.group(1).split(' y ')[0].strip(), m.group(2)))
    for m in re.finditer(r"([A-ZÁÉÍÓÚÑ][\w’'\-]+)(?: et al\.| (?:y|e) [A-ZÁÉÍÓÚÑ][\w’'\-]+(?: [A-Z][\w’'\-]+)?)? \((" + ANIO + r')\)', cuerpo):
        out.add((m.group(1), m.group(2)))
    return out

def main(docx):
    ps = [(e, norm(t)) for e, t in parrafos(docx)]
    refs = [t for e, t in ps if e.lower().startswith('bibliograf') and t.strip()]
    ini = max(i for i, (e, t) in enumerate(ps) if t.strip().startswith('Referencias bibliográficas'))
    cuerpo = '\n'.join(t for e, t in ps[:ini] if not e.upper().startswith(('TDC', 'TOC')) and 'ilustraciones' not in e.lower())
    claves = [clave_ref(r) for r in refs]
    malas = [r for r, c in zip(refs, claves) if c is None]
    nombres = {c: (alias(cuerpo, c[0]) if c[2] else {c[0]}) for c in claves if c}
    sin_cita = [r[:90] for r, c in zip(refs, claves) if c and not citada(cuerpo, nombres[c], c[1])]
    def conocida(a, y):
        return any(y == c[1] and any(a in n or n in a for n in nombres[c]) for c in nombres)
    sin_ref = sorted({(a, y) for a, y in citas(cuerpo) if a not in IGNORAR and not conocida(a, y)})
    print(f'Referencias en la lista: {len(refs)}')
    print(f'Entradas sin formato reconocible: {len(malas)}'); [print('  ', m[:90]) for m in malas]
    print(f'Referencias no citadas en el texto: {len(sin_cita)}'); [print('  ', s) for s in sin_cita]
    print(f'Citas candidatas sin entrada (revisar a mano; pueden ser falsos positivos): {len(sin_ref)}')
    for a, y in sin_ref: print(f'   {a} ({y})')
    return 1 if (malas or sin_cita or sin_ref) else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
