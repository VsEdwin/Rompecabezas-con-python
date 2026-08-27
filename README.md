# Rompecabezas con Manos

Toma una foto con tu cámara, se corta automáticamente en piezas, y las
armas usando el gesto de "pellizco" (pulgar + índice) frente a la
cámara — sin tocar el teclado ni el mouse.

## Descripción

El proyecto combina visión por computadora (OpenCV) y seguimiento de
manos (MediaPipe) para convertir cualquier foto tomada en el momento en
un rompecabezas jugable con gestos:

1. La cámara muestra una vista en vivo hasta que presionas **ESPACIO**.
2. La foto se recorta y se corta en una cuadrícula de piezas.
3. Las piezas se esparcen aleatoriamente por la pantalla.
4. Cierras el pulgar y el índice sobre una pieza para agarrarla, la
   mueves con la mano, y separas los dedos para soltarla. Si queda
   cerca de su lugar correcto, encaja sola.
5. Al colocar todas las piezas, el juego muestra el tiempo total.

## Requisitos

- Python 3.9 – 3.12
- Una cámara web
- Sistema con entorno gráfico (para las ventanas de OpenCV)

## Instalación

```bash
python3 -m venv .venv
source .venv/bin/activate      # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

> **Nota sobre `mediapipe`:** `requirements.txt` fija la versión
> `0.10.14`. Desde la versión 1.0, MediaPipe eliminó la API
> `mp.solutions.hands` que usa este proyecto, reemplazándola por una
> API nueva ("Tasks") que requiere descargar modelos aparte. Si
> actualizas la dependencia, el juego dejará de funcionar hasta migrar
> el módulo `rastreador_manos.py` a esa API nueva.

## Uso

```bash
python -m rompecabezas.principal
```

Opciones de línea de comandos:

```bash
python -m rompecabezas.principal --filas 4 --columnas 4   # más difícil
python -m rompecabezas.principal --camara 1                # otra cámara
```

## Controles

| Tecla / gesto | Acción |
|---|---|
| **ESPACIO** | Tomar la foto (en la pantalla de captura) |
| **Pellizco** (juntar pulgar e índice sobre una pieza) | Agarrar la pieza; al separar los dedos, se suelta |
| **R** | Mezclar de nuevo y jugar otra ronda (al ganar) |
| **ESC** | Salir |

## Estructura del proyecto

```
Proyecto Python/
├── requirements.txt
├── README.md
└── rompecabezas/
    ├── __init__.py
    ├── configuracion.py        # constantes ajustables del juego
    ├── utilidades_imagen.py    # recorte/ajuste de la foto al tablero
    ├── rastreador_manos.py     # detección de mano y gesto de pellizco
    ├── logica_rompecabezas.py  # piezas, mezclado, arrastre, victoria
    └── principal.py            # punto de entrada y bucle del juego
```

### `configuracion.py`

Todos los parámetros ajustables en un solo lugar: resolución pedida a
la cámara, tamaño de pieza, cantidad de filas/columnas por defecto,
sensibilidad del gesto de pellizco (`RATIO_PELLIZCO`) y qué tan cerca
debe soltarse una pieza de su lugar para encajar (`UMBRAL_ENCAJE`).

### `utilidades_imagen.py`

Funciones puras de procesamiento de imagen con OpenCV:
`recortar_centrado_a_aspecto` recorta la foto capturada a la relación
de aspecto del tablero (sin deformarla), y `preparar_imagen_tablero`
además la redimensiona al tamaño exacto en píxeles del tablero.

### `rastreador_manos.py`

Envuelve `mediapipe.solutions.hands` en la clase `RastreadorManos`.
Expone `procesar()` para detectar la mano en un fotograma, y
`obtener_estado_pellizco()`, que calcula la distancia entre la punta
del pulgar y del índice **normalizada por el tamaño de la palma**
(distancia muñeca–base del dedo medio), para que el gesto se detecte
de forma consistente sin importar qué tan lejos esté la mano de la
cámara.

### `logica_rompecabezas.py`

Contiene:

- `Pieza`: una pieza individual (posición correcta, posición actual,
  imagen recortada, si ya está colocada).
- `Rompecabezas`: corta la foto en piezas, las mezcla
  (`mezclar`), localiza la pieza bajo un punto (`encontrar_pieza_en`),
  las mueve mientras se arrastran (`mover_pieza`), decide si al
  soltarlas quedaron en su lugar (`intentar_encajar`), detecta la
  victoria (`esta_completo`) y las dibuja (`dibujar`).

### `principal.py`

Orquesta todo: abre la cámara, captura la foto, arma el
`Rompecabezas` ajustando el tamaño de pieza a la **resolución real**
entregada por la cámara (que puede no coincidir con lo pedido en
`configuracion.py`), y corre el bucle principal: lee cada fotograma,
detecta el pellizco, agarra/mueve/suelta piezas, y dibuja la interfaz
(tiempo, mensajes de victoria).

## Personalización

Todo se ajusta desde `rompecabezas/configuracion.py`:

- `TAMANO_PIEZA`: tamaño máximo de pieza en píxeles (se reduce
  automáticamente si la cámara entrega una resolución pequeña).
- `RATIO_PELLIZCO`: baja este valor si el juego detecta pellizcos sin
  que juntes los dedos del todo; súbelo si te cuesta que los detecte.
- `UMBRAL_ENCAJE`: qué tan preciso debes ser al soltar una pieza cerca
  de su lugar para que encaje.
- `FILAS` / `COLUMNAS`: dificultad por defecto (también configurable
  con `--filas`/`--columnas`).

## Solución de problemas

**El juego se cierra o falla justo al presionar ESPACIO.**
Puede pasar si la cámara ignora la resolución pedida en
`configuracion.py`. Esto ya está resuelto: `principal.py` recalcula el
tamaño del tablero según la resolución real de la foto capturada, no
según la de `configuracion.py`.

**No detecta mi mano o el pellizco es muy sensible/insensible.**
Asegúrate de tener buena iluminación y la mano completa dentro del
encuadre. Ajusta `RATIO_PELLIZCO` en `configuracion.py` (valores
típicos entre 0.3 y 0.6).

**Error al instalar o importar `mediapipe`.**
Verifica que quedó instalada la versión fijada en `requirements.txt`
(`pip show mediapipe` debe decir `0.10.14`). Versiones `1.0` o
superiores no incluyen la API que usa este proyecto.

**No se pudo abrir la cámara.**
Prueba con otro índice: `python -m rompecabezas.principal --camara 1`.
