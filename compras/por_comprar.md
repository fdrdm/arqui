# Por comprar

## Viga del estar: perfil IPN 220

- **Qué**: perfil doble T IPN 220 (220 × 98 × 8,1 mm), barra de 12,00 m.
- **Dónde**: Hierros Torrent — https://www.hierrostorrent.com.ar/productos/perfil-hierro-ipn-220-mm-x-98-mm-x-8-1-mm-12-00-metros-tv5la/
- **Precio publicado**: $ 1.184.123 la barra de 12 m (visto el 6/12/2026, 2 en stock; código «IPN 220 x 12.00»).
- **Para qué**: sostiene los tirantes del techo en el sector público, sobre la línea de la puerta de entrada (a 1,80 m del eje del muro del frente), del muro oeste al muro de la entrada.
- **Largo que se usa**: 7,35 m. Sobran 4,65 m de la barra.
- **Peso**: 31,1 kg/m, unos 230 kg el tramo.
- **Pendiente antes de comprar**: que quien firme la estructura confirme la sección y el apoyo de cada punta (placa y 2 bulones sobre la columna; 1,3 t por apoyo). Según el análisis del 7/12/2026 verifica (flecha 20 mm contra 24 admitidos), pero **solo si cada tirante va fijado al ala de arriba**: suelto no alcanza.

## Estructura de hormigón (cómputo de las láminas E1 a E5, 13/12/2026)

Lo que falta comprar descontando lo que ya hay (55 bolsas de cemento, 6 t de arena, 6 t de piedra, 12 barras de Ø10, 70 de Ø8, 15 de Ø6 y 30 de Ø4,2). Sale de `python3 herramientas/estructura.py`; si cambia la estructura, cambia esta lista.

| Material | Falta |
|---|---|
| Cemento, bolsas de 25 kg | 83 |
| Hierro Ø10, barras de 12 m | 55 |
| Hierro Ø6, barras de 12 m | 103 |
| Piedra | 3,8 t |
| Arena | 0,8 t |
| Telgopor de 5 cm (bajo las vigas de fundación) | 11 planchas de 1 × 1 m (9,2 m²) |
| Polietileno de 200 micrones (doble manga de los 26 pilotines, de 0,00 a −2,00) | unos 100 m² |
| Planchuela de 3 × 25 mm (una por atadura del techo, 47) | unos 8 m |

- El hormigón está computado hecho en obra (14 bolsas por m³, 9,9 m³ en total). El reglamento pide **H-20 como mínimo**; si se compra elaborado, la cuenta de cemento, arena y piedra cambia.
- El Ø8 alcanza con lo que hay (quedan unas 49 barras después de vigas y columnas).

## Madera del techo (lámina E7)

Eucalipto grandis clase 2 o mejor, **seca**. Pino común de segunda no sirve.

| Pieza | Sección | Cantidad | Largo |
|---|---|---|---|
| Tirantes | 2×6" | 20 | 7,81 m, de una pieza |
| Colas de alero | 2×6" | 8 | 0,84 m (4) y 1,20 m (4) |
| Canes | 2×6" | 12 | 0,64 m |
| Vigas de entrada y patio | 2×6" | 4 | 2,75 m |
| Testeros | 2×6" | 2 | 13,85 m (en tramos) |
| Clavaderas, de canto | 2×3" | 11 | 14,00 m (en tramos) |

## Pendiente de decidir antes de comprar

- **Ladrillo de los muros**: el reglamento de mampostería no admite el ladrillo hueco común como muro resistente. Si quien firme pide **bloque cerámico portante de 12**, cambia la compra de ladrillos (ver `estructura/analisis_estructural.pdf`, sección 6).
