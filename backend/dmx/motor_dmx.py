"""
Motor DMX512 Pro en tiempo real de 24 canales.
Incluye:
- Transmisión continua configurable (20 - 44 Hz) con reconexión automática uDMX
- Curva de corrección Gamma (suavidad visual en LEDs) y mapeo de orden de color por salida (RGBW/GRBW/etc.)
- 12 efectos automáticos con color primario/secundario personalizable y sincronización BPM
- Secuenciador de Escenas (Chaser / Cue List) con crossfade suave
- Anulaciones momentáneas en vivo (Flash Blinder, Estrobo instantáneo) y Blackout
- Persistencia en JSON de escenas, secuencias y configuración
"""

import colorsys
import json
import math
import os
import random
import threading
import time

from backend.dmx.interfaz_udmx import InterfazUDMX


# Mapeos soportados de orden de canales dentro de cada bloque de 4 canales
ORDENES_COLOR = {
    "RGBW": (0, 1, 2, 3),
    "GRBW": (1, 0, 2, 3),
    "BRGW": (2, 0, 1, 3),
    "RBGW": (0, 2, 1, 3),
    "GBRW": (1, 2, 0, 3),
    "BGRW": (2, 1, 0, 3),
}


def _hex_a_rgb(color_hex):
    """Convierte '#RRGGBB' a tupla (r, g, b)."""
    try:
        limpio = str(color_hex).lstrip("#")
        if len(limpio) == 6:
            return (
                int(limpio[0:2], 16),
                int(limpio[2:4], 16),
                int(limpio[4:6], 16),
            )
    except Exception:
        pass
    return (255, 0, 120)


class MotorDMX:
    """Núcleo de procesamiento y transmisión continua para el decodificador DMX de 24 canales."""

    def __init__(self, total_canales=24):
        self.total_canales = total_canales
        self.interfaz = InterfazUDMX()

        directorio_raiz = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..")
        )
        self.directorio_datos = os.path.join(directorio_raiz, "data")
        os.makedirs(self.directorio_datos, exist_ok=True)

        self.ruta_escenas = os.path.join(self.directorio_datos, "escenas.json")
        self.ruta_secuencias = os.path.join(self.directorio_datos, "secuencias.json")
        self.ruta_config = os.path.join(self.directorio_datos, "configuracion.json")

        # Cargar configuración, escenas y secuencias
        self.configuracion = self._cargar_config_disco()
        self.frecuencia_hz = max(
            15, min(44, int(self.configuracion.get("frecuencia_hz", 40)))
        )
        self.escenas = self._cargar_escenas_disco()
        self.secuencias = self._cargar_secuencias_disco()

        # Estado de canales (0-255 en orden lógico RGBW por salida)
        self.canales_manuales = [0] * self.total_canales
        self.canales_salida = [0] * self.total_canales
        self.canales_audio = [0] * self.total_canales

        # Controles globales
        self.atenuador_maestro = 100
        self.blackout_activo = False
        self.bpm = 120.0

        # Pads en vivo momentáneos ("ninguno", "flash_blanco", "estrobo_rapido")
        self.override_temporal = "ninguno"

        # Modo actual: "manual", "efecto", "audio", "secuencia"
        self.modo_actual = "manual"
        self.efecto_actual = "ninguno"
        self.efecto_secundario = "ninguno"
        self.modo_mezcla_efectos = "maximo"  # "maximo", "promedio", "sumar", "alternar_tiras"
        self.intensidad_efecto_secundario = 60
        self.velocidad_efecto = 50
        self.color_efecto_primario = "#ff0066"
        self.color_efecto_secundario = "#0088ff"
        self.salidas_activas_efecto = [1]

        # Modo MIX automático de diseños sin música
        self.mix_efectos_activo = False
        self.mix_intervalo_seg = 15
        self.mix_categoria = "todos"
        self._ultimo_cambio_mix = time.perf_counter()
        self._trama_previa_mix = None
        self._inicio_fade_mix = 0.0

        # Estado del secuenciador (Chaser)
        self.secuencia_activa_id = None
        self.indice_paso_secuencia = 0
        self._tiempo_inicio_paso = 0.0
        self._canales_inicio_crossfade = [0] * self.total_canales

        # Control de hilo y temporizadores internos
        self._candado_estado = threading.Lock()
        self._ejecutando = False
        self._hilo_transmision = None
        self._tiempo_inicio = time.perf_counter()
        self._ultimo_intento_reconexion = 0.0
        self._ultimo_cambio_aleatorio = 0.0
        self._color_aleatorio_actual = (255, 0, 128, 0)
        self._proximo_relampago = 0.0
        self._brillo_relampago = 0.0

    # ==================== CICLO DE VIDA ====================

    def iniciar(self):
        """Conecta la interfaz uDMX y arranca el hilo de transmisión continua."""
        self.interfaz.conectar()
        if not self._ejecutando:
            self._ejecutando = True
            self._hilo_transmision = threading.Thread(
                target=self._bucle_transmision, name="HiloMotorDMX", daemon=True
            )
            self._hilo_transmision.start()

    def detener(self):
        """Apaga los canales de forma segura y detiene el motor."""
        self._ejecutando = False
        if self._hilo_transmision and self._hilo_transmision.is_alive():
            self._hilo_transmision.join(timeout=1.0)
        if self.interfaz.conectado:
            self.interfaz.enviar_trama([0] * self.total_canales, canal_inicio=1)
        self.interfaz.desconectar()

    def reconectar_hardware(self):
        return self.interfaz.conectar()

    # ==================== CONTROLES DIRECTOS ====================

    def establecer_canal(self, numero_canal, valor):
        if 1 <= numero_canal <= self.total_canales:
            with self._candado_estado:
                self.modo_actual = "manual"
                self.efecto_actual = "ninguno"
                self.secuencia_activa_id = None
                self.canales_manuales[numero_canal - 1] = max(0, min(255, int(valor)))

    def establecer_canales_multiples(self, diccionario_canales):
        with self._candado_estado:
            self.modo_actual = "manual"
            self.efecto_actual = "ninguno"
            self.efecto_secundario = "ninguno"
            self.mix_efectos_activo = False
            self.secuencia_activa_id = None
            for clave_canal, valor in diccionario_canales.items():
                numero = int(clave_canal)
                if 1 <= numero <= self.total_canales:
                    self.canales_manuales[numero - 1] = max(0, min(255, int(valor)))

    def establecer_rgbw_salida(self, numero_salida, r, g, b, w):
        if 1 <= numero_salida <= 6:
            indice_base = (numero_salida - 1) * 4
            with self._candado_estado:
                self.modo_actual = "manual"
                self.efecto_actual = "ninguno"
                self.secuencia_activa_id = None
                self.canales_manuales[indice_base] = max(0, min(255, int(r)))
                self.canales_manuales[indice_base + 1] = max(0, min(255, int(g)))
                self.canales_manuales[indice_base + 2] = max(0, min(255, int(b)))
                self.canales_manuales[indice_base + 3] = max(0, min(255, int(w)))

    def establecer_trama_audio(self, r, g, b, w, salidas_destino=None, canales_por_salida=None):
        """
        Recibe valores RGBW desde el motor de audio reactivo.
        Soporta modo uniforme (todas las salidas activas iguales) o modo multi-zona (diccionario por salida).
        """
        with self._candado_estado:
            self.modo_actual = "audio"
            self.efecto_actual = "ninguno"
            self.secuencia_activa_id = None
            nuevos = [0] * self.total_canales

            if isinstance(canales_por_salida, dict) and canales_por_salida:
                for clave_s, rgbw in canales_por_salida.items():
                    num_s = int(clave_s)
                    if 1 <= num_s <= 6 and len(rgbw) >= 4:
                        idx = (num_s - 1) * 4
                        nuevos[idx] = max(0, min(255, int(rgbw[0])))
                        nuevos[idx + 1] = max(0, min(255, int(rgbw[1])))
                        nuevos[idx + 2] = max(0, min(255, int(rgbw[2])))
                        nuevos[idx + 3] = max(0, min(255, int(rgbw[3])))
            else:
                salidas = salidas_destino or self.salidas_activas_efecto
                r_val = max(0, min(255, int(r)))
                g_val = max(0, min(255, int(g)))
                b_val = max(0, min(255, int(b)))
                w_val = max(0, min(255, int(w)))
                for num_salida in salidas:
                    if 1 <= num_salida <= 6:
                        idx = (num_salida - 1) * 4
                        nuevos[idx] = r_val
                        nuevos[idx + 1] = g_val
                        nuevos[idx + 2] = b_val
                        nuevos[idx + 3] = w_val

            self.canales_audio = nuevos

    def activar_efecto(
        self,
        nombre_efecto,
        velocidad=None,
        salidas_destino=None,
        color_primario=None,
        color_secundario=None,
        efecto_secundario=None,
        modo_mezcla=None,
        intensidad_secundario=None,
    ):
        with self._candado_estado:
            self.secuencia_activa_id = None
            if nombre_efecto == "ninguno":
                self.modo_actual = "manual"
                self.efecto_actual = "ninguno"
                self.mix_efectos_activo = False
            else:
                self.modo_actual = "efecto"
                self.efecto_actual = nombre_efecto
            if velocidad is not None:
                self.velocidad_efecto = max(1, min(100, int(velocidad)))
            if salidas_destino is not None:
                self.salidas_activas_efecto = [
                    int(s) for s in salidas_destino if 1 <= int(s) <= 6
                ] or [1]
            if color_primario:
                self.color_efecto_primario = str(color_primario)
            if color_secundario:
                self.color_efecto_secundario = str(color_secundario)
            if efecto_secundario is not None:
                self.efecto_secundario = str(efecto_secundario)
            if modo_mezcla in ("maximo", "promedio", "sumar", "alternar_tiras"):
                self.modo_mezcla_efectos = modo_mezcla
            if intensidad_secundario is not None:
                self.intensidad_efecto_secundario = max(0, min(100, int(intensidad_secundario)))

    def configurar_mix_efectos(self, activo, intervalo_seg=None, categoria=None):
        with self._candado_estado:
            self.mix_efectos_activo = bool(activo)
            if intervalo_seg is not None:
                self.mix_intervalo_seg = max(5, min(120, int(intervalo_seg)))
            if categoria in ("todos", "fiesta", "chill", "multitira"):
                self.mix_categoria = categoria
            if self.mix_efectos_activo:
                self.secuencia_activa_id = None
                self.modo_actual = "efecto"
                self._ultimo_cambio_mix = time.perf_counter()
                if self.efecto_actual == "ninguno":
                    pool = self._obtener_pool_mix()
                    self.efecto_actual = pool[0]

    def _obtener_pool_mix(self):
        pools = {
            "fiesta": [
                "fiesta", "discoteca", "estrobo", "policia", "persecucion",
                "intercalado_secuencial", "intercalado_pares", "intercalado_pingpong",
                "rebotar_doble", "estrobo_alterno", "cascada_colores", "cometa_cola",
                "escaner_cylon", "duelo_mitades",
            ],
            "chill": [
                "arcoiris", "respiracion", "oceano", "aurora", "atardecer",
                "vaporwave", "semaforo_suave", "vela_calida", "ola_calida_fria",
                "respiracion_desfasada", "estrella_centelleo", "arcoiris_simetrico",
                "cortina_apertura",
            ],
            "multitira": [
                "fijo_colores_propios", "intercalado_secuencial", "intercalado_pares",
                "intercalado_pingpong", "cascada_colores", "estrella_centelleo",
                "matrix_verde", "rebotar_doble", "persecucion", "cometa_cola",
                "ola_calida_fria", "respiracion_desfasada", "estrobo_alterno",
                "cortina_apertura", "escaner_cylon", "arcoiris_simetrico", "duelo_mitades",
            ],
        }
        if self.mix_categoria in pools:
            return pools[self.mix_categoria]
        return [
            "arcoiris", "respiracion", "vaporwave", "oceano", "aurora", "atardecer",
            "fuego", "fiesta", "discoteca", "cascada_colores", "estrella_centelleo",
            "matrix_verde", "rebotar_doble", "cometa_cola", "ola_calida_fria",
            "respiracion_desfasada", "cortina_apertura", "escaner_cylon",
            "arcoiris_simetrico", "duelo_mitades", "intercalado_pingpong",
            "semaforo_suave", "vela_calida",
        ]

    def configurar_salidas_activas(self, salidas_destino):
        with self._candado_estado:
            self.salidas_activas_efecto = [
                int(s) for s in salidas_destino if 1 <= int(s) <= 6
            ] or [1]

    def establecer_atenuador_maestro(self, porcentaje):
        with self._candado_estado:
            self.atenuador_maestro = max(0, min(100, int(porcentaje)))

    def establecer_blackout(self, activo):
        with self._candado_estado:
            self.blackout_activo = bool(activo)

    def establecer_bpm(self, nuevo_bpm):
        with self._candado_estado:
            self.bpm = max(40.0, min(220.0, float(nuevo_bpm)))

    def establecer_override_temporal(self, tipo_override):
        """Activa o desactiva un pad momentáneo ('ninguno', 'flash_blanco', 'estrobo_rapido')."""
        with self._candado_estado:
            if tipo_override in ("ninguno", "flash_blanco", "estrobo_rapido"):
                self.override_temporal = tipo_override

    def apagar_todo(self):
        with self._candado_estado:
            self.modo_actual = "manual"
            self.efecto_actual = "ninguno"
            self.efecto_secundario = "ninguno"
            self.mix_efectos_activo = False
            self.secuencia_activa_id = None
            self.override_temporal = "ninguno"
            self.canales_manuales = [0] * self.total_canales
            self.canales_audio = [0] * self.total_canales

    # ==================== SECUENCIADOR (CHASER) ====================

    def iniciar_secuencia(self, id_secuencia):
        secuencia = self._buscar_secuencia(id_secuencia)
        if not secuencia or not secuencia.get("pasos"):
            return False
        with self._candado_estado:
            self.modo_actual = "secuencia"
            self.efecto_actual = "ninguno"
            self.secuencia_activa_id = id_secuencia
            self.indice_paso_secuencia = 0
            self._tiempo_inicio_paso = time.perf_counter()
            self._canales_inicio_crossfade = list(self.canales_salida)
        return True

    def detener_secuencia(self):
        with self._candado_estado:
            if self.modo_actual == "secuencia":
                self.modo_actual = "manual"
                self.canales_manuales = list(self.canales_salida)
            self.secuencia_activa_id = None

    def siguiente_paso_secuencia(self):
        with self._candado_estado:
            secuencia = self._buscar_secuencia(self.secuencia_activa_id)
            if not secuencia or not secuencia.get("pasos"):
                return False
            self._canales_inicio_crossfade = list(self.canales_salida)
            self.indice_paso_secuencia = (self.indice_paso_secuencia + 1) % len(
                secuencia["pasos"]
            )
            self._tiempo_inicio_paso = time.perf_counter()
        return True

    def _buscar_secuencia(self, id_secuencia):
        for s in self.secuencias:
            if s["id"] == id_secuencia:
                return s
        return None

    def _obtener_canales_escena(self, id_escena):
        for e in self.escenas:
            if e["id"] == id_escena:
                datos = e.get("canales", [0] * self.total_canales)
                return (datos + [0] * self.total_canales)[: self.total_canales]
        return [0] * self.total_canales

    def _calcular_trama_secuencia(self, ahora):
        secuencia = self._buscar_secuencia(self.secuencia_activa_id)
        if not secuencia or not secuencia.get("pasos"):
            return [0] * self.total_canales

        pasos = secuencia["pasos"]
        if self.indice_paso_secuencia >= len(pasos):
            self.indice_paso_secuencia = 0

        paso = pasos[self.indice_paso_secuencia]
        objetivo = self._obtener_canales_escena(paso.get("escena_id"))

        # Duración: fija en segundos o sincronizada con BPM (pulsos)
        if secuencia.get("sincronizar_bpm"):
            pulsos = max(0.5, float(paso.get("duracion_seg", 2.0)))
            duracion_total = (60.0 / self.bpm) * pulsos
        else:
            duracion_total = max(0.2, float(paso.get("duracion_seg", 2.0)))

        tiempo_fade = max(0.0, min(duracion_total, float(paso.get("fade_seg", 0.5))))
        transcurrido = ahora - self._tiempo_inicio_paso

        if transcurrido >= duracion_total:
            self._canales_inicio_crossfade = list(objetivo)
            self.indice_paso_secuencia = (self.indice_paso_secuencia + 1) % len(pasos)
            self._tiempo_inicio_paso = ahora
            return objetivo

        if tiempo_fade > 0.01 and transcurrido < tiempo_fade:
            progreso = transcurrido / tiempo_fade
            return [
                int(
                    self._canales_inicio_crossfade[i]
                    + (objetivo[i] - self._canales_inicio_crossfade[i]) * progreso
                )
                for i in range(self.total_canales)
            ]

        return objetivo

    # ==================== GENERADOR DE EFECTOS SIN MUSICA (32 DISEÑOS + MEZCLA + MIX) ====================

    def _calcular_trama_efecto(self, ahora):
        """Calcula los 24 canales del diseño activo, soporta MIX automático y mezcla de 2 capas."""
        if self.mix_efectos_activo and (ahora - self._ultimo_cambio_mix) >= self.mix_intervalo_seg:
            self._ultimo_cambio_mix = ahora
            self._trama_previa_mix = list(self.canales_salida)
            self._inicio_fade_mix = ahora
            pool = self._obtener_pool_mix()
            candidatos = [e for e in pool if e != self.efecto_actual] or pool
            self.efecto_actual = random.choice(candidatos)

        trama_base = self._calcular_trama_un_efecto(self.efecto_actual, ahora)

        if self.efecto_secundario and self.efecto_secundario != "ninguno" and self.efecto_secundario != self.efecto_actual:
            trama_sec = self._calcular_trama_un_efecto(self.efecto_secundario, ahora)
            peso = self.intensidad_efecto_secundario / 100.0
            combinada = [0] * self.total_canales
            if self.modo_mezcla_efectos == "alternar_tiras":
                for s in range(6):
                    ini = s * 4
                    fuente = trama_base if (s % 2 == 0) else trama_sec
                    esc_s = 1.0 if (s % 2 == 0) else peso
                    for k in range(4):
                        combinada[ini + k] = min(255, int(fuente[ini + k] * esc_s))
            elif self.modo_mezcla_efectos == "promedio":
                for i in range(self.total_canales):
                    combinada[i] = min(255, int(trama_base[i] * (1.0 - peso * 0.5) + trama_sec[i] * (peso * 0.5)))
            elif self.modo_mezcla_efectos == "sumar":
                for i in range(self.total_canales):
                    combinada[i] = min(255, int(trama_base[i] + trama_sec[i] * peso))
            else:
                for i in range(self.total_canales):
                    combinada[i] = min(255, max(trama_base[i], int(trama_sec[i] * peso)))
            trama_base = combinada

        if self._trama_previa_mix is not None:
            dt_fade = ahora - self._inicio_fade_mix
            if dt_fade < 1.2:
                prog = dt_fade / 1.2
                trama_base = [
                    int(self._trama_previa_mix[i] * (1.0 - prog) + trama_base[i] * prog)
                    for i in range(self.total_canales)
                ]
            else:
                self._trama_previa_mix = None

        return trama_base

    def _calcular_trama_un_efecto(self, nombre_efecto, ahora):
        """Calcula los 24 canales para un diseño/efecto automático individual."""
        tiempo = ahora - self._tiempo_inicio
        factor_vel = (0.15 + (self.velocidad_efecto / 100.0) * 3.5) * (self.bpm / 120.0)
        p_r, p_g, p_b = _hex_a_rgb(self.color_efecto_primario)
        s_r, s_g, s_b = _hex_a_rgb(self.color_efecto_secundario)

        # Efectos especiales multi-salida usando el color propio de cada tira (OUT 1..6)
        colores_propios = self.configuracion.get(
            "colores_salidas",
            ["#ff0033", "#0066ff", "#00ff66", "#ffaa00", "#cc00ff", "#00ffff"],
        )

        if nombre_efecto == "fijo_colores_propios":
            base = [0] * self.total_canales
            for num_s in self.salidas_activas_efecto or [1]:
                idx = (num_s - 1) * 4
                cr, cg, cb = _hex_a_rgb(colores_propios[num_s - 1])
                base[idx], base[idx + 1], base[idx + 2], base[idx + 3] = cr, cg, cb, 0
            return base

        if nombre_efecto == "intercalado_secuencial":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            indice_activo = int(tiempo * factor_vel * 2.0) % len(salidas)
            num_s = salidas[indice_activo]
            idx = (num_s - 1) * 4
            cr, cg, cb = _hex_a_rgb(colores_propios[num_s - 1])
            base[idx], base[idx + 1], base[idx + 2], base[idx + 3] = cr, cg, cb, 0
            return base

        if nombre_efecto == "intercalado_pares":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            turno_par = int(tiempo * factor_vel * 1.8) % 2
            for num_s in salidas:
                if (num_s % 2) == turno_par:
                    idx = (num_s - 1) * 4
                    cr, cg, cb = _hex_a_rgb(colores_propios[num_s - 1])
                    base[idx], base[idx + 1], base[idx + 2], base[idx + 3] = cr, cg, cb, 0
            return base

        if nombre_efecto == "intercalado_pingpong":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            if len(salidas) == 1:
                num_s = salidas[0]
            else:
                ciclo = salidas + list(reversed(salidas[1:-1]))
                num_s = ciclo[int(tiempo * factor_vel * 2.2) % len(ciclo)]
            idx = (num_s - 1) * 4
            cr, cg, cb = _hex_a_rgb(colores_propios[num_s - 1])
            base[idx], base[idx + 1], base[idx + 2], base[idx + 3] = cr, cg, cb, 0
            return base

        if nombre_efecto == "cascada_colores":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            for pos, num_s in enumerate(salidas):
                tono = (tiempo * factor_vel * 0.18 + pos * (1.0 / max(1, len(salidas)))) % 1.0
                rf, gf, bf = colorsys.hsv_to_rgb(tono, 1.0, 1.0)
                idx = (num_s - 1) * 4
                base[idx], base[idx + 1], base[idx + 2], base[idx + 3] = int(rf * 255), int(gf * 255), int(bf * 255), 0
            return base

        if nombre_efecto == "estrella_centelleo":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            for pos, num_s in enumerate(salidas):
                destello = math.sin(tiempo * factor_vel * (2.3 + pos * 0.67) + pos * 1.9)
                idx = (num_s - 1) * 4
                if destello > 0.86:
                    intens = (destello - 0.86) / 0.14
                    base[idx] = int(min(255, s_r * 0.25 + p_r * intens))
                    base[idx + 1] = int(min(255, s_g * 0.25 + p_g * intens))
                    base[idx + 2] = int(min(255, s_b * 0.25 + p_b * intens))
                    base[idx + 3] = int(220 * intens)
                else:
                    base[idx], base[idx + 1], base[idx + 2], base[idx + 3] = int(s_r * 0.2), int(s_g * 0.2), int(s_b * 0.2), 0
            return base

        if nombre_efecto == "matrix_verde":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            for pos, num_s in enumerate(salidas):
                onda = (math.sin(tiempo * factor_vel * 2.4 - pos * 0.85) + 1.0) / 2.0
                brillo = onda ** 2.5
                idx = (num_s - 1) * 4
                base[idx] = 0
                base[idx + 1] = int(brillo * 255)
                base[idx + 2] = int(brillo * 45)
                base[idx + 3] = int(120 * (brillo ** 4))
            return base

        if nombre_efecto == "rebotar_doble":
            base = [0] * self.total_canales
            pares_sim = [(1, 6), (2, 5), (3, 4), (2, 5)]
            grupo_act = pares_sim[int(tiempo * factor_vel * 2.2) % len(pares_sim)]
            for num_s in self.salidas_activas_efecto or [1]:
                if num_s in grupo_act:
                    idx = (num_s - 1) * 4
                    cr, cg, cb = _hex_a_rgb(colores_propios[num_s - 1])
                    base[idx], base[idx + 1], base[idx + 2], base[idx + 3] = cr, cg, cb, 0
            return base

        if nombre_efecto == "cometa_cola":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            n_s = len(salidas)
            cabeza = (tiempo * factor_vel * 2.2) % n_s
            for pos, num_s in enumerate(salidas):
                dist = (cabeza - pos) % n_s
                brillo = max(0.0, 1.0 - dist / max(1.5, n_s * 0.6)) ** 2.0
                idx = (num_s - 1) * 4
                base[idx] = int(p_r * brillo)
                base[idx + 1] = int(p_g * brillo)
                base[idx + 2] = int(p_b * brillo)
                base[idx + 3] = int(160 * (brillo ** 3))
            return base

        if nombre_efecto == "ola_calida_fria":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            for pos, num_s in enumerate(salidas):
                onda = (math.sin(tiempo * factor_vel * 1.1 - pos * 0.9) + 1.0) / 2.0
                idx = (num_s - 1) * 4
                base[idx] = int(p_r * onda + s_r * (1.0 - onda))
                base[idx + 1] = int(p_g * onda + s_g * (1.0 - onda))
                base[idx + 2] = int(p_b * onda + s_b * (1.0 - onda))
                base[idx + 3] = int(45 * onda)
            return base

        if nombre_efecto == "respiracion_desfasada":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            for pos, num_s in enumerate(salidas):
                onda = (math.sin(tiempo * factor_vel * 1.4 + pos * 1.05) + 1.0) / 2.0
                br = 0.08 + 0.92 * (onda ** 1.6)
                cr, cg, cb = _hex_a_rgb(colores_propios[num_s - 1])
                idx = (num_s - 1) * 4
                base[idx], base[idx + 1], base[idx + 2], base[idx + 3] = int(cr * br), int(cg * br), int(cb * br), 0
            return base

        if nombre_efecto == "estrobo_alterno":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            frec = 2.0 + (self.velocidad_efecto / 100.0) * 10.0
            fase_t = tiempo * frec
            if (fase_t % 1.0) < 0.32:
                num_s = salidas[int(fase_t) % len(salidas)]
                cr, cg, cb = _hex_a_rgb(colores_propios[num_s - 1])
                idx = (num_s - 1) * 4
                base[idx], base[idx + 1], base[idx + 2], base[idx + 3] = cr, cg, cb, 210
            return base

        if nombre_efecto == "cortina_apertura":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            centro = (len(salidas) - 1) / 2.0
            apertura = ((math.sin(tiempo * factor_vel * 1.2) + 1.0) / 2.0) * (centro + 1.1)
            for pos, num_s in enumerate(salidas):
                dist = abs(pos - centro)
                br = max(0.0, min(1.0, apertura - dist + 0.35))
                idx = (num_s - 1) * 4
                base[idx] = int((p_r * br + s_r * (1.0 - br)) * br)
                base[idx + 1] = int((p_g * br + s_g * (1.0 - br)) * br)
                base[idx + 2] = int((p_b * br + s_b * (1.0 - br)) * br)
                base[idx + 3] = int(50 * (br ** 2))
            return base

        if nombre_efecto == "escaner_cylon":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            n_s = len(salidas)
            pos_haz = ((math.sin(tiempo * factor_vel * 1.65) + 1.0) / 2.0) * max(0, n_s - 1)
            for pos, num_s in enumerate(salidas):
                dist = abs(pos - pos_haz)
                br = max(0.0, 1.0 - dist * 0.72) ** 2.0
                idx = (num_s - 1) * 4
                base[idx] = int(p_r * br)
                base[idx + 1] = int(p_g * br)
                base[idx + 2] = int(p_b * br)
                base[idx + 3] = int(110 * (br ** 3))
            return base

        if nombre_efecto == "arcoiris_simetrico":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            centro = (len(salidas) - 1) / 2.0
            for pos, num_s in enumerate(salidas):
                dist = abs(pos - centro)
                tono = (tiempo * factor_vel * 0.16 - dist * 0.14) % 1.0
                rf, gf, bf = colorsys.hsv_to_rgb(tono, 1.0, 1.0)
                idx = (num_s - 1) * 4
                base[idx], base[idx + 1], base[idx + 2], base[idx + 3] = int(rf * 255), int(gf * 255), int(bf * 255), 0
            return base

        if nombre_efecto == "duelo_mitades":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            mitad = max(1, len(salidas) // 2)
            onda = (math.sin(tiempo * factor_vel * 1.8) + 1.0) / 2.0
            for pos, num_s in enumerate(salidas):
                es_izq = pos < mitad
                br = onda if es_izq else (1.0 - onda)
                idx = (num_s - 1) * 4
                if es_izq:
                    base[idx], base[idx + 1], base[idx + 2], base[idx + 3] = int(p_r * br), int(p_g * br), int(p_b * br), 0
                else:
                    base[idx], base[idx + 1], base[idx + 2], base[idx + 3] = int(s_r * br), int(s_g * br), int(s_b * br), 0
            return base

        if nombre_efecto == "persecucion":
            base = [0] * self.total_canales
            salidas = self.salidas_activas_efecto or [1]
            indice_activo = int(tiempo * factor_vel * 2.0) % len(salidas)
            salida_encendida = salidas[indice_activo]
            idx = (salida_encendida - 1) * 4
            base[idx], base[idx + 1], base[idx + 2], base[idx + 3] = p_r, p_g, p_b, 0
            if len(salidas) > 1:
                anterior = salidas[(indice_activo - 1) % len(salidas)]
                idx_ant = (anterior - 1) * 4
                base[idx_ant] = int(s_r * 0.35)
                base[idx_ant + 1] = int(s_g * 0.35)
                base[idx_ant + 2] = int(s_b * 0.35)
            return base

        # Efectos RGBW estándar aplicados a las salidas seleccionadas
        r, g, b, w = 0, 0, 0, 0

        if nombre_efecto == "arcoiris":
            tono = (tiempo * factor_vel * 0.16) % 1.0
            rf, gf, bf = colorsys.hsv_to_rgb(tono, 1.0, 1.0)
            r, g, b = int(rf * 255), int(gf * 255), int(bf * 255)

        elif nombre_efecto == "respiracion":
            onda = (math.sin(tiempo * factor_vel * 1.4) + 1.0) / 2.0
            r = int((p_r * onda + s_r * (1.0 - onda)) * (0.2 + 0.8 * onda))
            g = int((p_g * onda + s_g * (1.0 - onda)) * (0.2 + 0.8 * onda))
            b = int((p_b * onda + s_b * (1.0 - onda)) * (0.2 + 0.8 * onda))
            w = int(onda * 40)

        elif nombre_efecto == "estrobo":
            frecuencia_estrobo = 1.5 + (self.velocidad_efecto / 100.0) * 14.0
            encendido = (tiempo * frecuencia_estrobo) % 1.0 < 0.25
            if encendido:
                r, g, b, w = p_r, p_g, p_b, 200

        elif nombre_efecto == "policia":
            ciclo = (tiempo * factor_vel * 2.2) % 2.0
            if ciclo < 0.8:
                r = 255 if (ciclo * 5) % 1.0 < 0.5 else 0
            elif 1.0 <= ciclo < 1.8:
                b = 255 if ((ciclo - 1.0) * 5) % 1.0 < 0.5 else 0

        elif nombre_efecto == "fuego":
            parpadeo = 0.65 + 0.35 * math.sin(tiempo * factor_vel * 7.3) * math.cos(
                tiempo * factor_vel * 3.1
            )
            r = int(min(255, 255 * parpadeo))
            g = int(min(255, max(0, 90 * parpadeo + random.randint(-15, 15))))
            b = int(max(0, 8 * parpadeo))
            w = int(max(0, 18 * parpadeo))

        elif nombre_efecto == "oceano":
            onda1 = (math.sin(tiempo * factor_vel * 0.9) + 1.0) / 2.0
            onda2 = (math.cos(tiempo * factor_vel * 0.5) + 1.0) / 2.0
            g = int(80 + onda1 * 140)
            b = int(140 + onda2 * 115)
            w = int(onda1 * 30)

        elif nombre_efecto == "aurora":
            o1 = (math.sin(tiempo * factor_vel * 0.7) + 1.0) / 2.0
            o2 = (math.sin(tiempo * factor_vel * 0.43 + 1.7) + 1.0) / 2.0
            r = int(o2 * 110)
            g = int(90 + o1 * 165)
            b = int(120 + (1.0 - o1) * 135)

        elif nombre_efecto == "atardecer":
            onda = (math.sin(tiempo * factor_vel * 0.55) + 1.0) / 2.0
            r = 255
            g = int(45 + onda * 115)
            b = int((1.0 - onda) * 95)
            w = int(onda * 45)

        elif nombre_efecto == "tormenta":
            if ahora >= self._proximo_relampago:
                self._brillo_relampago = 1.0
                espera = max(0.3, (2.8 - (self.velocidad_efecto / 100.0) * 2.2) * random.uniform(0.5, 1.5))
                self._proximo_relampago = ahora + espera
            else:
                self._brillo_relampago *= 0.80
            if self._brillo_relampago > 0.12:
                val = int(self._brillo_relampago * 255)
                r, g, b, w = int(val * 0.85), int(val * 0.92), val, val
            else:
                r, g, b, w = 5, 12, 40, 0

        elif nombre_efecto == "latido":
            fase = (tiempo * factor_vel * 1.1) % 1.0
            if fase < 0.12:
                pulso = math.sin((fase / 0.12) * math.pi)
            elif 0.18 < fase < 0.30:
                pulso = 0.75 * math.sin(((fase - 0.18) / 0.12) * math.pi)
            else:
                pulso = 0.08
            r, g, b = int(p_r * pulso), int(p_g * pulso), int(p_b * pulso)

        elif nombre_efecto == "fiesta":
            intervalo = max(0.12, 1.2 - (self.velocidad_efecto / 100.0) * 1.05)
            if ahora - self._ultimo_cambio_aleatorio >= intervalo:
                self._ultimo_cambio_aleatorio = ahora
                paleta = [
                    (255, 0, 60, 0),
                    (0, 255, 120, 0),
                    (0, 100, 255, 0),
                    (255, 180, 0, 0),
                    (210, 0, 255, 0),
                    (0, 255, 255, 0),
                    (255, 255, 255, 255),
                ]
                self._color_aleatorio_actual = random.choice(paleta)
            r, g, b, w = self._color_aleatorio_actual

        elif nombre_efecto == "vaporwave":
            o1 = (math.sin(tiempo * factor_vel * 0.65) + 1.0) / 2.0
            o2 = (math.cos(tiempo * factor_vel * 0.45) + 1.0) / 2.0
            r = int(255 * o1)
            g = int(190 * (1.0 - o1) * o2)
            b = int(160 + 95 * o2)

        elif nombre_efecto == "discoteca":
            paso = int(tiempo * factor_vel * 3.0)
            colores_disco = [
                (255, 0, 110, 0),
                (0, 220, 255, 0),
                (255, 200, 0, 0),
                (140, 0, 255, 0),
                (0, 255, 110, 0),
                (255, 255, 255, 220),
            ]
            r, g, b, w = colores_disco[paso % len(colores_disco)]

        elif nombre_efecto == "semaforo_suave":
            onda = (math.sin(tiempo * factor_vel * 0.4) + 1.0) / 2.0
            r = int(255 * onda)
            g = int(125 * onda + 60 * (1.0 - onda))
            b = int(255 * (1.0 - onda))
            w = int(60 * onda)

        elif nombre_efecto == "vela_calida":
            titileo = 0.72 + 0.28 * (
                0.6 * math.sin(tiempo * factor_vel * 4.7)
                + 0.4 * math.cos(tiempo * factor_vel * 9.3)
            )
            r = int(min(255, 255 * titileo))
            g = int(min(255, 118 * titileo))
            b = int(max(0, 12 * titileo))
            w = int(min(255, 95 * titileo))

        base = [0] * self.total_canales
        for num_salida in self.salidas_activas_efecto:
            idx = (num_salida - 1) * 4
            base[idx], base[idx + 1], base[idx + 2], base[idx + 3] = r, g, b, w
        return base

    # ==================== PROCESAMIENTO FINAL (GAMMA + MAPEO) ====================

    def _aplicar_gamma_y_mapeo(self, trama_logica):
        """Aplica corrección gamma opcional y reordenamiento de canales RGBW/GRBW por salida."""
        usar_gamma = bool(self.configuracion.get("curva_gamma", True))
        ordenes = self.configuracion.get("ordenes_salidas", ["RGBW"] * 6)

        trama_fisica = [0] * self.total_canales
        for salida in range(6):
            base = salida * 4
            bloque = trama_logica[base : base + 4]

            if usar_gamma:
                bloque = [
                    int(round(((v / 255.0) ** 2.2) * 255)) if v > 0 else 0
                    for v in bloque
                ]

            orden_nombre = ordenes[salida] if salida < len(ordenes) else "RGBW"
            mapa = ORDENES_COLOR.get(orden_nombre, (0, 1, 2, 3))
            for pos_fisica, pos_logica in enumerate(mapa):
                trama_fisica[base + pos_fisica] = bloque[pos_logica]

        return trama_fisica

    def _bucle_transmision(self):
        """Hilo principal que genera, procesa y envía DMX a la frecuencia configurada."""
        while self._ejecutando:
            inicio_ciclo = time.perf_counter()
            intervalo_cuadro = 1.0 / max(15, min(44, self.frecuencia_hz))

            if not self.interfaz.conectado:
                if inicio_ciclo - self._ultimo_intento_reconexion >= 3.0:
                    self._ultimo_intento_reconexion = inicio_ciclo
                    self.interfaz.conectar()

            with self._candado_estado:
                if self.override_temporal == "flash_blanco":
                    trama_logica = [0] * self.total_canales
                    for num_s in self.salidas_activas_efecto:
                        idx = (num_s - 1) * 4
                        trama_logica[idx : idx + 4] = [255, 255, 255, 255]
                elif self.override_temporal == "estrobo_rapido":
                    encendido = (inicio_ciclo * 16.0) % 1.0 < 0.35
                    trama_logica = [0] * self.total_canales
                    if encendido:
                        for num_s in self.salidas_activas_efecto:
                            idx = (num_s - 1) * 4
                            trama_logica[idx : idx + 4] = [255, 255, 255, 255]
                elif self.blackout_activo:
                    trama_logica = [0] * self.total_canales
                else:
                    if self.modo_actual == "efecto":
                        base = self._calcular_trama_efecto(inicio_ciclo)
                    elif self.modo_actual == "secuencia":
                        base = self._calcular_trama_secuencia(inicio_ciclo)
                    elif self.modo_actual == "audio":
                        base = list(self.canales_audio)
                    else:
                        base = list(self.canales_manuales)

                    escala = self.atenuador_maestro / 100.0
                    trama_logica = [int(v * escala) for v in base]

                self.canales_salida = trama_logica
                trama_fisica = self._aplicar_gamma_y_mapeo(trama_logica)

            if self.interfaz.conectado:
                self.interfaz.enviar_trama(trama_fisica, canal_inicio=1)

            transcurrido = time.perf_counter() - inicio_ciclo
            tiempo_espera = intervalo_cuadro - transcurrido
            if tiempo_espera > 0:
                time.sleep(tiempo_espera)

    # ==================== PERSISTENCIA: CONFIGURACIÓN ====================

    def _cargar_config_disco(self):
        por_defecto = {
            "frecuencia_hz": 40,
            "curva_gamma": False,
            "tema_ui": "obsidiana",
            "nombres_salidas": [
                "OUTPUT 1 (Tira Principal)",
                "OUTPUT 2",
                "OUTPUT 3",
                "OUTPUT 4",
                "OUTPUT 5",
                "OUTPUT 6",
            ],
            "ordenes_salidas": ["RGBW", "RGBW", "RGBW", "RGBW", "RGBW", "RGBW"],
            "colores_salidas": [
                "#ff0033",
                "#0066ff",
                "#00ff66",
                "#ffaa00",
                "#cc00ff",
                "#00ffff",
            ],
            "reglas_salidas": [
                {
                    "salida": 1,
                    "activa": True,
                    "grupo": "A",
                    "color": "#ff0033",
                    "blanco": 0,
                    "modo_color": "color_fijo",
                    "banda": "bajos",
                    "reaccion": "apagado_enciende",
                    "min_brillo": 0,
                    "max_brillo": 100,
                    "ganancia": 1.0,
                },
                {
                    "salida": 2,
                    "activa": True,
                    "grupo": "A",
                    "color": "#ff6a00",
                    "blanco": 0,
                    "modo_color": "color_fijo",
                    "banda": "bajos",
                    "reaccion": "pulso_golpe",
                    "min_brillo": 0,
                    "max_brillo": 100,
                    "ganancia": 1.0,
                },
                {
                    "salida": 3,
                    "activa": True,
                    "grupo": "B",
                    "color": "#00ff66",
                    "blanco": 0,
                    "modo_color": "color_fijo",
                    "banda": "medios",
                    "reaccion": "apagado_enciende",
                    "min_brillo": 0,
                    "max_brillo": 100,
                    "ganancia": 1.0,
                },
                {
                    "salida": 4,
                    "activa": True,
                    "grupo": "B",
                    "color": "#00ccff",
                    "blanco": 0,
                    "modo_color": "color_fijo",
                    "banda": "medios",
                    "reaccion": "apagado_enciende",
                    "min_brillo": 0,
                    "max_brillo": 100,
                    "ganancia": 1.0,
                },
                {
                    "salida": 5,
                    "activa": True,
                    "grupo": "C",
                    "color": "#3366ff",
                    "blanco": 0,
                    "modo_color": "color_fijo",
                    "banda": "agudos",
                    "reaccion": "apagado_enciende",
                    "min_brillo": 0,
                    "max_brillo": 100,
                    "ganancia": 1.0,
                },
                {
                    "salida": 6,
                    "activa": True,
                    "grupo": "C",
                    "color": "#cc00ff",
                    "blanco": 0,
                    "modo_color": "color_fijo",
                    "banda": "agudos",
                    "reaccion": "pulso_golpe",
                    "min_brillo": 0,
                    "max_brillo": 100,
                    "ganancia": 1.0,
                },
            ],
        }
        if os.path.exists(self.ruta_config):
            try:
                with open(self.ruta_config, "r", encoding="utf-8") as archivo:
                    cargada = json.load(archivo)
                    por_defecto.update(cargada)
                    return por_defecto
            except Exception:
                pass
        self._guardar_json(self.ruta_config, por_defecto)
        return por_defecto

    def actualizar_configuracion(self, cambios):
        with self._candado_estado:
            if "frecuencia_hz" in cambios:
                self.frecuencia_hz = max(15, min(44, int(cambios["frecuencia_hz"])))
                self.configuracion["frecuencia_hz"] = self.frecuencia_hz
            if "curva_gamma" in cambios:
                self.configuracion["curva_gamma"] = bool(cambios["curva_gamma"])
            if "tema_ui" in cambios:
                self.configuracion["tema_ui"] = str(cambios["tema_ui"])
            if "nombres_salidas" in cambios and isinstance(cambios["nombres_salidas"], list):
                self.configuracion["nombres_salidas"] = [
                    str(n)[:32] for n in cambios["nombres_salidas"][:6]
                ]
            if "ordenes_salidas" in cambios and isinstance(cambios["ordenes_salidas"], list):
                self.configuracion["ordenes_salidas"] = [
                    o if o in ORDENES_COLOR else "RGBW"
                    for o in cambios["ordenes_salidas"][:6]
                ]
            if "colores_salidas" in cambios and isinstance(cambios["colores_salidas"], list):
                self.configuracion["colores_salidas"] = [
                    str(c) for c in cambios["colores_salidas"][:6]
                ]
            if "reglas_salidas" in cambios and isinstance(cambios["reglas_salidas"], list):
                limpias = []
                for idx, r in enumerate(cambios["reglas_salidas"][:6]):
                    if not isinstance(r, dict):
                        continue
                    limpias.append(
                        {
                            "salida": idx + 1,
                            "activa": bool(r.get("activa", True)),
                            "grupo": str(r.get("grupo", "A"))[:8],
                            "color": str(r.get("color", "#ff0033")),
                            "blanco": max(0, min(255, int(r.get("blanco", 0)))),
                            "modo_color": str(r.get("modo_color", "color_fijo")),
                            "banda": str(r.get("banda", "bajos")),
                            "reaccion": str(r.get("reaccion", "apagado_enciende")),
                            "min_brillo": max(0, min(100, int(r.get("min_brillo", 0)))),
                            "max_brillo": max(5, min(100, int(r.get("max_brillo", 100)))),
                            "ganancia": max(0.3, min(3.0, float(r.get("ganancia", 1.0)))),
                        }
                    )
                if len(limpias) == 6:
                    self.configuracion["reglas_salidas"] = limpias
                    self.configuracion["colores_salidas"] = [x["color"] for x in limpias]
            self._guardar_json(self.ruta_config, self.configuracion)
        return self.configuracion

    # ==================== PERSISTENCIA: ESCENAS ====================

    def _cargar_escenas_disco(self):
        if os.path.exists(self.ruta_escenas):
            try:
                with open(self.ruta_escenas, "r", encoding="utf-8") as archivo:
                    return json.load(archivo)
            except Exception:
                pass

        escenas_iniciales = [
            {
                "id": "rojo-intenso",
                "nombre": "Rojo Intenso",
                "color_preview": "#ff2a54",
                "canales": [255, 0, 0, 0] + [0] * 20,
            },
            {
                "id": "azul-profundo",
                "nombre": "Azul Neón",
                "color_preview": "#0088ff",
                "canales": [0, 40, 255, 0] + [0] * 20,
            },
            {
                "id": "blanco-calido",
                "nombre": "Blanco Cálido",
                "color_preview": "#ffcf86",
                "canales": [255, 140, 30, 200] + [0] * 20,
            },
            {
                "id": "cyberpunk",
                "nombre": "Cyberpunk",
                "color_preview": "#d900ff",
                "canales": [220, 0, 255, 20] + [0] * 20,
            },
            {
                "id": "blanco-puro",
                "nombre": "Blanco 100%",
                "color_preview": "#ffffff",
                "canales": [0, 0, 0, 255] + [0] * 20,
            },
        ]
        self._guardar_json(self.ruta_escenas, escenas_iniciales)
        return escenas_iniciales

    def guardar_escena(self, nombre_escena):
        with self._candado_estado:
            canales_copia = list(self.canales_salida)

        r, g, b, w = canales_copia[0], canales_copia[1], canales_copia[2], canales_copia[3]
        color_hex = (
            f"#{min(255, r + int(w * 0.8)):02x}"
            f"{min(255, g + int(w * 0.8)):02x}"
            f"{min(255, b + int(w * 0.8)):02x}"
        )

        nueva_escena = {
            "id": f"escena-{int(time.time() * 1000)}",
            "nombre": nombre_escena.strip() or "Escena sin nombre",
            "color_preview": color_hex,
            "canales": canales_copia,
        }
        self.escenas.append(nueva_escena)
        self._guardar_json(self.ruta_escenas, self.escenas)
        return nueva_escena

    def eliminar_escena(self, id_escena):
        self.escenas = [e for e in self.escenas if e["id"] != id_escena]
        self._guardar_json(self.ruta_escenas, self.escenas)
        return True

    def aplicar_escena(self, id_escena):
        for escena in self.escenas:
            if escena["id"] == id_escena:
                with self._candado_estado:
                    self.modo_actual = "manual"
                    self.efecto_actual = "ninguno"
                    self.secuencia_activa_id = None
                    datos = escena.get("canales", [0] * self.total_canales)
                    self.canales_manuales = (datos + [0] * self.total_canales)[
                        : self.total_canales
                    ]
                return True
        return False

    # ==================== PERSISTENCIA: SECUENCIAS (CHASER) ====================

    def _cargar_secuencias_disco(self):
        if os.path.exists(self.ruta_secuencias):
            try:
                with open(self.ruta_secuencias, "r", encoding="utf-8") as archivo:
                    return json.load(archivo)
            except Exception:
                pass

        secuencias_iniciales = [
            {
                "id": "show-neon",
                "nombre": "Show Neón Suave",
                "sincronizar_bpm": False,
                "pasos": [
                    {"escena_id": "cyberpunk", "duracion_seg": 2.5, "fade_seg": 1.0},
                    {"escena_id": "azul-profundo", "duracion_seg": 2.5, "fade_seg": 1.0},
                    {"escena_id": "rojo-intenso", "duracion_seg": 2.5, "fade_seg": 1.0},
                ],
            },
            {
                "id": "pulso-bpm",
                "nombre": "Cambio al Ritmo (BPM)",
                "sincronizar_bpm": True,
                "pasos": [
                    {"escena_id": "rojo-intenso", "duracion_seg": 2.0, "fade_seg": 0.2},
                    {"escena_id": "azul-profundo", "duracion_seg": 2.0, "fade_seg": 0.2},
                    {"escena_id": "cyberpunk", "duracion_seg": 2.0, "fade_seg": 0.2},
                    {"escena_id": "blanco-puro", "duracion_seg": 1.0, "fade_seg": 0.1},
                ],
            },
        ]
        self._guardar_json(self.ruta_secuencias, secuencias_iniciales)
        return secuencias_iniciales

    def guardar_secuencia(self, datos_secuencia):
        id_sec = datos_secuencia.get("id") or f"sec-{int(time.time() * 1000)}"
        registro = {
            "id": id_sec,
            "nombre": str(datos_secuencia.get("nombre", "Nueva Secuencia")).strip()
            or "Nueva Secuencia",
            "sincronizar_bpm": bool(datos_secuencia.get("sincronizar_bpm", False)),
            "pasos": datos_secuencia.get("pasos", []),
        }
        # Actualizar si existe, si no agregar
        reemplazada = False
        for i, sec in enumerate(self.secuencias):
            if sec["id"] == id_sec:
                self.secuencias[i] = registro
                reemplazada = True
                break
        if not reemplazada:
            self.secuencias.append(registro)

        self._guardar_json(self.ruta_secuencias, self.secuencias)
        return registro

    def eliminar_secuencia(self, id_secuencia):
        if self.secuencia_activa_id == id_secuencia:
            self.detener_secuencia()
        self.secuencias = [s for s in self.secuencias if s["id"] != id_secuencia]
        self._guardar_json(self.ruta_secuencias, self.secuencias)
        return True

    def _guardar_json(self, ruta, objeto):
        with open(ruta, "w", encoding="utf-8") as archivo:
            json.dump(objeto, archivo, indent=2, ensure_ascii=False)

    def obtener_estado_completo(self):
        with self._candado_estado:
            restante_mix = 0
            if self.mix_efectos_activo:
                transc = time.perf_counter() - self._ultimo_cambio_mix
                restante_mix = max(0, int(math.ceil(self.mix_intervalo_seg - transc)))
            return {
                "hardware": self.interfaz.obtener_estado(),
                "modo": self.modo_actual,
                "efecto": self.efecto_actual,
                "efecto_secundario": self.efecto_secundario,
                "modo_mezcla_efectos": self.modo_mezcla_efectos,
                "intensidad_efecto_secundario": self.intensidad_efecto_secundario,
                "mix_efectos_activo": self.mix_efectos_activo,
                "mix_intervalo_seg": self.mix_intervalo_seg,
                "mix_categoria": self.mix_categoria,
                "mix_segundos_restantes": restante_mix,
                "velocidad_efecto": self.velocidad_efecto,
                "color_efecto_primario": self.color_efecto_primario,
                "color_efecto_secundario": self.color_efecto_secundario,
                "atenuador_maestro": self.atenuador_maestro,
                "blackout": self.blackout_activo,
                "bpm": round(self.bpm, 1),
                "override_temporal": self.override_temporal,
                "secuencia_activa_id": self.secuencia_activa_id,
                "indice_paso_secuencia": self.indice_paso_secuencia,
                "salidas_activas": list(self.salidas_activas_efecto),
                "canales_manuales": list(self.canales_manuales),
                "canales_salida": list(self.canales_salida),
                "frecuencia_hz": self.frecuencia_hz,
                "configuracion": self.configuracion,
            }
