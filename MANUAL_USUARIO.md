# Manual de Usuario — LuzRitmo

Bienvenido a **LuzRitmo**, tu sistema para controlar tiras LED DMX512 y sincronizarlas al ritmo de tu música (Spotify, YouTube, archivos MP3 o micrófono) desde tu computadora o tu celular.

---

## 1. Seguridad Eléctrica y Conexión del Hardware (¡MUY IMPORTANTE!)

Antes de encender cualquier equipo, revisa estos 3 puntos para proteger tus tiras LED y tu decodificador:

### A. Alimentación estricta de DC 5V y polaridad (`DC1+` / `DC1-`)
> **ADVERTENCIA ELÉCTRICA:** Si tus tiras LED son de **5 Voltios (DC 5V)**, **NUNCA** conectes una fuente de 12V o 24V porque quemarás las tiras LED de inmediato.

1. Verifica la etiqueta de tu fuente de alimentación: debe decir **Output: 5V DC**.
2. Conecta el cable positivo (**+5V**) al borne **`DC1+`** (o `V+`) de entrada del decodificador DMX de 24 canales.
3. Conecta el cable negativo (**GND / -**) al borne **`DC1-`** (o `V-`).
4. **No inviertas la polaridad (`+` con `-`)**; revisa dos veces antes de enchufar a la corriente.

### B. Conexión de las Tiras LED (OUTPUT 1 a OUTPUT 6)
El decodificador de 24 canales tiene **6 salidas independientes** (`OUTPUT 1` hasta `OUTPUT 6`), cada una con 4 canales (Rojo, Verde, Azul y Blanco):
* El cable positivo común de tu tira LED (**Ánodo Común `V+`**) va al borne **`V+`** de la salida.
* Los cables de color van a los canales correspondientes:
  * **OUTPUT 1:** Canales `1` (Rojo), `2` (Verde), `3` (Azul), `4` (Blanco).
  * **OUTPUT 2 a OUTPUT 6:** Canales `5–24` de la misma manera.
* *(Si al elegir Rojo en pantalla tu tira enciende Verde, no necesitas recablear: en la pestaña **Configuración** puedes cambiar el orden de `RGBW` a `GRBW`).*

### C. Configurar el Decodificador en modo `A001` y cable DMX
1. En la pantallita digital del decodificador, asegúrate de que muestre **`A001`** (Dirección DMX inicial 1).
2. Conecta tu interfaz USB **`uDMX`** a un puerto USB de la computadora y el cable DMX (`D+`, `D-`, `GND`) a la entrada `DMX IN` del decodificador.
   * *Tip:* Si al mover los controles no enciende la tira, prueba invertir entre sí los dos cables de datos (`D+` y `D-`) en la entrada del decodificador.

---

## 2. Cómo Descargar y Abrir LuzRitmo (`LuzRitmo.exe`)

1. Descarga el archivo **`.zip` completo** desde la sección **Releases** de GitHub.
2. **Descomprime toda la carpeta** (clic derecho → *Extraer todo...*). No ejecutes el programa directamente desde adentro del `.zip`.
3. Entra a la carpeta extraída y haz doble clic en **`LuzRitmo.exe`**.

### ¿Te aparece una pantalla azul de "Windows protegió su PC" (SmartScreen)?
Es completamente normal en programas nuevos independientes que no pagan un certificado comercial de Microsoft. Para abrirlo de forma segura:
1. Haz clic en el texto **"Más información"** (*More info*).
2. Aparecerá el botón **"Ejecutar de todas formas"** (*Run anyway*). Haz clic ahí.
3. Cuando Windows pregunte *"¿Quieres permitir que esta aplicación haga cambios en el dispositivo?"* (permisos de Administrador / UAC), haz clic en **Sí**. Esto permite abrir el puerto Wi-Fi para tu celular y comunicarse con el adaptador USB.

En un par de segundos se abrirá una ventana negra con información y automáticamente se abrirá tu navegador en **`http://127.0.0.1:8090`**.
*(No cierres la ventana negra mientras estés usando las luces; al cerrarla las luces se apagarán automáticamente).*

---

## 3. Cómo Controlar las Luces desde tu Celular o Tablet (Wi-Fi)

1. Conecta tu celular o tablet a la **misma red Wi-Fi** que tu computadora.
2. Mira la ventana negra de LuzRitmo (o entra a la pestaña **⚙️ Configuración** en la PC): verás una dirección parecida a:
   ```text
   http://192.168.1.45:8090
   ```
3. Escribe exactamente esa dirección en Chrome o Safari de tu celular. ¡Listo! Tendrás toda la consola adaptada a pantalla táctil en tiempo real.

---

## 4. Cómo Sincronizar Música con tus Luces

### Opción 1: Spotify, YouTube, Apple Music o cualquier app (Recomendada)
1. Pon tu música favorita en **Spotify, YouTube o cualquier programa** en tu computadora.
2. En LuzRitmo, entra a **🎵 Música + Luces** y presiona el botón morado **`🎧 Spotify / YouTube / PC (1 Clic)`**.
3. Si tienes varias salidas de audio (por ejemplo bocinas y audífonos Bluetooth), elige la que estés escuchando en el selector **`🔊 Salida de Windows (Spotify/YT)`**.

### Opción 2: Enviar música por Bluetooth a tu bocina o PC
* Si conectas una **bocina Bluetooth a tu PC**, simplemente selecciona esa bocina en el selector **`🔊 Salida de Windows (Spotify/YT)`** y dale clic a **`🎧 Spotify / YouTube / PC (1 Clic)`**.
* Si tu música suena en una bocina externa independiente (no conectada a la PC), usa el botón **`🎙️ Micrófono en Vivo`**, guarda silencio 2 segundos y presiona **`🎯 Calibrar Ruido (2s)`** para que ignore el ruido de fondo de la habitación.

### Opción 3: Reproductor MP3 / WAV integrado
* Haz clic en **`📂 Cargar MP3 / WAV`** o arrastra tus canciones directamente al cuadro del reproductor y presiona **Reproducir**.

---

## 5. Personalizar tus 6 Tiras de Luces

En la parte inferior de **🎵 Música + Luces** tienes el panel **3. Personalización Individual y por Conjuntos**:
* **1 color fijo por tira (solo intensidad):** En cada tira (`OUT 1` a `OUT 6`), elige tu color en *Color Fijo* y deja *Comportamiento Color* en **`1 Color Fijo`**. Así esa tira nunca cambia de color y solo sube y baja su brillo con la música.
* **Separar por sonidos:** Pon por ejemplo `OUT 1–2` en **Bajos / Bombo**, `OUT 3–4` en **Medios / Voces** y `OUT 5–6` en **Agudos / Brillo**.
* **Combinaciones rápidas:** Usa los botones de 1 clic (*Ecualizador 6 Bandas*, *Bajos vs Agudos*, *Impares Bombo / Pares Voces*, *Club Sidechain*, *Ambiente Fijo + Música*).

---

## 6. Solución Rápida de Problemas

| Problema | Solución |
| :--- | :--- |
| Aparece **"uDMX Sin conexión"** | Desconecta y vuelve a conectar el adaptador USB. Asegúrate de no tener abierto otro programa DMX (como QLC+) al mismo tiempo. |
| Las luces no cambian con la música | Verifica que el botón **BLACKOUT** no esté activado en rojo y que el **MAESTRO** esté por encima de `0%`. Si usas micrófono, presiona **Calibrar Ruido (2s)**. |
| No puedo entrar desde mi celular | Asegúrate de que el celular y la PC estén en el mismo Wi-Fi y que hayas aceptado el permiso de Administrador al abrir `LuzRitmo.exe` (para permitir el puerto `8090` en el Firewall). |
| El color Rojo sale Verde | Ve a **⚙️ Configuración** y cambia el orden de esa salida de `RGBW` a `GRBW`, luego guarda. |
