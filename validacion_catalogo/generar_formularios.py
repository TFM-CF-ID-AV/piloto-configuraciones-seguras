"""Genera los formularios de la validacion interna del catalogo.

- formulario_codificador_1.xlsx y formulario_codificador_2.xlsx: doble codificacion ciega
  de la correspondencia de cada control con NIST SP 800-53 Rev. 5. No muestran la
  asignacion del catalogo, para que la codificacion sea independiente.
- revision_ccss.xlsx: revision de los vectores CCSS propuestos para cada control.
"""
import csv, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

AQUI = os.path.dirname(os.path.abspath(__file__))
CAT = os.path.join(AQUI, '..', 'comun', 'catalogo_controles_mvp.csv')

SP80053 = [
 ('AC-2','Gestion de cuentas'),('AC-3','Aplicacion del control de acceso'),('AC-6','Minimo privilegio'),
 ('AC-7','Intentos de inicio de sesion fallidos'),('AC-11','Bloqueo de dispositivo'),('AC-12','Terminacion de sesion'),
 ('AC-14','Acciones permitidas sin identificacion o autenticacion'),('AC-17','Acceso remoto'),
 ('AU-2','Registro de eventos'),('AU-3','Contenido de los registros de auditoria'),('AU-4','Capacidad de almacenamiento de registros'),
 ('AU-5','Respuesta a fallos del registro de auditoria'),('AU-9','Proteccion de la informacion de auditoria'),
 ('AU-12','Generacion de registros de auditoria'),('CM-2','Configuracion de linea base'),('CM-6','Parametros de configuracion'),
 ('CM-7','Funcionalidad minima'),('CM-11','Software instalado por el usuario'),('CM-14','Componentes firmados'),
 ('IA-2','Identificacion y autenticacion de usuarios'),('IA-4','Gestion de identificadores'),('IA-5','Gestion de autenticadores'),
 ('SC-5','Proteccion frente a denegacion de servicio'),('SC-7','Proteccion de fronteras'),
 ('SC-8','Confidencialidad e integridad de la transmision'),('SC-10','Desconexion de red'),
 ('SC-13','Proteccion criptografica'),('SC-28','Proteccion de la informacion en reposo'),
 ('SI-2','Correccion de defectos'),('SI-7','Integridad de software, firmware e informacion'),('Otro','Otro control (indicar en notas)'),
]
CCSS_VALS = {'AV':['L','A','N'],'AC':['H','M','L'],'Au':['M','S','N'],'C':['N','P','C'],'I':['N','P','C'],'A':['N','P','C']}

hdr_font = Font(bold=True, color='FFFFFF'); hdr_fill = PatternFill('solid', fgColor='1F4E79')
borde = Border(*(Side(style='thin', color='A6A6A6'),)*4)
wrap = Alignment(wrap_text=True, vertical='top')

def cabecera(ws, cols, anchos):
    for i,(c,w) in enumerate(zip(cols,anchos),1):
        cell = ws.cell(row=1, column=i, value=c)
        cell.font, cell.fill, cell.alignment, cell.border = hdr_font, hdr_fill, wrap, borde
        ws.column_dimensions[cell.column_letter].width = w
    ws.freeze_panes = 'A2'

def leer_catalogo():
    with open(CAT, encoding='utf-8') as f:
        return list(csv.DictReader(f))

def formulario_codificador(n, filas):
    wb = Workbook()
    ins = wb.active; ins.title = 'Instrucciones'
    texto = [
     f'Formulario de doble codificacion - Codificador {n}',
     '',
     'Objetivo: asignar, para cada uno de los 40 controles del catalogo, el control de NIST SP 800-53 Rev. 5',
     'que el parametro desarrolla de forma principal.',
     '',
     'Reglas (son las que se describen en la memoria; no las cambieis):',
     '1. Trabajad solos. No consulteis al otro codificador ni el catalogo del bloque A.',
     '2. Decidid solo a partir del parametro y de su valor esperado.',
     '3. Elegid UN unico control en la columna E, con la lista desplegable.',
     '   Si dudais entre dos, elegid el que describe la funcion principal y anotad el otro en la columna F.',
     '4. Consultad la hoja "Catalogo SP 800-53" para ver el titulo de cada control.',
     '5. Rellenad vuestro nombre y la fecha abajo y devolved el fichero sin cambiar su estructura.',
     '',
     'Codificadores previstos: dos integrantes que no sean autores del catalogo (bloque A).',
     '',
     'Nombre del codificador:', 'Fecha:',
    ]
    for i,t in enumerate(texto,1):
        ins.cell(row=i, column=1, value=t)
    ins['A1'].font = Font(bold=True, size=14); ins.column_dimensions['A'].width = 110
    for r in (16,17):
        ins.cell(row=r, column=2).fill = PatternFill('solid', fgColor='FFF2CC'); ins.column_dimensions['B'].width = 40

    ws = wb.create_sheet('Codificacion')
    cabecera(ws, ['Id.','Plataforma','Parametro','Valor esperado','Control SP 800-53 asignado','Notas (segunda opcion, dudas)'],
             [7,20,50,38,24,45])
    for i,r in enumerate(filas, 2):
        vals = [r['id'], r['plataforma'], r['parametro'], r['valor_esperado'], None, None]
        for j,v in enumerate(vals,1):
            c = ws.cell(row=i, column=j, value=v); c.alignment, c.border = wrap, borde
        ws.cell(row=i, column=5).fill = PatternFill('solid', fgColor='FFF2CC')
    ref = wb.create_sheet('Catalogo SP 800-53')
    cabecera(ref, ['Control','Titulo'], [12,60])
    for i,(c,t) in enumerate(SP80053, 2):
        ref.cell(row=i, column=1, value=c); ref.cell(row=i, column=2, value=t)
    dv = DataValidation(type='list', formula1=f"='Catalogo SP 800-53'!$A$2:$A${len(SP80053)+1}", allow_blank=True,
                        showErrorMessage=True, errorTitle='Valor no valido', error='Elegid un control de la lista.')
    ws.add_data_validation(dv); dv.add(f'E2:E{len(filas)+1}')
    out = os.path.join(AQUI, f'formulario_codificador_{n}.xlsx'); wb.save(out); return out

def formulario_ccss(filas):
    wb = Workbook()
    ins = wb.active; ins.title = 'Instrucciones'
    texto = [
     'Revision de los vectores CCSS (NISTIR 7502)',
     '',
     'Cada fila trae un vector propuesto con las seis metricas base del CCSS:',
     'AV vector de acceso (L local, A red adyacente, N red); AC complejidad (H alta, M media, L baja);',
     'Au autenticacion (M multiple, S unica, N ninguna); C, I, A impacto en confidencialidad, integridad',
     'y disponibilidad (N ninguno, P parcial, C completo).',
     '',
     '1. Revisad cada metrica. Si estais de acuerdo, dejad "Si" en la columna "De acuerdo".',
     '2. Si no, poned "No" y escribid el valor que proponeis en las columnas de la derecha.',
     '3. Las puntuaciones finales se recalculan con la ecuacion base del CCSS a partir de vuestra revision.',
     '',
     'Revisor:', 'Fecha:',
    ]
    for i,t in enumerate(texto,1): ins.cell(row=i, column=1, value=t)
    ins['A1'].font = Font(bold=True, size=14); ins.column_dimensions['A'].width = 110
    ws = wb.create_sheet('Vectores')
    cols = ['Id.','Parametro','AV','AC','Au','C','I','A','De acuerdo','AV rev.','AC rev.','Au rev.','C rev.','I rev.','A rev.','Motivo']
    cabecera(ws, cols, [7,48,6,6,6,6,6,6,11,8,8,8,8,8,8,40])
    for i,r in enumerate(filas,2):
        vals=[r['id'],r['parametro'],r['ccss_av'],r['ccss_ac'],r['ccss_au'],r['ccss_c'],r['ccss_i'],r['ccss_a'],'Si']
        for j,v in enumerate(vals,1):
            c=ws.cell(row=i,column=j,value=v); c.alignment, c.border = wrap, borde
        ws.cell(row=i,column=9).fill = PatternFill('solid', fgColor='FFF2CC')
    dv = DataValidation(type='list', formula1='"Si,No"', allow_blank=False); ws.add_data_validation(dv); dv.add(f'I2:I{len(filas)+1}')
    for col,(k,opts) in zip('JKLMNO', CCSS_VALS.items()):
        d = DataValidation(type='list', formula1='"'+','.join(opts)+'"', allow_blank=True); ws.add_data_validation(d)
        d.add(f'{col}2:{col}{len(filas)+1}')
    out = os.path.join(AQUI, 'revision_ccss.xlsx'); wb.save(out); return out

if __name__ == '__main__':
    filas = leer_catalogo()
    for n in (1,2): print(formulario_codificador(n, filas))
    print(formulario_ccss(filas))
