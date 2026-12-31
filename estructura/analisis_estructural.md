# Análisis estructural de Casa Campito

*31 de diciembre de 2026. Verificación de la estructura **tal como está dibujada hoy** en las láminas E1 a E8. Los planos, el cómputo, el modelo 3D y este cálculo leen las medidas del mismo archivo (`herramientas/geometria.py`), así que no pueden contar cosas distintas. Reglamentos: CIRSOC 101 (cargas), 102 (viento), 201 (hormigón), 301 (acero), 501-E (mampostería) y 601 (madera), ediciones 2005, comparadas con las de 2024-2025 en la sección 9.*

## 1. Respuesta corta

**Con los datos que hay, todo lo que se calculó verifica.** La casa, con el techo cargado al máximo que pide el reglamento, pesa **43,2 t** (54,2 t con los pilotines). El pilotín más cargado recibe **4,8 t**. Si el suelo firme de este lote es como el típico de la zona, un pilotín de 25 cm a −3,50 m admite unas **7,2 t**: trabaja al 67 %.

**Tres cosas no se pueden asegurar desde acá**, y no son detalles:

1. **El suelo del lote.** El único dato es un estudio de otro terreno, a cinco cuadras, que conozco por un resumen. Si el firme resultara blando, el mismo pilotín admitiría 3,6 t y no alcanzaría. Por eso lo primero en obra son **tres pozos de prueba hasta −4,00 m** (sección 3.3), y lo ideal es un estudio de suelos propio.
2. **El ladrillo de los muros.** La casa necesita los muros para el viento: las columnas de 15 × 15 solas no alcanzan. **Esto choca con lo que se había decidido, que la estructura de hormigón se sostuviera sola sin contar los muros: para el peso lo hace; para el viento, no.** Y el reglamento de mampostería no reconoce el **ladrillo hueco común** como muro resistente. Hay que decidir, con quien firme, si los muros que trabajan van de **bloque cerámico portante** (sección 6).
3. **La firma.** Esto es un cálculo de verificación hecho por un programa y revisado por otro cálculo independiente. No reemplaza al profesional matriculado que se hace responsable.

**¿Se puede hundir?** Si los pilotines llegan al firme y el firme es el de la zona, no: la carga queda muy por debajo de lo que el suelo aguanta. **El riesgo real de este terreno es la arcilla de arriba**, que se hincha y se contrae con la humedad. Se resuelve con reglas de obra que ya están en los planos: pilotines hasta el firme y con manga, telgopor bajo las vigas, pilotines armados en todo el largo y el agua lejos de la casa.

## 2. Qué se cambió en los planos

Todo esto ya está dibujado (E1 a E8), computado y en el modelo 3D.

| Pieza | Cómo quedó | Por qué |
|---|---|---|
| Pilotines (E1) | **26**, Ø25, en filas, nunca a menos de 1,50 m uno de otro. Hasta **−3,50 m**: 1,50 m dentro del firme. **Doble manga de polietileno** de 0,00 a −2,00. 4 Ø8 en todo el largo | A −1,50 quedaban dentro de la arcilla que se mueve. El de (11,10; 2,40) es nuevo: la viga entre baño y dormitorio recorría 3 m sin apoyo |
| Vigas de fundación (E2) | 15 × 30 sobre 5 cm de telgopor, bajo todos los muros. Abajo 2 Ø10, arriba 3 Ø8, estribos Ø6 c/12. **Frente y fondo de corrido** (también por la entrada y el patio) y la viga entre baño y dormitorio cruza el pasillo. Los tabiques interiores, de ladrillo del 8, van sobre el contrapiso: **sin vigas cortas ni voladizos** | Si la arcilla se hincha aplasta el telgopor y no levanta la viga. Los cambios del 13 de diciembre son marcas del usuario (sección 4.2) |
| Columnas (E3) | 14 de 15 × 15, 4 Ø8, estribos c/12 | Sin columna sobre los pilotines de y = 3,75 (usuario, 30/12) |
| Encadenado (E4) | Sigue los muros, no las vigas. 15 × 20, abajo 2 Ø10 (3 en frente y fondo), arriba 3 Ø8. **Fondo del estar de 15 × 30** con 3 Ø10 arriba y abajo. Estribos c/15 y c/8 junto a las columnas | Para que se sostenga aun sin contar los muros |
| Techo (E7, nueva) | Tirantes 2×6" cada 60 cm, IPN 220 en el estar, **vigas de madera** (dos 2×6" juntos) en la entrada y el patio, apoyadas 25 cm en cada muro. Una atadura de Ø6 por tirante y apoyo | Sin esas vigas los tirantes de la entrada y el patio volaban 2,67 y 3,93 m |
| Notas de obra (E8, nueva) | Protocolo de pozos, hormigón, recubrimientos, armado y lo que queda por decidir | Para el que perfora y el albañil |

**Decisiones que tomé yo, porque no hubo respuesta y había que seguir** (todas se cambian con una constante en `geometria.py` y se rehace todo):

- Vigas de entrada y patio **de madera, por debajo** de los tirantes (las otras opciones eran madera a ras u hormigón).
- Tirantes del estar de **2×6"** (pasan en resistencia; la flecha final pasa lo recomendado, sección 5.1).
- Pilotines con **4 Ø10 y manga** de polietileno.
- Profundidad **−3,50 m** en vez de −3,00 (sección 3.2) (sección 3.2): sale de las verificaciones de hoy.

### Cuadro de verificación

Cada fila compara lo que la pieza tiene que aguantar (mayorado como pide el reglamento) con lo que resiste. Uso = exigencia ÷ resistencia. Madera: eucalipto grandis clase 2. 1 kN son unos 100 kg; 1 kNm, unos 100 kg·m.

| Pieza | Exigencia | Resistencia | Uso | Veredicto |
|---|---|---|---|---|
| Pilotín más cargado (9,60; 1,80), firme típico (su = 150 kPa) | 4,8 t | 7,2 t | 67 % | ✔ Verifica |
| Lo mismo si el firme es blando (su = 75 kPa) | 4,8 t | 3,6 t | 134 % | ? Falta dato: lo dicen los pozos de prueba (3.3) |
| Tirón de la arcilla sobre el hierro del pilotín, mayorado, caso medio | 75 kN | 76 kN | 99 % | ⚠ Justo |
| Lo mismo, caso alto (sin manga) | 151 kN | 76 kN | 198 % | ✘ No verifica: sin manga no alcanza; por eso la manga (3.4) |
| Vigas de fundación, flexión (la peor) | 5,4 kNm | 8,7 kNm | 62 % | ✔ Verifica |
| Vigas de fundación, corte | 15,5 kN | 38,8 kN | 40 % | ✔ Verifica |
| Columna más cargada, compresión | 44 kN | 192 kN | 23 % | ✔ Verifica |
| Columnas sueltas frente al viento, sin muros | 7,6 a 15,3 kNm | 4,1 kNm | 184 % | ✘ No verifica: el viento lo llevan los muros (6) |
| Encadenado, contando los muros | 1,6 kNm | 8,7 kNm | 19 % | ✔ Verifica |
| Encadenado sin contar los muros | 8,0 kNm | 8,7 kNm | 92 % | ⚠ Justo |
| Encadenado, corte (tramo de 15 × 30) | 17,2 kN | 59,5 kN | 29 % | ✔ Verifica |
| Muro más cargado (machón de 60 cm del fondo del estar) | 0,18 N/mm² | según el ladrillo |  | ? Falta dato: tipo de ladrillo (6) |
| IPN 220, con los tirantes fijados al ala | 32,8 kNm | 68,5 kNm | 48 % | ✔ Verifica |
| IPN 220, sin fijar los tirantes | 32,8 kNm | 28,4 kNm | 115 % | ✘ No verifica: por eso cada tirante va fijado al ala (5.3) |
| IPN 220, flecha con todo el techo cargado | 20 mm | 24 mm | 83 % | ✔ Verifica |
| Tirantes del estar (3,90 m), resistencia | 7,6 N/mm² | 10,3 N/mm² | 74 % | ✔ Verifica |
| Tirantes del estar, flecha por sobrecarga | 10,1 mm | 10,8 mm | 93 % | ⚠ Justo |
| Tirantes del estar, flecha final con los años | 16,3 mm | 13,0 mm | 126 % | ⚠ Justo: es estética, no de seguridad (5.1) |
| Tirantes de entrada y patio | 3,1 N/mm² | 10,3 N/mm² | 30 % | ✔ Verifica |
| Tirantes de dormitorio y baño | 3,4 N/mm² | 10,3 N/mm² | 33 % | ✔ Verifica |
| Vigas de madera de entrada y patio (dos 2×6") | 6,8 N/mm² | 9,4 N/mm² | 72 % | ✔ Verifica |
| Punta del alero del fondo con una persona parada | 7,4 N/mm² | 9,4 N/mm² | 79 % | ✔ Verifica |
| Atadura de cada tirante contra el viento (un Ø6) | 5,2 kN | 10,7 kN | 48 % | ✔ Verifica |
| Que el viento levante la casa entera | 159 kN | 287 kN | 55 % | ✔ Verifica |

## 3. Fundaciones

### 3.1 El suelo

No hay estudio de suelos de este lote. Hay un resumen, hecho por otra IA y guardado en `pancho/conversacion_proyecto_campo.html`, del **Estudio de Suelos N.º 11258 (Arana, La Plata), Ing. Leoni y Asociados**, de un terreno a cinco cuadras:

- Hasta **−2,00 m**: limo arcilloso de alta plasticidad (MH), **activo**: se hincha y se contrae con la humedad.
- Desde **−2,00 m**: suelo firme, limo duro con nódulos calcáreos (tosca). Sin napa hasta −6,00 m.
- Un pilotín de 30 cm admitiría 10 t a −2,50 m y 13 t a −3,00 m.
- El suelo cambia de un sondeo a otro: en uno el firme aparecía desde arriba y en otro recién a −2,00 m.

Ese resumen **no trae** los golpes de los ensayos (SPT), la resistencia del firme ni cómo se sacaron las 10 y 13 t. "Pilotín con 4 Ø10 o 4 Ø12" era criterio de la otra IA, no del estudio.

### 3.2 Cuánto aguanta un pilotín

En la versión anterior de este informe reduje las 13 t del estudio por el área de la punta. Esa cuenta queda del lado seguro, pero **no verifica nada**: depende de un número que no sé cómo se obtuvo. Ahora la capacidad se calcula con la fórmula de mecánica de suelos para arcillas firmes: punta 9·su·área con factor de seguridad 3, más el roce del fuste 0,55·su solo dentro del firme, con factor 2. El valor que manda es **su**, la resistencia al corte del firme, que no conozco. Por eso, tres casos:

| Firme | su | Admite a −3,00 m | Admite a −3,50 m | Uso del pilotín más cargado a −3,50 |
|---|---|---|---|---|
| Blando para la zona | 75 kPa | 2,8 t | 3,6 t | 134 % |
| **Típico de la zona** (Pampeano firme) | **150 kPa** | 5,6 t | **7,2 t** | **67 %** |
| Duro | 300 kPa | 11,1 t | 14,4 t | 34 % |

Con la punta a −3,00 m y el firme típico, el pilotín más cargado quedaba al 87 %: demasiado justo para algo que no se puede ver. A −3,50 m, con 1,50 m dentro del firme, queda al 67 % y además ancla mejor contra el tirón de la arcilla (3.4). Cuesta 0,64 m³ más de hormigón. Agrandar el diámetro a 30 cm daba lo mismo con casi el triple de hormigón.

Para que verifique hace falta un firme con su de 120 a 140 kPa o más. La manera barata de saberlo son los pozos de prueba; la segura, un estudio de suelos con dos sondeos de 6 m (CIRSOC 401) o el PDF original del estudio N.º 11258.

### 3.3 Protocolo de los pozos (está en E1 y E8)

1. **Antes que nada, tres pozos de prueba hasta −4,00 m**: dos esquinas y el centro. Cada 50 cm, anotar color, dureza y humedad, y a qué profundidad aparece la tosca.
2. El firme sirve si **el pulgar no lo hunde** y solo se raya con la uña.
3. Cada pilotín entra 1,50 m en el firme y nunca termina más arriba de −3,50. Si el firme aparece más abajo de −2,00, el pozo se alarga lo mismo.
4. **Parar y avisar** si a −2,50 no apareció el firme, si hay agua o barro en el pozo, si hay relleno, o si el firme cambia más de 50 cm entre pozos vecinos.
5. Pozo seco y fondo limpio; hormigonar el mismo día, de una vez. Anotar cuánto hormigón entra en cada uno (unos 172 litros).

### 3.4 La arcilla que se hincha

Los dos metros de arriba se mueven con la humedad. El pilotín los atraviesa y la arcilla, al hincharse, lo agarra del costado y tira hacia arriba: entre **47 y 94 kN** por pilotín con una adherencia de 30 a 60 kPa. Es una estimación: el estudio vecino no da ese número.

- **El hierro**: mayorado, el tirón es de 75 a 151 kN, y 4 Ø10 resisten 76 kN. Alcanza en el caso medio, no en el alto.
- **El anclaje**: lo que retiene al pilotín es el tramo en el firme (74 kN a −3,50), su peso (4,1 kN) y lo que tiene encima (desde 4,0 kN en el menos cargado): unos 82 kN. Alcanza para el caso medio y no para el alto.
- **Por eso la doble manga de polietileno** de 0,00 a −2,00: la arcilla resbala en vez de agarrar el fuste, y el tirón baja a una fracción. Con la manga, 4 Ø10 y 1,50 m en el firme alcanzan. **Sin manga habría que pasar a 4 Ø12** (171 kN) y aun así el anclaje quedaría justo en el caso alto.
- **Las vigas**: con 5 cm de telgopor debajo, la arcilla aplasta el telgopor y no las empuja.
- **El agua lejos**: vereda perimetral, desagües a más de 2 m, cañerías sin pérdidas, ningún árbol grande cerca. La arcilla solo se mueve si cambia de humedad.

### 3.5 Carga de cada pilotín

*(El plano con la carga de cada pilotín está en la versión HTML y en el PDF; los valores son los del cuadro que sigue.)*

| Pilotín (x; y) | Con muros | Sin contar muros | Con peso propio | Uso a −3,50 (firme típico) |
|---|---|---|---|---|
| (9,60; 1,80) | 2,4 t | 4,4 t | **4,8 t** | 67 % |
| (7,20; 1,80) | 3,4 t | 3,7 t | **4,2 t** | 58 % |
| (3,60; 5,70) | 1,9 t | 3,5 t | **3,9 t** | 54 % |
| (0,00; 1,80) | 2,6 t | 3,2 t | **3,6 t** | 50 % |
| (12,60; 1,80) | 1,8 t | 2,7 t | **3,1 t** | 44 % |
| (9,60; 5,70) | 1,5 t | 2,4 t | **2,8 t** | 39 % |
| (3,60; 0,00) | 1,3 t | 2,2 t | **2,6 t** | 37 % |
| (7,20; 5,70) | 1,6 t | 2,2 t | **2,6 t** | 36 % |
| (9,60; 3,75) | 2,1 t | 1,1 t | **2,5 t** | 34 % |
| (0,00; 5,70) | 1,5 t | 2,1 t | **2,5 t** | 34 % |
| (12,60; 5,70) | 1,3 t | 2,0 t | **2,4 t** | 34 % |
| (12,60; 3,75) | 2,0 t | 1,3 t | **2,4 t** | 33 % |
| (11,10; 2,40) nuevo | 1,9 t | 0,8 t | **2,3 t** | 32 % |
| (1,80; 5,70) | 1,8 t | 0,7 t | **2,3 t** | 31 % |
| (5,40; 5,70) | 1,7 t | 0,6 t | **2,1 t** | 29 % |
| (7,20; 3,75) | 1,6 t | 0,9 t | **2,1 t** | 29 % |
| (0,00; 3,75) | 1,6 t | 1,0 t | **2,1 t** | 29 % |
| (11,10; 0,00) | 1,6 t | 1,0 t | **2,0 t** | 28 % |
| (7,20; 0,00) | 1,5 t | 1,5 t | **1,9 t** | 27 % |
| (5,40; 0,00) | 1,5 t | 0,8 t | **1,9 t** | 26 % |
| (11,10; 5,70) | 1,5 t | 0,5 t | **1,9 t** | 26 % |
| (1,80; 0,00) | 1,4 t | 0,7 t | **1,8 t** | 25 % |
| (9,60; 0,00) | 1,3 t | 1,3 t | **1,8 t** | 24 % |
| (0,00; 0,00) | 1,3 t | 1,3 t | **1,7 t** | 23 % |
| (12,60; 0,00) | 0,9 t | 1,0 t | **1,4 t** | 19 % |
| (3,60; 2,85) | 0,4 t | 0,4 t | **0,8 t** | 12 % |

"Con muros": el techo baja repartido por las paredes. "Sin contar muros": baja todo por las 14 columnas. La casa real va a estar entre las dos; se toma la mayor.

**Asientos.** El modelo supone que todos los pilotines bajan lo mismo. La revisión independiente calculó que una diferencia de 3,5 a 7 mm entre dos pilotines vecinos agotaría la viga de fundación. Con pilotines apoyados en el firme y cargados a la mitad de lo que admiten, los asientos son de milímetros; pero eso es exactamente lo que garantizan los pozos de prueba y lo que no se puede garantizar desde acá.

## 4. Vigas de fundación

### 4.1 Flexión y corte

Sección 15 × 30, hormigón de 15 MPa en el cálculo (en obra, H-20 o más), altura útil 24 cm (5 cm de recubrimiento abajo). Resisten 19,1 kNm con 2 Ø10 abajo y 8,7 kNm con 3 Ø8 arriba.

| Viga | Abajo: exigido / resiste | Arriba: exigido / resiste | Corte | Veredicto |
|---|---|---|---|---|
| y = 0,00 (x de 0,00 a 7,20) | 2,8 / 19,1 | 3,7 / 8,7 | 11,4 kN | ✔ Verifica (43 %) |
| y = 0,00 (x de 7,20 a 9,60) | 1,1 / 19,1 | 0,0 / 8,7 | 1,9 kN | ✔ Verifica (6 %) |
| y = 0,00 (x de 9,60 a 12,60) | 1,8 / 19,1 | 3,1 / 8,7 | 10,0 kN | ✔ Verifica (35 %) |
| y = 5,70 (x de 0,00 a 7,20) | 6,7 / 19,1 | 5,4 / 8,7 | 15,5 kN | ✔ Verifica (62 %) |
| y = 5,70 (x de 7,20 a 9,60) | 1,1 / 19,1 | 0,0 / 8,7 | 1,9 kN | ✔ Verifica (6 %) |
| y = 5,70 (x de 9,60 a 12,60) | 3,7 / 19,1 | 3,9 / 8,7 | 9,5 kN | ✔ Verifica (45 %) |
| x = 0,00 (y de 0,00 a 5,70) | 3,2 / 19,1 | 3,4 / 8,7 | 10,8 kN | ✔ Verifica (39 %) |
| x = 7,20 (y de 0,00 a 5,70) | 4,0 / 19,1 | 3,7 / 8,7 | 11,5 kN | ✔ Verifica (43 %) |
| x = 9,60 (y de 0,00 a 5,70) | 4,3 / 19,1 | 4,7 / 8,7 | 13,6 kN | ✔ Verifica (55 %) |
| x = 12,60 (y de 0,00 a 5,70) | 2,7 / 19,1 | 4,6 / 8,7 | 12,5 kN | ✔ Verifica (53 %) |
| y = 1,80 (x de 7,20 a 9,60) | 2,1 / 19,1 | 0,0 / 8,7 | 3,5 kN | ✔ Verifica (11 %) |
| y = 3,00 (x de 7,20 a 9,60) | 4,2 / 19,1 | 0,0 / 8,7 | 11,4 kN | ✔ Verifica (22 %) |
| y = 2,40 (x de 9,60 a 12,60) | 2,1 / 19,1 | 4,0 / 8,7 | 12,4 kN | ✔ Verifica (46 %) |
| VF central | 0,9 / 19,1 | 1,6 / 8,7 | 2,8 kN | ✔ Verifica (18 %) |

Momentos en kNm, envolvente de las dos hipótesis. El corte mayor es de 15,5 kN y los estribos Ø6 cada 12 cm resisten 38,8 kN.

### 4.2 Cambios del 13 de diciembre: tabiques sobre el contrapiso

Marcas del usuario en su capa del plano:

- **Las vigas del frente y del fondo siguen de corrido** por la entrada y el patio (x de 7,20 a 9,60). Esos tramos no tienen muro encima, pero cierran el anillo de la fundación: las dos alas quedan atadas también por el perímetro. Ya había pilotines en sus puntas.
- **La viga entre baño y dormitorio cruza el pasillo** hasta la viga x = 9,60.
- **El tabique del despensero no se hace.**
- **Los tabiques interiores (heladera, fondo del pasillo, ducha) y los umbrales de las puertas del baño y del dormitorio van sobre el contrapiso**, de ladrillo hueco del 8, sin viga. Se sacaron las cinco vigas cortas.

Consecuencias:

- **Ya no hay torsión.** Los dos tramos de 25 × 30 existían solo para sostener los tabiques en voladizo; ahora toda la viga de fundación es de 15 × 30. Lo que queda es corte común: las bielas trabajan al 14 %.
- El muro del fondo del pasillo **no apoya el encadenado**: entre el último ladrillo y el encadenado va una junta blanda de 2 cm (telgopor o espuma), para que el encadenado no cargue un tabique que está sobre el contrapiso. El encadenado de ese tramo ya verificaba sin muros (caso S2).
- **El contrapiso tiene que sostener esos tabiques**: malla Ø6 cada 15 cm y 10 cm de espesor en una franja de 60 cm bajo cada uno, sobre relleno bien compactado. En el encuentro con un muro que está sobre viga va una junta (buña o sellador): el contrapiso y la viga se mueven distinto y ahí puede aparecer una fisura. En la ducha, la impermeabilización sube por esa junta.
- La casa pesa menos sobre los pilotines y el más cargado baja a 4,8 t.

## 5. Techo

### 5.1 Tirantes de 2×6" cada 60 cm

| Madera | Estar: tensión / admisible | Flecha por sobrecarga (3,90 m) | Flecha final | Veredicto |
|---|---|---|---|---|
| Eucalipto grandis clase 2 | 7,6 / 10,3 N/mm² | 10,1 mm (límite 10,8) | 16,3 mm (recomendado 13,0) | ⚠ Justo: resiste; la flecha final pasa lo recomendado |
| Pino elliottii o taeda clase 1 | 6,7 / 8,5 N/mm² | 12,4 mm | 20,0 mm | ⚠ Justo: resiste, se pasa de flecha |
| Pino elliottii o taeda clase 2 | 6,4 / 4,4 N/mm² | | | ✘ No verifica |

- **Flecha**: con los años los tirantes del estar llegan a 16 mm en el medio, y lo recomendado son 13. No es de seguridad: es que la panza se empieza a ver. Si molesta, los 11 tirantes del estar pueden ser de 2×8" o 3×6".
- **Sobrecarga alternada** (techo cargado entre apoyos y aleros vacíos): el momento sube 13 % y la tensión llega a unos 8,6 contra 10,3 N/mm². Verifica.
- **Madera seca y clase 2 o mejor.** Con pino de segunda no verifica.
- **Alero del fondo** (1,22 m): la punta baja 6 mm con sobrecarga (límite 7).

### 5.2 Vigas de madera de la entrada y del patio

Dos tirantes de 2×6" juntos, clavados cada 30 cm, por debajo de los tirantes, en la línea del frente y en la del fondo, apoyados 25 cm en cada muro (el reglamento de mampostería pide 20 o más). Trabajan a 6,8 contra 9,4 N/mm² y bajan 5 mm con los años.

### 5.3 IPN 220 (7,35 m)

- **Resistencia**: 32,8 kNm exigidos contra 68,5 con los tirantes fijados al ala de arriba, y solo 28,4 si no se fijan: **sueltos no alcanza**, así que cada tirante va fijado al ala de arriba (módulo de torsión de la tabla INTI-CIRSOC, 15,3 cm⁴, el menor de las tablas consultadas).
- **Con viento** el IPN trabaja al revés, con el ala de abajo comprimida y suelta: la revisión independiente lo estimó al 71-80 %. Pasa.
- **Flecha**: 6 mm por peso propio más 13 por sobrecarga, 20 mm en total. Si se quiere recto a la vista, contraflecha de 1 cm.
- **Apoyos**: 12,3 kN por punta, sobre una placa con dos bulones a la columna, que también toman el tirón del viento (unos 12 kN).

### 5.4 Viento

Viento de 46 m/s (Figura 1B del CIRSOC 102-2005, confirmado), campo abierto, casa cerrada, Kz = 0,87. Presión a la altura del techo: 0,96 kN/m².

- **Succión**: 0,91 kN/m² de promedio y 1,90 en bordes. El techo pesa 0,35: sin atar, se vuela.
- **Ataduras**: cada tirante tira hasta 5,2 kN. Un Ø6 que nace en el encadenado y abraza el tirante resiste 10,7 kN. Tiene que pasar **sobre una planchuela** de 3 × 25 mm: directo sobre la madera la aplasta.
- **La casa entera**: el viento la levanta con 159 kN y pesa, minorada, 287 kN. No se levanta si la cadena está completa: tirante, atadura, encadenado, columna y viga de fundación.
- **El camino horizontal.** El frente y el fondo del estar miden 7,20 m entre muros transversales. El encadenado, solo, no alcanza a llevar el empuje de costado hasta esos muros (la revisión lo calculó al 187-281 %). Lo tiene que llevar el techo como **diafragma**: el cielorraso de fenólico de 18 mm, clavado a cada tirante y unido a los muros, lo hace con un corte bajo (2,5 kN/m). **Está pedido en las notas, pero el clavado y las uniones los tiene que definir quien firme.**

## 6. Columnas, muros y el reglamento de mampostería

**Columnas.** La más cargada es la de (9,60; 1,80), con 3,2 t de servicio si no se cuentan los muros: mayorado, 44 kN contra 192. Para el peso alcanzan sobradas. **Para el viento no**: como pórtico, solas, quedan al límite en un sentido y pasadas en el otro. Por eso, en términos de reglamento, no son columnas de hormigón armado (el CIRSOC 201 pide lado de 20 cm y barras de 12) sino **encadenados verticales de una mampostería encadenada** (CIRSOC 501-E), y como tales cumplen con creces.

**Muros.** Son los que frenan el viento, y les sobra: 39 kN de norte a sur y 17 de este a oeste repartidos en unos 14 m de muro dan 0,02 N/mm². El más cargado por peso, un machón de 60 cm del fondo del estar, lleva 0,18 N/mm².

**Lo que el reglamento de mampostería no deja pasar tal como está** (revisión de mampostería de hoy):

1. **El ladrillo hueco común no portante no se admite como muro resistente.** Hace falta bloque cerámico portante de 12 (5 MPa o más) o ladrillo macizo, al menos en los cuatro muros perimetrales, en x = 7,20 o x = 9,60 y en y = 2,40. Con portante, la casa tiene 15,3 m de muro en un sentido y 13,6 en el otro contra 7,6 exigidos.
2. **Tres vanos pasan de 1,80 m**: el ventanal del fondo del estar (2,40) y los dos pasos del pasillo (2,25).
3. **Siete tramos de muro de menos de 60 cm** entre una abertura y una columna.
4. **El encadenado tendría que ir pegado al techo**, y desde el 29 de diciembre va lo más alto posible: arriba en +2,985, donde apoya el IPN, con 12 cm de ladrillo encima en el frente y 44 cm en el fondo. Si quien firma pide más, la salida es un encadenado de coronamiento de 12 cm con 3 Ø6 en el fondo.

**Las dos salidas para el viento**, a decidir: (a) contar con los muros, haciéndolos de bloque portante y cumpliendo los puntos de arriba; o (b) que el hormigón lo lleve solo, con columnas más grandes en los pórticos norte-sur (por ejemplo 20 × 20 con 4 Ø12 en el frente y el fondo; habría que calcularlo). La (a) es la habitual en una casa así; la (b) cambia la estructura y no la toqué.

No cambié ventanas, ladrillo ni columnas, ni agregué el coronamiento: son decisiones de proyecto, para tomar con quien firme. Están en E8 como "pendiente de decidir".

## 7. Encadenado

Calculado de dos maneras, y tiene que pasar las dos: **con muros** (apoya en las paredes y solo trabaja sobre las aberturas, que es lo que va a pasar) y **sin contar los muros** (va de columna a columna y lleva todo).

| Tramo | Con muros: abajo | Con muros: arriba | Sin muros: abajo | Sin muros: arriba | Veredicto |
|---|---|---|---|---|---|
| y = 0,00 (x de 0,00 a 7,20) | 1,0 / 12,7 | 1,2 / 12,5 | 4,1 / 12,7 | 7,6 / 12,5 | ✔ Verifica (61 %) |
| y = 0,00 (x de 9,60 a 12,60) | 0,1 / 12,7 | 0,0 / 8,7 | 5,1 / 12,7 | 0,0 / 8,7 | ✔ Verifica (40 %) |
| y = 5,70 (x de 0,00 a 7,20) | 2,9 / 21,6 | 3,4 / 21,6 | 7,6 / 21,6 | 13,4 / 21,6 | ✔ Verifica (62 %) |
| y = 5,70 (x de 9,60 a 12,60) | 1,3 / 12,7 | 1,6 / 8,7 | 8,2 / 12,7 | 0,0 / 8,7 | ✔ Verifica (65 %) |
| x = 0,00 (y de 0,00 a 5,70) | 0,3 / 9,0 | 0,5 / 8,7 | 4,9 / 9,0 | 5,4 / 8,7 | ✔ Verifica (62 %) |
| x = 7,20 (y de 0,00 a 5,70) | 0,6 / 9,0 | 0,5 / 8,7 | 3,9 / 9,0 | 4,5 / 8,7 | ✔ Verifica (51 %) |
| x = 9,60 (y de 0,00 a 5,70) | 0,2 / 9,0 | 0,4 / 8,7 | 6,4 / 9,0 | 8,0 / 8,7 | ⚠ Justo (92 %) |
| x = 12,60 (y de 0,00 a 5,70) | 0,3 / 9,0 | 0,4 / 8,7 | 5,5 / 9,0 | 7,3 / 8,7 | ✔ Verifica (84 %) |
| y = 1,80 (x de 7,20 a 10,50) | 1,1 / 9,0 | 1,5 / 8,7 | 2,1 / 9,0 | 8,0 / 8,7 | ⚠ Justo (92 %) |
| y = 3,00 (x de 7,20 a 10,50) | 1,2 / 9,0 | 1,4 / 8,7 | 0,1 / 9,0 | 3,9 / 8,7 | ✔ Verifica (45 %) |
| y = 2,40 (x de 10,50 a 12,60) | 0,0 / 9,0 | 0,0 / 8,7 | 4,0 / 9,0 | 0,0 / 8,7 | ✔ Verifica (44 %) |
| x = 10,50 (y de 1,80 a 3,00) | 0,0 / 9,0 | 0,8 / 8,7 | 2,5 / 9,0 | 0,0 / 8,7 | ✔ Verifica (28 %) |

Momentos en kNm: exigido / resiste. **Corte**: con estribos cada 15 cm, más separados que la mitad de la altura útil, el reglamento no deja contarlos; el tramo de 15 × 20 resiste 12,3 kN con el hormigón solo y 49,9 kN con los estribos cada 8 junto a las columnas. El corte solo pasa de 12,3 kN a menos de 8 cm de una columna, dentro de la zona de c/8. El fondo del estar (15 × 30, c/12) resiste 59,5 kN contra 17,2.

## 8. Lo que dijo ChatGPT, punto por punto

Se recibió una revisión crítica de la versión anterior, hecha con ChatGPT (no está en el repo). **No estaba equivocado**: tenía razón en lo central, y casi todo ya se corrigió.

| Lo que dijo | ¿Tenía razón? | Qué se hizo |
|---|---|---|
| Los resultados buenos eran de cambios que no estaban en E1–E6 | **Sí**, cuando lo escribió | Los cambios están dibujados (E1 a E8) y este informe verifica lo dibujado, leyendo las medidas del mismo archivo que los planos |
| El suelo es de un lote vecino y el escalado por área no verifica la capacidad | **Sí** | La capacidad se calcula ahora con la fórmula de suelos para tres firmes posibles (3.2). En el blando no verifica: no se puede afirmar sin datos del lote. Pozos de prueba antes de todo y, mejor, estudio propio |
| Fórmulas de memoria; emparrillado sin torsión | **En parte** | Una revisión independiente rehízo las cuentas a mano: coinciden dentro del 5 % en las piezas principales. Encontró una verificación que faltaba (torsión), que no pasaba y se corrigió; desde el 13 de diciembre ya no hay voladizos y no hace falta (4.2) |
| Reglamentos de 2005; la Resolución SOP 11/2026 puso ediciones nuevas | **Sí, existe** | Comparadas en la sección 9. Lo más exigente (hormigón mínimo, recubrimientos) se pasó a las notas |
| Viento de 46 m/s y muros de ladrillo hueco no portante | **Sí**, y es lo más serio | El viento está confirmado. El ladrillo es la decisión pendiente más importante (6) |
| Falta plano de techo, resistencia del hormigón y uniones | **Sí** | E7 (techo) y E8 (notas, H-20 mínimo) son nuevas. Ataduras con planchuela e IPN con placa y bulones están pedidos; el clavado del diafragma lo define quien firme |
| Cotas de techo +3,33/+3,77 contra +3,10/+3,43 | **A medias** | Miden caras distintas. Al frente cierra: 3,10 bajo tirante + 15 cm de tirante + 7,5 de clavadera ≈ 3,33 arriba del techo. Al fondo sobran unos 11 cm que no pude explicar: hay que coordinarlo en un corte |
| "No se puede afirmar que esté bien dimensionada" | **Sí** | Verifica todo lo calculado con los datos que hay, pero el suelo y el ladrillo no son datos todavía. Esa frase sigue siendo cierta hasta que estén los pozos y la decisión del ladrillo |

## 9. Normativa: ediciones 2005 y 2024-2025

La **Resolución 11/2026** de la Secretaría de Obras Públicas (publicada el 21/01/2026, vigente desde el 22/01/2026) puso en vigencia los CIRSOC 101-2025, 102-2025, 200-2024 y 201-2025. Solo *invita* a provincias y municipios a adherir; no trae transición ni deroga las ediciones 2005. La Provincia de Buenos Aires adhirió a las 2005 por el Decreto 250/2021; no encontré adhesión a las nuevas. **Qué pide el municipio para una obra particular hay que preguntarlo.**

| Tema | 2005 (lo que se usó) | 2024-2025 | Efecto |
|---|---|---|---|
| Sobrecarga de techo liviano | 0,96 kN/m² | 0,45 kN/m² | Menos exigente: se dejó 0,96 |
| Viento | 46 m/s, 1,6W | 56,3 m/s, 1,0W | La presión mayorada da 4 % menos |
| Aleros | mismo coeficiente que el techo | cara de arriba + cara de abajo: 3,5 a 5,2 kN/m² | **Más exigente** para las fijaciones de chapa en los aleros: verificarlas |
| Hormigón | H-20 mínimo armado, H-25 en fundación | H-20; **H-30 en pilotes preexcavados** | En E8: H-20 como mínimo. El cálculo usa 15 MPa, del lado seguro |
| Recubrimientos | 5 cm en fundación, 2-3 cm en el resto | 5,5-6 cm en fundación y pilotes, 3,5-4 contra suelo | En E8: 6 cm en pilotines, 5 abajo en vigas, 3 en el resto |
| Columnas | lado ≥ 20 cm y barras ≥ Ø12 | igual | Las de 15 × 15 valen como encadenados verticales (6) |
| Kz (exposición C, hasta 5 m) | 0,87 | 0,87 | Se usaba 0,85: corregido |
| IPN 220, módulo de torsión | 15,3 cm⁴ (INTI-CIRSOC) | | Se usaba 18,6: corregido |

Con la edición 2025, además: los pilotines entran como pilotes preexcavados (φ = 0,55); su resistencia sobra igual. En vigas de 15 cm con 4 cm de recubrimiento lateral, 3 Ø8 no entran en una capa con la separación mínima: es otro punto para quien firme si se aplica 2025.

## 10. Revisión independiente del cálculo

Un segundo cálculo, hecho a mano y con otros programas, sin mirar los resultados de este:

| Pieza | Este cálculo | Independiente | Diferencia |
|---|---|---|---|
| Peso total D + L | 454,0 kN | 453,9 kN | 0 % |
| Pilotín más cargado, sin peso propio | 40,0 kN | 39,4 kN | −2 % |
| Tirante del estar: momento / flecha por sobrecarga | 1,42 kNm / 10,1 mm | 1,42 / 10,1 | 0 % |
| IPN: momento / flecha / reacción | 21,5 kNm / 19,1 mm / 11,7 kN | 21,4 / 19,1 / 11,7 | −1 % |
| Encadenado del fondo del estar, sin muros: M+ / M− | 8,5 / 14,3 kNm | 8,6 / 14,4 | +1 % |
| Viga de fundación x = 9,60: M+ / corte | 10,0 kNm / 23,1 kN | 11,2 / 25,4 | +12 % (verifica igual) |
| Voladizos: momento en el arranque | 3,26 / 3,91 kNm | 3,26 / 3,91 | 0 % |
| Torsión admitida en 15 × 30 | 2,59 kNm | 1,37 kNm | **−47 %: faltaba una verificación (4.2)** |
| Viga de madera doble: momento | 2,58 kNm | 2,61 kNm | +1 % |

Hallazgos de la revisión y qué se hizo: torsión (corregido; desde el 13 de diciembre ya no hay voladizos, 4.2); camino del viento por el techo (pedido como diafragma, 5.4); columnas solas frente al viento (ya se contaba con los muros, 6); tirón de la arcilla sin mayorar (mayorado ahora y resuelto con la manga, 3.4); asientos diferenciales (3.5); corte del encadenado mal informado (corregido, 7); sobrecarga alternada (5.1); hasta 5 % de peso sin contar (columnas y antepechos, no cambia ningún veredicto); la atadura aplasta la madera (planchuela, 5.4).

## 11. Cargas y supuestos

| Qué | Valor | De dónde sale |
|---|---|---|
| Peso del techo | 0,35 kN/m² | Chapa, clavaderas, aislación, cielorraso de fenólico de 18 mm y tirantes |
| Sobrecarga de techo | 0,96 kN/m² | CIRSOC 101-2005, art. 4.9.1 (la edición 2025 da 0,45) |
| Persona en el techo | 1 kN en el peor lugar | CIRSOC 101 |
| Muro de ladrillo hueco revocado | 1,58 kN/m² | 10,5 kN/m³ × 15 cm |
| Hormigón armado | 25 kN/m³ | CIRSOC 101 |
| Hormigón, resistencia en el cálculo | 15 MPa | Valor bajo a propósito. En obra, H-20 como mínimo |
| Acero | ADN 420; IPN de acero F-24 | |
| Viento | 46 m/s, exposición C, Kz 0,87 | CIRSOC 102-2005 |
| Combinaciones | 1,4 D; 1,2 D + 1,6 L; 0,9 D + 1,6 W | CIRSOC 201-2005 |
| Rigidez de vigas y encadenado | 35 % de la sin fisurar | CIRSOC 201 |
| Suelo firme | su de 75, 150 y 300 kPa | Rango de la zona: no hay dato del lote |

Peso total que baja a los pilotines: 424 kN (43,2 t), 319 kN de peso propio y 105 de sobrecarga de techo. El piso es un contrapiso sobre relleno compactado que no carga las vigas; si alguna vez se hace losa apoyada en las vigas, este análisis deja de valer.

## 12. Lo que falta para que no quede ninguna duda

1. **Los tres pozos de prueba** hasta −4,00 m, antes de perforar los pilotines. Y, si se puede, un estudio de suelos propio o el PDF del estudio N.º 11258.
2. **El ladrillo**: bloque cerámico portante en los muros que trabajan, o justificarlo de otra manera. Junto con eso, los vanos de más de 1,80 m, los tramos de muro cortos y el encadenado bajo el techo (6).
3. **El diafragma del techo y las uniones**: clavado del cielorraso, bulones del IPN, fijación de las chapas en los aleros (9).
4. **La madera**: eucalipto grandis clase 2 o mejor, seca. Y si molesta la flecha del estar, tirantes de 2×8" (5.1).
5. **Qué pide el municipio** (ediciones 2005 o 2025) y **la firma** de un profesional matriculado.
6. **Lo que no se calculó**: decks, pérgola, instalaciones, y los canes del alero lateral (64 cm que entran 14 en la pared: o se anclan al hormigón o el alero lo llevan las clavaderas). La zona no es sísmica.

## 13. Cómo se hizo

- El techo y la fundación son dos **emparrillados** de barras (`herramientas/emparrillado.py`): cada tirante, tramo de encadenado, IPN y viga de fundación es una barra; donde se cruzan, una apoya en la otra. El programa se prueba contra cuatro casos de solución conocida antes de cada corrida.
- Se calcula todo dos veces: con el encadenado apoyado en los muros (un muro solo empuja hacia arriba) y apoyado solo en las 14 columnas. Lo que baja de cada apoyo del techo se le carga a la fundación.
- Además de este cálculo, hoy se hicieron cuatro revisiones aparte: una del suelo, una de mampostería y madera, una de normativa (leyendo los PDF oficiales) y una revisión independiente de las cuentas.
- Para rehacerlo todo después de cambiar algo en `herramientas/geometria.py`: `python3 herramientas/analisis_estructural.py` (este informe), `python3 herramientas/estructura.py` (planos en el DWG), `python3 herramientas/laminas.py` (PDF) y `blender -b --python herramientas/estructura_3d.py` (3D).
