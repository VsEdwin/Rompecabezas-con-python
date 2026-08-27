"""Rompecabezas controlado con las manos.

Flujo del juego:
  1. Se muestra la cámara en vivo. Presiona ESPACIO para tomar la foto.
  2. La foto se corta en piezas que se esparcen por la pantalla.
  3. Junta el pulgar y el índice sobre una pieza para "agarrarla", muévela
     y separa los dedos para soltarla. Si la sueltas cerca de su lugar
     correcto, la pieza encaja sola.
  4. Cuando todas las piezas estén en su lugar, ¡ganaste!

Controles:
  ESPACIO  -> tomar foto (en la pantalla de captura)
  R        -> reiniciar / volver a mezclar (al ganar)
  ESC      -> salir

Uso:
  python -m rompecabezas.principal
  python -m rompecabezas.principal --filas 4 --columnas 4
  python -m rompecabezas.principal --camara 1
"""

import argparse
import time

import cv2

from . import configuracion
from .rastreador_manos import RastreadorManos
from .logica_rompecabezas import Rompecabezas

FUENTE = cv2.FONT_HERSHEY_SIMPLEX
COLOR_TEXTO = (0, 255, 0)
COLOR_PUNTO_PELLIZCO = (0, 255, 255)
COLOR_PUNTO_SUELTO = (255, 0, 0)

MARGEN_TABLERO = 20
MARGEN_SUPERIOR_TABLERO = 90


def analizar_argumentos() -> argparse.Namespace:
    """Define y procesa los argumentos de línea de comandos del juego."""
    analizador = argparse.ArgumentParser(description="Rompecabezas con cámara y manos")
    analizador.add_argument("--filas", type=int, default=configuracion.FILAS,
                             help="filas del rompecabezas")
    analizador.add_argument("--columnas", type=int, default=configuracion.COLUMNAS,
                             help="columnas del rompecabezas")
    analizador.add_argument("--camara", type=int, default=configuracion.INDICE_CAMARA,
                             help="índice de la cámara")
    return analizador.parse_args()


def capturar_foto(captura: cv2.VideoCapture):
    """Muestra la cámara en vivo hasta que el usuario tome la foto (ESPACIO)
    o cancele (ESC). Devuelve el fotograma capturado, o None si se canceló."""
    while True:
        ok, fotograma = captura.read()
        if not ok:
            continue
        fotograma = cv2.flip(fotograma, 1)
        vista_previa = fotograma.copy()
        cv2.putText(vista_previa, "ESPACIO: tomar foto   |   ESC: salir",
                    (20, 40), FUENTE, 0.8, COLOR_TEXTO, 2)
        cv2.imshow(configuracion.NOMBRE_VENTANA, vista_previa)

        tecla = cv2.waitKey(1) & 0xFF
        if tecla == 32:  # ESPACIO
            return fotograma
        if tecla == 27:  # ESC
            return None


def _crear_rompecabezas(foto, filas: int, columnas: int) -> Rompecabezas:
    """Arma el tablero ajustando el tamaño de pieza a la resolución real
    de la foto capturada (la cámara puede ignorar la resolución pedida
    en configuracion.py y entregar fotogramas de otro tamaño)."""
    alto_fotograma, ancho_fotograma = foto.shape[:2]
    tamano_pieza = max(20, min(
        configuracion.TAMANO_PIEZA,
        (ancho_fotograma - 2 * MARGEN_TABLERO) // columnas,
        (alto_fotograma - MARGEN_SUPERIOR_TABLERO - MARGEN_TABLERO) // filas,
    ))
    origen_tablero = (MARGEN_TABLERO, MARGEN_SUPERIOR_TABLERO)

    return Rompecabezas(
        imagen=foto,
        filas=filas,
        columnas=columnas,
        tamano_pieza=tamano_pieza,
        tamano_fotograma=(ancho_fotograma, alto_fotograma),
        origen_tablero=origen_tablero,
    )


def ejecutar_juego(captura: cv2.VideoCapture, filas: int, columnas: int):
    """Bucle principal: captura la foto y luego juega hasta ESC."""
    foto = capturar_foto(captura)
    if foto is None:
        return

    rompecabezas = _crear_rompecabezas(foto, filas, columnas)
    rastreador = RastreadorManos(max_manos=1)

    pieza_sostenida = None
    estaba_pellizcando = False
    tiempo_inicio = time.time()
    tiempo_victoria = None

    try:
        while True:
            ok, fotograma = captura.read()
            if not ok:
                break
            fotograma = cv2.flip(fotograma, 1)
            fotograma_rgb = cv2.cvtColor(fotograma, cv2.COLOR_BGR2RGB)
            resultado = rastreador.procesar(fotograma_rgb)

            punto_pellizco = None
            esta_pellizcando = False

            if resultado.multi_hand_landmarks:
                puntos_mano = resultado.multi_hand_landmarks[0]
                rastreador.dibujar_puntos(fotograma, puntos_mano)
                distancia, punto_medio, tamano_palma = rastreador.obtener_estado_pellizco(
                    puntos_mano, fotograma.shape
                )
                esta_pellizcando = distancia < configuracion.RATIO_PELLIZCO * tamano_palma
                punto_pellizco = punto_medio
                color_punto = COLOR_PUNTO_PELLIZCO if esta_pellizcando else COLOR_PUNTO_SUELTO
                cv2.circle(fotograma, punto_medio, 8, color_punto, -1)

            if tiempo_victoria is None:
                if esta_pellizcando and not estaba_pellizcando and punto_pellizco is not None:
                    pieza_sostenida = rompecabezas.encontrar_pieza_en(punto_pellizco)
                elif esta_pellizcando and pieza_sostenida is not None and punto_pellizco is not None:
                    rompecabezas.mover_pieza(pieza_sostenida, punto_pellizco)
                elif not esta_pellizcando and pieza_sostenida is not None:
                    rompecabezas.intentar_encajar(pieza_sostenida)
                    pieza_sostenida = None

                estaba_pellizcando = esta_pellizcando
                rompecabezas.dibujar(fotograma)

                transcurrido = time.time() - tiempo_inicio
                cv2.putText(fotograma, f"Tiempo: {transcurrido:0.1f}s", (20, 40),
                            FUENTE, 0.7, COLOR_TEXTO, 2)

                if rompecabezas.esta_completo():
                    tiempo_victoria = transcurrido
            else:
                rompecabezas.dibujar(fotograma)
                cv2.putText(fotograma, f"Completado en {tiempo_victoria:0.1f}s!",
                            (20, 40), FUENTE, 0.8, COLOR_TEXTO, 2)
                cv2.putText(fotograma, "R: jugar de nuevo   |   ESC: salir",
                            (20, 75), FUENTE, 0.7, COLOR_TEXTO, 2)

            cv2.imshow(configuracion.NOMBRE_VENTANA, fotograma)
            tecla = cv2.waitKey(1) & 0xFF
            if tecla == 27:  # ESC
                break
            if tecla == ord("r") and tiempo_victoria is not None:
                rompecabezas.mezclar()
                pieza_sostenida = None
                estaba_pellizcando = False
                tiempo_inicio = time.time()
                tiempo_victoria = None
    finally:
        rastreador.cerrar()


def principal():
    argumentos = analizar_argumentos()

    captura = cv2.VideoCapture(argumentos.camara)
    captura.set(cv2.CAP_PROP_FRAME_WIDTH, configuracion.ANCHO_FOTOGRAMA)
    captura.set(cv2.CAP_PROP_FRAME_HEIGHT, configuracion.ALTO_FOTOGRAMA)

    if not captura.isOpened():
        print(f"No se pudo abrir la cámara (índice {argumentos.camara}).")
        return

    cv2.namedWindow(configuracion.NOMBRE_VENTANA)

    try:
        ejecutar_juego(captura, argumentos.filas, argumentos.columnas)
    finally:
        captura.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    principal()
