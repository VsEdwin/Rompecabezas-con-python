"""Funciones de procesamiento de imagen usadas para preparar la foto
capturada antes de cortarla en piezas."""

import cv2


def recortar_centrado_a_aspecto(imagen, ancho_objetivo: int, alto_objetivo: int):
    """Recorta `imagen` centrada para que tenga la relación de aspecto
    ancho_objetivo:alto_objetivo, sin deformarla.

    Args:
        imagen: imagen de OpenCV (array BGR).
        ancho_objetivo: ancho deseado, en píxeles.
        alto_objetivo: alto deseado, en píxeles.

    Returns:
        La región central de `imagen` con la relación de aspecto pedida.
    """
    alto, ancho = imagen.shape[:2]
    relacion_objetivo = ancho_objetivo / alto_objetivo
    relacion_actual = ancho / alto

    if relacion_actual > relacion_objetivo:
        nuevo_ancho = int(alto * relacion_objetivo)
        x0 = (ancho - nuevo_ancho) // 2
        recorte = imagen[:, x0:x0 + nuevo_ancho]
    else:
        nuevo_alto = int(ancho / relacion_objetivo)
        y0 = (alto - nuevo_alto) // 2
        recorte = imagen[y0:y0 + nuevo_alto, :]

    return recorte


def preparar_imagen_tablero(imagen, ancho_tablero: int, alto_tablero: int):
    """Recorta y redimensiona `imagen` para que encaje exactamente en un
    tablero de ancho_tablero x alto_tablero píxeles."""
    recorte = recortar_centrado_a_aspecto(imagen, ancho_tablero, alto_tablero)
    return cv2.resize(recorte, (ancho_tablero, alto_tablero), interpolation=cv2.INTER_AREA)
