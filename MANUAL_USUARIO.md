# Manual de Usuario — LuzRitmo

Esta guia explica paso a paso como conectar el hardware DMX512 de forma segura, instalar y abrir `LuzRitmo.exe`, conectar dispositivos moviles por Wi-Fi y sincronizar la iluminacion con musica.

---

## 1. Seguridad electrica y conexion del hardware

Antes de energizar el equipo, verifica cuidadosamente las conexiones electricas para evitar danos en las tiras LED o en el decodificador.

### A. Alimentacion estricta DC 5V y polaridad (`DC1+` / `DC1-`)
> **ADVERTENCIA ELECTRICA:** Si utilizas tiras LED de **5 Voltios (DC 5V)**, nunca conectes una fuente de 12V o 24V, ya que provocara dano inmediato e irreversible en los LEDs.

1. Confirma en la etiqueta de la fuente de alimentacion que la salida sea exactamente **5V DC**.
2. Conecta el conductor positivo (**+5V**) al borne **`DC1+`** (o `V+`) de entrada de alimentacion del decodificador DMX de 24 canales.
3. Conecta el conductor negativo (**GND / -**) al borne **`DC1-`** (o `V-`).
4. Verifica que la polaridad no este invertida antes de conectar la fuente a la red electrica.

### B. Conexion de tiras LED (`OUTPUT 1` a `OUTPUT 6`)
El decodificador de 24 canales dispone de **6 salidas independientes** (`OUTPUT 1` a `OUTPUT 6`), cada una con 4 canales (Rojo, Verde, Azul y Blanco):
- El conductor positivo comun de la tira LED (**Anodo Comun `V+`**) se conecta al borne **`V+`** de la salida.
- Los conductores de color se conectan a los canales de la salida correspondiente:
  - **OUTPUT 1:** Canales `1` (Rojo), `2` (Verde), `3` (Azul) y `4` (Blanco).
  - **OUTPUT 2 a OUTPUT 6:** Canales `5` a `24` siguiendo el mismo orden.
- Si al seleccionar Rojo en pantalla se ilumina otro color, puedes corregir el mapeo desde la pestana **Configuracion** (por ejemplo, cambiando `RGBW` a `GRBW`) sin modificar el cableado.

### C. Direccion DMX `A001` y cable de senal
1. Configura la pantalla digital del decodificador en modo **`A001`** (direccion inicial DMX 1).
2. Conecta la interfaz USB `uDMX` a un puerto USB de la computadora y el cable DMX (`D+`, `D-`, `GND`) a la entrada `DMX IN` del decodificador.
3. Si los canales no responden al mover los controles, verifica la conexion de `GND` e invierte entre si los conductores `D+` y `D-` en la entrada del decodificador.

---

## 2. Descarga y ejecucion de `LuzRitmo.exe`

1. Descarga el archivo **`LuzRitmo-Windows-x64.zip`** completo desde la seccion **Releases** en GitHub.
2. Extrae todo el contenido del archivo `.zip` en una carpeta local (clic derecho -> *Extraer todo*). No ejecutes el programa directamente dentro del archivo comprimido.
3. Abre la carpeta extraida y ejecuta **`LuzRitmo.exe`**.

### Aviso de Windows SmartScreen y permisos de Administrador
Al ser una aplicacion independiente sin certificado comercial, Windows puede mostrar la pantalla **Windows protegio su PC**:
1. Haz clic en **Mas informacion**.
2. Selecciona **Ejecutar de todas formas**.
3. Cuando aparezca la ventana de Control de Cuentas de Usuario (UAC), selecciona **Si** para permitir la configuracion del puerto `8090` en el Firewall y el acceso a la interfaz USB.

Al iniciar, se abrira una ventana de consola y el navegador mostrara automaticamente `http://127.0.0.1:8090`. Manten abierta la ventana de consola mientras utilizas el sistema; al cerrarla, todos los canales DMX se apagaran automaticamente.

---

## 3. Control desde celular o tablet por Wi-Fi

1. Conecta el celular o tablet a la **misma red Wi-Fi** que la computadora.
2. Consulta la direccion LAN que aparece en la ventana de consola o en la pestana **Configuracion** (formato `http://<IP-local>:8090`).
3. Ingresa esa direccion en el navegador del dispositivo movil para operar la consola de forma remota.

---

## 4. Sincronizacion con musica

### Opcion 1: Spotify, YouTube y aplicaciones de escritorio (WASAPI)
1. Reproduce musica en Spotify, YouTube o cualquier aplicacion en la computadora.
2. En la pestana **Musica + Luces**, presiona **Spotify / YouTube / PC (1 Clic)**.
3. Si utilizas varias salidas de audio (bocinas, audifonos o dispositivos Bluetooth conectados a la PC), selecciona la salida activa en el selector **Salida de Windows (Spotify/YT)**.

### Opcion 2: Audio por Bluetooth
- Si el audio se envia desde la computadora hacia una bocina Bluetooth, selecciona dicha bocina en el selector **Salida de Windows (Spotify/YT)** y activa la captura de audio del sistema.
- Si el audio suena en una bocina externa independiente a la PC, utiliza **Microfono en Vivo**, guarda silencio durante 2 segundos y presiona **Calibrar Ruido (2s)** para ajustar automaticamente la puerta de ruido.

### Opcion 3: Reproductor local integrado
- Selecciona **Cargar MP3 / WAV** o arrastra los archivos de audio al area del reproductor y presiona **Reproducir**.

---

## 5. Personalizacion de las 6 salidas (`OUT 1` a `OUT 6`)

En la seccion **3. Personalizacion Individual y por Conjuntos** dentro de **Musica + Luces**:
- **Un color fijo por tira (solo intensidad):** Selecciona el color deseado en *Color Fijo* y configura *Comportamiento Color* en **1 Color Fijo**. La tira mantendra ese color y solo variara su brillo segun el sonido.
- **Separacion por frecuencias:** Asigna frecuencias independientes a cada salida (por ejemplo, `OUT 1–2` en *Bajos / Bombo*, `OUT 3–4` en *Medios / Voces* y `OUT 5–6` en *Agudos / Brillo*).
- **Edicion por grupos y combinaciones:** Utiliza los botones de combinacion rapida o la barra *Editar Conjunto* para modificar grupos `A`, `B`, `C`, impares o pares simultaneamente.

---

## 6. Resolucion de problemas frecuentes

| Sintoma | Accion recomendada |
| :--- | :--- |
| Estado **uDMX Sin conexion** | Desconecta y reconecta el adaptador USB. Cierra cualquier otro software DMX (como QLC+) que pueda estar usando el dispositivo. |
| Las luces no responden a la musica | Verifica que **BLACKOUT** este desactivado y que el control **MAESTRO** sea mayor que `0%`. En modo microfono, ejecuta **Calibrar Ruido (2s)**. |
| No se puede abrir desde el celular | Confirma que ambos dispositivos compartan la misma red Wi-Fi y que el programa se haya ejecutado con permisos de Administrador para habilitar el puerto `8090` en el Firewall. |
| Los colores rojo y verde aparecen invertidos | Abre la pestana **Configuracion**, cambia el orden de esa salida de `RGBW` a `GRBW` y guarda la configuracion. |
