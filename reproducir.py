"""Reproduce de principio a fin los artefactos de la memoria con un solo comando.

    python reproducir.py                 # todo (incluye las diez replicas de E1)
    python reproducir.py --sin-replicas  # omite las replicas (la parte mas lenta)

Todo se ejecuta sobre datos sinteticos y un gemelo digital basado en simulacion; no se
conecta a ningun servidor. Al final ejecuta las pruebas y escribe MANIFIESTO_SHA256.txt.
"""
import argparse, hashlib, os, subprocess, sys, time

RAIZ = os.path.dirname(os.path.abspath(__file__))
PASOS = [
    ('Catalogo de 40 controles', [sys.executable, '-m', 'comun.construir_catalogo']),
    ('Correspondencia con CIS Benchmark', [sys.executable, '-m', 'comun.correspondencia_cis']),
    ('Puntuacion CCSS de los controles', [sys.executable, '-m', 'comun.ccss']),
    ('Historico sintetico v1.0 (semilla 2026)', [sys.executable, '-m', 'comun.generador_sintetico']),
    ('Evaluacion fuera de linea, umbral y congelacion', [sys.executable, '-m', 'experimentos.evaluacion_fuera_de_linea']),
    ('Sensibilidad a la auditoria y exploratorio v0.2/v1.0', [sys.executable, '-m', 'experimentos.sensibilidad_auditoria']),
    ('Piloto E1 en el gemelo digital', [sys.executable, '-m', 'experimentos.piloto_e1']),
    ('Piloto E2 en replicas simuladas', [sys.executable, '-m', 'experimentos.piloto_e2']),
    ('Replicas de E1 (semillas 2027-2036)', [sys.executable, '-m', 'experimentos.replicas_e1']),
    ('Figuras de resultados', [sys.executable, '-m', 'experimentos.figuras_resultados']),
    ('Diagramas', [sys.executable, '-m', 'experimentos.figuras_diagramas']),
    ('Pruebas automaticas', [sys.executable, '-m', 'pytest', '-q', 'pruebas']),
]
INCLUIR = ('resultados', 'comun/catalogo_controles_mvp.csv', 'comun/correspondencia_cis.csv', 'validacion_catalogo')

def manifiesto(ruta=os.path.join(RAIZ, 'MANIFIESTO_SHA256.txt')):
    filas = []
    for base in INCLUIR:
        p = os.path.join(RAIZ, base)
        archivos = [p] if os.path.isfile(p) else [os.path.join(d, f) for d, _, fs in os.walk(p) for f in fs]
        for a in archivos:
            if '__pycache__' in a or a.endswith(('.py', '.DS_Store')): continue
            h = hashlib.sha256(open(a, 'rb').read()).hexdigest()
            filas.append(f'{h}  {os.path.relpath(a, RAIZ)}')
    with open(ruta, 'w') as f: f.write('\n'.join(sorted(filas, key=lambda x: x[66:])) + '\n')
    return len(filas)

def main():
    a = argparse.ArgumentParser(); a.add_argument('--sin-replicas', action='store_true'); x = a.parse_args()
    os.chdir(RAIZ); t0 = time.time()
    for nombre, cmd in PASOS:
        if x.sin_replicas and 'replicas_e1' in cmd[-1]: continue
        t = time.time(); print(f'== {nombre}', flush=True)
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL if 'pytest' not in cmd else None)
        if r.returncode: sys.exit(f'Fallo en: {nombre}')
        print(f'   {time.time() - t:.0f} s', flush=True)
    print(f'Manifiesto: {manifiesto()} archivos con SHA-256 | total {time.time() - t0:.0f} s')

if __name__ == '__main__':
    main()
