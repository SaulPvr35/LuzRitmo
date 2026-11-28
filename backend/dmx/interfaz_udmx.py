"""
Interfaz de bajo nivel para el adaptador USB a DMX512 (uDMX).
Se comunica directamente mediante libusb-1.0 sobre el controlador WinUSB de Windows 11.
Soporta reconexión automática, diagnóstico de errores y envío seguro con bloqueo de hilos.
"""

import ctypes
import os
import threading

# Protocolo del firmware uDMX (Anyma / Lutz Schneider)
COMANDO_CANAL_INDIVIDUAL = 1
COMANDO_RANGO_CANALES = 2
TIPO_SOLICITUD_VENDOR_OUT = 0x40

# Identificadores de hardware USB del adaptador uDMX
ID_PROVEEDOR_UDMX = 0x16C0
ID_PRODUCTO_UDMX = 0x05DC


class InterfazUDMX:
    """Gestiona el acceso exclusivo al dispositivo USB uDMX mediante libusb-1.0."""

    def __init__(self, ruta_biblioteca_libusb=None):
        self.ruta_biblioteca = ruta_biblioteca_libusb or self._localizar_biblioteca_libusb()
        self.biblioteca_libusb = None
        self.contexto_usb = ctypes.c_void_p()
        self.manejador_dispositivo = None
        self.conectado = False
        self.ultimo_error = ""
        self._candado_usb = threading.Lock()
        self._cargar_biblioteca()

    def _localizar_biblioteca_libusb(self):
        """Busca libusb-1.0.dll en la carpeta local libs/ y en rutas conocidas."""
        directorio_raiz = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..")
        )
        rutas_candidatas = [
            os.path.join(directorio_raiz, "libs", "libusb-1.0.dll"),
            r"C:\QLC+5\libusb-1.0.dll",
            r"C:\QLC+\libusb-1.0.dll",
            r"C:\Program Files\QLC+\libusb-1.0.dll",
            "libusb-1.0.dll",
        ]
        for ruta in rutas_candidatas:
            if os.path.exists(ruta):
                return ruta
        return "libusb-1.0.dll"

    def _cargar_biblioteca(self):
        """Carga la DLL de libusb-1.0 y configura las firmas de ctypes para 64 bits."""
        try:
            self.biblioteca_libusb = ctypes.CDLL(self.ruta_biblioteca)
        except Exception as error_carga:
            self.ultimo_error = f"No se pudo cargar libusb-1.0.dll: {error_carga}"
            self.biblioteca_libusb = None
            return

        self.biblioteca_libusb.libusb_init.argtypes = [ctypes.POINTER(ctypes.c_void_p)]
        self.biblioteca_libusb.libusb_init.restype = ctypes.c_int

        self.biblioteca_libusb.libusb_exit.argtypes = [ctypes.c_void_p]
        self.biblioteca_libusb.libusb_exit.restype = None

        self.biblioteca_libusb.libusb_open_device_with_vid_pid.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint16,
            ctypes.c_uint16,
        ]
        self.biblioteca_libusb.libusb_open_device_with_vid_pid.restype = ctypes.c_void_p

        self.biblioteca_libusb.libusb_close.argtypes = [ctypes.c_void_p]
        self.biblioteca_libusb.libusb_close.restype = None

        self.biblioteca_libusb.libusb_claim_interface.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int,
        ]
        self.biblioteca_libusb.libusb_claim_interface.restype = ctypes.c_int

        self.biblioteca_libusb.libusb_release_interface.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int,
        ]
        self.biblioteca_libusb.libusb_release_interface.restype = ctypes.c_int

        self.biblioteca_libusb.libusb_control_transfer.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint8,
            ctypes.c_uint8,
            ctypes.c_uint16,
            ctypes.c_uint16,
            ctypes.c_char_p,
            ctypes.c_uint16,
            ctypes.c_uint,
        ]
        self.biblioteca_libusb.libusb_control_transfer.restype = ctypes.c_int

        self.biblioteca_libusb.libusb_strerror.argtypes = [ctypes.c_int]
        self.biblioteca_libusb.libusb_strerror.restype = ctypes.c_char_p

    def conectar(self):
        """Abre la conexión con el adaptador uDMX."""
        with self._candado_usb:
            if not self.biblioteca_libusb:
                self._cargar_biblioteca()
                if not self.biblioteca_libusb:
                    self.conectado = False
                    return False

            self._cerrar_interno()

            self.contexto_usb = ctypes.c_void_p()
            codigo_init = self.biblioteca_libusb.libusb_init(ctypes.byref(self.contexto_usb))
            if codigo_init != 0:
                self.ultimo_error = f"Error libusb_init: código {codigo_init}"
                self.conectado = False
                return False

            manejador = self.biblioteca_libusb.libusb_open_device_with_vid_pid(
                self.contexto_usb, ID_PROVEEDOR_UDMX, ID_PRODUCTO_UDMX
            )

            if not manejador:
                self.biblioteca_libusb.libusb_exit(self.contexto_usb)
                self.contexto_usb = ctypes.c_void_p()
                self.ultimo_error = (
                    "No se pudo abrir uDMX (VID_16C0 & PID_05DC). "
                    "Verifica que esté conectado y que QLC+ u otro programa no lo esté usando."
                )
                self.conectado = False
                return False

            try:
                self.biblioteca_libusb.libusb_claim_interface(manejador, 0)
            except Exception:
                pass

            # Inicializar el universo DMX completo (512 canales en 0) para que el firmware uDMX
            # emita tramas DMX512 de longitud estandar compatibles con cualquier decodificador.
            try:
                bufer_init = bytes(512)
                self.biblioteca_libusb.libusb_control_transfer(
                    manejador,
                    TIPO_SOLICITUD_VENDOR_OUT,
                    COMANDO_RANGO_CANALES,
                    512,
                    0,
                    bufer_init,
                    512,
                    1000,
                )
            except Exception:
                pass

            self.manejador_dispositivo = manejador
            self.conectado = True
            self.ultimo_error = ""
            return True

    def _cerrar_interno(self):
        """Cierra los manejadores USB sin adquirir el candado (uso interno)."""
        if self.manejador_dispositivo and self.biblioteca_libusb:
            try:
                self.biblioteca_libusb.libusb_release_interface(
                    self.manejador_dispositivo, 0
                )
            except Exception:
                pass
            try:
                self.biblioteca_libusb.libusb_close(self.manejador_dispositivo)
            except Exception:
                pass
            self.manejador_dispositivo = None

        if self.contexto_usb and self.contexto_usb.value and self.biblioteca_libusb:
            try:
                self.biblioteca_libusb.libusb_exit(self.contexto_usb)
            except Exception:
                pass
            self.contexto_usb = ctypes.c_void_p()

        self.conectado = False

    def desconectar(self):
        """Cierra de forma segura la conexión con uDMX."""
        with self._candado_usb:
            self._cerrar_interno()

    def enviar_trama(self, valores_canales, canal_inicio=1, tiempo_espera_ms=500):
        """
        Envía un bloque continuo de canales DMX (por ejemplo, los 24 canales del decodificador).
        Retorna True si la transferencia USB tuvo éxito.
        """
        with self._candado_usb:
            if not self.conectado or not self.manejador_dispositivo:
                return False

            cantidad = len(valores_canales)
            if cantidad == 0:
                return True

            bufer = bytes(max(0, min(255, int(v))) for v in valores_canales)
            indice_inicio = max(0, canal_inicio - 1)

            resultado = self.biblioteca_libusb.libusb_control_transfer(
                self.manejador_dispositivo,
                TIPO_SOLICITUD_VENDOR_OUT,
                COMANDO_RANGO_CANALES,
                cantidad,
                indice_inicio,
                bufer,
                cantidad,
                tiempo_espera_ms,
            )

            if resultado < 0:
                texto_error = self.biblioteca_libusb.libusb_strerror(resultado)
                self.ultimo_error = (
                    f"Fallo de transferencia USB ({resultado}): "
                    f"{texto_error.decode('utf-8', errors='ignore') if texto_error else 'Desconocido'}"
                )
                self._cerrar_interno()
                return False

            return resultado == cantidad

    def obtener_estado(self):
        """Devuelve un diccionario con el estado actual del adaptador."""
        return {
            "conectado": self.conectado,
            "ultimo_error": self.ultimo_error,
            "ruta_libusb": self.ruta_biblioteca,
            "vid": f"0x{ID_PROVEEDOR_UDMX:04X}",
            "pid": f"0x{ID_PRODUCTO_UDMX:04X}",
        }
