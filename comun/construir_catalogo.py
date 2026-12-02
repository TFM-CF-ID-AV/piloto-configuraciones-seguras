"""Construye catalogo_controles_mvp.csv, fuente unica del catalogo de 40 controles.

Cada fila reune la definicion normativa (Anexo A de la memoria), la regla ejecutable
(valor de referencia, predicado, valor estricto y valor no conforme) y los mecanismos
de falso positivo admisibles. Ejecutar una vez; el CSV resultante se versiona.
"""
import csv, os

# tipo de predicado: igual | min | max | rango | distinto
# mecanismos: L=lectura erronea, A=fuente alternativa, E=valor mas estricto,
#             T=estado transitorio en mantenimiento (depende de un servicio), N=no aplicable por rol
C = [
# id, plat, familia, parametro, esperado, tipo, ref, estricto, no_conf, sp80053, sev, remed, mecanismos, no_aplica_rol, metodo
("W01","Windows Server 2022","Cuentas","Longitud minima de la contrasena","Al menos 14 caracteres","min","14","16","8","IA-5","Media","No","LAE","","secedit /export (MinimumPasswordLength)"),
("W02","Windows Server 2022","Cuentas","Requisitos de complejidad de la contrasena","Habilitado","igual","Habilitado","","Deshabilitado","IA-5","Media","No","LA","","secedit /export (PasswordComplexity)"),
("W03","Windows Server 2022","Cuentas","Vigencia maxima de la contrasena","Entre 1 y 365 dias","rango:1:365","365","90","0","IA-5","Baja","No","LAE","","secedit /export (MaximumPasswordAge)"),
("W04","Windows Server 2022","Bloqueo","Umbral de bloqueo de cuenta","Entre 1 y 5 intentos","rango:1:5","5","3","0","AC-7","Media","Si","LAE","","secedit /export (LockoutBadCount)"),
("W05","Windows Server 2022","Bloqueo","Duracion del bloqueo de cuenta","Al menos 15 minutos","min","15","30","5","AC-7","Baja","No","LAE","","secedit /export (LockoutDuration)"),
("W06","Windows Server 2022","Cuentas","Cuenta de invitado","Deshabilitada","igual","Deshabilitada","","Habilitada","AC-2","Alta","No","L","","Get-LocalUser Guest"),
("W07","Windows Server 2022","Servicios","Protocolo SMBv1 en el servidor","Deshabilitado","igual","Deshabilitado","","Habilitado","CM-7","Critica","No","L","","Get-SmbServerConfiguration"),
("W08","Windows Server 2022","Comunicaciones","Firma digital de las comunicaciones del servidor SMB (siempre)","Habilitada","igual","Habilitada","","Deshabilitada","SC-8","Alta","No","L","","Registro LanmanServer RequireSecuritySignature"),
("W09","Windows Server 2022","Autenticacion","Autenticacion a nivel de red para RDP","Requerida","igual","Requerida","","No requerida","IA-2","Alta","No","L","","Registro RDP-Tcp UserAuthentication"),
("W10","Windows Server 2022","Autenticacion","Nivel de autenticacion de LAN Manager","Solo NTLMv2, rechazar LM y NTLM","min","5","","2","IA-2","Alta","No","L","","Registro Lsa LmCompatibilityLevel"),
("W11","Windows Server 2022","Autenticacion","No almacenar el valor hash de LAN Manager","Habilitado","igual","Habilitado","","Deshabilitado","IA-5","Alta","No","L","","Registro Lsa NoLMHash"),
("W12","Windows Server 2022","Acceso anonimo","Enumeracion anonima de cuentas SAM","No permitida","igual","No permitida","","Permitida","AC-3","Media","No","L","","Registro Lsa RestrictAnonymousSAM"),
("W13","Windows Server 2022","Auditoria","Auditoria de inicio de sesion (Logon)","Exito y error","igual","Exito y error","","Sin auditoria","AU-2","Media","Si","LA","","auditpol /get /subcategory:Logon"),
("W14","Windows Server 2022","Auditoria","Auditoria de cambios en la directiva de auditoria","Exito","igual","Exito","","Sin auditoria","AU-2","Media","No","L","","auditpol /get /subcategory:Audit Policy Change"),
("W15","Windows Server 2022","Auditoria","Auditoria de administracion de cuentas de usuario","Exito y error","igual","Exito y error","","Sin auditoria","AU-2","Media","No","L","","auditpol /get /subcategory:User Account Management"),
("W16","Windows Server 2022","Registro de eventos","Tamano maximo del registro de seguridad","Al menos 196 608 KB","min","196608","1048576","20480","AU-4","Baja","Si","LAE","","Get-WinEvent -ListLog Security"),
("W17","Windows Server 2022","Cortafuegos","Firewall de Windows Defender, perfil de dominio","Activado","igual","Activado","","Desactivado","SC-7","Alta","No","LT","","Get-NetFirewallProfile -Name Domain"),
("W18","Windows Server 2022","Servicios","Servicio de cola de impresion en servidores sin funcion de impresion","Deshabilitado","igual","Deshabilitado","","Habilitado","CM-7","Media","No","LTN","impresion","Get-Service Spooler"),
("W19","Windows Server 2022","Cuentas","Cuenta de administrador integrada","Renombrada","igual","Renombrada","","Administrator","AC-2","Baja","No","L","","Get-LocalUser (SID -500)"),
("W20","Windows Server 2022","Medios extraibles","Reproduccion automatica en todas las unidades","Desactivada","igual","Desactivada","","Activada","CM-7","Baja","Si","LA","","Registro Explorer NoDriveTypeAutoRun"),
("L01","RHEL 9","SSH","Inicio de sesion de root por SSH","PermitRootLogin no","igual","no","","yes","AC-6","Alta","No","LA","","sshd -T | grep permitrootlogin"),
("L02","RHEL 9","SSH","Contrasenas vacias en SSH","PermitEmptyPasswords no","igual","no","","yes","IA-5","Critica","No","LA","","sshd -T | grep permitemptypasswords"),
("L03","RHEL 9","SSH","Intentos maximos de autenticacion","MaxAuthTries de 4 o menos","max","4","3","10","AC-7","Media","Si","LAE","","sshd -T | grep maxauthtries"),
("L04","RHEL 9","SSH","Desconexion de sesiones inactivas","ClientAliveInterval > 0 y ClientAliveCountMax <= 3","igual","activo","","inactivo","AC-12","Baja","No","LA","","sshd -T | grep clientalive"),
("L05","RHEL 9","SSH","Nivel de registro de SSH","LogLevel INFO o VERBOSE","igual","INFO","","QUIET","AU-2","Baja","No","LA","","sshd -T | grep loglevel"),
("L06","RHEL 9","Cuentas","Longitud minima de la contrasena","minlen de 14 o mas","min","14","16","8","IA-5","Media","No","LAE","","grep minlen /etc/security/pwquality.conf{,.d/*}"),
("L07","RHEL 9","Cuentas","Vigencia maxima de la contrasena","PASS_MAX_DAYS de 365 o menos","max","365","90","99999","IA-5","Baja","Si","LE","","grep PASS_MAX_DAYS /etc/login.defs"),
("L08","RHEL 9","Cuentas","Bloqueo por intentos fallidos","deny de 5 o menos en faillock","max","5","3","10","AC-7","Media","No","LE","","grep deny /etc/security/faillock.conf"),
("L09","RHEL 9","Control de acceso obligatorio","SELinux","Modo enforcing","igual","enforcing","","permissive","AC-3","Alta","No","LT","","getenforce"),
("L10","RHEL 9","Cortafuegos","Cortafuegos firewalld","Habilitado y en ejecucion","igual","activo","","inactivo","SC-7","Alta","No","LT","","systemctl is-enabled/is-active firewalld"),
("L11","RHEL 9","Auditoria","Servicio auditd","Habilitado y en ejecucion","igual","activo","","inactivo","AU-12","Alta","No","LT","","systemctl is-enabled/is-active auditd"),
("L12","RHEL 9","Auditoria","Reglas de auditoria sobre /etc/passwd y /etc/shadow","Presentes (escritura y atributos)","igual","presentes","","ausentes","AU-2","Media","No","L","","auditctl -l"),
("L13","RHEL 9","Permisos de ficheros","Permisos de /etc/shadow","0000 y propietario root","igual","0000 root","","0644 root","AC-3","Media","No","L","","stat -c '%a %U' /etc/shadow"),
("L14","RHEL 9","Red","Reenvio de paquetes IPv4","net.ipv4.ip_forward = 0","igual","0","","1","SC-7","Media","Si","LAN","pasarela","sysctl net.ipv4.ip_forward"),
("L15","RHEL 9","Red","Aceptacion de redirecciones ICMP","net.ipv4.conf.all.accept_redirects = 0","igual","0","","1","SC-7","Baja","No","LA","","sysctl net.ipv4.conf.all.accept_redirects"),
("L16","RHEL 9","Servicios","Paquete telnet-server","No instalado","igual","no instalado","","instalado","CM-7","Critica","No","L","","rpm -q telnet-server"),
("L17","RHEL 9","Servicios","Servicio avahi-daemon","Deshabilitado","igual","deshabilitado","","habilitado","CM-7","Baja","No","LT","","systemctl is-enabled avahi-daemon"),
("L18","RHEL 9","Sistema de ficheros","Opciones de montaje de /tmp","nodev, nosuid y noexec","igual","nodev,nosuid,noexec","","defaults","CM-6","Baja","No","L","","findmnt -no OPTIONS /tmp"),
("L19","RHEL 9","Criptografia","Politica criptografica del sistema","Distinta de LEGACY","distinto:LEGACY","DEFAULT","","LEGACY","SC-13","Alta","No","L","","update-crypto-policies --show"),
("L20","RHEL 9","Gestion de paquetes","Verificacion de firmas GPG en dnf","gpgcheck = 1","igual","1","","0","SI-7","Media","Si","L","","grep gpgcheck /etc/dnf/dnf.conf"),
]

# Vectores CCSS propuestos (AV, AC, Au, C, I, A) segun NISTIR 7502
CCSS = {
'W01':'N M N P P N','W02':'N M N P P N','W03':'N H N P N N','W04':'N M N P P N','W05':'N H N P N N',
'W06':'N L N P P N','W07':'N L N C C C','W08':'A M N P P N','W09':'N M N P P P','W10':'N M N P P N',
'W11':'N M N P P N','W12':'N L N P N N','W13':'L M S N P N','W14':'L M S N P N','W15':'L M S N P N',
'W16':'L H S N P N','W17':'N L N P P N','W18':'N M S P P N','W19':'N H N P N N','W20':'L H S P P N',
'L01':'N L N P P N','L02':'N L N C C C','L03':'N M N P P N','L04':'N H S P N N','L05':'L H S N P N',
'L06':'N M N P P N','L07':'N H N P N N','L08':'N M N P P N','L09':'N M N P P P','L10':'N L N P P N',
'L11':'L M S N C N','L12':'L M S N P N','L13':'L L S P P N','L14':'N M N P P N','L15':'A H N N P N',
'L16':'N L N C C P','L17':'A H N P N N','L18':'L M S N P N','L19':'N M N P P N','L20':'N M S P C N',
}

CAMPOS = ['id','plataforma','familia','parametro','valor_esperado','tipo_predicado','valor_referencia',
          'valor_estricto','valor_no_conforme','nist_sp800_53','nist_csf_2_0','iso_iec_27001_2022',
          'resolucion_sb_2021_2126','severidad_preliminar','remediable','mecanismos_fp','no_aplica_rol',
          'metodo_comprobacion','fuente_alternativa','depende_servicio',
          'ccss_av','ccss_ac','ccss_au','ccss_c','ccss_i','ccss_a']

def main(salida):
    filas = []
    for (cid,plat,fam,par,esp,tipo,ref,estr,nc,sp,sev,rem,mec,noap,met) in C:
        fuente = ''
        if 'A' in mec:
            fuente = 'GPO de dominio' if cid.startswith('W') else ('sshd_config.d' if fam=='SSH' else
                     ('sysctl.d' if fam=='Red' else 'pwquality.conf.d'))
        av,ac,au,cc,ii,aa = CCSS[cid].split()
        filas.append(dict(zip(CAMPOS,[cid,plat,fam,par,esp,tipo,ref,estr,nc,sp,'PR.PS-01','8.9','Art. 26',
                     sev,rem,mec,noap,met,fuente,'Si' if 'T' in mec else 'No',av,ac,au,cc,ii,aa])))
    with open(salida,'w',newline='',encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS); w.writeheader(); w.writerows(filas)
    return filas

if __name__ == '__main__':
    out = os.path.join(os.path.dirname(__file__), 'catalogo_controles_mvp.csv')
    f = main(out)
    from collections import Counter
    print('controles:', len(f))
    print('familias:', len({r['familia'] for r in f}),
          '| Windows:', len({r['familia'] for r in f if r['id'][0]=='W'}),
          '| RHEL:', len({r['familia'] for r in f if r['id'][0]=='L'}))
    print('mas numerosas:', Counter(r['familia'] for r in f).most_common(3))
    m = Counter(c for r in f for c in r['mecanismos_fp'])
    print('mecanismos:', dict(m), '| media por control:', sum(m.values())/len(f))
    print('severidad W:', Counter(r['severidad_preliminar'] for r in f if r['id'][0]=='W'))
    print('severidad L:', Counter(r['severidad_preliminar'] for r in f if r['id'][0]=='L'))
