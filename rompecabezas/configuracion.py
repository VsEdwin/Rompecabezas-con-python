"""Parámetros de configuración del juego."""

INDICE_CAMARA = 0
ANCHO_FOTOGRAMA = 1280
ALTO_FOTOGRAMA = 720

NOMBRE_VENTANA = "Rompecabezas con Manos"

FILAS = 3
COLUMNAS = 3
TAMANO_PIEZA = 130       # tamaño en píxeles de cada pieza (cuadrada), valor máximo deseado
ORIGEN_TABLERO = (20, 90)  # esquina superior izquierda donde va el tablero

# Un pellizco (pulgar + índice juntos) se detecta cuando la distancia entre
# ambas puntas es menor a RATIO_PELLIZCO * tamaño_de_la_palma. Se usa el
# tamaño de la palma como referencia para que la detección funcione sin
# importar qué tan cerca o lejos esté la mano de la cámara.
RATIO_PELLIZCO = 0.45

UMBRAL_ENCAJE = 28       # px: qué tan cerca debe soltarse una pieza de su lugar correcto
