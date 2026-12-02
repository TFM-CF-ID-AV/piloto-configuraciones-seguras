"""Correspondencia de los 40 controles del catalogo con recomendaciones CIS Benchmark.

Los identificadores y perfiles se verificaron el 2026-12-02 contra implementaciones publicas
de referencia que declaran la version del benchmark que siguen (ansible-lockdown):
  - Windows-2022-CIS, release 4.2.0 (08-10-2026): CIS Microsoft Windows Server 2022 Benchmark v4.0.0 (23-05-2025).
  - RHEL9-CIS, release 2.5.0 (01-12-2026): CIS Red Hat Enterprise Linux 9 Benchmark v2.0.0.
No se consulto el PDF oficial de CIS (requiere registro). Existen versiones posteriores para
Windows Server 2022 (v5.0.0 y v5.1.0, 2026) cuyos identificadores pueden diferir.
"""
import csv, os

BENCH = {'W': ('CIS Microsoft Windows Server 2022 Benchmark', 'v4.0.0', '2025-05-23',
               'github.com/ansible-lockdown/Windows-2022-CIS (release 4.2.0)'),
         'L': ('CIS Red Hat Enterprise Linux 9 Benchmark', 'v2.0.0', 'no verificada',
               'github.com/ansible-lockdown/RHEL9-CIS (release 2.5.0)')}
# id: (recomendacion, perfil, valor recomendado, correspondencia, adaptacion)
CORR = {
 'W01': ('1.1.4', 'L1 DC y MS', '14 o mas caracteres', 'exacta', ''),
 'W02': ('1.1.5', 'L1 DC y MS', 'Habilitado', 'exacta', ''),
 'W03': ('1.1.2', 'L1 DC y MS', '365 dias o menos, distinto de 0', 'exacta', ''),
 'W04': ('1.2.2', 'L1 DC y MS', '5 intentos o menos, distinto de 0', 'exacta', ''),
 'W05': ('1.2.1', 'L1 DC y MS', '15 minutos o mas', 'exacta', ''),
 'W06': ('2.3.1.1', 'L1 MS', 'Deshabilitada', 'parcial', 'CIS la limita a servidores miembro; el catalogo la aplica tambien al controlador de dominio'),
 'W07': ('18.4.3', 'L1 DC y MS', 'Deshabilitado', 'exacta', ''),
 'W08': ('2.3.9.2', 'L1 DC y MS', 'Habilitado', 'exacta', ''),
 'W09': ('18.10.57.3.9.4', 'L1 DC y MS', 'Habilitado', 'exacta', ''),
 'W10': ('2.3.11.7', 'L1 DC y MS', 'Solo respuestas NTLMv2; rechazar LM y NTLM', 'exacta', ''),
 'W11': ('2.3.11.5', 'L1 DC y MS', 'Habilitado', 'exacta', ''),
 'W12': ('2.3.10.2', 'L1 MS', 'Habilitado (no permitir)', 'parcial', 'CIS la limita a servidores miembro; el catalogo la aplica a todos los roles'),
 'W13': ('17.5.4', 'L1 DC y MS', 'Exito y error', 'exacta', ''),
 'W14': ('17.7.1', 'L1 DC y MS', 'Incluir exito', 'exacta', ''),
 'W15': ('17.2.6', 'L1 DC y MS', 'Exito y error', 'exacta', ''),
 'W16': ('18.10.26.2.2', 'L1 DC y MS', '196 608 KB o mas', 'exacta', ''),
 'W17': ('9.1.1', 'L1 DC y MS', 'Activado', 'exacta', ''),
 'W18': ('5.2', 'L2 MS', 'Deshabilitado', 'parcial', 'En controladores de dominio corresponde a 5.1 (L1 DC); el catalogo lo exime en servidores con funcion de impresion'),
 'W19': ('2.3.1.3', 'L1 DC y MS', 'Cuenta renombrada', 'exacta', ''),
 'W20': ('18.10.8.3', 'L1 DC y MS', 'Habilitado: todas las unidades', 'exacta', ''),
 'L01': ('5.1.20', 'L1 Server', 'PermitRootLogin no', 'exacta', ''),
 'L02': ('5.1.19', 'L1 Server', 'PermitEmptyPasswords no', 'exacta', ''),
 'L03': ('5.1.16', 'L1 Server', 'MaxAuthTries 4 o menos', 'exacta', ''),
 'L04': ('5.1.9', 'L1 Server', 'ClientAliveInterval y ClientAliveCountMax configurados', 'parcial', 'El catalogo fija ClientAliveInterval > 0 y ClientAliveCountMax <= 3 (la implementacion de referencia usa 15 y 3)'),
 'L05': ('5.1.15', 'L1 Server', 'LogLevel INFO o VERBOSE', 'exacta', ''),
 'L06': ('5.3.3.2.2', 'L1 Server', 'minlen 14 o mas', 'exacta', ''),
 'L07': ('5.4.1.1', 'L1 Server', 'PASS_MAX_DAYS 365 o menos', 'exacta', ''),
 'L08': ('5.3.3.1.1', 'L1 Server', 'deny 5 o menos', 'exacta', ''),
 'L09': ('1.3.1.5', 'L2 Server', 'enforcing', 'exacta', 'Perfil de nivel 2 incluido por su relevancia para el piloto'),
 'L10': ('4.1.2', 'L1 Server', 'Una unica utilidad de cortafuegos en uso', 'parcial', 'El catalogo fija firewalld habilitado y en ejecucion; CIS admite firewalld o nftables'),
 'L11': ('6.3.1.4', 'L2 Server', 'Habilitado y activo', 'exacta', 'Perfil de nivel 2 incluido por su relevancia para el piloto'),
 'L12': ('6.3.3.8', 'L2 Server', 'Reglas sobre ficheros de usuarios y grupos', 'parcial', 'El catalogo solo comprueba /etc/passwd y /etc/shadow; la recomendacion CIS abarca mas ficheros de identidad'),
 'L13': ('7.1.5', 'L1 Server', '0000 y propietario root', 'exacta', ''),
 'L14': ('3.3.1', 'L1 Server', 'net.ipv4.ip_forward = 0', 'exacta', 'No aplicable al rol pasarela (decision del catalogo)'),
 'L15': ('3.3.5', 'L1 Server', 'accept_redirects = 0', 'exacta', ''),
 'L16': ('2.1.15', 'L1 Server', 'Servicio telnet no en uso', 'exacta', ''),
 'L17': ('2.1.2', 'L1 Server', 'Servicio avahi no en uso', 'exacta', ''),
 'L18': ('1.1.2.1.2-1.1.2.1.4', 'L1 Server', 'nodev, nosuid y noexec en /tmp', 'exacta', 'Agrupa tres recomendaciones en un control'),
 'L19': ('1.6.1', 'L1 Server', 'Distinta de LEGACY', 'exacta', ''),
 'L20': ('1.2.1.2', 'L1 Server', 'gpgcheck = 1', 'exacta', ''),
}

def main(salida):
    campos = ['id', 'benchmark', 'version', 'fecha_version', 'recomendacion', 'perfil', 'valor_recomendado',
              'correspondencia', 'adaptacion', 'fuente_verificacion', 'fecha_consulta']
    with open(salida, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(campos)
        for cid, (rec, perf, val, corr, adap) in CORR.items():
            b, v, fv, fuente = BENCH[cid[0]]
            w.writerow([cid, b, v, fv, rec, perf, val, corr, adap, fuente, '2026-12-02'])
    return len(CORR)

if __name__ == '__main__':
    print(main(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'correspondencia_cis.csv')))
