"""
Capturador nativo de audio del sistema en Windows 11 mediante WASAPI Loopback (pyaudiowpatch + NumPy FFT).
Permite sincronizar las luces DMX con Spotify, YouTube, Apple Music, VLC o cualquier app de Windows
con 1 solo clic, sin compartir pantalla, sin micrófono y sin acople acústico.
"""

import colorsys
import math
import random
import threading
import time

import numpy as np

try:
    import pyaudiowpatch as pyaudio
except ImportError:
    pyaudio = None


PALETAS_BACKEND = {
    "neon": [
        (255, 0, 85, 0),
        (0, 240, 170, 0),
        (0, 110, 255, 0),
        (200, 0, 255, 0),
        (255, 190, 0, 0),
    ],
    "fuego": [
        (255, 20, 0, 0),
        (255, 95, 0, 15),
        (255, 185, 0, 30),
        (255, 45, 25, 0),
    ],
    "oceano": [
        (0, 80, 255, 0),
        (0, 210, 255, 20),
        (0, 255, 160, 0),
        (70, 40, 255, 0),
    ],
    "rave": [
        (180, 0, 255, 0),
        (0, 255, 80, 0),
        (255, 0, 180, 0),
        (0, 220, 255, 0),
    ],
    "arcoiris": [
        (255, 0, 0, 0),
        (255, 150, 0, 0),
        (0, 255, 0, 0),
        (0, 255, 255, 0),
        (0, 60, 255, 0),
        (190, 0, 255, 0),
    ],
    "vaporwave": [
        (255, 20, 145, 0),
        (0, 235, 255, 0),
        (150, 40, 255, 0),
        (255, 110, 199, 20),
    ],
    "navidad": [
        (255, 0, 20, 0),
        (0, 220, 50, 0),
        (255, 175, 0, 40),
        (255, 200, 140, 200),
    ],
    "tropical": [
        (255, 70, 50, 0),
        (0, 225, 185, 0),
        (160, 255, 0, 0),
        (255, 210, 0, 0),
    ],
    "monocromo_blanco": [
        (0, 0, 0, 255),
        (200, 225, 255, 180),
        (255, 185, 100, 220),
        (255, 255, 255, 255),
    ],
}


def _hex_a_rgbw(color_hex):
    try:
        limpio = str(color_hex or "#ff0055").lstrip("#")
        if len(limpio) == 6:
            return (
                int(limpio[0:2], 16),
                int(limpio[2:4], 16),
                int(limpio[4:6], 16),
                0,
            )
    except Exception:
        pass
    return (255, 0, 85, 0)


class CapturadorAudioSistema:
    """Captura audio digital de salida de Windows (WASAPI Loopback) y alimenta directamente al MotorDMX."""

    def __init__(self, motor_dmx):
        self.motor_dmx = motor_dmx
        self.activo = False
        self.dispositivo_actual_indice = None
        self.dispositivo_actual_nombre = ""
        self.ultimo_error = ""

        # Parámetros sincronizados con la interfaz web
        self.modo_reactivo = "apagado_cambia"
        self.paleta_activa = "neon"
        self.colores_personalizados = ["#ff0055", "#00e5a0", "#0077ff"]
        self.distribucion_salidas = "uniforme"
        self.puerta_ruido = 0.14
        self.umbral_disparo = 0.38
        self.ganancia_entrada = 1.0
        self.filtro_frecuencia = "solo_bajos"
        self.velocidad_caida = 0.80
        self.cooldown_cambio_ms = 240
        self.brillo_minimo = 0
        self.agc_activo = True
        self.criterio_disparo = "golpe_beat"
        self.curva_respuesta = "dinamica"
        self.invertir_reaccion = False
        self.flash_blanco_golpe = False
        self.auto_dj_activo = False
        self.auto_dj_cooldown_seg = 18
        self.auto_mix_audio_activo = False
        self.auto_mix_audio_seg = 20

        # Estado interno DSP
        self._candado = threading.Lock()
        self._hilo_captura = None
        self._historial_energia = [0.0] * 28
        self._indice_historial = 0
        self._historial_largo_energia = [0.0] * 90
        self._indice_largo = 0
        self._historial_flujo = [0.0] * 24
        self._indice_flujo = 0
        self._espectro_previo = None
        self._centroide_suavizado = 0.35
        self._centroide_previo = 0.35
        self._flujo_actual = 0.0
        self._planitud_actual = 0.2
        self._bpm_estimado = 120.0
        self._tiempos_golpes_ms = []
        self._ultimo_eval_autodj_ms = 0.0
        self._ultimo_cambio_perfil_ms = 0.0
        self._inicio_silencio_ms = 0.0
        self._cambio_cancion_pendiente = False
        self._ultimo_cambio_automix_ms = 0.0
        self._autodj_perfil = "Manual"
        self._autodj_candidato = ""
        self._autodj_votos = 0
        self._autodj_bloqueo_seg = 0
        self._autodj_reparto = ""
        self._autodj_detalle = ""
        self._autodj_paso = 0
        self._autodj_revision = 0
        self._reglas_auto_dj = None
        self._salidas_autodj_previas = None
        self._voz_autodj_previa = False
        self._nivel_voz = 0.0
        self._voz_activa = False
        self._inicio_voz_ms = 0.0
        self._fin_voz_ms = 0.0
        self._bandas6_previas = [0.0] * 6
        self._pico_por_tira = [0.35] * 6
        self._ventana_autodj_sub = []
        self._ventana_autodj_bajos = []
        self._ventana_autodj_medios = []
        self._ventana_autodj_agudos = []
        self._ventana_autodj_centroide = []
        self._ventana_autodj_energia = []
        self._ventana_autodj_flujo = []
        self._ventana_autodj_planitud = []
        self._ultimo_golpe_ms = 0.0
        self._contador_golpes = 0
        self._puerta_abierta_previa = False
        self._fase_arcoiris = 0.0
        self._envolvente = 0.0
        self._pulso_golpe = 0.0
        self._puerta_abierta = False
        self._indice_color = 0
        self._indice_salida_beat = 0
        self._tira_aleatoria = 0
        self._estado_switch = False
        self._pico_agc = 0.35
        self._color_suavizado = [0.0, 0.0, 0.0, 0.0]
        self._env_por_tira = [0.0] * 6
        self._pulso_por_tira = [0.0] * 6
        self._pico_retenido_tira = [0.0] * 6
        self._fase_tira = [0.0, 0.16, 0.33, 0.5, 0.66, 0.83]
        self._color_idx_por_tira = [0, 1, 2, 3, 4, 0]
        self._ultimo_golpe_tira_ms = [0.0] * 6
        self._tira_encendida_previa = [False] * 6

        # Calibración
        self._calibrando = False
        self._muestras_calibracion = []
        self._fin_calibracion_ms = 0.0

        # Telemetría para el visualizador Canvas del navegador
        self.telemetria = {
            "activo": False,
            "dispositivo": "",
            "barras": [0] * 64,
            "bajos": 0.0,
            "medios": 0.0,
            "agudos": 0.0,
            "nivel": 0.0,
            "flujo_espectral": 0.0,
            "centroide_espectral": 0.0,
            "presencia_vocal": 0.0,
            "brillo_agudo": 0.0,
            "bpm_estimado": 120.0,
            "es_drop": False,
            "auto_dj_activo": False,
            "auto_dj_perfil": "Manual",
            "auto_dj_detalle": "",
            "modo_actual": self.modo_reactivo,
            "paleta_actual": self.paleta_activa,
            "puerta_abierta": False,
            "es_golpe": False,
            "calibrando": False,
            "puerta_ruido": self.puerta_ruido,
            "umbral_disparo": self.umbral_disparo,
        }

    def disponible(self):
        return pyaudio is not None

    def listar_dispositivos_loopback(self):
        """Devuelve la lista de dispositivos WASAPI Loopback (bocinas/audífonos) de Windows."""
        if pyaudio is None:
            return []

        lista = []
        instancia = pyaudio.PyAudio()
        try:
            wasapi_info = instancia.get_host_api_info_by_type(pyaudio.paWASAPI)
            salida_defecto = instancia.get_device_info_by_index(
                wasapi_info["defaultOutputDevice"]
            )
            nombre_defecto = salida_defecto.get("name", "")

            for disp in instancia.get_loopback_device_info_generator():
                es_defecto = nombre_defecto and (nombre_defecto in disp.get("name", ""))
                lista.append(
                    {
                        "indice": int(disp["index"]),
                        "nombre": str(disp["name"]),
                        "frecuencia": int(disp["defaultSampleRate"]),
                        "canales": int(disp["maxInputChannels"]),
                        "por_defecto": bool(es_defecto),
                    }
                )
        except Exception as err:
            self.ultimo_error = str(err)
        finally:
            instancia.terminate()
        return lista

    def actualizar_parametros(self, params):
        """Actualiza en caliente los parámetros DSP desde la interfaz web."""
        with self._candado:
            if "modo_reactivo" in params:
                self.modo_reactivo = str(params["modo_reactivo"])
            if "paleta_activa" in params:
                self.paleta_activa = str(params["paleta_activa"])
            if "colores_personalizados" in params and isinstance(params["colores_personalizados"], list):
                self.colores_personalizados = [str(c) for c in params["colores_personalizados"][:3]]
            if "distribucion_salidas" in params:
                self.distribucion_salidas = str(params["distribucion_salidas"])
            if "puerta_ruido" in params:
                self.puerta_ruido = max(0.0, min(0.65, float(params["puerta_ruido"])))
            if "umbral_disparo" in params:
                self.umbral_disparo = max(0.10, min(0.90, float(params["umbral_disparo"])))
            if "ganancia_entrada" in params:
                self.ganancia_entrada = max(0.3, min(3.0, float(params["ganancia_entrada"])))
            if "filtro_frecuencia" in params:
                self.filtro_frecuencia = str(params["filtro_frecuencia"])
            if "velocidad_caida" in params:
                self.velocidad_caida = max(0.45, min(0.96, float(params["velocidad_caida"])))
            if "cooldown_cambio_ms" in params:
                self.cooldown_cambio_ms = max(100, min(1500, int(params["cooldown_cambio_ms"])))
            if "brillo_minimo" in params:
                self.brillo_minimo = max(0, min(100, int(params["brillo_minimo"])))
            if "agc_activo" in params:
                self.agc_activo = bool(params["agc_activo"])
            if "criterio_disparo" in params:
                self.criterio_disparo = str(params["criterio_disparo"])
            if "curva_respuesta" in params:
                self.curva_respuesta = str(params["curva_respuesta"])
            if "invertir_reaccion" in params:
                self.invertir_reaccion = bool(params["invertir_reaccion"])
            if "flash_blanco_golpe" in params:
                self.flash_blanco_golpe = bool(params["flash_blanco_golpe"])
            if "auto_dj_activo" in params:
                self.auto_dj_activo = bool(params["auto_dj_activo"])
                if not self.auto_dj_activo:
                    self._autodj_perfil = "Manual"
                    self._autodj_candidato = ""
                    self._autodj_votos = 0
                    self._autodj_bloqueo_seg = 0
                    self._autodj_detalle = ""
                    self._reglas_auto_dj = None
                else:
                    self._ultimo_eval_autodj_ms = 0.0
                    self._ultimo_cambio_perfil_ms = 0.0
                    self._autodj_candidato = ""
                    self._autodj_votos = 0
                    self._cambio_cancion_pendiente = True
            if "auto_dj_cooldown_seg" in params:
                self.auto_dj_cooldown_seg = max(6, min(60, int(params["auto_dj_cooldown_seg"])))
            if "auto_mix_audio_activo" in params:
                self.auto_mix_audio_activo = bool(params["auto_mix_audio_activo"])
                self._ultimo_cambio_automix_ms = time.perf_counter() * 1000.0
            if "auto_mix_audio_seg" in params:
                self.auto_mix_audio_seg = max(5, min(120, int(params["auto_mix_audio_seg"])))

    def iniciar_calibracion(self, duracion_ms=2000):
        if not self.activo:
            return False
        with self._candado:
            self._calibrando = True
            self._muestras_calibracion = []
            self._fin_calibracion_ms = time.perf_counter() * 1000.0 + duracion_ms
        return True

    def iniciar(self, indice_dispositivo=None):
        """Inicia la captura de audio WASAPI Loopback en un hilo dedicado."""
        if pyaudio is None:
            self.ultimo_error = "pyaudiowpatch no está instalado."
            return False

        self.detener()

        dispositivos = self.listar_dispositivos_loopback()
        if not dispositivos:
            self.ultimo_error = "No se encontró ninguna salida de audio WASAPI Loopback en Windows."
            return False

        elegido = None
        if indice_dispositivo is not None:
            for d in dispositivos:
                if d["indice"] == int(indice_dispositivo):
                    elegido = d
                    break

        if elegido is None:
            for d in dispositivos:
                if d["por_defecto"]:
                    elegido = d
                    break
        if elegido is None:
            elegido = dispositivos[0]

        self.dispositivo_actual_indice = elegido["indice"]
        self.dispositivo_actual_nombre = elegido["nombre"]
        self.ultimo_error = ""
        self.activo = True

        self._hilo_captura = threading.Thread(
            target=self._bucle_captura,
            args=(elegido,),
            name="HiloAudioSistemaWASAPI",
            daemon=True,
        )
        self._hilo_captura.start()
        return True

    def detener(self):
        """Detiene la captura de audio del sistema."""
        self.activo = False
        self._calibrando = False
        if self._hilo_captura and self._hilo_captura.is_alive():
            self._hilo_captura.join(timeout=1.2)
        self._hilo_captura = None
        self.telemetria["activo"] = False
        self.telemetria["barras"] = [0] * 64
        self.telemetria["puerta_abierta"] = False
        self.telemetria["es_golpe"] = False

    def _obtener_paleta(self):
        if self.paleta_activa == "personalizada":
            return [_hex_a_rgbw(c) for c in self.colores_personalizados]
        return PALETAS_BACKEND.get(self.paleta_activa, PALETAS_BACKEND["neon"])

    def _bucle_captura(self, dispositivo):
        instancia = pyaudio.PyAudio()
        flujo = None
        tasa = dispositivo["frecuencia"]
        canales = max(1, dispositivo["canales"])
        tamano_bloque = 1024  # ~21 ms a 48 kHz -> ~46 cuadros por segundo
        ventana_hann = np.hanning(tamano_bloque).astype(np.float32)

        try:
            flujo = instancia.open(
                format=pyaudio.paFloat32,
                channels=canales,
                rate=tasa,
                input=True,
                input_device_index=dispositivo["indice"],
                frames_per_buffer=tamano_bloque,
            )

            while self.activo:
                try:
                    datos_crudos = flujo.read(tamano_bloque, exception_on_overflow=False)
                except Exception:
                    time.sleep(0.02)
                    continue

                muestras = np.frombuffer(datos_crudos, dtype=np.float32)
                if canales > 1:
                    muestras = muestras.reshape(-1, canales).mean(axis=1)

                if len(muestras) < tamano_bloque:
                    continue

                # FFT real con ventana Hann
                espectro = np.abs(np.fft.rfft(muestras * ventana_hann)) / (tamano_bloque * 0.25)
                frecuencias = np.fft.rfftfreq(tamano_bloque, d=1.0 / tasa)

                self._procesar_espectro(espectro, frecuencias)

        except Exception as err:
            self.ultimo_error = f"Error WASAPI Loopback: {err}"
            self.activo = False
        finally:
            if flujo is not None:
                try:
                    flujo.stop_stream()
                    flujo.close()
                except Exception:
                    pass
            instancia.terminate()
            self.telemetria["activo"] = False

    def _energia_rango_hz(self, espectro, frecuencias, f_min, f_max):
        mascara = (frecuencias >= f_min) & (frecuencias < f_max)
        if not np.any(mascara):
            return 0.0
        # Escala logarítmica suave similar a AnalyserNode de Web Audio
        valor = float(np.mean(espectro[mascara]))
        if valor <= 1e-6:
            return 0.0
        db = 20.0 * math.log10(valor + 1e-6)
        # Normalizar de -55 dB .. -4 dB hacia 0.0 .. 1.0
        return max(0.0, min(1.0, (db + 55.0) / 51.0))

    def _procesar_espectro(self, espectro, frecuencias):
        ahora_ms = time.perf_counter() * 1000.0

        # 6 bandas musicales precisas en Hz
        b1 = self._energia_rango_hz(espectro, frecuencias, 28, 85)       # Sub-graves
        b2 = self._energia_rango_hz(espectro, frecuencias, 85, 190)      # Bombo / Bajos
        b3 = self._energia_rango_hz(espectro, frecuencias, 190, 480)     # Medios-bajos
        b4 = self._energia_rango_hz(espectro, frecuencias, 480, 1400)    # Medios / Voz
        b5 = self._energia_rango_hz(espectro, frecuencias, 1400, 4200)   # Medios-agudos
        b6 = self._energia_rango_hz(espectro, frecuencias, 4200, 14000)  # Agudos / Platillos

        bajos_crudo = b1 * 0.6 + b2 * 0.4
        medios_crudo = b3 * 0.5 + b4 * 0.5
        agudos_crudo = b5 * 0.5 + b6 * 0.5

        with self._candado:
            if self.filtro_frecuencia == "solo_bajos":
                energia_base = bajos_crudo
            elif self.filtro_frecuencia == "musical":
                energia_base = bajos_crudo * 0.55 + medios_crudo * 0.32 + agudos_crudo * 0.13
            elif self.filtro_frecuencia == "voz_agudos":
                energia_base = medios_crudo * 0.55 + agudos_crudo * 0.45
            else:
                energia_base = max(bajos_crudo, medios_crudo * 0.88, agudos_crudo * 0.82)

            factor_ganancia = self.ganancia_entrada
            if self.agc_activo:
                self._pico_agc = max(energia_base, self._pico_agc * 0.992, 0.18)
                factor_ganancia = min(2.6, (0.76 / self._pico_agc) * (self.ganancia_entrada * 0.85))

            nivel = min(1.0, energia_base * factor_ganancia)
            bajos_esc = min(1.0, bajos_crudo * factor_ganancia)
            medios_esc = min(1.0, medios_crudo * factor_ganancia)
            agudos_esc = min(1.0, agudos_crudo * factor_ganancia)

            bandas6 = []
            for v in (b1, b2, b3, b4, b5, b6):
                esc = min(1.0, v * factor_ganancia)
                if esc < self.puerta_ruido:
                    bandas6.append(0.0)
                else:
                    norm = (esc - self.puerta_ruido) / max(0.15, 1.0 - self.puerta_ruido)
                    bandas6.append(min(1.0, norm) ** 1.85)

            # Calibración
            if self._calibrando:
                self._muestras_calibracion.append(nivel)
                if ahora_ms >= self._fin_calibracion_ms:
                    self._calibrando = False
                    max_ruido = max(self._muestras_calibracion) if self._muestras_calibracion else 0.02
                    self.puerta_ruido = round(min(0.62, max(0.06, max_ruido + 0.08)), 2)
                    self.umbral_disparo = round(min(0.88, max(self.puerta_ruido + 0.16, 0.28)), 2)

            # Puerta de ruido con histéresis (usa energía global de la mezcla para no apagar en intros melódicos sin bajos)
            nivel_presencia = max(nivel, medios_esc * 0.85, agudos_esc * 0.78)
            umbral_cierre = max(0.0, self.puerta_ruido - 0.03)
            if nivel_presencia >= self.puerta_ruido:
                self._puerta_abierta = True
            elif nivel_presencia < umbral_cierre:
                self._puerta_abierta = False

            nivel_util = max(nivel, nivel_presencia * 0.65) if self.auto_dj_activo else nivel
            energia_lineal = (
                min(1.0, max(0.0, (nivel_util - self.puerta_ruido) / max(0.15, 1.0 - self.puerta_ruido)))
                if self._puerta_abierta
                else 0.0
            )
            if self.curva_respuesta == "lineal":
                energia_contraste = energia_lineal
            elif self.curva_respuesta == "agresiva":
                energia_contraste = energia_lineal ** 3.0
            elif self.curva_respuesta == "logaritmica":
                energia_contraste = math.sqrt(energia_lineal)
            else:
                energia_contraste = energia_lineal ** 2.0

            # Nuevas métricas espectrales: flujo (ataque/onset) desde bandas log-dB y centroide (timbre/brillo)
            bandas_crudo_6 = [b1, b2, b3, b4, b5, b6]
            dif_bandas = sum(
                max(0.0, bandas_crudo_6[i] - self._bandas6_previas[i]) for i in range(6)
            )
            self._bandas6_previas = bandas_crudo_6
            flujo_crudo = (dif_bandas / 6.0) * 6.5 * factor_ganancia
            self._espectro_previo = espectro.copy()
            flujo = max(0.0, min(1.0, self._flujo_actual * 0.35 + flujo_crudo * 0.65))
            self._flujo_actual = flujo

            mascara_c = (frecuencias >= 40) & (frecuencias <= 12000)
            espec_c = espectro[mascara_c]
            frec_c = frecuencias[mascara_c]
            suma_espec = float(np.sum(espec_c))
            if suma_espec > 1e-5:
                centroide_hz = float(np.sum(frec_c * espec_c)) / suma_espec
                centroide_norm = max(0.0, min(1.0, (math.log10(max(60.0, centroide_hz)) - 1.8) / 2.1))
                # Planitud espectral (distingue guitarras distorsionadas/Metal/Dubstep de tonos limpios/Jazz)
                media_arit = float(np.mean(espec_c)) + 1e-6
                media_geom = float(np.exp(np.mean(np.log(espec_c + 1e-6))))
                planitud = max(0.0, min(1.0, media_geom / media_arit))
            else:
                centroide_norm = self._centroide_suavizado
                planitud = self._planitud_actual
            self._planitud_actual = self._planitud_actual * 0.78 + planitud * 0.22
            self._centroide_previo = self._centroide_suavizado
            self._centroide_suavizado = self._centroide_suavizado * 0.72 + centroide_norm * 0.28
            salto_centroide = abs(self._centroide_suavizado - self._centroide_previo)

            # Detección de Voz / Cantante (formantes 320-3200 Hz + tonalidad armónica + continuidad temporal)
            e_voz_core = self._energia_rango_hz(espectro, frecuencias, 320, 2600)
            e_voz_pres = self._energia_rango_hz(espectro, frecuencias, 1000, 3400)
            mascara_v = (frecuencias >= 320) & (frecuencias <= 3000)
            espec_v = espectro[mascara_v]
            if len(espec_v) > 2 and float(np.sum(espec_v)) > 1e-5:
                m_arit_v = float(np.mean(espec_v)) + 1e-6
                m_geom_v = float(np.exp(np.mean(np.log(espec_v + 1e-6))))
                tonalidad_vocal = max(0.0, min(1.0, 1.0 - (m_geom_v / m_arit_v)))
            else:
                tonalidad_vocal = 0.0
            voz_frame = min(
                1.0,
                (e_voz_core * 0.65 + e_voz_pres * 0.35)
                * factor_ganancia
                * (0.55 + 0.65 * tonalidad_vocal),
            )
            self._nivel_voz = self._nivel_voz * 0.80 + voz_frame * 0.20

            # Histéresis temporal para distinguir canto sostenido de golpes breves de tarola
            if self._puerta_abierta and self._nivel_voz >= 0.33 and e_voz_core >= 0.16:
                self._fin_voz_ms = 0.0
                if not self._voz_activa:
                    if self._inicio_voz_ms == 0.0:
                        self._inicio_voz_ms = ahora_ms
                    elif (ahora_ms - self._inicio_voz_ms) >= 420.0:
                        self._voz_activa = True
            else:
                self._inicio_voz_ms = 0.0
                if self._voz_activa:
                    if not self._puerta_abierta or self._nivel_voz < 0.21:
                        if self._fin_voz_ms == 0.0:
                            self._fin_voz_ms = ahora_ms
                        elif (ahora_ms - self._fin_voz_ms) >= 1400.0:
                            self._voz_activa = False
                    else:
                        self._fin_voz_ms = 0.0

            presencia_vocal = self._nivel_voz
            brillo_agudo = min(1.0, (b5 * 0.45 + b6 * 0.55) * factor_ganancia)

            # Detección de Drop / Explosión musical
            promedio_largo = sum(self._historial_largo_energia) / len(self._historial_largo_energia)
            self._historial_largo_energia[self._indice_largo] = nivel
            self._indice_largo = (self._indice_largo + 1) % len(self._historial_largo_energia)
            es_drop = bool(
                self._puerta_abierta
                and nivel > max(0.45, promedio_largo * 1.55)
                and flujo > 0.35
            )

            promedio_flujo = sum(self._historial_flujo) / len(self._historial_flujo)
            self._historial_flujo[self._indice_flujo] = flujo
            self._indice_flujo = (self._indice_flujo + 1) % len(self._historial_flujo)

            # Detector de Golpe / Beat y criterios espectrales configurables
            promedio = sum(self._historial_energia) / len(self._historial_energia)
            self._historial_energia[self._indice_historial] = nivel
            self._indice_historial = (self._indice_historial + 1) % len(self._historial_energia)

            es_golpe = False
            disparar_cambio_color = False
            paso_cooldown = (ahora_ms - self._ultimo_golpe_ms) >= self.cooldown_cambio_ms
            supera_umbral = nivel >= self.umbral_disparo
            salto_real = (nivel > promedio * 1.10) or (nivel > self.umbral_disparo + 0.18)

            if self.criterio_disparo == "silencio_a_sonido":
                if self._puerta_abierta and not self._puerta_abierta_previa and paso_cooldown:
                    es_golpe = True
                    disparar_cambio_color = True
            elif self.criterio_disparo == "flujo_espectral":
                if self._puerta_abierta and flujo > max(0.24, promedio_flujo * 1.45) and paso_cooldown:
                    es_golpe = True
                    disparar_cambio_color = True
            elif self.criterio_disparo == "cambio_brillo":
                if self._puerta_abierta and salto_centroide > 0.055 and paso_cooldown:
                    es_golpe = True
                    disparar_cambio_color = True
            elif self.criterio_disparo == "pico_vocal":
                if self._puerta_abierta and presencia_vocal >= max(0.30, self.umbral_disparo * 0.9) and paso_cooldown:
                    es_golpe = True
                    disparar_cambio_color = True
            elif self.criterio_disparo == "pico_agudos":
                if self._puerta_abierta and brillo_agudo >= max(0.26, self.umbral_disparo * 0.85) and paso_cooldown:
                    es_golpe = True
                    disparar_cambio_color = True
            elif self.criterio_disparo == "drop_musical":
                if es_drop and paso_cooldown:
                    es_golpe = True
                    disparar_cambio_color = True
                elif self._puerta_abierta and supera_umbral and salto_real and paso_cooldown:
                    es_golpe = True
                    disparar_cambio_color = False
            elif self._puerta_abierta and supera_umbral and salto_real and paso_cooldown:
                es_golpe = True
                self._contador_golpes += 1
                if self.criterio_disparo == "cada_2_golpes":
                    disparar_cambio_color = (self._contador_golpes % 2) == 0
                elif self.criterio_disparo == "cada_4_golpes":
                    disparar_cambio_color = (self._contador_golpes % 4) == 0
                elif self.criterio_disparo == "cambio_energia":
                    disparar_cambio_color = nivel > max(promedio * 1.35, self.umbral_disparo + 0.15)
                else:
                    disparar_cambio_color = True

            self._puerta_abierta_previa = self._puerta_abierta

            if es_golpe:
                if self._ultimo_golpe_ms > 0:
                    delta_beat = ahora_ms - self._ultimo_golpe_ms
                    if 310.0 <= delta_beat <= 1250.0:
                        self._tiempos_golpes_ms.append(delta_beat)
                        if len(self._tiempos_golpes_ms) > 8:
                            self._tiempos_golpes_ms.pop(0)
                        if len(self._tiempos_golpes_ms) >= 3:
                            ordenados = sorted(self._tiempos_golpes_ms)
                            mediana = ordenados[len(ordenados) // 2]
                            bpm_nuevo = 60000.0 / mediana
                            if bpm_nuevo > 172.0:
                                bpm_nuevo *= 0.5
                            bpm_nuevo = max(60.0, min(172.0, bpm_nuevo))
                            self._bpm_estimado = self._bpm_estimado * 0.72 + bpm_nuevo * 0.28

                self._ultimo_golpe_ms = ahora_ms
                self._pulso_golpe = 1.0
                if disparar_cambio_color:
                    paleta = self._obtener_paleta()
                    self._indice_color = (self._indice_color + 1) % len(paleta)
                    self._indice_salida_beat += 1
                    self._tira_aleatoria = random.randint(0, 5)
                    self._estado_switch = not self._estado_switch
            else:
                self._pulso_golpe = max(0.0, self._pulso_golpe * self.velocidad_caida)
                if self._pulso_golpe < 0.02:
                    self._pulso_golpe = 0.0

            if self.auto_dj_activo:
                self._evaluar_auto_dj(
                    ahora_ms,
                    min(1.0, b1 * factor_ganancia),
                    bajos_esc,
                    medios_esc,
                    agudos_esc,
                    self._centroide_suavizado,
                    nivel,
                    flujo,
                    self._planitud_actual,
                    self._puerta_abierta,
                    es_drop,
                )
            elif self.auto_mix_audio_activo and (ahora_ms - self._ultimo_cambio_automix_ms) >= self.auto_mix_audio_seg * 1000.0:
                self._ultimo_cambio_automix_ms = ahora_ms
                modos_mix = [
                    "apagado_cambia", "espectro", "club", "pulso_doble", "sidechain_inverso",
                    "fuego_musical", "arcoiris_ritmo", "aurora_musical", "psicodelico",
                    "timbre_color", "ataque_espectral", "onda_chill",
                ]
                actual_i = modos_mix.index(self.modo_reactivo) if self.modo_reactivo in modos_mix else -1
                self.modo_reactivo = modos_mix[(actual_i + 1) % len(modos_mix)]

            objetivo_env = 1.0 if es_golpe else energia_contraste
            if objetivo_env > self._envolvente:
                self._envolvente = self._envolvente * 0.2 + objetivo_env * 0.8
            else:
                self._envolvente = self._envolvente * self.velocidad_caida
                if self._envolvente < 0.015:
                    self._envolvente = 0.0

            # Calcular color y enviarlo al MotorDMX
            bandas_dict = {
                "sub_bajos": b1 * factor_ganancia,
                "bajos": bajos_esc,
                "medios_bajos": b3 * factor_ganancia,
                "medios": medios_esc,
                "voz": self._nivel_voz,
                "agudos": agudos_esc,
                "todo": max(nivel, medios_esc * 0.85, agudos_esc * 0.78),
                "flujo": flujo,
                "centroide": self._centroide_suavizado,
            }
            r, g, b, w = self._calcular_color(bajos_esc, medios_esc, agudos_esc, es_golpe, ahora_ms)
            self._enviar_al_motor(r, g, b, w, bandas6, bandas_dict, ahora_ms)

            # Construir 64 barras visuales para el canvas web (30 Hz a 12 kHz logarítmico)
            barras = self._construir_barras_visuales(espectro, frecuencias)
            self.telemetria = {
                "activo": True,
                "dispositivo": self.dispositivo_actual_nombre,
                "barras": barras,
                "bajos": bajos_esc if self._puerta_abierta else 0.0,
                "medios": medios_esc if self._puerta_abierta else 0.0,
                "agudos": agudos_esc if self._puerta_abierta else 0.0,
                "nivel": nivel,
                "flujo_espectral": flujo if self._puerta_abierta else 0.0,
                "centroide_espectral": self._centroide_suavizado,
                "presencia_vocal": self._nivel_voz if self._puerta_abierta else 0.0,
                "voz_activa": bool(self._voz_activa and self._puerta_abierta),
                "brillo_agudo": brillo_agudo if self._puerta_abierta else 0.0,
                "bpm_estimado": round(self._bpm_estimado, 1),
                "es_drop": es_drop,
                "auto_dj_activo": self.auto_dj_activo,
                "auto_dj_perfil": self._autodj_perfil,
                "auto_dj_reparto": self._autodj_reparto,
                "auto_dj_candidato": self._autodj_candidato,
                "auto_dj_votos": self._autodj_votos,
                "auto_dj_bloqueo_seg": self._autodj_bloqueo_seg,
                "auto_dj_detalle": self._autodj_detalle,
                "auto_dj_revision": self._autodj_revision,
                "auto_dj_estado": {
                    "modo_reactivo": self.modo_reactivo,
                    "paleta_activa": self.paleta_activa,
                    "filtro_frecuencia": self.filtro_frecuencia,
                    "criterio_disparo": self.criterio_disparo,
                    "curva_respuesta": self.curva_respuesta,
                    "distribucion_salidas": self.distribucion_salidas,
                    "umbral_disparo": round(self.umbral_disparo, 2),
                    "velocidad_caida": round(self.velocidad_caida, 2),
                    "cooldown_cambio_ms": int(self.cooldown_cambio_ms),
                    "brillo_minimo": int(self.brillo_minimo),
                    "agc_activo": bool(self.agc_activo),
                    "invertir_reaccion": bool(self.invertir_reaccion),
                    "flash_blanco_golpe": bool(self.flash_blanco_golpe),
                    "reglas_salidas": self._reglas_auto_dj,
                } if self.auto_dj_activo else None,
                "modo_actual": self.modo_reactivo,
                "paleta_actual": self.paleta_activa,
                "puerta_abierta": self._puerta_abierta,
                "es_golpe": es_golpe,
                "calibrando": self._calibrando,
                "puerta_ruido": self.puerta_ruido,
                "umbral_disparo": self.umbral_disparo,
            }

    def _construir_barras_visuales(self, espectro, frecuencias):
        # 64 bandas distribuidas de 35 Hz a 11000 Hz
        bordes = np.geomspace(35.0, 11000.0, 65)
        barras = []
        for i in range(64):
            val = self._energia_rango_hz(espectro, frecuencias, bordes[i], bordes[i + 1])
            barras.append(int(min(255, val * 255)))
        return barras

    def _calcular_color(self, bajos, medios, agudos, es_golpe, ahora_ms):
        paleta = self._obtener_paleta()
        c_act = paleta[self._indice_color % len(paleta)]
        c_alt = paleta[(self._indice_color + 1) % len(paleta)]
        env = self._envolvente
        pulso = self._pulso_golpe

        r = g = b = w = 0.0

        if self.modo_reactivo == "apagado_enciende":
            c0 = paleta[0]
            niv = max(pulso, env * 0.85)
            r, g, b, w = c0[0] * niv, c0[1] * niv, c0[2] * niv, c0[3] * niv
        elif self.modo_reactivo == "apagado_cambia":
            niv = max(pulso, env * 0.7)
            r, g, b, w = c_act[0] * niv, c_act[1] * niv, c_act[2] * niv, c_act[3] * niv
        elif self.modo_reactivo == "fijo_cambia_golpe":
            boost = 0.65 + pulso * 0.35
            r, g, b, w = c_act[0] * boost, c_act[1] * boost, c_act[2] * boost, c_act[3] * boost
        elif self.modo_reactivo == "solo_bombo":
            r, g, b = c_act[0] * pulso, c_act[1] * pulso, c_act[2] * pulso
            w = 120.0 if es_golpe else 0.0
        elif self.modo_reactivo == "espectro":
            if self._puerta_abierta:
                rb, mg, ab = bajos ** 2.2, medios ** 2.2, agudos ** 2.2
                mx = max(rb, mg, ab, 0.01)
                r = (rb if rb / mx > 0.6 else rb * 0.25) * 255.0
                g = (mg if mg / mx > 0.6 else mg * 0.25) * 255.0
                b = (ab if ab / mx > 0.6 else ab * 0.25) * 255.0
                w = 140.0 if es_golpe else 0.0
        elif self.modo_reactivo == "club":
            intens = 0.1 + max(pulso, env) * 0.9
            r, g, b = c_act[0] * intens, c_act[1] * intens, c_act[2] * intens
            w = 200.0 if es_golpe else 0.0
        elif self.modo_reactivo == "estrobo_beat":
            if pulso > 0.55:
                r = g = b = w = 255.0
        elif self.modo_reactivo == "semaforo_volumen":
            if env > 0.02:
                if env < 0.4:
                    g, b = env * 2.5 * 255.0, (1.0 - env) * 160.0
                elif env < 0.75:
                    r, g = 255.0 * env, 190.0 * env
                else:
                    r, g, b, w = 255.0, 20.0, 10.0, (env - 0.72) * 3.5 * 255.0
        elif self.modo_reactivo == "energia":
            r, g, b, w = env * 255.0, env * 120.0, env * 15.0, (env ** 1.8) * 255.0
        elif self.modo_reactivo == "dual_bajo_agudo":
            if self._puerta_abierta:
                kb, ka = bajos ** 2.0, agudos ** 2.0
                r = c_act[0] * kb + c_alt[0] * ka
                g = c_act[1] * kb + c_alt[1] * ka
                b = c_act[2] * kb + c_alt[2] * ka
        elif self.modo_reactivo == "aplauso_switch":
            if self._estado_switch:
                r, g, b, w = c_act
        elif self.modo_reactivo == "onda_chill":
            ps = 0.2 + env * 0.8
            mez = (math.sin(ahora_ms * 0.0012) + 1.0) / 2.0
            r = (c_act[0] * mez + c_alt[0] * (1.0 - mez)) * ps
            g = (c_act[1] * mez + c_alt[1] * (1.0 - mez)) * ps
            b = (c_act[2] * mez + c_alt[2] * (1.0 - mez)) * ps
        elif self.modo_reactivo == "fuego_musical":
            llama = min(1.0, 0.15 + env * 0.85 + (0.25 if es_golpe else 0.0))
            titileo = 0.82 + 0.18 * math.sin(ahora_ms * 0.021)
            r = 255.0 * llama * titileo
            g = (45.0 + 105.0 * (llama ** 1.5)) * titileo
            b = 10.0 * llama
            w = 180.0 * pulso if es_golpe else 25.0 * llama
        elif self.modo_reactivo == "arcoiris_ritmo":
            self._fase_arcoiris = (self._fase_arcoiris + 0.004 + env * 0.032 + (0.14 if es_golpe else 0.0)) % 1.0
            rf, gf, bf = colorsys.hsv_to_rgb(self._fase_arcoiris, 1.0, max(0.12, max(env, pulso)))
            r, g, b = rf * 255.0, gf * 255.0, bf * 255.0
        elif self.modo_reactivo == "aurora_musical":
            o1 = (math.sin(ahora_ms * 0.0018 + medios * 2.0) + 1.0) / 2.0
            br = 0.12 + max(env, agudos * 0.8) * 0.88
            r = 120.0 * (1.0 - o1) * br
            g = (80.0 + 175.0 * o1) * br
            b = (110.0 + 145.0 * (1.0 - o1)) * br
        elif self.modo_reactivo == "tormenta_musical":
            if pulso > 0.35:
                r, g, b, w = 220.0 * pulso, 235.0 * pulso, 255.0 * pulso, 255.0 * pulso
            else:
                r, g, b, w = 4.0, 12.0, 38.0 + env * 35.0, 0.0
        elif self.modo_reactivo == "sidechain_inverso":
            inv = max(0.05, 1.0 - max(pulso, env * 0.9))
            r, g, b, w = c_act[0] * inv, c_act[1] * inv, c_act[2] * inv, c_act[3] * inv
        elif self.modo_reactivo == "pulso_doble":
            delta = ahora_ms - self._ultimo_golpe_ms
            if delta < 75 or (120 <= delta < 195):
                r, g, b, w = c_act[0], c_act[1], c_act[2], 140.0
        elif self.modo_reactivo == "psicodelico":
            f1 = (math.sin(ahora_ms * 0.008 + bajos * 4.0) + 1.0) / 2.0
            f2 = (math.cos(ahora_ms * 0.011 + agudos * 4.0) + 1.0) / 2.0
            br = max(0.1, env)
            r = (c_act[0] * f1 + c_alt[0] * (1.0 - f1)) * br
            g = (c_act[1] * f2 + c_alt[1] * (1.0 - f2)) * br
            b = (c_act[2] * (1.0 - f1) + c_alt[2] * f2) * br
        elif self.modo_reactivo == "vela_ambiente":
            base_v = 0.25 + env * 0.75
            onda_v = 0.88 + 0.12 * math.sin(ahora_ms * 0.013) * math.cos(ahora_ms * 0.007)
            r, g, b, w = 255.0 * base_v * onda_v, 115.0 * base_v * onda_v, 12.0 * base_v, 110.0 * base_v * onda_v
        elif self.modo_reactivo == "timbre_color":
            tono = (self._centroide_suavizado * 0.85) % 1.0
            br = max(0.08, min(1.0, max(env, self._flujo_actual * 0.9)))
            rf, gf, bf = colorsys.hsv_to_rgb(tono, 0.95, br)
            r, g, b = rf * 255.0, gf * 255.0, bf * 255.0
            w = 140.0 * self._flujo_actual if self._centroide_suavizado > 0.72 else 0.0
        elif self.modo_reactivo == "ataque_espectral":
            imp = min(1.0, max(self._flujo_actual * 1.35, pulso * 0.9))
            r, g, b, w = c_act[0] * imp, c_act[1] * imp, c_act[2] * imp, c_act[3] * imp

        if self.invertir_reaccion and self.modo_reactivo not in ("sidechain_inverso", "aplauso_switch"):
            r, g, b, w = max(0.0, 255.0 - r), max(0.0, 255.0 - g), max(0.0, 255.0 - b), max(0.0, 120.0 - w)

        if self.flash_blanco_golpe and pulso > 0.55:
            w = max(w, 255.0 * pulso)

        if self.brillo_minimo > 0 and self.modo_reactivo != "aplauso_switch":
            fp = self.brillo_minimo / 255.0
            r = max(r, c_act[0] * fp)
            g = max(g, c_act[1] * fp)
            b = max(b, c_act[2] * fp)

        suav = (
            0.12
            if self.modo_reactivo in ("apagado_enciende", "apagado_cambia", "solo_bombo", "estrobo_beat", "aplauso_switch")
            else 0.30
        )
        valores = [r, g, b, w]
        for i in range(4):
            self._color_suavizado[i] = self._color_suavizado[i] * suav + valores[i] * (1.0 - suav)

        return tuple(0 if v < 3 else min(255, int(round(v))) for v in self._color_suavizado)

    def _obtener_salidas_disponibles_autodj(self):
        """Devuelve la lista ordenada de salidas (1..6) que el usuario dejó habilitadas manualmente."""
        activas_efecto = set(self.motor_dmx.salidas_activas_efecto or [1, 2, 3, 4, 5, 6])
        reglas_usuario = self.motor_dmx.configuracion.get("reglas_salidas", [])
        disponibles = []
        for idx in range(6):
            num_s = idx + 1
            if num_s not in activas_efecto:
                continue
            regla_u = reglas_usuario[idx] if idx < len(reglas_usuario) else {}
            if regla_u.get("activa", True):
                disponibles.append(num_s)
        return disponibles or [1]

    def _construir_reglas_auto_dj(self, perfil, salidas_disponibles=None, con_voz=False):
        """
        Adapta la coreografía del género dinámicamente SOLO a las tiras habilitadas por el usuario.
        Cuando detecta voces activas (con_voz=True), reserva automáticamente 1 o 2 tiras centrales
        para la voz, otras para bajos/bombo y el resto para música/melodía.
        """
        colores_eq = ["#ff0044", "#ff6a00", "#ffdd00", "#00e676", "#00ccff", "#7b2cff"]
        disp = list(salidas_disponibles or self._obtener_salidas_disponibles_autodj())
        n_disp = len(disp)

        if con_voz and n_disp >= 2:
            # Colores armónicos para Voz, Bajos y Música según el género activo
            temas_voz = {
                "Dubstep / Bass Heavy": ("#00ff88", "#ff00aa", "#ffffff", 150, "cambia_al_encender"),
                "House / Deep House": ("#ff0066", "#00e5ff", "#ffd6a0", 130, "timbre_brillo"),
                "Techno / Hardstyle": ("#ff0033", "#0088ff", "#ffffff", 170, "cambia_golpe"),
                "Drum & Bass / Jungle": ("#9900ff", "#00ff88", "#ffe0b0", 140, "aleatorio_al_encender"),
                "Synthwave / Retrowave": ("#ff1493", "#00e5ff", "#ffbbdd", 110, "timbre_brillo"),
                "Metal / Hard Rock": ("#ff1100", "#ff7700", "#ffffff", 180, "cambia_golpe"),
                "Rock Alternativo / Indie": ("#ff2233", "#ffaa00", "#ffe4b5", 130, "cambia_al_encender"),
                "Reggaeton / Urbano": ("#ff0055", "#00e676", "#ffd966", 120, "cambia_al_encender"),
                "Hip-Hop / Trap": ("#aa00ff", "#00ccff", "#ffe5b4", 130, "cambia_al_encender"),
                "Latina / Salsa / Cumbia": ("#ff3300", "#ffdd00", "#fff0cc", 110, "arcoiris_banda"),
                "Jazz / Funk / Soul": ("#ff7700", "#00ccaa", "#ffcf88", 140, "calido_frio"),
                "Acustica / Balada": ("#ff8833", "#44aaff", "#ffddaa", 160, "calido_frio"),
                "Chill / Lo-Fi / Ambient": ("#0077ff", "#8844ff", "#cceeff", 120, "calido_frio"),
            }
            c_bajos, c_musica, c_voz, w_voz, modo_col_musica = temas_voz.get(
                perfil, ("#ff0055", "#00ccff", "#ffe6c0", 130, "cambia_al_encender")
            )

            # Reparto inteligente simétrico según cantidad de tiras disponibles (2..6)
            asignacion = {}  # pos en disp -> tipo ("bajos" | "voz" | "musica")
            if n_disp == 2:
                asignacion = {0: "bajos", 1: "voz"}
                n_b, n_v, n_m = 1, 1, 0
            elif n_disp == 3:
                asignacion = {0: "bajos", 1: "voz", 2: "musica"}
                n_b, n_v, n_m = 1, 1, 1
            elif n_disp == 4:
                if perfil in ("Acustica / Balada", "Jazz / Funk / Soul"):
                    asignacion = {0: "bajos", 1: "voz", 2: "voz", 3: "musica"}
                    n_b, n_v, n_m = 1, 2, 1
                else:
                    asignacion = {0: "bajos", 1: "voz", 2: "musica", 3: "bajos"}
                    n_b, n_v, n_m = 2, 1, 1
            elif n_disp == 5:
                asignacion = {0: "bajos", 1: "musica", 2: "voz", 3: "musica", 4: "bajos"}
                n_b, n_v, n_m = 2, 1, 2
            else:  # 6 tiras: 2 Bajos extremos (1,6) · 2 Voz centro (3,4) · 2 Música (2,5)
                asignacion = {0: "bajos", 1: "musica", 2: "voz", 3: "voz", 4: "musica", 5: "bajos"}
                n_b, n_v, n_m = 2, 2, 2

            self._autodj_reparto = f"{n_b} Bajos · {n_v} Voz · {n_m} Musica"
            resultado = []
            pos_act = 0
            for idx in range(6):
                num_s = idx + 1
                if num_s in disp:
                    rol = asignacion[pos_act]
                    pos_act += 1
                    if rol == "voz":
                        resultado.append({
                            "salida": num_s,
                            "activa": True,
                            "grupo": "B",
                            "color": c_voz,
                            "blanco": w_voz,
                            "modo_color": "calido_frio" if perfil in ("Acustica / Balada", "Chill / Lo-Fi / Ambient", "Jazz / Funk / Soul") else "timbre_brillo",
                            "banda": "voz",
                            "reaccion": "apagado_enciende",
                            "min_brillo": 14,
                            "max_brillo": 100,
                            "ganancia": 1.25,
                        })
                    elif rol == "bajos":
                        resultado.append({
                            "salida": num_s,
                            "activa": True,
                            "grupo": "A",
                            "color": c_bajos,
                            "blanco": 30 if perfil in ("Dubstep / Bass Heavy", "Techno / Hardstyle", "Metal / Hard Rock") else 0,
                            "modo_color": "cambia_al_encender",
                            "banda": "bajos",
                            "reaccion": "pulso_golpe" if perfil in ("House / Deep House", "Techno / Hardstyle") else "apagado_enciende",
                            "min_brillo": 6,
                            "max_brillo": 100,
                            "ganancia": 1.15,
                        })
                    else:  # musica
                        resultado.append({
                            "salida": num_s,
                            "activa": True,
                            "grupo": "C",
                            "color": c_musica,
                            "blanco": 0,
                            "modo_color": modo_col_musica,
                            "banda": "agudos" if pos_act > n_disp // 2 else "medios_bajos",
                            "reaccion": "apagado_enciende",
                            "min_brillo": 10,
                            "max_brillo": 95,
                            "ganancia": 1.18,
                        })
                else:
                    resultado.append({
                        "salida": num_s,
                        "activa": False,
                        "grupo": "A" if idx < 2 else ("B" if idx < 4 else "C"),
                        "color": colores_eq[idx],
                        "blanco": 0,
                        "modo_color": "color_fijo",
                        "banda": "bajos",
                        "reaccion": "apagado_enciende",
                        "min_brillo": 0,
                        "max_brillo": 100,
                        "ganancia": 1.0,
                    })
            return resultado

        self._autodj_reparto = f"{n_disp} Instrumental / Ritmo"
        # Roles ordenados por prioridad visual (los primeros siempre cubren bombo/bajos y energía completa)
        roles_por_perfil = {
            "Dubstep / Bass Heavy": [
                ("bajos", "aleatorio_al_encender", "apagado_enciende", "#b400ff", 40, 6, 100),
                ("sub_bajos", "cambia_al_encender", "pulso_golpe", "#00ff88", 60, 4, 100),
                ("bajos", "cambia_golpe", "apagado_enciende", "#ff0088", 40, 8, 100),
                ("medios_bajos", "aleatorio_al_encender", "apagado_enciende", "#00e5ff", 20, 8, 100),
                ("todo", "cambia_al_encender", "doble_destello", "#ffffff", 180, 6, 100),
                ("bajos", "aleatorio_al_encender", "pico_retenido", "#ff2255", 50, 8, 100),
            ],
            "House / Deep House": [
                ("bajos", "cambia_al_encender", "apagado_enciende", "#ff0066", 0, 8, 100),
                ("todo", "timbre_brillo", "invertido", "#2244ff", 0, 14, 92),
                ("bajos", "cambia_al_encender", "pulso_golpe", "#ff00cc", 0, 6, 100),
                ("medios", "timbre_brillo", "apagado_enciende", "#00d4ff", 0, 10, 95),
                ("agudos", "cambia_golpe", "apagado_enciende", "#00ffaa", 90, 8, 95),
                ("todo", "arcoiris_banda", "respiracion_banda", "#aa44ff", 0, 12, 90),
            ],
            "Techno / Hardstyle": [
                ("bajos", "cambia_golpe", "apagado_enciende", "#ff0033", 100, 4, 100),
                ("bajos", "cambia_al_encender", "pulso_golpe", "#0055ff", 140, 4, 100),
                ("todo", "cambia_golpe", "doble_destello", "#ffffff", 200, 4, 100),
                ("bajos", "cambia_al_encender", "apagado_enciende", "#00ffff", 80, 4, 100),
                ("medios_bajos", "cambia_golpe", "apagado_enciende", "#ff0033", 80, 4, 100),
                ("todo", "cambia_golpe", "estrobo_golpe", "#ffffff", 220, 4, 100),
            ],
            "Drum & Bass / Jungle": [
                ("bajos", "aleatorio_al_encender", "apagado_enciende", "#8800ff", 20, 8, 100),
                ("todo", "aleatorio_al_encender", "doble_destello", "#00ff66", 60, 8, 100),
                ("sub_bajos", "cambia_al_encender", "pico_retenido", "#ff00aa", 0, 6, 100),
                ("medios", "aleatorio_al_encender", "apagado_enciende", "#00ccff", 20, 8, 100),
                ("agudos", "cambia_golpe", "apagado_enciende", "#ffdd00", 120, 6, 100),
                ("bajos", "cambia_golpe", "pulso_golpe", "#ffffff", 140, 6, 100),
            ],
            "Synthwave / Retrowave": [
                ("bajos", "cambia_al_encender", "apagado_enciende", "#ff1493", 0, 14, 100),
                ("medios", "timbre_brillo", "respiracion_banda", "#00e5ff", 0, 16, 95),
                ("todo", "timbre_brillo", "apagado_enciende", "#9933ff", 0, 14, 95),
                ("medios_bajos", "arcoiris_banda", "apagado_enciende", "#ff44cc", 0, 12, 95),
                ("agudos", "timbre_brillo", "pico_retenido", "#00bfff", 0, 12, 95),
                ("bajos", "cambia_al_encender", "respiracion_banda", "#ff1493", 0, 14, 100),
            ],
            "Metal / Hard Rock": [
                ("bajos", "cambia_golpe", "apagado_enciende", "#ff0000", 40, 8, 100),
                ("todo", "cambia_golpe", "apagado_enciende", "#ff4400", 80, 8, 100),
                ("medios", "cambia_golpe", "doble_destello", "#ff7700", 90, 6, 100),
                ("medios_bajos", "cambia_al_encender", "apagado_enciende", "#ff1100", 40, 8, 100),
                ("agudos", "cambia_golpe", "apagado_enciende", "#ffffff", 200, 6, 100),
                ("bajos", "cambia_golpe", "pulso_golpe", "#ffaa00", 120, 6, 100),
            ],
            "Rock Alternativo / Indie": [
                ("bajos", "cambia_al_encender", "apagado_enciende", "#ff2233", 0, 10, 100),
                ("medios", "cambia_al_encender", "apagado_enciende", "#ff7700", 0, 10, 100),
                ("todo", "cambia_golpe", "apagado_enciende", "#ffdd00", 0, 10, 100),
                ("medios_bajos", "cambia_al_encender", "pico_retenido", "#00e676", 0, 10, 100),
                ("agudos", "timbre_brillo", "apagado_enciende", "#00ccff", 0, 10, 100),
                ("bajos", "cambia_al_encender", "pulso_golpe", "#7b2cff", 0, 8, 100),
            ],
            "Reggaeton / Urbano": [
                ("bajos", "cambia_al_encender", "apagado_enciende", "#ff0044", 0, 8, 100),
                ("sub_bajos", "cambia_al_encender", "pulso_golpe", "#ff6600", 0, 6, 100),
                ("medios", "cambia_al_encender", "apagado_enciende", "#00e676", 0, 10, 100),
                ("todo", "cambia_al_encender", "apagado_enciende", "#ffdd00", 0, 10, 100),
                ("agudos", "aleatorio_al_encender", "apagado_enciende", "#00d4ff", 0, 8, 100),
                ("bajos", "cambia_golpe", "apagado_enciende", "#cc00ff", 0, 8, 100),
            ],
            "Hip-Hop / Trap": [
                ("sub_bajos", "cambia_al_encender", "pico_retenido", "#aa00ff", 0, 8, 100),
                ("bajos", "cambia_al_encender", "apagado_enciende", "#ff0055", 0, 8, 100),
                ("todo", "calido_frio", "apagado_enciende", "#ff4400", 0, 8, 100),
                ("medios", "timbre_brillo", "apagado_enciende", "#0099ff", 0, 8, 100),
                ("agudos", "aleatorio_al_encender", "doble_destello", "#ffffff", 160, 6, 100),
                ("bajos", "cambia_golpe", "pulso_golpe", "#00ffff", 80, 6, 100),
            ],
            "Latina / Salsa / Cumbia": [
                ("bajos", "cambia_al_encender", "apagado_enciende", "#ff3300", 0, 12, 100),
                ("medios", "arcoiris_banda", "apagado_enciende", "#ffbb00", 0, 12, 100),
                ("todo", "cambia_al_encender", "apagado_enciende", "#00e676", 0, 12, 100),
                ("medios_bajos", "arcoiris_banda", "apagado_enciende", "#00d4ff", 0, 12, 100),
                ("agudos", "cambia_golpe", "apagado_enciende", "#ff0088", 40, 10, 100),
                ("todo", "arcoiris_banda", "pico_retenido", "#7b2cff", 0, 12, 100),
            ],
            "Jazz / Funk / Soul": [
                ("bajos", "timbre_brillo", "pico_retenido", "#ff7700", 30, 14, 92),
                ("medios", "calido_frio", "apagado_enciende", "#ffaa22", 30, 14, 95),
                ("todo", "timbre_brillo", "respiracion_banda", "#00ccaa", 20, 14, 90),
                ("medios_bajos", "calido_frio", "pico_retenido", "#ff4466", 20, 12, 92),
                ("agudos", "timbre_brillo", "apagado_enciende", "#44aaff", 20, 12, 90),
                ("todo", "calido_frio", "respiracion_banda", "#ff8822", 30, 14, 90),
            ],
            "Acustica / Balada": [
                ("todo", "calido_frio", "respiracion_banda", "#ff8833", 90, 22, 82),
                ("medios", "calido_frio", "apagado_enciende", "#ffaa44", 70, 20, 86),
                ("todo", "timbre_brillo", "respiracion_banda", "#ffbb66", 60, 18, 86),
                ("medios", "timbre_brillo", "apagado_enciende", "#00ccff", 40, 18, 86),
                ("agudos", "calido_frio", "pico_retenido", "#66aaff", 30, 16, 80),
                ("todo", "calido_frio", "respiracion_banda", "#ff8833", 90, 22, 82),
            ],
            "Chill / Lo-Fi / Ambient": [
                ("todo", "calido_frio", "respiracion_banda", "#0077ff", 40, 24, 76),
                ("bajos", "timbre_brillo", "respiracion_banda", "#00ccaa", 30, 20, 78),
                ("medios", "timbre_brillo", "respiracion_banda", "#3366ff", 20, 20, 80),
                ("todo", "arcoiris_banda", "respiracion_banda", "#8844ff", 20, 20, 80),
                ("agudos", "timbre_brillo", "pico_retenido", "#00e5ff", 20, 18, 76),
                ("todo", "calido_frio", "respiracion_banda", "#0077ff", 40, 24, 76),
            ],
        }
        roles_default = [
            ("bajos", "cambia_al_encender", "apagado_enciende", "#ff0044", 0, 10, 100),
            ("todo", "cambia_al_encender", "apagado_enciende", "#ff6a00", 0, 10, 100),
            ("medios", "cambia_al_encender", "apagado_enciende", "#ffdd00", 0, 10, 100),
            ("medios_bajos", "timbre_brillo", "apagado_enciende", "#00e676", 0, 10, 100),
            ("agudos", "cambia_golpe", "apagado_enciende", "#00ccff", 40, 8, 100),
            ("bajos", "cambia_al_encender", "pulso_golpe", "#7b2cff", 0, 8, 100),
        ]
        roles = roles_por_perfil.get(perfil, roles_default)

        resultado = []
        pos_activa = 0
        for idx in range(6):
            num_s = idx + 1
            if num_s in disp:
                banda, modo_col, reaccion, color, blanco, min_b, max_b = roles[pos_activa % len(roles)]
                # Si el usuario solo tiene 1 tira activa, forzar reaccion con toda la mezcla/bajos para que nunca quede muerta
                if len(disp) == 1:
                    banda = "bajos" if perfil in ("Dubstep / Bass Heavy", "Techno / Hardstyle", "Reggaeton / Urbano", "Hip-Hop / Trap") else "todo"
                    reaccion = "apagado_enciende"
                grupo = "A" if pos_activa < 2 else ("B" if pos_activa < 4 else "C")
                resultado.append({
                    "salida": num_s,
                    "activa": True,
                    "grupo": grupo,
                    "color": color or colores_eq[idx],
                    "blanco": blanco,
                    "modo_color": modo_col,
                    "banda": banda,
                    "reaccion": reaccion,
                    "min_brillo": min_b,
                    "max_brillo": max_b,
                    "ganancia": 1.15,
                })
                pos_activa += 1
            else:
                resultado.append({
                    "salida": num_s,
                    "activa": False,
                    "grupo": "A" if idx < 2 else ("B" if idx < 4 else "C"),
                    "color": colores_eq[idx],
                    "blanco": 0,
                    "modo_color": "color_fijo",
                    "banda": "bajos",
                    "reaccion": "apagado_enciende",
                    "min_brillo": 0,
                    "max_brillo": 100,
                    "ganancia": 1.0,
                })
        return resultado

    def _clasificar_genero_auto_dj(self, bpm, m_sub, m_b, m_m, m_a, m_c, m_en, m_f, m_pl, var_c, es_drop):
        """Clasifica el audio sostenido en 14 géneros y subgéneros musicales."""
        if m_en < 0.25 or (bpm < 84.0 and m_f < 0.14 and m_b < 0.28):
            return "Chill / Lo-Fi / Ambient"
        if m_en < 0.40 and m_m > m_b * 1.15 and m_f < 0.20:
            return "Acustica / Balada"
        # Dubstep / Bass Heavy (ej. Skrillex): bajos/sub muy dominantes sobre medios/agudos, drops o 130-155 / 68-78 BPM
        if (
            (es_drop and (m_b > 0.42 or m_sub > 0.40))
            or (m_b > 0.36 and m_b > m_m * 1.24 and (bpm >= 126.0 or bpm <= 78.0))
            or (m_sub > 0.46 and m_f > 0.24)
        ):
            return "Dubstep / Bass Heavy"
        if bpm >= 158.0 and m_f > 0.28 and m_a > 0.30:
            return "Drum & Bass / Jungle"
        if m_pl > 0.44 and m_en > 0.50 and m_m > 0.40 and m_f > 0.24:
            return "Metal / Hard Rock"
        if bpm >= 130.0 and m_b >= 0.36 and m_en >= 0.46:
            return "Techno / Hardstyle"
        if 116.0 <= bpm < 130.0 and m_b >= 0.34 and m_pl < 0.42:
            return "House / Deep House"
        if m_sub > m_m * 1.20 and m_a >= 0.25 and (bpm < 90.0 or bpm >= 128.0):
            return "Hip-Hop / Trap"
        if 86.0 <= bpm <= 106.0 and m_b >= 0.34 and m_m >= 0.24:
            return "Reggaeton / Urbano"
        if var_c > 0.042 and 82.0 <= bpm <= 122.0 and m_m >= 0.32 and m_pl < 0.38:
            return "Jazz / Funk / Soul"
        if 96.0 <= bpm <= 122.0 and m_c > 0.44 and m_f < 0.22 and m_en >= 0.34:
            return "Synthwave / Retrowave"
        if (m_m + m_a) > m_b * 1.45 and m_f > 0.22 and 94.0 <= bpm <= 126.0:
            return "Latina / Salsa / Cumbia"
        if m_m >= 0.34 and m_f > 0.20 and m_pl >= 0.28:
            return "Rock Alternativo / Indie"
        return "Pop / Dance Pop"

    def _aplicar_perfil_auto_dj(self, perfil, bpm):
        """Aplica la receta completa de DSP, luces y las tiras disponibles para el género seleccionado."""
        recetas = {
            "Dubstep / Bass Heavy": ("apagado_cambia", "rave", "solo_bajos", "golpe_beat", "dinamica", "personalizado_por_tira", 0.36, 0.78, 200, 8, True),
            "House / Deep House": ("sidechain_inverso", "vaporwave", "solo_bajos", "cada_2_golpes", "dinamica", "personalizado_por_tira", 0.38, 0.80, 220, 8, True),
            "Techno / Hardstyle": ("apagado_cambia", "neon", "solo_bajos", "golpe_beat", "agresiva", "personalizado_por_tira", 0.40, 0.76, 190, 5, True),
            "Drum & Bass / Jungle": ("apagado_cambia", "rave", "todas", "golpe_beat", "dinamica", "personalizado_por_tira", 0.38, 0.76, 180, 8, True),
            "Synthwave / Retrowave": ("psicodelico", "vaporwave", "musical", "cada_4_golpes", "dinamica", "personalizado_por_tira", 0.36, 0.85, 300, 14, False),
            "Metal / Hard Rock": ("fuego_musical", "fuego", "todas", "flujo_espectral", "dinamica", "personalizado_por_tira", 0.42, 0.78, 190, 8, True),
            "Rock Alternativo / Indie": ("espectro", "fuego", "musical", "flujo_espectral", "dinamica", "personalizado_por_tira", 0.38, 0.82, 240, 10, False),
            "Reggaeton / Urbano": ("apagado_cambia", "tropical", "solo_bajos", "golpe_beat", "dinamica", "personalizado_por_tira", 0.38, 0.78, 230, 8, False),
            "Hip-Hop / Trap": ("solo_bombo", "neon", "solo_bajos", "golpe_beat", "dinamica", "personalizado_por_tira", 0.38, 0.78, 240, 8, False),
            "Pop / Dance Pop": ("club", "arcoiris", "musical", "cada_2_golpes", "dinamica", "personalizado_por_tira", 0.38, 0.82, 240, 10, False),
            "Latina / Salsa / Cumbia": ("arcoiris_ritmo", "tropical", "voz_agudos", "flujo_espectral", "dinamica", "personalizado_por_tira", 0.38, 0.82, 230, 12, False),
            "Jazz / Funk / Soul": ("timbre_color", "fuego", "musical", "cambio_brillo", "dinamica", "personalizado_por_tira", 0.35, 0.86, 320, 14, False),
            "Acustica / Balada": ("vela_ambiente", "oceano", "voz_agudos", "pico_vocal", "logaritmica", "personalizado_por_tira", 0.32, 0.89, 400, 20, False),
            "Chill / Lo-Fi / Ambient": ("onda_chill", "oceano", "musical", "cambio_brillo", "logaritmica", "personalizado_por_tira", 0.30, 0.92, 460, 24, False),
        }
        r = recetas.get(perfil, recetas["Pop / Dance Pop"])
        (
            self.modo_reactivo,
            self.paleta_activa,
            self.filtro_frecuencia,
            self.criterio_disparo,
            self.curva_respuesta,
            self.distribucion_salidas,
            self.umbral_disparo,
            self.velocidad_caida,
            self.cooldown_cambio_ms,
            self.brillo_minimo,
            self.flash_blanco_golpe,
        ) = r
        self.agc_activo = True
        self.invertir_reaccion = False
        salidas_disp = self._obtener_salidas_disponibles_autodj()
        self._salidas_autodj_previas = tuple(salidas_disp)
        self._voz_autodj_previa = bool(self._voz_activa)
        self._autodj_perfil = perfil
        self._autodj_candidato = ""
        self._autodj_votos = 0
        self._reglas_auto_dj = self._construir_reglas_auto_dj(perfil, salidas_disp, con_voz=self._voz_activa)
        self._autodj_revision += 1
        self._autodj_detalle = (
            f"{self.modo_reactivo} | {self.paleta_activa} | {self._autodj_reparto} | {int(round(bpm))} BPM"
        )

    def _evaluar_auto_dj(self, ahora_ms, sub_b, bajos, medios, agudos, centroide, nivel, flujo, planitud, puerta_abierta, es_drop):
        """Analiza el perfil musical con ventana sostenida, detección de pausa entre canciones, cooldown y consenso de 3 votos."""
        # 1. Detectar pausa real entre canciones (>= 1.8s de silencio)
        if not puerta_abierta:
            if self._inicio_silencio_ms == 0.0:
                self._inicio_silencio_ms = ahora_ms
            return
        else:
            if self._inicio_silencio_ms > 0.0:
                if (ahora_ms - self._inicio_silencio_ms) >= 1800.0:
                    # Regresó música después de silencio -> posible canción nueva: limpiar ventana y permitir cambio rápido
                    self._cambio_cancion_pendiente = True
                    self._autodj_candidato = ""
                    self._autodj_votos = 0
                    self._ventana_autodj_sub.clear()
                    self._ventana_autodj_bajos.clear()
                    self._ventana_autodj_medios.clear()
                    self._ventana_autodj_agudos.clear()
                    self._ventana_autodj_centroide.clear()
                    self._ventana_autodj_energia.clear()
                    self._ventana_autodj_flujo.clear()
                    self._ventana_autodj_planitud.clear()
                self._inicio_silencio_ms = 0.0

        self._ventana_autodj_sub.append(sub_b)
        self._ventana_autodj_bajos.append(bajos)
        self._ventana_autodj_medios.append(medios)
        self._ventana_autodj_agudos.append(agudos)
        self._ventana_autodj_centroide.append(centroide)
        self._ventana_autodj_energia.append(nivel)
        self._ventana_autodj_flujo.append(flujo)
        self._ventana_autodj_planitud.append(planitud)
        if len(self._ventana_autodj_energia) > 240:
            self._ventana_autodj_sub.pop(0)
            self._ventana_autodj_bajos.pop(0)
            self._ventana_autodj_medios.pop(0)
            self._ventana_autodj_agudos.pop(0)
            self._ventana_autodj_centroide.pop(0)
            self._ventana_autodj_energia.pop(0)
            self._ventana_autodj_flujo.pop(0)
            self._ventana_autodj_planitud.pop(0)

        # Si el usuario encendió/apagó tiras o entró/salió voz cantada, reacomodar reparto al instante sin perder el género
        salidas_ahora = tuple(self._obtener_salidas_disponibles_autodj())
        voz_ahora = bool(self._voz_activa)
        if self._autodj_perfil != "Manual" and (
            (self._salidas_autodj_previas is not None and salidas_ahora != self._salidas_autodj_previas)
            or (voz_ahora != self._voz_autodj_previa)
        ):
            self._salidas_autodj_previas = salidas_ahora
            self._voz_autodj_previa = voz_ahora
            self._reglas_auto_dj = self._construir_reglas_auto_dj(self._autodj_perfil, salidas_ahora, con_voz=voz_ahora)
            self._autodj_revision += 1
            self._autodj_detalle = (
                f"{self.modo_reactivo} | {self.paleta_activa} | {self._autodj_reparto} | {int(round(self._bpm_estimado))} BPM"
            )

        # Actualizar cuenta regresiva de estabilidad
        if self._ultimo_cambio_perfil_ms > 0.0 and not self._cambio_cancion_pendiente:
            restante_ms = (self.auto_dj_cooldown_seg * 1000.0) - (ahora_ms - self._ultimo_cambio_perfil_ms)
            self._autodj_bloqueo_seg = max(0, int(math.ceil(restante_ms / 1000.0)))
        else:
            self._autodj_bloqueo_seg = 0

        if (ahora_ms - self._ultimo_eval_autodj_ms) < 2500.0:
            return
        if len(self._ventana_autodj_energia) < 20:
            return

        self._ultimo_eval_autodj_ms = ahora_ms
        n = len(self._ventana_autodj_energia)
        m_sub = sum(self._ventana_autodj_sub) / n
        m_b = sum(self._ventana_autodj_bajos) / n
        m_m = sum(self._ventana_autodj_medios) / n
        m_a = sum(self._ventana_autodj_agudos) / n
        m_c = sum(self._ventana_autodj_centroide) / n
        m_en = sum(self._ventana_autodj_energia) / n
        m_f = sum(self._ventana_autodj_flujo) / n
        m_pl = sum(self._ventana_autodj_planitud) / n
        var_c = sum(abs(x - m_c) for x in self._ventana_autodj_centroide) / n
        bpm = self._bpm_estimado

        candidato = self._clasificar_genero_auto_dj(
            bpm, m_sub, m_b, m_m, m_a, m_c, m_en, m_f, m_pl, var_c, es_drop
        )

        # Arranque inicial o canción nueva tras silencio: aplicar rápido para responder sin demora
        if self._autodj_perfil == "Manual" or self._cambio_cancion_pendiente:
            self._cambio_cancion_pendiente = False
            self._ultimo_cambio_perfil_ms = ahora_ms
            self._autodj_bloqueo_seg = self.auto_dj_cooldown_seg
            self._aplicar_perfil_auto_dj(candidato, bpm)
            return

        # Si sigue coincidiendo el género actual, cancelar cualquier candidato transitorio
        if candidato == self._autodj_perfil:
            self._autodj_candidato = ""
            self._autodj_votos = 0
            return

        # Cooldown de estabilidad activo: no cambiar de golpe
        if self._autodj_bloqueo_seg > 0:
            self._autodj_candidato = ""
            self._autodj_votos = 0
            return

        # Consenso de 3 evaluaciones consecutivas (~7.5s) para confirmar cambio real de canción/estilo
        if candidato == self._autodj_candidato:
            self._autodj_votos += 1
        else:
            self._autodj_candidato = candidato
            self._autodj_votos = 1

        if self._autodj_votos >= 3:
            self._ultimo_cambio_perfil_ms = ahora_ms
            self._autodj_bloqueo_seg = self.auto_dj_cooldown_seg
            self._aplicar_perfil_auto_dj(candidato, bpm)

    def _enviar_al_motor(self, r, g, b, w, bandas6, bandas_dict=None, ahora_ms=0.0):
        salidas = self.motor_dmx.salidas_activas_efecto or [1]
        if self.distribucion_salidas == "uniforme":
            self.motor_dmx.establecer_trama_audio(r, g, b, w, salidas_destino=salidas)
            return

        if self.distribucion_salidas == "personalizado_por_tira" and bandas_dict is not None:
            reglas = (
                self._reglas_auto_dj
                if (self.auto_dj_activo and self._reglas_auto_dj)
                else self.motor_dmx.configuracion.get("reglas_salidas", [])
            )
            paleta = self._obtener_paleta()
            mapa = {}
            nivel_global = bandas_dict.get("todo", 0.0)
            bajos_global = bandas_dict.get("bajos", 0.0)
            for idx in range(6):
                num_s = idx + 1
                regla = reglas[idx] if idx < len(reglas) else {}
                if (num_s not in salidas) or (not regla.get("activa", True)):
                    mapa[num_s] = [0, 0, 0, 0]
                    continue

                banda_nom = regla.get("banda", "bajos")
                gan_tira = float(regla.get("ganancia", 1.0))
                val_banda = bandas_dict.get(banda_nom, 0.0) * gan_tira

                # Auto-nivelación suave por banda: evita que 1 sola tira brille mientras las demás mueren
                self._pico_por_tira[idx] = max(val_banda, self._pico_por_tira[idx] * 0.992, 0.24)
                val_norm = min(1.0, (val_banda / self._pico_por_tira[idx]) * 0.88)
                val_crudo = max(min(1.0, val_banda), val_norm * (0.65 if self._puerta_abierta else 0.0))

                # En Auto-DJ, mezclar presencia musical global para que partes bajas/melódicas nunca dejen las tiras apagadas
                if self.auto_dj_activo and self._puerta_abierta:
                    val_crudo = max(val_crudo, nivel_global * 0.55, bajos_global * 0.45)

                puerta_tira = self.puerta_ruido * (0.42 if self._puerta_abierta else 1.0)
                abierta_tira = val_crudo >= puerta_tira
                en_tira = (
                    min(1.0, max(0.0, (val_crudo - puerta_tira) / max(0.15, 1.0 - puerta_tira))) ** 1.35
                    if abierta_tira
                    else 0.0
                )

                umbral_tira = max(puerta_tira + 0.12, self.umbral_disparo * 0.85)
                golpe_tira = False
                if (
                    abierta_tira
                    and val_crudo >= umbral_tira
                    and (ahora_ms - self._ultimo_golpe_tira_ms[idx]) >= self.cooldown_cambio_ms
                ):
                    golpe_tira = True
                    self._ultimo_golpe_tira_ms[idx] = ahora_ms
                    self._pulso_por_tira[idx] = 1.0
                    self._color_idx_por_tira[idx] = (self._color_idx_por_tira[idx] + 1) % len(paleta)
                else:
                    self._pulso_por_tira[idx] = max(0.0, self._pulso_por_tira[idx] * self.velocidad_caida)
                    if self._pulso_por_tira[idx] < 0.02:
                        self._pulso_por_tira[idx] = 0.0

                if en_tira > self._env_por_tira[idx]:
                    self._env_por_tira[idx] = self._env_por_tira[idx] * 0.25 + en_tira * 0.75
                else:
                    self._env_por_tira[idx] = self._env_por_tira[idx] * self.velocidad_caida
                    if self._env_por_tira[idx] < 0.015:
                        self._env_por_tira[idx] = 0.0

                if en_tira > self._pico_retenido_tira[idx]:
                    self._pico_retenido_tira[idx] = en_tira
                else:
                    self._pico_retenido_tira[idx] = max(0.0, self._pico_retenido_tira[idx] * 0.94 - 0.004)

                reaccion = regla.get("reaccion", "apagado_enciende")
                if reaccion == "fijo_brillo":
                    intensidad = 1.0
                elif reaccion == "pulso_golpe":
                    intensidad = max(self._pulso_por_tira[idx], self._env_por_tira[idx] * 0.35)
                elif reaccion == "invertido":
                    intensidad = max(0.08, 1.0 - max(self._pulso_por_tira[idx], self._env_por_tira[idx]))
                elif reaccion == "estrobo_golpe":
                    intensidad = 1.0 if self._pulso_por_tira[idx] > 0.50 else self._env_por_tira[idx] * 0.20
                elif reaccion == "pico_retenido":
                    intensidad = self._pico_retenido_tira[idx]
                elif reaccion == "respiracion_banda":
                    onda_r = 0.28 + 0.72 * ((math.sin(ahora_ms * 0.003 + idx * 0.9) + 1.0) / 2.0)
                    intensidad = min(1.0, onda_r * (0.38 + self._env_por_tira[idx] * 0.85))
                elif reaccion == "doble_destello":
                    dt_t = ahora_ms - self._ultimo_golpe_tira_ms[idx]
                    intensidad = (
                        1.0
                        if (self._puerta_abierta and (dt_t < 75 or (115 <= dt_t < 190)))
                        else self._env_por_tira[idx] * 0.30
                    )
                elif reaccion == "flujo_ataque":
                    intensidad = min(1.0, max(bandas_dict.get("flujo", 0.0) * 1.25, self._env_por_tira[idx] * 0.65))
                else:
                    intensidad = max(self._pulso_por_tira[idx] * 0.92, self._env_por_tira[idx])

                # Si hay música sonando suavemente (puerta abierta), mantener presencia viva mínima en Auto-DJ
                if self.auto_dj_activo and self._puerta_abierta:
                    intensidad = max(intensidad, 0.16 * max(nivel_global, self._envolvente, 0.35))

                # En silencio real (puerta cerrada) con Auto-DJ, apagar limpio; con música suave, mantener presencia viva
                min_b = float(regla.get("min_brillo", 0)) / 100.0
                if self.auto_dj_activo and not self._puerta_abierta:
                    min_b = 0.0
                max_b = float(regla.get("max_brillo", 100)) / 100.0
                escala = min_b + intensidad * max(0.0, max_b - min_b)
                if escala < 0.015:
                    escala = 0.0

                # Detectar transicion APAGADO -> ENCENDIDO para cambiar de color limpio al volver a encender
                encendida_ahora = escala > 0.03
                if encendida_ahora and not self._tira_encendida_previa[idx]:
                    modo_col_tmp = regla.get("modo_color", "color_fijo")
                    if modo_col_tmp == "cambia_al_encender":
                        self._color_idx_por_tira[idx] = (self._color_idx_por_tira[idx] + 1) % len(paleta)
                    elif modo_col_tmp == "aleatorio_al_encender" and len(paleta) > 1:
                        actual_c = self._color_idx_por_tira[idx] % len(paleta)
                        opciones = [i for i in range(len(paleta)) if i != actual_c]
                        self._color_idx_por_tira[idx] = random.choice(opciones)
                self._tira_encendida_previa[idx] = encendida_ahora

                modo_col = regla.get("modo_color", "color_fijo")
                if modo_col in ("cambia_golpe", "cambia_al_encender", "aleatorio_al_encender"):
                    cr, cg, cb, cw = paleta[self._color_idx_por_tira[idx] % len(paleta)]
                elif modo_col == "espectro":
                    cr, cg, cb, cw = r, g, b, w
                    escala = max_b
                elif modo_col == "timbre_brillo":
                    tono_t = (bandas_dict.get("centroide", 0.4) + idx * 0.08) % 1.0
                    rf, gf, bf = colorsys.hsv_to_rgb(tono_t, 1.0, 1.0)
                    cr, cg, cb, cw = rf * 255.0, gf * 255.0, bf * 255.0, 0
                elif modo_col == "arcoiris_banda":
                    self._fase_tira[idx] = (self._fase_tira[idx] + 0.003 + en_tira * 0.03) % 1.0
                    rf, gf, bf = colorsys.hsv_to_rgb(self._fase_tira[idx], 1.0, 1.0)
                    cr, cg, cb, cw = rf * 255.0, gf * 255.0, bf * 255.0, 0
                elif modo_col == "calido_frio":
                    cr = 255.0 * en_tira
                    cg = 120.0 * en_tira + 80.0 * (1.0 - en_tira)
                    cb = 255.0 * (1.0 - en_tira)
                    cw = 90.0 * en_tira
                else:
                    cr, cg, cb, _ = _hex_a_rgbw(regla.get("color", "#ff0033"))
                    cw = int(regla.get("blanco", 0))

                mapa[num_s] = [
                    int(cr * escala),
                    int(cg * escala),
                    int(cb * escala),
                    int(cw * escala),
                ]

            self.motor_dmx.establecer_trama_audio(0, 0, 0, 0, canales_por_salida=mapa)
            return

        colores_propios = self.motor_dmx.configuracion.get(
            "colores_salidas",
            ["#ff0033", "#0066ff", "#00ff66", "#ffaa00", "#cc00ff", "#00ffff"],
        )
        env = max(self._pulso_golpe, self._envolvente)

        def color_tira(num_s, escala=1.0):
            cr, cg, cb, cw = _hex_a_rgbw(colores_propios[num_s - 1])
            return [int(cr * escala), int(cg * escala), int(cb * escala), int(cw * escala)]

        mapa = {}
        if self.distribucion_salidas == "color_propio":
            for s in salidas:
                mapa[s] = color_tira(s, env)
        elif self.distribucion_salidas == "intercalado_1a1":
            activa = salidas[self._indice_salida_beat % len(salidas)]
            for s in salidas:
                mapa[s] = color_tira(s, env) if s == activa else [0, 0, 0, 0]
        elif self.distribucion_salidas == "pares_impares":
            turno_par = self._indice_salida_beat % 2
            for s in salidas:
                mapa[s] = color_tira(s, env) if (s % 2 == turno_par) else [0, 0, 0, 0]
        elif self.distribucion_salidas == "ping_pong":
            ciclo = salidas + list(reversed(salidas[1:-1])) if len(salidas) > 1 else salidas
            activa = ciclo[self._indice_salida_beat % len(ciclo)]
            for s in salidas:
                mapa[s] = color_tira(s, env) if s == activa else [0, 0, 0, 0]
        elif self.distribucion_salidas == "aleatorio_tira":
            activa = salidas[self._tira_aleatoria % len(salidas)]
            for s in salidas:
                mapa[s] = color_tira(s, env) if s == activa else [0, 0, 0, 0]
        elif self.distribucion_salidas == "bandas_6":
            for s in range(1, 7):
                mapa[s] = color_tira(s, bandas6[s - 1]) if s in salidas else [0, 0, 0, 0]
        elif self.distribucion_salidas == "vu_6_tiras":
            enc = int(round(env * len(salidas)))
            for idx, s in enumerate(salidas):
                mapa[s] = color_tira(s, 1.0) if idx < enc else [0, 0, 0, 0]

        self.motor_dmx.establecer_trama_audio(0, 0, 0, 0, canales_por_salida=mapa)
