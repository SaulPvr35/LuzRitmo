"""
Punto de entrada principal de LuminaDMX Studio Pro.
Inicia el motor DMX512 (uDMX sobre WinUSB) y el servidor web/WebSocket accesible desde PC y celular (LAN).
"""

import argparse
import signal
import socket
import threading
import webbrowser
import tornado.ioloop

from backend.audio.captura_sistema import CapturadorAudioSistema
from backend.dmx.motor_dmx import MotorDMX
from backend.server.servidor_web import (
    crear_aplicacion_web,
    ManejadorWebSocketDMX,
    obtener_ip_local_lan,
)


def _puerto_en_uso(puerto):
    """Comprueba si ya hay una instancia escuchando en el puerto local."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as conector:
        conector.settimeout(0.3)
        return conector.connect_ex(("127.0.0.1", puerto)) == 0


def iniciar_sistema():
    analizador = argparse.ArgumentParser(description="LuminaDMX Studio Pro - Control DMX512 y Música")
    analizador.add_argument("--puerto", type=int, default=8090, help="Puerto HTTP/WebSocket (por defecto 8090)")
    analizador.add_argument("--sin-navegador", action="store_true", help="No abrir el navegador automáticamente")
    argumentos = analizador.parse_args()

    url_local = f"http://127.0.0.1:{argumentos.puerto}"

    if _puerto_en_uso(argumentos.puerto):
        print("=" * 64)
        print(f"  LuminaDMX Studio ya está ejecutándose en {url_local}")
        print("  Abriendo la consola en tu navegador...")
        print("=" * 64)
        if not argumentos.sin_navegador:
            webbrowser.open(url_local)
        return

    print("=" * 64)
    print("  LuminaDMX Studio Pro — Control DMX512 + Música + Secuencias")
    print("=" * 64)

    motor_dmx = MotorDMX(total_canales=24)
    motor_dmx.iniciar()
    capturador_audio = CapturadorAudioSistema(motor_dmx)

    estado_hw = motor_dmx.interfaz.obtener_estado()
    if estado_hw["conectado"]:
        print(
            f"[OK]  Interfaz uDMX conectada ({estado_hw['vid']}:{estado_hw['pid']}) "
            f"a {motor_dmx.frecuencia_hz} Hz."
        )
    else:
        print(f"[AVISO] uDMX no conectado al inicio: {estado_hw['ultimo_error']}")
        print("        El motor reintentará conectarse automáticamente cada 3 segundos.")

    if capturador_audio.disponible():
        print("[OK]  Captura nativa de Spotify / YouTube / Windows (WASAPI Loopback) lista.")

    aplicacion = crear_aplicacion_web(
        motor_dmx, puerto_servidor=argumentos.puerto, capturador_audio=capturador_audio
    )
    aplicacion.listen(argumentos.puerto, address="0.0.0.0")

    ip_lan = obtener_ip_local_lan()
    print(f"[PC]  Consola local:   {url_local}")
    print(f"[LAN] Desde tu celular (mismo Wi-Fi): http://{ip_lan}:{argumentos.puerto}")
    print("      Presiona Ctrl+C para detener el servidor y apagar las luces.\n")

    temporizador_estado = tornado.ioloop.PeriodicCallback(
        lambda: ManejadorWebSocketDMX.difundir_estado(motor_dmx, capturador_audio), 120
    )
    temporizador_estado.start()

    temporizador_audio = tornado.ioloop.PeriodicCallback(
        lambda: ManejadorWebSocketDMX.difundir_telemetria_audio(capturador_audio), 42
    )
    temporizador_audio.start()

    if not argumentos.sin_navegador:
        threading.Timer(0.8, lambda: webbrowser.open(url_local)).start()

    bucle = tornado.ioloop.IOLoop.current()

    def manejar_cierre(*_):
        print("\n[CIERRE] Apagando canales DMX y cerrando servidor...")
        temporizador_estado.stop()
        temporizador_audio.stop()
        capturador_audio.detener()
        motor_dmx.detener()
        bucle.add_callback_from_signal(bucle.stop)

    signal.signal(signal.SIGINT, manejar_cierre)
    signal.signal(signal.SIGTERM, manejar_cierre)

    try:
        bucle.start()
    finally:
        capturador_audio.detener()
        motor_dmx.detener()
        print("[OK] Sistema detenido limpiamente.")


if __name__ == "__main__":
    iniciar_sistema()
