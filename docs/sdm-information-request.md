# Information request to the Secretaría Distrital de Movilidad — draft

**Status: draft, not sent.** Sender details are left blank on purpose.

- Legal basis: derecho de petición de información (Constitución art. 23;
  Ley 1755 de 2015) and access to public information (Ley 1712 de 2014).
  The reply period for information requests is 10 working days.
- Where to file: the Secretaría's citizen-service channel or the city's
  "Bogotá te escucha" system. **Check the current channel before sending;
  it was not verified for this draft.**
- A copy of question 5 should go to TransMilenio S.A., which runs the feed.

## Text to send (Spanish)

**Asunto:** Derecho de petición de información — datos de velocidad
Bitcarrier, aforos vehiculares y planes semafóricos, Av. Caracas, 2019–2022

Señores
Secretaría Distrital de Movilidad
Bogotá D.C.

Respetados señores:

En ejercicio del derecho de petición de información (artículo 23 de la
Constitución, Ley 1755 de 2015 y Ley 1712 de 2014), y en el marco de un
proyecto abierto y reproducible de análisis de movilidad que usa
exclusivamente datos públicos, solicito de manera respetuosa la siguiente
información:

**1. Qué miden los sensores Bitcarrier en corredores con troncal.**
Los conjuntos "Velocidades Bitcarrier" publicados en
datos.movilidadbogota.gov.co (febrero de 2019 a noviembre de 2022) incluyen
los campos `COEF_BRT`, `COEF_MIXTO`, `VEL_MEDIA_BRT`, `VEL_MEDIA_MIXTO` y
`VEL_MEDIA_PONDERADA`, que aparecen vacíos en los archivos consultados.
Solicito:

- a) La metodología con la que se calcula `VEL_PROMEDIO`, en particular si
  las detecciones Wi-Fi/Bluetooth incluyen dispositivos de pasajeros de
  buses troncales y zonales, y cómo se filtran.
- b) Si existen los valores separados para tráfico mixto y troncal de la
  Av. Caracas (entre Av. Primero de Mayo y Calle 80), y en ese caso los
  datos de 2019 a 2022.
- c) El diccionario de datos de estos conjuntos.

**2. Aforos vehiculares en la Av. Caracas, 2019–2022.**
Volúmenes vehiculares por hora (o en la mayor resolución disponible) y por
tipo de vehículo, para cualquier punto de la Av. Caracas entre Calle 26 y
Calle 72, en el periodo 2019–2022; en especial la intersección Av. Caracas
con Calle 53 (estación `AK_14_X_AC_53`).

**3. Series de los sensores fijos de conteo.**
La capa "Conteo Vehículos CGT" publica la ubicación de 20 sensores, sin los
conteos. Solicito las series históricas de conteo de esos sensores y la
fecha de inicio de operación de cada uno.

**4. Planes semafóricos.**
Los planes de señales (ciclo, fases y repartos de verde por franja horaria)
vigentes en 2019 para las intersecciones de la Av. Caracas entre Calle 32 y
Calle 63, y las fechas de sus cambios posteriores.

**5. Días sin carro y sin moto.**
Las mediciones de volumen vehicular y velocidad por corredor
correspondientes a las jornadas del 7 de febrero de 2019, 6 de febrero de
2020 y 22 de septiembre de 2022, y la metodología del balance publicado.

**6. Archivos faltantes o con defectos.**
En la serie publicada no se encuentran enero de 2019 ni diciembre de 2022;
el archivo de junio de 2019 contiene del 16 al 30 de junio de 2020 en lugar
de 2019; y en noviembre de 2019 y mayo de 2020 el campo `TID` no contiene
identificadores de tramo. Solicito, si existen, los archivos corregidos.

**7. Licencia de uso.**
La licencia aplicable a las capas "Volumen promedio hora monitoreo 2024",
"Volúmenes monitoreo hábil sept 2025" y "Velocidades Waze Bogotá
Septiembre 2025", que no la indican.

Agradezco que la información se entregue en formato digital abierto (CSV,
GeoJSON o similar). Si alguna parte no existe o es reservada, solicito que
así se indique expresamente, con su fundamento.

Recibo respuesta en: [correo electrónico]

Atentamente,

[Nombre completo]
[Documento de identidad]
[Dirección o ciudad]

## What it asks, in English

1. How the Bitcarrier speed is computed on busway corridors, whether bus
   passengers' devices are included, and the separate mixed-traffic and
   busway values for Av. Caracas if they exist.
2. Vehicle counts on Av. Caracas (Calle 26–72) for 2019–2022, especially at
   Calle 53.
3. The count series behind the 20 fixed sensors that are published as
   locations only.
4. Signal plans in force in 2019 for Calle 32–63, and when they changed.
5. Measured volumes and speeds by corridor for the three car-free days.
6. Corrected files for the missing and defective months.
7. The licence for three layers that state none.

Each item maps to a gap listed in `phase1-verdict.md`.
