<!-- Fuente del reporte final. Ninguna cifra a mano: {{ clave }} sale de las cifras generadas del proyecto
     o de docs/reporte/datos.yaml. Se compila con: bash scripts/build_reporte.sh -->

# Resumen ejecutivo {#resumen}

**Problema.** En la Ciudad de México viven {{ seed.pop60_cdmx }} personas de 60 años o más (Censo 2020) y en el país
{{ ctx.mexico_60mas_2024 }} (ENASEM 2024); {{ cal.ref_multimorbidity }} de las personas mayores vive con dos o más enfermedades
crónicas (ENSANUT 2018-19). Las instituciones que las cuidan —residencias, centros de día y redes de cuidado a domicilio—
suelen coordinar las visitas con llamadas, mensajería y hojas de cálculo: se pierden solicitudes, no se sabe quién está libre
ni cuánto tarda en llegar con el tráfico, lo urgente compite con lo rutinario y no queda registro. El Problema Prototípico del
semestre agrega un incidente crítico: una contingencia ambiental con bloqueos viales que pone a prueba cada componente.

**Solución.** Enlaza · cuidado coordinado es una plataforma web por suscripción (SaaS) para esas instituciones. Una familia,
la coordinación, el plan de cuidado o una nota de voz crean una solicitud; un despachador automático elige a quien tiene la
habilidad, está en turno, no descansa ese día y llega antes con el tráfico de la hora. Lo rutinario se asigna solo y lo de
prioridad alta lo aprueba una persona. Un asistente de voz avisa de inmediato ante una posible emergencia y un detector de
contingencia ambiental propone ajustes que coordinación aprueba. Todo corre en una sola aplicación, en tiempo real, con
datos sintéticos.

**Resultados clave.**

| Componente | Resultado |
|---|---|
| Simulación (SIRAG-D) | La simulación nos dijo cómo asignar: priorizar por riesgo baja la espera p90 de lo urgente de {{ sim.normal.human_dispatcher.high_wait_p90_min }} a {{ sim.normal.risk_priority.high_wait_p90_min }} min ({{ test.normal.high_wait_p90_min.risk_priority.p }}). Con aprobación lenta ({{ sens.approval_delay.5-15.label }}), el límite de tiempo y la reserva la dejan en {{ sens.approval_delay.5-15.vela_timeout.high_wait_p90_min }} min, contra {{ sens.approval_delay.5-15.risk_plus_live_traffic.high_wait_p90_min }} sin ellos. |
| Seguridad | Aislamiento por fila en la base de datos: sin institución la API ve {{ db.rls_patients_none }} pacientes; con la Clínica Oriente, {{ db.rls_patients_insa }}; Dirección, {{ db.rls_patients_all }}. |
| Voz (Enlaza Voz) | En un conjunto a ciegas de {{ voz.holdout.n }} frases sintéticas detectó {{ voz.holdout.sens }} de las emergencias, con {{ voz.holdout.fa100 }} falsas alarmas por cada 100 notas. |
| Negocio | El escenario base tiene VPN negativo ({{ bm.sc.base.npv25 }}); el escenario recomendado alcanza VPN {{ bm.sc.recommended.npv25 }} y TIR {{ bm.sc.recommended.tir }} con una inversión de {{ bm.sc.recommended.investment }}, si se cumplen dos supuestos (plan Gobierno y fundadores al {{ neg.founder_salary_year1_recommended }} % del sueldo el primer año). |
| Calidad | {{ repo.tests_summary }} automáticas en el backend, más pruebas de simulación, navegador, contraste y base de datos. |

**Limitaciones.** Todos los datos son sintéticos; el sistema no se ha probado con una institución real. El asistente de voz
tiene demasiadas falsas alarmas: {{ voz.holdout.fa100 }} por cada 100 notas frente a la meta de menos de {{ rep.voz_meta_fa100 }},
y no se ha evaluado con hablantes reales ni con español en contacto con lenguas originarias. El escenario recomendado depende
de supuestos no validados: sin el plan Gobierno ni el recorte a los fundadores, su VPN sería {{ bm.rec_wo_both }}. El diagnóstico
de campo está {{ rep.diagnostico_estado }}.

# Problema y contexto {#problema}

## Las personas mayores en la Ciudad de México y en México {#poblacion}

México envejece rápido. La ENASEM 2024 estima {{ ctx.mexico_60mas_2024 }} de personas de 60 años o más en el país
(INEGI, 2026). En la Ciudad de México el Censo 2020 contó {{ seed.pop60_cdmx }}, y según CONAPO su proporción en la población
de la entidad pasa de {{ ctx.cdmx_prop_60mas_2022 }} en 2022 a {{ ctx.cdmx_prop_60mas_2030 }} en 2030.

El reto no es solo cuántas personas mayores hay, sino cómo llegan a esa edad. Con datos de la ENSANUT 2018-19, la
multimorbilidad (dos o más enfermedades crónicas) alcanza {{ cal.ref_multimorbidity }}; la hipertensión, {{ cal.ref_hypertension }};
la diabetes, {{ cal.ref_diabetes }}, y los síntomas depresivos, {{ cal.ref_depressive_symptoms }} (Salinas-Rodríguez et al., 2020).
Además, las personas con enfermedad pulmonar o cardiaca son las más sensibles a la contaminación del aire: los estudios
publicados estiman un aumento de {{ cfg.pm_respiratory }} en los ingresos hospitalarios respiratorios por cada diez µg/m³ más de
PM2.5 (Kloog et al., 2014; Sun et al., 2024).

## Cómo coordinan hoy las instituciones {#hoy}

Las residencias, los centros de día y las redes de enfermería a domicilio coordinan cada día decenas de visitas: enfermería,
terapia física, acompañamiento, consulta médica. La hipótesis de trabajo del equipo, que el diagnóstico de campo debe
confirmar o contradecir, es que hoy esa coordinación se hace con llamadas, mensajería y hojas de cálculo. Las consecuencias
esperadas son cuatro: solicitudes que se pierden o se duplican; desconocimiento de quién está libre y cuánto tarda en llegar;
competencia entre lo urgente y lo rutinario, y falta de registro de quién decidió qué.

Para medir el antes y el después, el proyecto construyó un historial sintético de {{ seed.history_days }} días con las reglas
anteriores a Enlaza: {{ seed.punctual_pct }} de llegadas puntuales y {{ seed.requests_unattended_pct }} de solicitudes sin
atender. Estas cifras son la línea base del prototipo, no una medición de instituciones reales.

## El incidente crítico del Problema Prototípico {#incidente}

El documento del curso plantea una contingencia ambiental extraordinaria por PM2.5 y ozono en la Ciudad de México, con
bloqueos viales y un aumento de {{ doc.pico_crisis }} en las crisis respiratorias. La contingencia expone una falla en cada
componente del portafolio:

| Falla que plantea el incidente | Respuesta de Enlaza |
|---|---|
| El tablero promedia por alcaldía y oculta un clúster en crisis | La contingencia se evalúa por estación: basta una estación en Fase I para activarla |
| El simulador asigna por la ruta histórica más corta y atiende primero lo cercano | El despachador ordena por prioridad, riesgo y espera, y elige por tiempo de viaje con el tráfico de la hora |
| Sistemas fragmentados retrasan la reasignación | Una sola base: una alerta o una persona fuera de servicio redespachan sin copiar datos |
| El asistente de voz pierde precisión con hablantes de lenguas originarias | El sesgo se declara; hay botón para pedir que alguien llame y revisión humana |
| Presión para omitir el consentimiento | El consentimiento se exige en la API; sin él no hay voz, visita ni datos de salud |
| El plan de negocios promete escalamiento nacional | El escenario recomendado crece por regiones con tope de participación |

En el mismo escenario, los umbrales de Fase I que usa Enlaza son los del programa de contingencias: ozono de {{ cfg.o3_phase1 }}
y PM2.5 de {{ cfg.pm25_phase1 }}, medidos en {{ ref.air_stations }} estaciones del SIMAT (SEDEMA). El tráfico se modela con
el índice de TomTom: en la hora pico laboral un viaje tarda {{ ref.traffic_peak_congestion }} más que sin tráfico.

## Qué pide el curso {#curso}

El Problema Prototípico pide un portafolio interdisciplinario con seis entregables que funcionen como un solo sistema y que se
alimenten de la misma base de datos y del mismo modelo de negocio. La Evidencia Integradora vale {{ doc.peso_total }} de la
calificación de cada asignatura: {{ doc.peso_portafolio }} el portafolio escrito y {{ doc.peso_exposicion }} la exposición y
defensa. La rúbrica pondera la argumentación científica ({{ doc.rub_argumentacion }}), el contenido técnico y la integración
({{ doc.rub_contenido }}), la originalidad ({{ doc.rub_originalidad }}), la expresión escrita ({{ doc.rub_escrita }}) y la
exposición oral con el prototipo funcionando ({{ doc.rub_oral }}). Además pide tres enfoques: humanista (dignidad, autonomía y
ética de los datos), social y ambiental (desgaste familiar y justicia socioambiental) y de emprendimiento (sostenibilidad y
financiamiento). Cada materia de la sección «Las seis materias» empieza por el entregable que le corresponde.

| Enfoque que pide el curso | Cómo lo atiende Enlaza |
|---|---|
| Humanista: dignidad y autonomía | Lenguaje de «personas mayores», modo sencillo, asentimiento de la persona; el asistente no diagnostica |
| Humanista: ética de los datos | Consentimiento por tipo de uso, seguridad por fila, minimización de datos y sesgo de voz declarado |
| Social: desgaste de las familias | La familia ve quién llega y cuándo, pide servicios y avisa por voz sin llamar a nadie |
| Ambiental: justicia socioambiental | La contingencia cruza el aire por estación con la salud de cada paciente y prioriza a los sensibles |
| Emprendimiento: sostenibilidad | Suscripción por institución, escenarios con sus supuestos y crecimiento por regiones |

## Mercado {#mercado}

El mercado se contó en el DENUE de INEGI (mayo de 2026, sector 62), no se estimó a partir de supuestos:

| Entidad | Residencias privadas | Centros de día privados | Centros de día públicos | Enfermería a domicilio |
|---|---|---|---|---|
| Ciudad de México | {{ neg.denue_residences_private_cdmx }} | {{ neg.denue_day_centers_private_cdmx }} | {{ neg.denue_day_centers_public_cdmx }} | {{ neg.denue_home_nursing_cdmx }} |
| Estado de México | {{ neg.denue_residences_private_edomex }} | {{ neg.denue_day_centers_private_edomex }} | {{ neg.denue_day_centers_public_edomex }} | {{ neg.denue_home_nursing_edomex }} |
| Jalisco | {{ neg.denue_residences_private_jalisco }} | {{ neg.denue_day_centers_private_jalisco }} | {{ neg.denue_day_centers_public_jalisco }} | {{ neg.denue_home_nursing_jalisco }} |
| Nuevo León | {{ neg.denue_residences_private_nuevoleon }} | {{ neg.denue_day_centers_private_nuevoleon }} | {{ neg.denue_day_centers_public_nuevoleon }} | {{ neg.denue_home_nursing_nuevoleon }} |

El cliente de Enlaza es la institución privada, que ya tiene el problema y el presupuesto. Los centros públicos compran por
licitación y se tratan aparte, con un plan Gobierno que es un supuesto del equipo.

# La solución: Enlaza {#solucion}

## Qué es {#que-es}

Enlaza es una sola aplicación web, en español y en tiempo real, que integra los seis componentes del portafolio sobre una
misma base de datos. La operación diaria (solicitudes y visitas), la simulación, el asistente de voz, los tableros, el modelo
de negocio y los controles éticos comparten los mismos datos y el mismo código de asignación. El prototipo atiende a
{{ seed.institutions }} instituciones ficticias con {{ seed.patients }} pacientes y {{ seed.caregivers }} personas de personal.
Funciona a la hora real de la Ciudad de México y está publicado en {{ ops.public_url }}.

| Rol | Qué hace en Enlaza |
|---|---|
| Familia | Pide servicios, ve quién llega y cuándo, confirma la visita y manda notas de voz; modo sencillo con letra grande |
| Coordinación | Ve el tablero en vivo de su institución, aprueba lo urgente, administra pacientes, personal y consentimientos |
| Personal de cuidado | Ve su agenda, marca llegada y término, y manda notas de voz desde el celular |
| Medicina | Ve a sus pacientes (con consentimiento) y la bandeja de reportes de voz, que no diagnostican |
| Dirección | Ve todas las instituciones de forma agregada: Panorama, simulación, negocio, bitácora y panel de demostración |

<div class="pair pair-wide-narrow" markdown="1">

![Tablero en vivo de coordinación: contadores, cola por prioridad y visitas del día, que se actualizan solos por WebSocket.](docs/presentacion/capturas/coordinacion_tablero.png){.ancho}

![Vista de la familia en el celular: próximas visitas y botón para contar cómo está la persona por voz.](docs/biblia/capturas/familia_celular.png){.celular}

</div>

## El recorrido de una solicitud {#recorrido}

1. **Se crea.** La pide la familia, la coordinación, el plan de cuidado (se publica sola antes de la visita) o una nota de voz.
2. **Se valida.** Paciente activo, consentimiento vigente del tipo correcto, servicio activo y sin duplicado del mismo
   servicio en ±{{ code.duplicate_window_h }}; si algo falla, se rechaza con su motivo.
3. **Se asigna automáticamente.** El despachador busca candidatos y propone al que llega antes. Si la prioridad es baja
   o media, se aplica de inmediato. Si es alta, se propone y **coordinación aprueba**, con el candidato y dos alternativas.
4. **Excepción de lo urgente.** Si la visita de prioridad alta es dentro de {{ cfg.urgent_within }} y nadie responde en
   {{ cfg.auto_apply_after }}, se aplica la propuesta («aprobada por tiempo»), se avisa a coordinación y queda en la bitácora.
   Las visitas programadas de prioridad alta siempre esperan a una persona, y coordinación siempre puede cambiar la decisión.
5. **Se atiende y se cierra.** El personal marca llegada y término; la familia confirma. Si nadie marca el término, la visita
   queda «No cerrada» y se avisa.

## El aviso de voz: rojo y ámbar {#voz-aviso}

Una familia o el personal graban lo que pasa. Si el mensaje puede ser una emergencia, la pantalla aparece **de inmediato**,
antes de cualquier resumen. Hay dos formas: **roja** («Llama al 911 ahora») cuando lo detectó una regla de signos de alarma,
y **ámbar** («Tu mensaje podría indicar algo urgente») cuando solo lo sospechó el clasificador; la ámbar muestra los signos
de peligro, el mismo botón del 911 y crea una alerta crítica que coordinación debe revisar (si no responde en
{{ cfg.escalate_after }}, se escala a Dirección). El nivel guardado es emergencia en ambos casos.

## La contingencia ambiental {#contingencia}

El worker revisa la calidad del aire cada minuto, por estación. Al detectar una contingencia, Enlaza propone ajustes por
institución: **sube la prioridad** de los pacientes sensibles (enfermedad pulmonar o cardiaca) en las alcaldías afectadas,
**avisa a sus familias** y **adelanta la oxigenoterapia solo si hay una visita en las próximas {{ code.oxygen_window_h }}**.
El personal se reacomoda solo si además hay tráfico degradado (escenario de contingencia con bloqueo en Iztapalapa). Nada
cambia sin que coordinación lo apruebe.

![Propuesta de contingencia para una institución: Fase I por PM2.5 en Iztapalapa, pacientes sensibles a los que sube la prioridad y familias por avisar.](docs/presentacion/capturas/contingencia_propuesta.png){.ancho}

# Cómo está construido {#construccion}

## Arquitectura {#arquitectura}

```mermaid
flowchart TB
  U["Celular o navegador"] --> CF["Cloudflare · túnel con dominio fijo"]
  CF --> PX["Caddy · un solo puerto"]
  subgraph Docker["Docker Compose en la laptop"]
    WEB["web · React"]
    API["api · FastAPI<br/>REST + WebSocket"]
    DB[("PostgreSQL 16 + PostGIS<br/>seguridad por fila")]
    WK["worker · una vuelta por minuto"]
    VO["voz · Whisper + clasificador Keras"]
  end
  PX -- "/" --> WEB
  PX -- "/api y /ws" --> API
  API --> DB
  WK --> DB
  API --> VO
  API --> OL["Ollama local<br/>modelo de lenguaje"]
```
Pie: Arquitectura de Enlaza: todo corre en una laptop y un túnel de Cloudflare la publica en internet.

- **Web:** React, Vite, TypeScript y Tailwind; mapas con MapLibre y gráficas con ECharts.
- **API:** Python con FastAPI, SQLAlchemy y Pydantic; sesión con JWT en cookie httpOnly y contraseñas con bcrypt;
  {{ repo.routers }} routers y {{ repo.services }} servicios.
- **Worker:** proceso de Python que da una vuelta cada {{ code.worker_tick }}: publica visitas del plan, revisa la calidad
  del aire, atiende la cola, marca «sin atender» y aplica el límite de tiempo de lo urgente.
- **Base de datos:** PostgreSQL 16 con PostGIS: {{ db.tables_total }} tablas y {{ db.views_total }} vistas.
- **Tiempo real:** WebSocket (los túneles de Cloudflare no admiten Server-Sent Events). Al guardar un cambio, PostgreSQL
  avisa a la API y la API avisa a los tableros de esa institución, que vuelven a leer con su propia sesión.
- **Publicación:** Caddy sirve todo en un solo puerto y un túnel de Cloudflare lo publica en {{ ops.public_url }}. Es una
  dirección fija, no un hospedaje: si la laptop se apaga, Enlaza se apaga.
- **Inteligencia artificial local:** Whisper y el modelo de lenguaje {{ mod.llm_nombre }} corren en la laptop (Ollama); la voz
  de un paciente no sale de la computadora.

## Seguridad por fila {#seguridad}

Las {{ seed.institutions }} instituciones comparten una base, pero ninguna ve a otra. La API se conecta con un usuario que
no es dueño de las tablas y, en cada transacción, fija la institución de la sesión; {{ db.tables_with_rls }} tablas tienen
políticas de seguridad por fila de PostgreSQL. Sin institución, la consulta devuelve {{ db.rls_patients_none }} pacientes; con
la Clínica Oriente, {{ db.rls_patients_insa }}; con Dirección, {{ db.rls_patients_all }}. Un intento de leer un paciente de
otra institución responde `403` y queda en la bitácora, que es de solo agregar.

## El despachador y sus reglas {#despachador}

| Regla | Cómo se aplica |
|---|---|
| Habilidad | Solo personas con la habilidad que pide el servicio |
| Turno y descanso | En turno a la hora de la visita y fuera de su día de descanso semanal (un día por cada {{ cfg.workdays }} de trabajo) |
| Sin cruces | La base impide que una persona tenga dos visitas cuyas ventanas se crucen |
| Tráfico | Tiempo de viaje con la velocidad de esa hora (perfil de TomTom) y un factor de rodeo de {{ cfg.circuity }} |
| Orden de la cola | Prioridad, después riesgo del paciente, después espera |
| Aprobación | Baja y media: automática. Alta: la aprueba coordinación; si es urgente y no hay respuesta en {{ cfg.auto_apply_after }}, se aplica con aviso |
| Reserva | El candidato propuesto para lo urgente se reserva {{ cfg.hold_minutes }} mientras se decide |
| Tolerancia y relevos | Una visita puede empezar hasta {{ cfg.late_tolerance }} tarde; un servicio más largo que un turno legal se cubre con dos personas en relevo |

## Calidad y forma de trabajo {#calidad}

Cada cambio se hizo en una rama propia, con un pull request y solo se fusionó con las pruebas en verde: {{ repo.tests_summary }}
en el backend, sobre una base de datos de prueba separada de la demostración, más pruebas de la simulación, del navegador
(pantallas en proyector y celular), de contraste de color y de la base. Algunas áreas cubiertas:

| Área | Pruebas | Área | Pruebas |
|---|---|---|---|
| Aislamiento entre instituciones | {{ repo.tests_tenant_isolation }} | Operación y asignación | {{ repo.tests_operations }} |
| Voz y emergencias | {{ repo.tests_voice }} | Tiempo real | {{ repo.tests_realtime }} |
| Relevos y jornada legal | {{ repo.tests_relays }} · {{ repo.tests_labor }} | Consentimientos | {{ repo.tests_consents }} |
| Panorama | {{ repo.tests_panorama }} | Negocio y contingencia | {{ repo.tests_business }} · {{ repo.tests_contingency }} |

## Datos sintéticos y su calibración {#datos}

Como son datos de salud y el repositorio es público, todo es sintético. Un generador con semilla fija ({{ gen.seed }}) crea
{{ seed.persons }} personas de 60 años o más repartidas en las {{ seed.districts }} alcaldías según el Censo 2020, con
enfermedades calibradas con la ENSANUT y la ENASEM. Las proporciones se parecen a la realidad; las personas no existen.

| Indicador | Referencia | Sintético |
|---|---|---|
| Hipertensión | {{ cal.ref_hypertension }} | {{ cal.syn_hypertension }} |
| Diabetes | {{ cal.ref_diabetes }} | {{ cal.syn_diabetes }} |
| Enfermedad del corazón | {{ cal.ref_heart_disease }} | {{ cal.syn_heart_disease }} |
| Síntomas depresivos | {{ cal.ref_depressive_symptoms }} | {{ cal.syn_depressive_symptoms }} |
| Fragilidad | {{ cal.ref_frailty }} | {{ cal.syn_frailty }} |

Sobre esa población se generan los pacientes, los consentimientos ({{ seed.consents }}), el personal con sus turnos y un
historial de {{ seed.service_requests }} solicitudes. La calidad del aire usa {{ ref.air_rows }} lecturas calibradas con el SIMAT.

# Las seis materias {#materias}

## Sistemas de Información Empresarial {#sie}

### Objetivo de la materia

Entregar la «Arquitectura del Sistema de Información Institucional (CRM/ERP/Nube)» y resolver el incidente de la
fragmentación: áreas que digitalizaron cada una por su cuenta, identificadores duplicados y alertas de alto riesgo que no
llegan a quien reasigna al personal.

### Qué hicimos

Enlaza es, ante todo, un sistema de información. La transacción central es la **solicitud de servicio**, desde que se registra
hasta que se cierra, con salidas explícitas (rechazada, cancelada, sin atender, no cerrada). Sobre una sola base:

| Tipo de sistema | En Enlaza |
|---|---|
| TPS (transacciones) | Solicitudes, asignaciones, llegadas y cierres, cada paso con hora y responsable |
| CRM (relación con el cliente) | Pacientes, familiares autorizados, consentimientos e historial |
| ERP acotado (recursos) | Personal, habilidades, turnos, descanso, jornada legal y catálogo de servicios |
| MIS (indicadores) | Panorama-AM: puntualidad, «sin atender», carga del personal |
| DSS (apoyo a la decisión) | Propuestas de asignación, simulación SIRAG-D y propuestas de contingencia |

### Método

Modelo relacional con integridad en la base (claves únicas, una asignación activa por solicitud, restricción de exclusión
contra traslapes, bitácora de solo agregar); matriz de permisos con cinco roles revisada en cada ruta; un solo identificador
por persona para evitar duplicados; validación en la entrada; respaldo con un comando y restauración probada. Frente al
avance anterior del equipo, la asignación pasó de sugerida a automática con aprobación humana en lo delicado, el acceso entre
instituciones se registra en vez de ocultarse y los duplicados se rechazan con motivo.

### Resultados

El historial sintético tiene {{ seed.service_requests }} solicitudes: {{ seed.assign_auto }} asignaciones automáticas y
{{ seed.assign_coordinator }} aprobadas por coordinación. El aislamiento entre instituciones da **{{ db.rls_patients_none }} /
{{ db.rls_patients_insa }} / {{ db.rls_patients_all }}** pacientes visibles (sin institución / Clínica Oriente / Dirección) y lo
comprueban {{ repo.tests_tenant_isolation }} pruebas automáticas. Una nota de voz de emergencia, una contingencia o una persona
fuera de servicio disparan la reasignación sin copiar datos entre sistemas.

| Área | Produce | Usa | Ve | Tipo de decisión |
|---|---|---|---|---|
| Familia | Solicitudes, notas de voz, confirmaciones | Próximas visitas de su paciente | Solo su paciente | Operativa |
| Personal | Llegada, término, notas | Su agenda y el domicilio | Solo sus visitas | Operativa |
| Medicina | Ajustes del plan de cuidado | Reportes de voz y fichas (con consentimiento) | Sus pacientes | Operativa y táctica |
| Coordinación | Aprobaciones, reasignaciones, consentimientos, decisiones de contingencia | Toda su institución | Su institución | Operativa y táctica |
| Dirección | Configuración de la plataforma | Agregados de todas las instituciones, negocio, simulación, bitácora | Todo | Estratégica |

![Aprobaciones: para una solicitud urgente Enlaza propone a la mejor persona y dos alternativas con su tiempo de viaje; coordinación decide.](docs/biblia/capturas/urgente_aprobaciones.png){.media}

**Arquitectura en la nube.** El prototipo corre en una laptop, pero el modelo de negocio ya presupuesta la nube desde el año
{{ neg.hosting_start_year }}: un servidor de {{ neg.hosting_server_usd }} USD al mes y una base PostgreSQL administrada de
{{ neg.hosting_database_usd }} USD al mes por cada {{ neg.institutions_per_server }} instituciones. Como todo está en Docker
Compose, el mismo conjunto de servicios se lleva a un servidor cambiando el túnel por un dominio propio y la base por una
administrada con respaldos. En una institución real la adopción sería por etapas, sin sustituir de golpe lo que ya funciona.

### Limitaciones

Sin EIS, nómina, facturación ni inventario: el ERP es acotado a propósito. No hay alta de usuarios desde la aplicación. La
evidencia de cierre no incluye firma ni foto. El respaldo es manual, no automático. No se probó con procesos de una
institución real.

## Modelado y Simulación (SIRAG-D) {#simulacion}

### Objetivo de la materia

Entregar un «Simulador de Optimización de Servicios de Cuidado (Agentes/Markov)» que no colapse ante la contingencia: que no
mande al personal por rutas saturadas ni atienda primero lo cercano antes que lo grave.

### Qué hicimos

SIRAG-D simula semanas completas de operación de las {{ seed.institutions }} instituciones **con el mismo código de asignación
que la aplicación**, de modo que sus conclusiones valen para la lógica de asignación de la aplicación (no para una institución real, que no
se ha probado). Compara cinco políticas en tres escenarios
(normal, contingencia en el oriente y contingencia con bloqueo en Iztapalapa):

| Política | Cómo asigna |
|---|---|
| Despacho humano | Una persona asigna con un retraso de {{ cfg.human_delay }}, en orden de llegada (modelo de cómo se trabaja hoy) |
| Más cercano | La persona más cercana, en orden de llegada: el simulador que describe el incidente |
| Prioridad por riesgo | La cola se ordena por prioridad, riesgo del paciente y espera |
| Riesgo + tráfico | Lo anterior, eligiendo por tiempo de viaje con el tráfico de la hora |
| Enlaza con límite de tiempo | Lo anterior, con aprobación humana de lo urgente, límite de {{ cfg.auto_apply_after }} y reserva del candidato: como opera la aplicación |

### Método

- **Eventos discretos** con SimPy y **agentes**: cada paciente tiene una **cadena de Markov** por hora (estable, en riesgo,
  crisis); la probabilidad de pasar de estable a en riesgo es {{ cfg.markov_stable_to_at_risk }} por hora, multiplicada por su
  riesgo y por el efecto del PM2.5 (supuestos calibrados).
- **Diseño experimental:** {{ cfg.replications }} réplicas de {{ cfg.horizon_days }} días por combinación ({{ sim.runs_main }}
  corridas) con números aleatorios comunes, de modo que las comparaciones son pareadas.
- **Estadística:** intervalos de confianza del {{ cfg.confidence }}; Friedman y Wilcoxon con corrección de Holm, porque las
  muestras son pareadas y no normales.
- **Validación:** con las reglas anteriores, el modelo reproduce el «sin atender» del historial en servicios cortos
  ({{ sim.val_sim_short_pct }} simulado contra {{ sim.val_real_short_pct }} real); en turnos largos difiere y se sabe por qué.
- **Sensibilidad:** {{ sim.runs_sensitivity }} corridas adicionales que mueven un supuesto a la vez.

### Resultados

**La simulación nos dijo cómo asignar.** Priorizar por riesgo baja la espera p90 de lo urgente de
{{ sim.normal.human_dispatcher.high_wait_p90_min }} a {{ sim.normal.risk_priority.high_wait_p90_min }} minutos
({{ test.normal.high_wait_p90_min.risk_priority.p }}). El tráfico casi no agrega. Enlaza con el límite de tiempo, como opera
hoy, queda en {{ sim.normal.vela_timeout.high_wait_p90_min }} minutos.

{{ grafica sirag }}

El límite de tiempo importa cuando coordinación tarda en aprobar: con una aprobación de {{ sens.approval_delay.5-15.label }},
el límite de {{ cfg.auto_apply_after }} y la reserva mantienen la espera en
{{ sens.approval_delay.5-15.vela_timeout.high_wait_p90_min }} minutos, contra
{{ sens.approval_delay.5-15.risk_plus_live_traffic.high_wait_p90_min }} sin ellos. Ese hallazgo cambió el producto: en una
corrida anterior (21 de noviembre de 2026), con coordinación lenta, Enlaza sin límite quedaba peor que el despacho humano
({{ hist.sens_antes_espera }}). En el escenario del incidente (contingencia con bloqueo), la política «más cercano» tiene una
espera p90 de {{ sim.contingency_east_roadblocks.nearest.high_wait_p90_min }} minutos contra
{{ sim.contingency_east_roadblocks.vela_timeout.high_wait_p90_min }} de Enlaza. El «sin atender»
({{ sim.normal.vela_timeout.unattended_pct }}) es igual con todas las políticas: lo limita el personal disponible, no el despachador.

**Resultados por escenario** (promedio de {{ cfg.replications }} réplicas; despacho humano contra Enlaza con límite de tiempo):

| Escenario | Espera p90 de lo urgente (min) | Crisis atendidas en menos de una hora | Sin atender | Horas extra por semana |
|---|---|---|---|---|
| Normal | {{ sim.normal.human_dispatcher.high_wait_p90_min }} → {{ sim.normal.vela_timeout.high_wait_p90_min }} | {{ sim.normal.human_dispatcher.crisis_under_60_pct }} → {{ sim.normal.vela_timeout.crisis_under_60_pct }} | {{ sim.normal.human_dispatcher.unattended_pct }} → {{ sim.normal.vela_timeout.unattended_pct }} | {{ sim.normal.human_dispatcher.overtime_hours }} → {{ sim.normal.vela_timeout.overtime_hours }} |
| Contingencia en el oriente | {{ sim.contingency_east.human_dispatcher.high_wait_p90_min }} → {{ sim.contingency_east.vela_timeout.high_wait_p90_min }} | {{ sim.contingency_east.human_dispatcher.crisis_under_60_pct }} → {{ sim.contingency_east.vela_timeout.crisis_under_60_pct }} | {{ sim.contingency_east.human_dispatcher.unattended_pct }} → {{ sim.contingency_east.vela_timeout.unattended_pct }} | {{ sim.contingency_east.human_dispatcher.overtime_hours }} → {{ sim.contingency_east.vela_timeout.overtime_hours }} |
| Contingencia con bloqueo | {{ sim.contingency_east_roadblocks.human_dispatcher.high_wait_p90_min }} → {{ sim.contingency_east_roadblocks.vela_timeout.high_wait_p90_min }} | {{ sim.contingency_east_roadblocks.human_dispatcher.crisis_under_60_pct }} → {{ sim.contingency_east_roadblocks.vela_timeout.crisis_under_60_pct }} | {{ sim.contingency_east_roadblocks.human_dispatcher.unattended_pct }} → {{ sim.contingency_east_roadblocks.vela_timeout.unattended_pct }} | {{ sim.contingency_east_roadblocks.human_dispatcher.overtime_hours }} → {{ sim.contingency_east_roadblocks.vela_timeout.overtime_hours }} |

La diferencia en crisis atendidas en menos de una hora no es significativa: las crisis de noche dependen de que haya
personal de turno. El bloqueo pesa más que el aire porque alarga los traslados y las horas extra.

**Análisis de sensibilidad** (escenario normal, espera p90 de lo urgente en minutos; un supuesto a la vez):

| Supuesto que se mueve | Despacho humano | Riesgo + tráfico, sin límite | Enlaza con límite y reserva |
|---|---|---|---|
| Coordinación aprueba al instante ({{ sens.approval_delay.0-0.label }}) | {{ sens.approval_delay.0-0.human_dispatcher.high_wait_p90_min }} | {{ sens.approval_delay.0-0.risk_plus_live_traffic.high_wait_p90_min }} | {{ sens.approval_delay.0-0.vela_timeout.high_wait_p90_min }} |
| Coordinación tarda {{ sens.approval_delay.1-5.label }} | {{ sens.approval_delay.1-5.human_dispatcher.high_wait_p90_min }} | {{ sens.approval_delay.1-5.risk_plus_live_traffic.high_wait_p90_min }} | {{ sens.approval_delay.1-5.vela_timeout.high_wait_p90_min }} |
| Coordinación tarda {{ sens.approval_delay.5-15.label }} | {{ sens.approval_delay.5-15.human_dispatcher.high_wait_p90_min }} | {{ sens.approval_delay.5-15.risk_plus_live_traffic.high_wait_p90_min }} | **{{ sens.approval_delay.5-15.vela_timeout.high_wait_p90_min }}** |
| Riesgo de crisis al doble | {{ sens.risk_multiplier.2.human_dispatcher.high_wait_p90_min }} | {{ sens.risk_multiplier.2.risk_plus_live_traffic.high_wait_p90_min }} | {{ sens.risk_multiplier.2.vela_timeout.high_wait_p90_min }} |
| Riesgo de crisis al triple | {{ sens.risk_multiplier.3.human_dispatcher.high_wait_p90_min }} | {{ sens.risk_multiplier.3.risk_plus_live_traffic.high_wait_p90_min }} | {{ sens.risk_multiplier.3.vela_timeout.high_wait_p90_min }} |

La sensibilidad también midió el personal: contratar donde está el cuello de botella baja el «sin atender» de
{{ sens.extra_staff.current.vela_timeout.unattended_pct }} a {{ sens.extra_staff.targeted.vela_timeout.unattended_pct }}, y cumplir
la jornada nocturna legal pide {{ sens.extra_staff.night_legal.vela_timeout.staff }} personas en lugar de
{{ sens.extra_staff.current.vela_timeout.staff }}, sin empeorar la espera. Ese costo es de la institución y Enlaza lo informa.

![Pantalla de simulación de Enlaza: el hallazgo que cambió el producto, explicado para Dirección.](docs/biblia/capturas/tarjeta_simulacion_02.png){.ancho}

**Respuesta al dilema del incidente** (ceder el control a despachadores humanos o recalibrar en caliente con variables no
validadas): ni una cosa ni la otra. La asignación automática usa reglas ya validadas en simulación, coordinación aprueba lo
delicado y la contingencia propone, no impone. Todo el experimento corre fuera de línea, más rápido que el tiempo real
({{ sim.elapsed_s }} segundos para todas las corridas), y solo escribe resultados; la aplicación usa siempre el reloj real.

### Limitaciones

Las probabilidades de salud son supuestos; el efecto del aire viene de estudios diarios aplicado por hora; el tráfico es un
promedio por hora, no en vivo, y las distancias son línea recta por un factor; el despacho humano es un modelo simplificado;
cada réplica dura una semana y no capta efectos de largo plazo.

## Cómputo Cognitivo (Enlaza Voz) {#voz}

### Objetivo de la materia

Entregar un «Asistente Cognitivo por Voz y Clasificador de Riesgo (NLP/TensorFlow)» que traduzca señales del habla en
alertas operativas medibles, con modelo local, nivel de urgencia y de confianza, y revisión de sesgos.

### Qué hicimos

Enlaza Voz (antes ORACLE-Voz) recibe una nota de voz o un texto y lo procesa en cuatro pasos:

1. **Reconocimiento de voz:** faster-whisper, modelo {{ mod.whisper_modelo }} cuantizado en {{ mod.whisper_tipo }}, en CPU; una
   nota de unos diez segundos tarda {{ voz.t_transcribe_10 }}.
2. **Reglas** de signos de alarma: {{ cfg.emergency_categories }} categorías y {{ cfg.emergency_patterns }} patrones. Una regla
   siempre marca emergencia.
3. **Clasificador** de Keras/TensorFlow (rutina, urgente, emergencia) con dos vistas del texto: palabras y fragmentos de
   letras, que resisten errores de dedo; {{ mod.clasificador_parametros }} parámetros. Puede subir el nivel, nunca bajar una regla.
4. **Modelo de lenguaje local** {{ mod.llm_nombre }} con Ollama (temperatura {{ mod.llm_temperatura }}): escribe un reporte para
   el médico en un formato fijo, con filtro de frases prohibidas. **Nunca diagnostica** y nunca dice que algo no es una
   emergencia; la pantalla de emergencia sale antes que él.

### Método

Se separaron los datos para no engañarse: {{ ref.triage_phrases }} frases sintéticas para entrenar, validar y probar; un
conjunto externo de {{ ref.external_phrases }}; y un **holdout a ciegas** de {{ ref.holdout_phrases }} frases escritas por un
agente que no vio las reglas ni los otros conjuntos, guardado en Git antes de evaluarse una sola vez. La métrica principal es
la sensibilidad de emergencia del sistema completo; las falsas alarmas por cada 100 notas se reportan aparte.

### Resultados

| Conjunto | Sensibilidad de emergencia | Falsas alarmas por 100 notas | F1 macro |
|---|---|---|---|
| Prueba interna (contaminada) | {{ voz.internal_test.sens }} | {{ voz.internal_test.fa100 }} | {{ voz.internal_test.f1 }} |
| Externo | {{ voz.external.sens }} | {{ voz.external.fa100 }} | {{ voz.external.f1 }} |
| **Holdout a ciegas** | **{{ voz.holdout.sens }}** | **{{ voz.holdout.fa100 }}** | {{ voz.holdout.f1 }} |

En el holdout, el sistema detectó {{ voz.holdout.sens }} de las emergencias; solo con reglas habría sido {{ voz.holdout.sens_rules }}.
El clasificador encontró {{ vozb.holdout.emerg_only_classifier }} emergencias que ninguna regla vio, pero también causó
{{ vozb.holdout.false_by_classifier }} falsas alarmas de {{ vozb.holdout.non_emergencies }} frases que no eran emergencia. Por eso el
equipo decidió los dos niveles: la pantalla roja ({{ vozb.holdout.red }} en el holdout, {{ vozb.holdout.red_false }} falsas) y el
aviso ámbar con revisión humana ({{ vozb.holdout.amber }}, {{ vozb.holdout.amber_false }} falsas). Un segundo modelo preentrenado
bajó las falsas alarmas a {{ vozv2.v2.fa100 }}, pero su sensibilidad cayó a {{ vozv2.v2.sens }}; la regla de adopción, escrita
antes de ver el resultado, no se cumplió y no se adoptó.

<div class="pair" markdown="1">

![Pantalla roja: una regla detectó un signo de alarma.](docs/presentacion/capturas/voz_emergencia_911.png){.ancho}

![Aviso ámbar: solo el clasificador sospechó; coordinación revisa.](docs/presentacion/capturas/voz_ambar_falsa_alarma.png){.ancho}

</div>

**Tiempos medidos en la laptop del equipo** y respuesta al incidente «el filtro del silencio» (precisión que cae de
{{ doc.voz_precision_antes }} a {{ doc.voz_precision_despues }} fuera de la Ciudad de México):

| Paso | Tiempo |
|---|---|
| Transcribir una nota de diez, treinta y sesenta segundos | {{ voz.t_transcribe_10 }} · {{ voz.t_transcribe_30 }} · {{ voz.t_transcribe_60 }} |
| Clasificar el texto | {{ mod.clasificador_ms }} |
| Reporte del modelo de lenguaje (GPU integrada) | {{ mod.llm_gpu_reporte }} |

Como el reporte tarda, nada urgente lo espera: la pantalla de emergencia y la alerta salen al clasificar. Ante el incidente,
la postura del equipo es no desplegar el asistente donde no se ha medido su error por grupo lingüístico; mientras, funcionaría
solo con reglas, con el botón «No hablo español / Pedir que alguien me llame» y con la advertencia visible. El nivel de confianza
del clasificador se muestra al médico (con consentimiento de datos de salud), nunca a la familia.

### Limitaciones

Las falsas alarmas son altas: {{ voz.holdout.fa100 }} por cada 100 notas, y **no se cumple la meta de menos de
{{ rep.voz_meta_fa100 }}**. Las frases son sintéticas; la evaluación con frases del equipo está pendiente. Whisper se midió con
voz sintética, no con personas mayores reales. No se evaluó con hablantes de lenguas originarias: el equipo no desplegaría el
asistente en otras regiones sin medir antes su error por grupo. Enlaza no intenta detectar deterioro cognitivo ni ansiedad.

## Visualización (Panorama-AM) {#visualizacion}

### Objetivo de la materia

Entregar un «Dashboard de Monitoreo Territorial y Temporal» que evite el «espejismo del promedio» del incidente: un semáforo
por alcaldía que se quedó en ámbar mientras un clúster de colonias tenía un aumento de {{ doc.vis_alertas }} en alertas graves.

### Qué hicimos

Panorama-AM es el tablero analítico de Enlaza, con vistas de operación, población, aire, tráfico y simulación; se suma el
tablero en vivo de coordinación y el mapa de contingencia por estación. Coordinación ve solo su institución y Dirección ve todas.
El cálculo de cada indicador está en Python (la API); la interfaz, en React con ECharts y MapLibre, solo dibuja.

### Método

Cada tarjeta sigue la misma jerarquía: **pregunta → número grande → gráfica → fuente → «Ver como tabla»**. Siempre se compara
contra una referencia (línea base, ENSANUT, umbral oficial, despacho humano con intervalos de confianza). Con menos de
{{ code.min_visits_rate }} el tablero dice «Datos insuficientes» en lugar de un porcentaje engañoso, y los grupos de menos de
{{ code.small_cell }} se ocultan. La contingencia usa umbrales absolutos por estación, no promedios anuales. Accesibilidad:
tipografía Atkinson Hyperlegible, contraste WCAG AA comprobado con un script, paleta validada para daltonismo y ningún estado
comunicado solo con color (siempre ícono y palabra).

![Panorama-AM, vista de población: dónde vive la población de 60 años o más con más riesgo, con su fuente y la opción de verlo como tabla.](docs/biblia/capturas/tarjeta_poblacion_01.png){.media}

| Vista o pantalla | Pregunta que responde | Referencia con la que compara |
|---|---|---|
| Operación (MIS) | ¿Estamos cumpliendo? ¿Cómo va la carga del personal? ¿Quién espera más? | Línea base antes de Enlaza |
| Población | ¿Dónde vive la población de 60 años o más con más riesgo? ¿Qué enfermedades pesan más? | ENSANUT y ENASEM |
| Aire | ¿Cómo está el aire y cuándo se activa una contingencia? | Umbrales del programa de contingencias |
| Tráfico | ¿Cuándo es peor el tráfico? | Índice de TomTom |
| Simulación (DSS) | ¿Qué política de asignación conviene? ¿Las diferencias son reales o azar? | Despacho humano, con intervalos de confianza |
| Tablero en vivo | ¿Qué pasa ahora y quién espera más? | Prioridad y espera de cada solicitud |

**Principios de narrativa de datos.** Innegociables: no esconder lo localizado dentro de un promedio, decir de dónde sale cada
número, no mostrar un porcentaje sin datos suficientes, nada comunicado solo con color y comparar contra una referencia.
Negociables: la estética, la simplicidad visual y cuántas gráficas caben en la primera vista. Se evitaron los recursos que
engañan: nada de doble eje, barras siempre desde cero y una rampa de un solo tono para el mapa.

<div class="pair" markdown="1">

![Operación: puntualidad contra la línea base; con pocas visitas el tablero dice «datos insuficientes» en lugar de un porcentaje.](docs/biblia/capturas/tarjeta_operacion_05.png){.ancho}

![Contingencia por estación: cada estación con forma y palabra; la alcaldía se sombrea si una sola estación llega a Fase I.](docs/biblia/capturas/tarjeta_contingencia_02.png){.ancho}

</div>

### Resultados

La aplicación tiene {{ repo.pages }} pantallas que siguen las mismas reglas y se leen igual en un proyector que en un celular.
El mapa de contingencia marca cada una de las {{ ref.air_stations }} estaciones con forma y palabra, y basta una estación en
Fase I para sombrear su alcaldía; el tablero de coordinación muestra cada solicitud en espera, no un promedio.

### Limitaciones

La coropleta de población es por alcaldía (no por colonia) y no hay detección automática de clústeres. No se probó con
lectores de pantalla ni con personas mayores reales. Los mapas con calles dependen de internet. Las gráficas de la simulación
muestran la corrida guardada, no se recalculan en vivo.

## Emprendimiento (modelo de negocio) {#negocio}

### Objetivo de la materia

Entregar un «Plan de Negocios Viable y Canvas de la Startup» con propuesta de valor sostenible, finanzas realistas, precios
asequibles y una respuesta honesta a la presión de prometer un escalamiento nacional.

### Qué hicimos

Enlaza se vende como SaaS a la institución (la familia no paga): {{ seed.subscription_plans }} planes por tamaño —Básico
({{ neg.plan_basic_price }} pesos al mes, hasta {{ seed.plan_limit_basic }} pacientes), Profesional ({{ neg.plan_professional_price }},
hasta {{ seed.plan_limit_professional }}) e Institucional ({{ neg.plan_institutional_price }})—, todos supuestos. Con el plan lleno
cuesta {{ bm.per_patient_basic }} o {{ bm.per_patient_professional }} al mes por paciente. La página de negocio de la aplicación
calcula el modelo en vivo y deja mover cada supuesto.

| Bloque del Canvas | Enlaza |
|---|---|
| Segmento de clientes | Residencias, centros de día y redes de enfermería a domicilio privadas; después, centros de día públicos |
| Propuesta de valor | Asignación automática con aprobación humana, tablero en vivo, aviso de emergencias por voz, cumplimiento legal y trazabilidad |
| Canales | Venta directa a coordinación y dirección de cada institución; piloto por etapas |
| Relación con clientes | Suscripción mensual con soporte; la familia usa la aplicación sin costo |
| Fuentes de ingreso | Suscripción por tamaño de institución; plan Gobierno como supuesto |
| Recursos y actividades clave | Plataforma, despachador validado en simulación, datos de referencia públicos, soporte |
| Socios clave | Instituciones piloto, proveedores de nube, fuentes de datos abiertos (INEGI, SEDEMA) |
| Estructura de costos | Sueldos de los fundadores, hospedaje en la nube, soporte y adquisición de clientes |

### Método

Modelo financiero mensual a cinco años sobre un archivo de supuestos donde cada valor tiene fuente o dice «supuesto»: ingreso
promedio de {{ bm.arpa1 }} al mes por institución el primer año, costo fijo de {{ bm.fixed1 }} al mes, abandono mensual de
{{ neg.monthly_churn }} %, costo de adquisición de {{ bm.cac }}. Indicadores: punto de equilibrio, VPN al {{ bm.rate_25 }}, TIR,
LTV/CAC e inversión necesaria (déficit máximo de caja). Mercado contado en el DENUE y tres escenarios lado a lado.

### Resultados

LTV/CAC de {{ bm.ltv_cac }}: cada cliente vale mucho más de lo que cuesta conseguirlo. Pero el **escenario base** tiene VPN al
{{ bm.rate_25 }} **negativo ({{ bm.sc.base.npv25 }})** y pediría quedarse con {{ bm.sc.base.share_cdmx }} de los establecimientos
privados de la Ciudad de México. El **escenario recomendado** limita la participación por entidad, crece por regiones y agrega
un plan Gobierno: VPN {{ bm.sc.recommended.npv25 }}, TIR {{ bm.sc.recommended.tir }}, inversión {{ bm.sc.recommended.investment }}
y equilibrio en el mes {{ bm.sc.recommended.breakeven }}. **Supone** el plan Gobierno y que los fundadores cobran el
{{ neg.founder_salary_year1_recommended }} % del sueldo el primer año; sin el plan Gobierno sería {{ bm.rec_wo_gov }}, sin el recorte
{{ bm.rec_wo_cut }} y **sin ambos, {{ bm.rec_wo_both }}**.

| Año | Instituciones al cierre (escenario base) | Utilidad del año |
|---|---|---|
| Año uno | {{ bm.y1.customers }} | {{ bm.y1.profit }} |
| Año dos | {{ bm.y2.customers }} | {{ bm.y2.profit }} |
| Año tres | {{ bm.y3.customers }} | {{ bm.y3.profit }} |
| Año cuatro | {{ bm.y4.customers }} | {{ bm.y4.profit }} |
| Año cinco | {{ bm.y5.customers }} | {{ bm.y5.profit }} |

Unidad económica: margen de {{ bm.margin }} al mes por institución, vida promedio de {{ bm.lifetime }}, LTV de {{ bm.ltv }}
contra CAC de {{ bm.cac }}, recuperado en {{ bm.cac_payback }}. Punto de equilibrio estático: {{ bm.breakeven_static }}; con el
modelo mes a mes, el escenario base deja de perder dinero en el mes {{ bm.breakeven_month }}. A una tasa de {{ bm.rate_15 }} su VPN
sería {{ bm.npv_15 }}; a {{ bm.rate_25 }}, {{ bm.npv_25 }}; a {{ bm.rate_35 }}, {{ bm.npv_35 }}: el resultado depende de la tasa.

![Comparación de los escenarios base, conservador y recomendado en la página de negocio de Enlaza.](docs/biblia/capturas/tarjeta_negocio_07.png){.grande}

### Limitaciones

No hay entrevistas a clientes ni prueba de disposición a pagar; precios, mezcla de planes, abandono, costo de adquisición y
crecimiento son supuestos. El plan Gobierno no tiene precio de referencia público. No se calculó un retorno social en pesos.
Cifras en pesos nominales, antes de impuestos y sin IVA.

## Práctica Profesional {#practica}

### Objetivo de la materia

Entregar el «Diagnóstico de Campo, Protocolo de Ética y Práctica Profesional», y responder al incidente del consentimiento
firmado por conveniencia para personas con demencia, con presión para omitir el protocolo.

### Qué hicimos

- **Consentimientos:** tres tipos separados (voz, visita a domicilio, datos de salud), con vigencia, quién firmó y el
  asentimiento de la persona; {{ seed.consents }} en la semilla. La **API bloquea** la función si falta el consentimiento del
  tipo correcto, y el asentimiento «no» bloquea la voz. Sin permiso de datos de salud, el despachador y la contingencia no los usan.
- **Privacidad (LFPDPPP de 2025):** aviso de privacidad, datos sensibles minimizados y derechos **ARCO** desde la aplicación,
  con folio y respuesta en un máximo de {{ neg.arco_response_days }} días hábiles.
- **Bitácora:** lecturas de expedientes, asignaciones, aprobaciones, decisiones de contingencia e intentos bloqueados, de solo agregar.
- **Ley Federal del Trabajo:** descanso semanal (art. 69), tipo y máximo de jornada (arts. 60 y 61: {{ code.max_day }} diurna,
  {{ code.max_mixed }} mixta, {{ code.max_night }} nocturna) y relevos. Los {{ seed.night_12h }} turnos nocturnos de doce horas de la
  plantilla **se marcan como alerta, no se corrigen**: Enlaza informa y la institución decide.
- **Ética de la IA:** avisa pero no decide; prefiere una falsa alarma a una emergencia perdida; no diagnostica; lo delicado lo
  aprueba una persona.

### Método y uso de IA en el desarrollo

El equipo definió el problema, el diseño, las reglas del proyecto, todas las decisiones y la revisión de cada cambio. **La mayor
parte del código, las pruebas y la documentación técnica la escribió un asistente de programación con IA (Claude Code)** siguiendo
esas reglas escritas, con un pull request por cambio ({{ rep.prs_fusionados }} fusionados), {{ repo.tests_summary }} en el backend y
revisiones en un navegador real. Los commits no llevan una marca automática de IA por decisión del equipo; por eso se declara
aquí. El riesgo de no entender el propio sistema se atendió con material de estudio y ensayos de la defensa.

**Diagnóstico de campo.** Diseño: entrevistas semiestructuradas (ruta cualitativa; Hernández-Sampieri y Mendoza, 2018) a
coordinación de residencias o centros de día, personal de enfermería, geriatría y familias cuidadoras, con consentimiento verbal,
sin nombres ni datos de salud y citando solo por rol y alcaldía. Estado: {{ rep.diagnostico_estado }}. Las hipótesis que debe
confirmar o contradecir —cómo se coordina hoy, si es aceptable la asignación automática con aprobación humana, los precios y el
uso de la voz— siguen sin validar.

**Respuesta al incidente «el consentimiento silenciado».** Ante consentimientos firmados por conveniencia y la presión para
omitir el protocolo, la postura del equipo es detener el procesamiento de esos datos y rediseñar el protocolo, aunque cueste
tiempo: un consentimiento firmado sin informar a la persona no es válido éticamente. El sistema no puede saber si la firma fue
informada —esa es responsabilidad profesional de las personas—, pero sí impide procesar sin consentimiento, obliga a registrar
quién firmó y el asentimiento, y deja todo en la bitácora. Ante la desconfianza del personal de salud, Enlaza no sustituye el
criterio clínico: el médico ve la transcripción y frases textuales, no solo un número.

<div class="pair" markdown="1">

![Bitácora de Dirección: intentos bloqueados en el periodo y usuarios con más bloqueos.](docs/biblia/capturas/tarjeta_bitacora_01.png){.ancho}

![Agenda del personal: día de descanso semanal según la Ley Federal del Trabajo.](docs/biblia/capturas/tarjeta_personal_03.png){.ancho}

</div>

### Resultados y limitaciones

El sistema impide técnicamente omitir el consentimiento y deja rastro de cada decisión automática o humana con su origen
(automática, coordinación o por tiempo). Limitaciones: las plantillas legales no tienen revisión de un abogado; no hay comité
de ética ni evaluación de impacto formal; qué hacer cuando la persona no asiente a una visita lo decide la institución; las
falsas alarmas de voz pueden generar ansiedad en las familias, y el diagnóstico de campo aún no aporta hallazgos.

# Resultados integrados y lecciones {#resultados}

**Un solo sistema, no seis entregables.** La simulación usa el despachador de la operación; la voz crea alertas que el tablero
recibe al instante; Panorama lee la operación; el negocio cuenta servicios coordinados del propio sistema, y la ética está en la
API y en la bitácora. Ese diseño es lo que permite responder al incidente crítico de forma coordinada.

| Pregunta | Respuesta del proyecto |
|---|---|
| ¿Mejora la atención de lo urgente? | Sí, en simulación: de {{ sim.normal.human_dispatcher.high_wait_p90_min }} a {{ sim.normal.risk_priority.high_wait_p90_min }} min de espera p90 al priorizar por riesgo ({{ test.normal.high_wait_p90_min.risk_priority.p }}) |
| ¿Y si coordinación tarda en aprobar? | El límite de {{ cfg.auto_apply_after }} y la reserva: {{ sens.approval_delay.5-15.vela_timeout.high_wait_p90_min }} min contra {{ sens.approval_delay.5-15.risk_plus_live_traffic.high_wait_p90_min }} sin ellos |
| ¿Reduce lo que queda sin atender? | No: {{ sim.normal.vela_timeout.unattended_pct }} con cualquier política; depende del personal disponible |
| ¿Están aisladas las instituciones? | Sí: {{ db.rls_patients_none }} / {{ db.rls_patients_insa }} / {{ db.rls_patients_all }}, comprobado con pruebas |
| ¿Detecta emergencias por voz? | {{ voz.holdout.sens }} en el holdout, con {{ voz.holdout.fa100 }} falsas alarmas por 100 notas |
| ¿Es viable el negocio? | El escenario base no ({{ bm.sc.base.npv25 }}); el recomendado sí ({{ bm.sc.recommended.npv25 }}) solo bajo sus dos supuestos |

**Lecciones.**

1. **Simular antes de decidir cambia el producto.** El límite de tiempo y la reserva de lo urgente no estaban en el diseño
   original: salieron de un análisis de sensibilidad.
2. **La mayor parte de la mejora viene de priorizar por riesgo**, no del tráfico; decirlo así es más útil que atribuirlo todo al algoritmo.
3. **Medir a ciegas evita engañarse.** La prueba interna de voz daba {{ voz.internal_test.sens }}; el holdout mostró el costo real
   en falsas alarmas y llevó a los dos niveles de aviso.
4. **Escribir la regla antes de ver el resultado** permitió rechazar un modelo que parecía mejor por su F1.
5. **La seguridad en la base de datos falla cerrada:** sin institución, cero filas, aunque el código olvide filtrar.
6. **Un número negativo dicho a tiempo es un argumento.** Reconocer el VPN base negativo llevó a un escenario más defendible.
7. **Cada cifra con su fuente** (o marcada como supuesto) hizo posible revisar el proyecto completo.

# Limitaciones y siguientes pasos {#limitaciones}

## Limitaciones {#lim}

- **Datos sintéticos.** Las proporciones se calibraron con el Censo, la ENSANUT y la ENASEM, pero ninguna institución real
  ha usado Enlaza; puntualidad, «sin atender» y carga son del prototipo.
- **Voz.** {{ voz.holdout.fa100 }} falsas alarmas por cada 100 notas (meta: menos de {{ rep.voz_meta_fa100 }}); frases sintéticas;
  sin hablantes reales, sin personas mayores reales y sin español en contacto con lenguas originarias.
- **Simulación.** Probabilidades de salud supuestas, tráfico promedio por hora y despacho humano simplificado.
- **Negocio.** Precios, abandono, costo de adquisición y plan Gobierno son supuestos; sin ellos, el escenario recomendado
  tiene VPN {{ bm.rec_wo_both }}.
- **Trabajo.** Los turnos nocturnos de doce horas de la plantilla exceden el máximo legal; Enlaza los marca como alerta, no los corrige.
- **Diagnóstico de campo** {{ rep.diagnostico_estado }}.
- **Operación.** Corre en una laptop publicada con un túnel; el respaldo es manual; no hay alta de usuarios desde la aplicación.
- **Revisión externa.** Plantillas legales sin abogado, sin comité de ética y reportes del modelo de lenguaje sin revisión clínica.
- **Construcción con IA.** La mayor parte del código la escribió un asistente; la autoría de cada línea no se puede
  reconstruir desde el historial.

## Siguientes pasos {#pasos}

1. **Terminar el diagnóstico de campo** y ajustar la propuesta de valor, los precios y las pantallas con lo que se encuentre.
2. **Piloto con una institución real** por etapas: primero agenda y tablero; después voz y tableros de decisión. Medir
   puntualidad y «sin atender» reales contra la línea base.
3. **Evaluar la voz con frases y voces reales**, recogidas con consentimiento, a ciegas y con la regla de adopción ya escrita;
   medir el error por grupo lingüístico antes de llevarla a otra región.
4. **Bajar las falsas alarmas sin perder emergencias**, sin cambiar la regla de que una regla nunca se baja.
5. **Validar el modelo de negocio** con entrevistas de disposición a pagar y una conversación con compradores públicos.
6. **Llevar la plataforma a la nube** (ya presupuestada en el modelo) con respaldos automáticos y cifrados.
7. **Revisión legal y ética externa** de los consentimientos, el aviso de privacidad y el protocolo de asentimiento.

# Referencias {#referencias}

{{ referencias Censo 2020; ENASEM; CONAPO Ciudad de México; Salinas-Rodríguez; INSP; Kloog; Sun; SIMAT; TomTom; DENUE; LFPDPPP; LFT; PP; Hernández-Sampieri; Cairo; Few; Nussbaumer Knaflic; OMS; Muñoz-Basols; Radford et al.; Yang et al.; Ollama; SimPy; TensorFlow; Keras; PostgreSQL; FastAPI; faster-whisper }}
