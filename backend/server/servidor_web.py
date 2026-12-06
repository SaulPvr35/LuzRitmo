"""
Servidor HTTP y WebSocket en tiempo real usando Tornado.
Incluye endpoints para estado, escenas, secuencias (chaser), configuración y red LAN.
"""

import json
import os
import re
import socket
import time
import tornado.web
import tornado.websocket

TOKEN_INICIO_CACHE = str(int(time.time()))


def obtener_ip_local_lan():
    """Detecta la dirección IP local de la PC en la red Wi-Fi/Ethernet para acceso desde celular."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


class ManejadorWebSocketDMX(tornado.websocket.WebSocketHandler):
    """Canal bidireccional de baja latencia para faders, pads en vivo, audio reactivo y chaser."""

    clientes_conectados = set()
    _capturador_global = None

    def initialize(self, motor_dmx, capturador_audio=None):
        self.motor_dmx = motor_dmx
        self.capturador_audio = capturador_audio
        if capturador_audio is not None:
            ManejadorWebSocketDMX._capturador_global = capturador_audio

    def check_origin(self, origin):
        return True

    def open(self):
        self.clientes_conectados.add(self)
        self.enviar_estado()

    def on_close(self):
        self.clientes_conectados.discard(self)

    @classmethod
    def _construir_estado(cls, motor_dmx, capturador_audio=None):
        cap = capturador_audio or cls._capturador_global
        estado = motor_dmx.obtener_estado_completo()
        estado["audio_sistema_activo"] = bool(cap and cap.activo)
        if cap is not None:
            estado["audio_params"] = cap.obtener_parametros()
        return estado

    def enviar_estado(self):
        try:
            estado = self._construir_estado(self.motor_dmx, self.capturador_audio)
            self.write_message(json.dumps({"tipo": "estado", "datos": estado}))
        except Exception:
            pass

    @classmethod
    def difundir_estado(cls, motor_dmx, capturador_audio=None):
        if not cls.clientes_conectados:
            return
        estado = cls._construir_estado(motor_dmx, capturador_audio)
        mensaje = json.dumps({"tipo": "estado", "datos": estado})
        for cliente in list(cls.clientes_conectados):
            try:
                cliente.write_message(mensaje)
            except Exception:
                cls.clientes_conectados.discard(cliente)

    @classmethod
    def difundir_evento(cls, tipo, datos):
        if not cls.clientes_conectados:
            return
        mensaje = json.dumps({"tipo": tipo, "datos": datos})
        for cliente in list(cls.clientes_conectados):
            try:
                cliente.write_message(mensaje)
            except Exception:
                cls.clientes_conectados.discard(cliente)

    @classmethod
    def difundir_telemetria_audio(cls, capturador_audio):
        if not cls.clientes_conectados or not capturador_audio or not capturador_audio.activo:
            return
        mensaje = json.dumps(
            {"tipo": "telemetria_audio", "datos": capturador_audio.telemetria}
        )
        for cliente in list(cls.clientes_conectados):
            try:
                cliente.write_message(mensaje)
            except Exception:
                cls.clientes_conectados.discard(cliente)

    def _detener_audio_sistema_si_activo(self):
        if self.capturador_audio and self.capturador_audio.activo:
            self.capturador_audio.detener()

    def on_message(self, mensaje_texto):
        try:
            datos = json.loads(mensaje_texto)
        except Exception:
            return

        accion = datos.get("accion")

        if accion == "trama_audio":
            self._detener_audio_sistema_si_activo()
            self.motor_dmx.establecer_trama_audio(
                datos.get("r", 0),
                datos.get("g", 0),
                datos.get("b", 0),
                datos.get("w", 0),
                datos.get("salidas"),
                datos.get("canales_por_salida"),
            )
            return

        if accion == "audio_sistema_iniciar" and self.capturador_audio:
            if "params" in datos:
                self.capturador_audio.actualizar_parametros(datos["params"])
            self.capturador_audio.iniciar(datos.get("indice_dispositivo"))
            self.difundir_estado(self.motor_dmx, self.capturador_audio)
            return
        elif accion == "audio_sistema_detener" and self.capturador_audio:
            self.capturador_audio.detener()
            self.motor_dmx.apagar_todo()
            self.difundir_estado(self.motor_dmx, self.capturador_audio)
            return
        elif accion == "audio_sistema_params" and self.capturador_audio:
            self.capturador_audio.actualizar_parametros(datos.get("params", {}))
            self.difundir_estado(self.motor_dmx, self.capturador_audio)
            return
        elif accion == "audio_sistema_calibrar" and self.capturador_audio:
            self.capturador_audio.iniciar_calibracion(2000)
            return

        if accion == "canal":
            self._detener_audio_sistema_si_activo()
            self.motor_dmx.establecer_canal(datos.get("canal", 1), datos.get("valor", 0))
        elif accion == "rgbw":
            self._detener_audio_sistema_si_activo()
            self.motor_dmx.establecer_rgbw_salida(
                datos.get("salida", 1),
                datos.get("r", 0),
                datos.get("g", 0),
                datos.get("b", 0),
                datos.get("w", 0),
            )
        elif accion == "canales_multiples":
            self._detener_audio_sistema_si_activo()
            self.motor_dmx.establecer_canales_multiples(datos.get("canales", {}))
        elif accion == "maestro":
            self.motor_dmx.establecer_atenuador_maestro(datos.get("valor", 100))
        elif accion == "blackout":
            self.motor_dmx.establecer_blackout(datos.get("activo", False))
        elif accion == "bpm":
            self.motor_dmx.establecer_bpm(datos.get("valor", 120))
        elif accion == "override":
            self.motor_dmx.establecer_override_temporal(datos.get("tipo", "ninguno"))
        elif accion == "apagar_todo":
            self._detener_audio_sistema_si_activo()
            self.motor_dmx.apagar_todo()
        elif accion == "efecto":
            self._detener_audio_sistema_si_activo()
            self.motor_dmx.activar_efecto(
                datos.get("nombre", "ninguno"),
                datos.get("velocidad"),
                datos.get("salidas"),
                datos.get("color_primario"),
                datos.get("color_secundario"),
                datos.get("efecto_secundario"),
                datos.get("modo_mezcla"),
                datos.get("intensidad_secundario"),
            )
        elif accion == "mix_efectos":
            self._detener_audio_sistema_si_activo()
            self.motor_dmx.configurar_mix_efectos(
                datos.get("activo", False),
                datos.get("intervalo_seg"),
                datos.get("categoria"),
            )
        elif accion == "salidas_activas":
            self.motor_dmx.configurar_salidas_activas(datos.get("salidas", [1]))
        elif accion == "reconectar":
            self.motor_dmx.reconectar_hardware()
        elif accion == "aplicar_escena":
            self._detener_audio_sistema_si_activo()
            self.motor_dmx.aplicar_escena(datos.get("id", ""))
        elif accion == "iniciar_secuencia":
            self._detener_audio_sistema_si_activo()
            self.motor_dmx.iniciar_secuencia(datos.get("id", ""))
        elif accion == "detener_secuencia":
            self.motor_dmx.detener_secuencia()
        elif accion == "siguiente_paso":
            self.motor_dmx.siguiente_paso_secuencia()

        self.difundir_estado(self.motor_dmx, self.capturador_audio)


class ManejadorEstadoAPI(tornado.web.RequestHandler):
    def initialize(self, motor_dmx, puerto_servidor):
        self.motor_dmx = motor_dmx
        self.puerto_servidor = puerto_servidor

    def get(self):
        self.set_header("Content-Type", "application/json; charset=utf-8")
        estado = self.motor_dmx.obtener_estado_completo()
        ip_lan = obtener_ip_local_lan()
        estado["red"] = {
            "ip_lan": ip_lan,
            "url_lan": f"http://{ip_lan}:{self.puerto_servidor}",
            "puerto": self.puerto_servidor,
        }
        self.write(json.dumps(estado))


class ManejadorEscenasAPI(tornado.web.RequestHandler):
    def initialize(self, motor_dmx):
        self.motor_dmx = motor_dmx

    def get(self):
        self.set_header("Content-Type", "application/json; charset=utf-8")
        self.write(json.dumps({"escenas": self.motor_dmx.escenas}))

    def post(self):
        self.set_header("Content-Type", "application/json; charset=utf-8")
        try:
            cuerpo = json.loads(self.request.body.decode("utf-8"))
        except Exception:
            self.set_status(400)
            self.write(json.dumps({"error": "JSON inválido"}))
            return
        escena = self.motor_dmx.guardar_escena(cuerpo.get("nombre", "Nueva Escena"))
        ManejadorWebSocketDMX.difundir_evento("escenas", self.motor_dmx.escenas)
        self.write(json.dumps({"escena": escena, "escenas": self.motor_dmx.escenas}))

    def delete(self, id_escena=None):
        self.set_header("Content-Type", "application/json; charset=utf-8")
        if id_escena:
            self.motor_dmx.eliminar_escena(id_escena)
            ManejadorWebSocketDMX.difundir_evento("escenas", self.motor_dmx.escenas)
        self.write(json.dumps({"escenas": self.motor_dmx.escenas}))


class ManejadorSecuenciasAPI(tornado.web.RequestHandler):
    def initialize(self, motor_dmx):
        self.motor_dmx = motor_dmx

    def get(self):
        self.set_header("Content-Type", "application/json; charset=utf-8")
        self.write(json.dumps({"secuencias": self.motor_dmx.secuencias}))

    def post(self):
        self.set_header("Content-Type", "application/json; charset=utf-8")
        try:
            cuerpo = json.loads(self.request.body.decode("utf-8"))
        except Exception:
            self.set_status(400)
            self.write(json.dumps({"error": "JSON inválido"}))
            return
        secuencia = self.motor_dmx.guardar_secuencia(cuerpo)
        ManejadorWebSocketDMX.difundir_evento("secuencias", self.motor_dmx.secuencias)
        self.write(
            json.dumps({"secuencia": secuencia, "secuencias": self.motor_dmx.secuencias})
        )

    def delete(self, id_secuencia=None):
        self.set_header("Content-Type", "application/json; charset=utf-8")
        if id_secuencia:
            self.motor_dmx.eliminar_secuencia(id_secuencia)
            ManejadorWebSocketDMX.difundir_evento("secuencias", self.motor_dmx.secuencias)
        self.write(json.dumps({"secuencias": self.motor_dmx.secuencias}))


class ManejadorConfiguracionAPI(tornado.web.RequestHandler):
    def initialize(self, motor_dmx):
        self.motor_dmx = motor_dmx

    def get(self):
        self.set_header("Content-Type", "application/json; charset=utf-8")
        self.write(json.dumps({"configuracion": self.motor_dmx.configuracion}))

    def post(self):
        self.set_header("Content-Type", "application/json; charset=utf-8")
        try:
            cuerpo = json.loads(self.request.body.decode("utf-8"))
        except Exception:
            self.set_status(400)
            self.write(json.dumps({"error": "JSON inválido"}))
            return
        config = self.motor_dmx.actualizar_configuracion(cuerpo)
        ManejadorWebSocketDMX.difundir_estado(self.motor_dmx)
        self.write(json.dumps({"configuracion": config}))


class ManejadorDispositivosAudioAPI(tornado.web.RequestHandler):
    def initialize(self, capturador_audio):
        self.capturador_audio = capturador_audio

    def get(self):
        self.set_header("Content-Type", "application/json; charset=utf-8")
        if not self.capturador_audio:
            self.write(json.dumps({"disponible": False, "dispositivos": []}))
            return
        self.write(
            json.dumps(
                {
                    "disponible": self.capturador_audio.disponible(),
                    "activo": self.capturador_audio.activo,
                    "dispositivo_actual": self.capturador_audio.dispositivo_actual_indice,
                    "dispositivos": self.capturador_audio.listar_dispositivos_loopback(),
                }
            )
        )


class ManejadorEstaticoSinCache(tornado.web.StaticFileHandler):
    """Sirve archivos CSS/JS sin caché agresivo para que los cambios se vean al instante."""

    def set_extra_headers(self, path):
        self.set_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.set_header("Pragma", "no-cache")
        self.set_header("Expires", "0")


class ManejadorPaginaPrincipal(tornado.web.RequestHandler):
    def initialize(self, ruta_frontend):
        self.ruta_frontend = ruta_frontend

    def get(self):
        self.set_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.set_header("Pragma", "no-cache")
        self.set_header("Expires", "0")
        with open(os.path.join(self.ruta_frontend, "index.html"), "r", encoding="utf-8") as f:
            html = f.read()
        # Inyecta token único de arranque para invalidar caché en PC y celular automáticamente
        html = re.sub(r'(\.(?:css|js))\?v=[^"\']+', rf'\1?v={TOKEN_INICIO_CACHE}', html)
        self.write(html)


def crear_aplicacion_web(motor_dmx, puerto_servidor=8090, capturador_audio=None):
    directorio_raiz = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..")
    )
    ruta_frontend = os.path.join(directorio_raiz, "frontend")

    return tornado.web.Application(
        [
            (r"/", ManejadorPaginaPrincipal, {"ruta_frontend": ruta_frontend}),
            (
                r"/ws/dmx",
                ManejadorWebSocketDMX,
                {"motor_dmx": motor_dmx, "capturador_audio": capturador_audio},
            ),
            (
                r"/api/estado",
                ManejadorEstadoAPI,
                {"motor_dmx": motor_dmx, "puerto_servidor": puerto_servidor},
            ),
            (
                r"/api/audio-sistema/dispositivos",
                ManejadorDispositivosAudioAPI,
                {"capturador_audio": capturador_audio},
            ),
            (r"/api/escenas", ManejadorEscenasAPI, {"motor_dmx": motor_dmx}),
            (r"/api/escenas/([^/]+)", ManejadorEscenasAPI, {"motor_dmx": motor_dmx}),
            (r"/api/secuencias", ManejadorSecuenciasAPI, {"motor_dmx": motor_dmx}),
            (r"/api/secuencias/([^/]+)", ManejadorSecuenciasAPI, {"motor_dmx": motor_dmx}),
            (r"/api/configuracion", ManejadorConfiguracionAPI, {"motor_dmx": motor_dmx}),
            (
                r"/css/(.*)",
                ManejadorEstaticoSinCache,
                {"path": os.path.join(ruta_frontend, "css")},
            ),
            (
                r"/js/(.*)",
                ManejadorEstaticoSinCache,
                {"path": os.path.join(ruta_frontend, "js")},
            ),
        ],
        debug=False,
        compiled_template_cache=False,
        static_hash_cache=False,
    )
