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
        self._bpm_estimado = 120.0
        self._tiempos_golpes_ms = []
        self._ultimo_eval_autodj_ms = 0.0
        self._ultimo_cambio_automix_ms = 0.0
        self._autodj_perfil = "Manual"
        self._autodj_detalle = ""
        self._autodj_paso = 0
        self._autodj_revision = 0
        self._reglas_auto_dj = None
        self._ventana_autodj_bajos = []
        self._ventana_autodj_medios = []
        self._ventana_autodj_agudos = []
        self._ventana_autodj_centroide = []
        self._ventana_autodj_energia = []
        self._ventana_autodj_flujo = []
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
                    self._autodj_detalle = ""
                    self._reglas_auto_dj = None
                else:
                    self._ultimo_eval_autodj_ms = 0.0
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

            # Puerta de ruido con histéresis
            umbral_cierre = max(0.0, self.puerta_ruido - 0.03)
            if nivel >= self.puerta_ruido:
                self._puerta_abierta = True
            elif nivel < umbral_cierre:
                self._puerta_abierta = False

            energia_lineal = (
                min(1.0, max(0.0, (nivel - self.puerta_ruido) / max(0.15, 1.0 - self.puerta_ruido)))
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

            # Nuevas métricas espectrales: flujo (ataque/onset) y centroide (brillo/timbre)
            if self._espectro_previo is not None and len(self._espectro_previo) == len(espectro):
                diff_pos = np.maximum(0.0, espectro - self._espectro_previo)
                flujo_crudo = float(np.mean(diff_pos)) * 18.0 * factor_ganancia
            else:
                flujo_crudo = 0.0
            self._espectro_previo = espectro.copy()
            flujo = max(0.0, min(1.0, flujo_crudo))
            self._flujo_actual = flujo

            mascara_c = (frecuencias >= 40) & (frecuencias <= 12000)
            espec_c = espectro[mascara_c]
            frec_c = frecuencias[mascara_c]
            suma_espec = float(np.sum(espec_c))
            if suma_espec > 1e-5:
                centroide_hz = float(np.sum(frec_c * espec_c)) / suma_espec
                centroide_norm = max(0.0, min(1.0, (math.log10(max(60.0, centroide_hz)) - 1.8) / 2.1))
            else:
                centroide_norm = self._centroide_suavizado
            self._centroide_previo = self._centroide_suavizado
            self._centroide_suavizado = self._centroide_suavizado * 0.72 + centroide_norm * 0.28
            salto_centroide = abs(self._centroide_suavizado - self._centroide_previo)

            presencia_vocal = min(1.0, b4 * factor_ganancia)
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
                    if 260.0 <= delta_beat <= 1250.0:
                        self._tiempos_golpes_ms.append(delta_beat)
                        if len(self._tiempos_golpes_ms) > 8:
                            self._tiempos_golpes_ms.pop(0)
                        if len(self._tiempos_golpes_ms) >= 3:
                            ordenados = sorted(self._tiempos_golpes_ms)
                            mediana = ordenados[len(ordenados) // 2]
                            bpm_nuevo = max(55.0, min(195.0, 60000.0 / mediana))
                            self._bpm_estimado = self._bpm_estimado * 0.7 + bpm_nuevo * 0.3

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
                    ahora_ms, bajos_esc, medios_esc, agudos_esc,
                    self._centroide_suavizado, nivel, flujo, es_drop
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
                "agudos": agudos_esc,
                "todo": nivel,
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
                "presencia_vocal": presencia_vocal if self._puerta_abierta else 0.0,
                "brillo_agudo": brillo_agudo if self._puerta_abierta else 0.0,
                "bpm_estimado": round(self._bpm_estimado, 1),
                "es_drop": es_drop,
                "auto_dj_activo": self.auto_dj_activo,
                "auto_dj_perfil": self._autodj_perfil,
                "auto_dj_detalle": self._autodj_detalle,
                "auto_dj_revision": self._autodj_revision,
                "auto_dj_estado": {
                    "modo_reactivo": self.modo_reactivo,
                    "paleta_activa": self.paleta_activa,
                    "filtro_frecuencia": self.filtro_frecuencia,
                    "criterio_disparo": self.criterio_disparo,
                    "curva_respuesta": self.curva_respuesta,
                    "distribucion_salidas": self.distribucion_salidas,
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

    def _construir_reglas_auto_dj(self, perfil):
        """Genera una configuración completa e individual para las 6 tiras según el estilo detectado."""
        colores_eq = ["#ff0044", "#ff6a00", "#ffdd00", "#00e676", "#00ccff", "#7b2cff"]

        def regla(i, grupo, banda, modo_color, reaccion, color=None, blanco=0, min_b=0, max_b=100):
            return {
                "salida": i + 1,
                "activa": True,
                "grupo": grupo,
                "color": color or colores_eq[i],
                "blanco": blanco,
                "modo_color": modo_color,
                "banda": banda,
                "reaccion": reaccion,
                "min_brillo": min_b,
                "max_brillo": max_b,
                "ganancia": 1.0,
            }

        if perfil == "Climax / Drop":
            return [
                regla(0, "A", "sub_bajos", "aleatorio_al_encender", "pulso_golpe", "#ff0055", 40),
                regla(1, "A", "bajos", "aleatorio_al_encender", "doble_destello", "#ff2288", 60),
                regla(2, "B", "medios", "cambia_golpe", "flujo_ataque", "#00ff88", 0),
                regla(3, "B", "medios", "cambia_golpe", "doble_destello", "#00ccff", 0),
                regla(4, "C", "agudos", "aleatorio_al_encender", "estrobo_golpe", "#ffffff", 220),
                regla(5, "C", "agudos", "aleatorio_al_encender", "estrobo_golpe", "#ffffff", 220),
            ]
        if perfil == "Electronica / Club":
            return [
                regla(0, "A", "bajos", "cambia_al_encender", "pulso_golpe", "#ff0055"),
                regla(1, "A", "bajos", "cambia_al_encender", "pulso_golpe", "#ff00aa"),
                regla(2, "B", "bajos", "timbre_brillo", "invertido", "#2244ff", 0, 12, 92),
                regla(3, "B", "bajos", "timbre_brillo", "invertido", "#00ccff", 0, 12, 92),
                regla(4, "C", "agudos", "cambia_golpe", "flujo_ataque", "#ffffff", 180),
                regla(5, "C", "agudos", "cambia_golpe", "estrobo_golpe", "#ffffff", 200),
            ]
        if perfil == "Urbano / Bass":
            return [
                regla(0, "A", "sub_bajos", "cambia_al_encender", "pico_retenido", "#ff1100"),
                regla(1, "A", "bajos", "cambia_al_encender", "pulso_golpe", "#ff5500"),
                regla(2, "A", "bajos", "calido_frio", "pico_retenido", "#ff9900"),
                regla(3, "B", "medios_bajos", "cambia_al_encender", "apagado_enciende", "#ff0066"),
                regla(4, "C", "medios", "cambia_golpe", "flujo_ataque", "#cc00ff"),
                regla(5, "C", "agudos", "aleatorio_al_encender", "doble_destello", "#00d4ff"),
            ]
        if perfil == "Vocal / Brillante":
            bandas = ["bajos", "medios_bajos", "medios", "medios", "agudos", "agudos"]
            return [
                regla(
                    i,
                    "A" if i < 2 else ("B" if i < 4 else "C"),
                    bandas[i],
                    "timbre_brillo" if i % 2 == 0 else "arcoiris_banda",
                    "respiracion_banda" if i < 2 else "apagado_enciende",
                    colores_eq[i],
                    0,
                    8,
                    95,
                )
                for i in range(6)
            ]
        if perfil == "Chill / Acustica":
            bandas = ["todo", "todo", "bajos", "medios", "medios", "agudos"]
            return [
                regla(0, "A", "todo", "calido_frio", "respiracion_banda", "#0088ff", 40, 18, 70),
                regla(1, "A", "todo", "calido_frio", "respiracion_banda", "#00ccaa", 40, 18, 70),
                regla(2, "B", bandas[2], "timbre_brillo", "respiracion_banda", "#2266ff", 0, 12, 80),
                regla(3, "B", bandas[3], "timbre_brillo", "respiracion_banda", "#00e5ff", 0, 12, 80),
                regla(4, "C", bandas[4], "arcoiris_banda", "pico_retenido", "#7b2cff", 0, 10, 75),
                regla(5, "C", bandas[5], "calido_frio", "pico_retenido", "#ff88cc", 20, 10, 75),
            ]
        # Pop / Rock / Melodico (6 bandas dinamicas)
        bandas = ["sub_bajos", "bajos", "medios_bajos", "medios", "agudos", "agudos"]
        return [
            regla(
                i,
                "A" if i < 2 else ("B" if i < 4 else "C"),
                bandas[i],
                "cambia_al_encender" if i < 4 else "timbre_brillo",
                "pulso_golpe" if i < 2 else ("apagado_enciende" if i < 4 else "flujo_ataque"),
                colores_eq[i],
            )
            for i in range(6)
        ]

    def _evaluar_auto_dj(self, ahora_ms, bajos, medios, agudos, centroide, nivel, flujo, es_drop):
        """Analiza el perfil musical y personaliza TODOS los controles (modo, paleta, filtro, disparo, contraste, 6 tiras)."""
        self._ventana_autodj_bajos.append(bajos)
        self._ventana_autodj_medios.append(medios)
        self._ventana_autodj_agudos.append(agudos)
        self._ventana_autodj_centroide.append(centroide)
        self._ventana_autodj_energia.append(nivel)
        self._ventana_autodj_flujo.append(flujo)
        if len(self._ventana_autodj_energia) > 140:
            self._ventana_autodj_bajos.pop(0)
            self._ventana_autodj_medios.pop(0)
            self._ventana_autodj_agudos.pop(0)
            self._ventana_autodj_centroide.pop(0)
            self._ventana_autodj_energia.pop(0)
            self._ventana_autodj_flujo.pop(0)

        if not es_drop and (ahora_ms - self._ultimo_eval_autodj_ms) < 3500.0:
            return
        if len(self._ventana_autodj_energia) < 20:
            return

        self._ultimo_eval_autodj_ms = ahora_ms
        self._autodj_paso += 1
        paso = self._autodj_paso
        n = len(self._ventana_autodj_energia)
        m_en = sum(self._ventana_autodj_energia) / n
        m_b = sum(self._ventana_autodj_bajos) / n
        m_m = sum(self._ventana_autodj_medios) / n
        m_a = sum(self._ventana_autodj_agudos) / n
        m_c = sum(self._ventana_autodj_centroide) / n
        m_f = sum(self._ventana_autodj_flujo) / n
        bpm = self._bpm_estimado

        self.agc_activo = True
        self.invertir_reaccion = False

        if es_drop or (m_en > 0.60 and m_f > 0.28):
            perfil = "Climax / Drop"
            self.modo_reactivo = ("pulso_doble", "club", "estrobo_beat")[paso % 3] if es_drop else ("club", "pulso_doble")[paso % 2]
            self.paleta_activa = ("rave", "neon")[paso % 2]
            self.filtro_frecuencia = "todas"
            self.criterio_disparo = "drop_musical" if paso % 3 == 0 else "golpe_beat"
            self.curva_respuesta = "agresiva"
            self.distribucion_salidas = ("personalizado_por_tira", "pares_impares", "aleatorio_tira")[paso % 3]
            self.flash_blanco_golpe = True
            self.velocidad_caida = 0.72
            self.cooldown_cambio_ms = 180
            self.brillo_minimo = 0
        elif bpm >= 116.0 and m_b >= 0.34:
            perfil = "Electronica / Club"
            self.modo_reactivo = ("sidechain_inverso", "apagado_cambia", "psicodelico")[paso % 3]
            self.paleta_activa = "neon" if m_c > 0.45 else "vaporwave"
            self.filtro_frecuencia = "solo_bajos"
            self.criterio_disparo = "cada_2_golpes" if paso % 2 == 0 else "golpe_beat"
            self.curva_respuesta = "dinamica"
            self.distribucion_salidas = ("personalizado_por_tira", "ping_pong", "pares_impares")[paso % 3]
            self.flash_blanco_golpe = True
            self.velocidad_caida = 0.78
            self.cooldown_cambio_ms = 220
            self.brillo_minimo = 0
        elif m_b > m_m * 1.12 and m_en >= 0.32:
            perfil = "Urbano / Bass"
            self.modo_reactivo = ("solo_bombo", "fuego_musical", "apagado_cambia")[paso % 3]
            self.paleta_activa = "fuego" if paso % 2 == 0 else "neon"
            self.filtro_frecuencia = "solo_bajos"
            self.criterio_disparo = "golpe_beat" if paso % 2 == 0 else "cambio_energia"
            self.curva_respuesta = "agresiva"
            self.distribucion_salidas = "personalizado_por_tira" if paso % 3 != 2 else "vu_6_tiras"
            self.flash_blanco_golpe = False
            self.velocidad_caida = 0.75
            self.cooldown_cambio_ms = 240
            self.brillo_minimo = 0
        elif (m_m + m_a) > m_b * 1.55 and m_en >= 0.30:
            perfil = "Vocal / Brillante"
            self.modo_reactivo = ("timbre_color", "dual_bajo_agudo", "arcoiris_ritmo")[paso % 3]
            self.paleta_activa = "tropical" if m_c > 0.50 else "arcoiris"
            self.filtro_frecuencia = "voz_agudos"
            self.criterio_disparo = "pico_vocal" if m_m >= m_a else "pico_agudos"
            self.curva_respuesta = "dinamica"
            self.distribucion_salidas = "personalizado_por_tira" if paso % 2 == 0 else "bandas_6"
            self.flash_blanco_golpe = False
            self.velocidad_caida = 0.84
            self.cooldown_cambio_ms = 280
            self.brillo_minimo = 10
        elif m_en < 0.32 or bpm < 92.0:
            perfil = "Chill / Acustica"
            self.modo_reactivo = ("aurora_musical", "onda_chill", "vela_ambiente")[paso % 3]
            self.paleta_activa = "oceano" if m_c > 0.45 else "vaporwave"
            self.filtro_frecuencia = "musical"
            self.criterio_disparo = "cambio_brillo" if paso % 2 == 0 else "silencio_a_sonido"
            self.curva_respuesta = "logaritmica"
            self.distribucion_salidas = "personalizado_por_tira" if paso % 2 == 0 else "uniforme"
            self.flash_blanco_golpe = False
            self.velocidad_caida = 0.90
            self.cooldown_cambio_ms = 420
            self.brillo_minimo = 20
        else:
            perfil = "Pop / Rock / Melodico"
            self.modo_reactivo = ("ataque_espectral", "espectro", "fijo_cambia_golpe")[paso % 3]
            self.paleta_activa = "arcoiris" if paso % 2 == 0 else "tropical"
            self.filtro_frecuencia = "musical"
            self.criterio_disparo = "flujo_espectral" if m_f > 0.20 else "cada_4_golpes"
            self.curva_respuesta = "dinamica"
            self.distribucion_salidas = ("personalizado_por_tira", "intercalado_1a1", "bandas_6")[paso % 3]
            self.flash_blanco_golpe = False
            self.velocidad_caida = 0.81
            self.cooldown_cambio_ms = 250
            self.brillo_minimo = 5

        self._autodj_perfil = perfil
        self._reglas_auto_dj = self._construir_reglas_auto_dj(perfil)
        self._autodj_revision += 1
        self._autodj_detalle = (
            f"{self.modo_reactivo} | {self.filtro_frecuencia} | {self.criterio_disparo} | "
            f"{self.distribucion_salidas} | {int(round(bpm))} BPM"
        )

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
            for idx in range(6):
                num_s = idx + 1
                regla = reglas[idx] if idx < len(reglas) else {}
                if not regla.get("activa", True):
                    mapa[num_s] = [0, 0, 0, 0]
                    continue

                banda_nom = regla.get("banda", "bajos")
                gan_tira = float(regla.get("ganancia", 1.0))
                val_crudo = min(1.0, bandas_dict.get(banda_nom, 0.0) * gan_tira)

                abierta_tira = val_crudo >= self.puerta_ruido
                en_tira = (
                    ((val_crudo - self.puerta_ruido) / max(0.15, 1.0 - self.puerta_ruido)) ** 1.9
                    if abierta_tira
                    else 0.0
                )

                golpe_tira = False
                if (
                    abierta_tira
                    and val_crudo >= self.umbral_disparo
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
                    intensidad = self._pulso_por_tira[idx]
                elif reaccion == "invertido":
                    intensidad = max(0.0, 1.0 - max(self._pulso_por_tira[idx], self._env_por_tira[idx]))
                elif reaccion == "estrobo_golpe":
                    intensidad = 1.0 if self._pulso_por_tira[idx] > 0.55 else 0.0
                elif reaccion == "pico_retenido":
                    intensidad = self._pico_retenido_tira[idx]
                elif reaccion == "respiracion_banda":
                    onda_r = 0.25 + 0.75 * ((math.sin(ahora_ms * 0.003 + idx * 0.9) + 1.0) / 2.0)
                    intensidad = min(1.0, onda_r * (0.35 + self._env_por_tira[idx] * 0.9))
                elif reaccion == "doble_destello":
                    dt_t = ahora_ms - self._ultimo_golpe_tira_ms[idx]
                    intensidad = 1.0 if (dt_t < 65 or (115 <= dt_t < 180)) else 0.0
                elif reaccion == "flujo_ataque":
                    intensidad = min(1.0, bandas_dict.get("flujo", 0.0) * 1.35 * gan_tira)
                else:
                    intensidad = max(self._pulso_por_tira[idx] * 0.9, self._env_por_tira[idx])

                min_b = float(regla.get("min_brillo", 0)) / 100.0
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
