"""Lógica del rompecabezas: piezas, mezclado, arrastre, encaje y dibujo."""

import math
import random
from dataclasses import dataclass
from typing import List, Optional, Tuple

import cv2

from . import configuracion
from .utilidades_imagen import preparar_imagen_tablero

COLOR_BORDE_LIBRE = (255, 255, 255)
COLOR_BORDE_COLOCADA = (0, 200, 0)
COLOR_ESPACIO_VACIO = (110, 110, 110)


@dataclass(eq=False)
class Pieza:
    """Una pieza del rompecabezas.

    `eq=False` evita que Python compare piezas por el contenido de sus
    campos (incluida la imagen): dos piezas nunca deben considerarse
    iguales solo porque su posición o contenido coincida.
    """

    fila: int
    columna: int
    imagen: "cv2.Mat"
    posicion_correcta: Tuple[int, int]  # esquina superior izquierda correcta
    posicion: List[int]                 # esquina superior izquierda actual
    ancho: int
    alto: int
    colocada: bool = False


class Rompecabezas:
    """Genera las piezas de una foto y gestiona el estado del juego:
    mezclado, arrastre con la mano y detección de victoria."""

    def __init__(self, imagen, filas: int, columnas: int, tamano_pieza: int,
                 tamano_fotograma: Tuple[int, int], origen_tablero: Tuple[int, int]):
        self.filas = filas
        self.columnas = columnas
        self.ancho_pieza = tamano_pieza
        self.alto_pieza = tamano_pieza
        self.ancho_fotograma, self.alto_fotograma = tamano_fotograma
        self.origen_tablero = origen_tablero
        self.piezas: List[Pieza] = self._construir_piezas(imagen)
        # Los rectángulos de los espacios del tablero no cambian entre
        # fotogramas, así que se calculan una sola vez.
        self._espacios_tablero = self._calcular_espacios_tablero()
        self.mezclar()

    @property
    def tamano_tablero(self) -> Tuple[int, int]:
        return self.columnas * self.ancho_pieza, self.filas * self.alto_pieza

    def _calcular_espacios_tablero(self):
        espacios = []
        for fila in range(self.filas):
            for columna in range(self.columnas):
                x = self.origen_tablero[0] + columna * self.ancho_pieza
                y = self.origen_tablero[1] + fila * self.alto_pieza
                espacios.append((x, y, x + self.ancho_pieza, y + self.alto_pieza))
        return espacios

    def _construir_piezas(self, imagen) -> List[Pieza]:
        ancho_tablero, alto_tablero = self.tamano_tablero
        imagen_tablero = preparar_imagen_tablero(imagen, ancho_tablero, alto_tablero)

        piezas = []
        for fila in range(self.filas):
            for columna in range(self.columnas):
                y0, y1 = fila * self.alto_pieza, (fila + 1) * self.alto_pieza
                x0, x1 = columna * self.ancho_pieza, (columna + 1) * self.ancho_pieza
                imagen_pieza = imagen_tablero[y0:y1, x0:x1].copy()
                posicion_correcta = (self.origen_tablero[0] + x0, self.origen_tablero[1] + y0)
                piezas.append(Pieza(
                    fila=fila, columna=columna, imagen=imagen_pieza,
                    posicion_correcta=posicion_correcta, posicion=list(posicion_correcta),
                    ancho=self.ancho_pieza, alto=self.alto_pieza,
                ))
        return piezas

    def mezclar(self):
        """Coloca todas las piezas en posiciones aleatorias del fotograma."""
        margen = 5
        x_maximo = max(self.ancho_fotograma - self.ancho_pieza - margen, margen)
        y_maximo = max(self.alto_fotograma - self.alto_pieza - margen, margen)
        for pieza in self.piezas:
            pieza.colocada = False
            pieza.posicion = [random.randint(margen, x_maximo), random.randint(margen, y_maximo)]
        random.shuffle(self.piezas)

    def encontrar_pieza_en(self, punto: Tuple[int, int]) -> Optional[Pieza]:
        """Devuelve la pieza dibujada más arriba que contiene `punto`
        (típicamente el punto de pellizco de la mano), o None si no hay
        ninguna. La pieza encontrada pasa al final de la lista para
        dibujarse por encima de las demás mientras se arrastra."""
        px, py = punto
        for indice in range(len(self.piezas) - 1, -1, -1):
            pieza = self.piezas[indice]
            x, y = pieza.posicion
            if x <= px <= x + pieza.ancho and y <= py <= y + pieza.alto:
                self.piezas.pop(indice)
                self.piezas.append(pieza)
                return pieza
        return None

    def mover_pieza(self, pieza: Pieza, punto_central: Tuple[int, int]):
        """Mueve `pieza` para que su centro quede en `punto_central`,
        sin salirse de los límites del fotograma."""
        x = punto_central[0] - pieza.ancho // 2
        y = punto_central[1] - pieza.alto // 2
        x = max(0, min(x, self.ancho_fotograma - pieza.ancho))
        y = max(0, min(y, self.alto_fotograma - pieza.alto))
        pieza.posicion = [x, y]

    def intentar_encajar(self, pieza: Pieza):
        """Si `pieza` se soltó cerca de su lugar correcto, la ajusta
        exactamente a esa posición y la marca como colocada."""
        distancia = math.hypot(
            pieza.posicion[0] - pieza.posicion_correcta[0],
            pieza.posicion[1] - pieza.posicion_correcta[1],
        )
        pieza.colocada = distancia <= configuracion.UMBRAL_ENCAJE
        if pieza.colocada:
            pieza.posicion = list(pieza.posicion_correcta)

    def esta_completo(self) -> bool:
        return all(pieza.colocada for pieza in self.piezas)

    def _dibujar_espacios(self, fotograma):
        for x0, y0, x1, y1 in self._espacios_tablero:
            cv2.rectangle(fotograma, (x0, y0), (x1, y1), COLOR_ESPACIO_VACIO, 1)

    def _dibujar_pieza(self, fotograma, pieza: Pieza):
        x, y = pieza.posicion
        fotograma[y:y + pieza.alto, x:x + pieza.ancho] = pieza.imagen
        color = COLOR_BORDE_COLOCADA if pieza.colocada else COLOR_BORDE_LIBRE
        cv2.rectangle(fotograma, (x, y), (x + pieza.ancho, y + pieza.alto), color, 2)

    def dibujar(self, fotograma):
        """Dibuja los espacios del tablero y todas las piezas sobre
        `fotograma` (se modifica in-place)."""
        self._dibujar_espacios(fotograma)
        for pieza in self.piezas:
            self._dibujar_pieza(fotograma, pieza)
