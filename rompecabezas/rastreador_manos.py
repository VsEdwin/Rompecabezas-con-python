"""Envoltorio sobre MediaPipe Hands para detectar la mano y el gesto de
'pellizco' (pulgar + índice) que se usa para agarrar y soltar piezas.

Nota de compatibilidad: se requiere `mediapipe==0.10.14` (ver
requirements.txt). Desde la versión 1.0 MediaPipe eliminó la API
`mp.solutions` que se usa aquí, en favor de una API nueva ("Tasks") que
exige descargar modelos por separado.
"""

import math

import mediapipe as mp

PUNTA_PULGAR = 4
PUNTA_INDICE = 8
MUNECA = 0
BASE_DEDO_MEDIO = 9


class RastreadorManos:
    """Detecta una mano por cámara y expone su gesto de pellizco."""

    def __init__(self, max_manos: int = 1, confianza_deteccion: float = 0.7,
                 confianza_seguimiento: float = 0.7):
        self._mp_manos = mp.solutions.hands
        self._mp_dibujo = mp.solutions.drawing_utils
        self.manos = self._mp_manos.Hands(
            max_num_hands=max_manos,
            min_detection_confidence=confianza_deteccion,
            min_tracking_confidence=confianza_seguimiento,
        )

    def procesar(self, fotograma_rgb):
        """Ejecuta la detección de manos sobre un fotograma en formato RGB
        y devuelve el resultado crudo de MediaPipe."""
        return self.manos.process(fotograma_rgb)

    def dibujar_puntos(self, fotograma, puntos_mano):
        """Dibuja el esqueleto de la mano detectada sobre `fotograma`."""
        self._mp_dibujo.draw_landmarks(
            fotograma, puntos_mano, self._mp_manos.HAND_CONNECTIONS
        )

    @staticmethod
    def _a_pixeles(punto, forma_fotograma):
        alto, ancho = forma_fotograma[:2]
        return int(punto.x * ancho), int(punto.y * alto)

    def obtener_estado_pellizco(self, puntos_mano, forma_fotograma):
        """Calcula la distancia entre pulgar e índice y el tamaño de la
        palma, para detectar el gesto de pellizco de forma independiente
        a qué tan cerca esté la mano de la cámara.

        Returns:
            Tupla (distancia_pellizco, punto_medio, tamano_palma).
        """
        px_pulgar = self._a_pixeles(puntos_mano.landmark[PUNTA_PULGAR], forma_fotograma)
        px_indice = self._a_pixeles(puntos_mano.landmark[PUNTA_INDICE], forma_fotograma)
        px_muneca = self._a_pixeles(puntos_mano.landmark[MUNECA], forma_fotograma)
        px_base_medio = self._a_pixeles(puntos_mano.landmark[BASE_DEDO_MEDIO], forma_fotograma)

        distancia_pellizco = math.hypot(px_pulgar[0] - px_indice[0], px_pulgar[1] - px_indice[1])
        tamano_palma = math.hypot(px_muneca[0] - px_base_medio[0], px_muneca[1] - px_base_medio[1])
        punto_medio = ((px_pulgar[0] + px_indice[0]) // 2, (px_pulgar[1] + px_indice[1]) // 2)

        return distancia_pellizco, punto_medio, max(tamano_palma, 1.0)

    def cerrar(self):
        """Libera los recursos internos de MediaPipe."""
        self.manos.close()
