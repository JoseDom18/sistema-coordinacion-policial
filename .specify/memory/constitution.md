<!--
Sync Impact Report
- Version change: (plantilla sin versión) → 1.0.0
- Modified principles:
  - [PRINCIPLE_1_NAME] → I. Stack Tecnológico Pragmático y Local-First
  - [PRINCIPLE_2_NAME] → II. Restricción de Alcance (Anti-Sobreingeniería)
  - [PRINCIPLE_3_NAME] → III. Ética y Privacidad Innegociables
  - [PRINCIPLE_4_NAME] → IV. Calidad y Organización del Código
  - [PRINCIPLE_5_NAME] → (eliminado; el proyecto define exactamente 4 principios)
- Added sections:
  - Contexto Académico y Propósito del MVP
  - Criterios de Cumplimiento Técnicos
  - Governance (procedimiento de enmienda, versionado y revisión)
- Removed sections:
  - Ninguna sección nombrada previa; se sustituyen placeholders de plantilla
- Follow-up TODOs: ninguno
-->

# Constitución del Sistema Cloud de Coordinación Policial y Prevención Comunitaria (Villahermosa)

## Core Principles

### I. Stack Tecnológico Pragmático y Local-First

El MVP MUST ejecutarse de punta a punta en un entorno local reproducible.
El lenguaje principal MUST ser Python 3.11+ con entorno virtual (`venv` o `uv`)
y tipado estático obligatorio en módulos de dominio (anotaciones de tipos
verificables). La base de datos MUST ser PostgreSQL con extensión PostGIS e
índices espaciales GiST, levantada obligatoriamente mediante Docker Compose;
queda prohibido asumir una instalación PostGIS "manual" no documentada como
única vía de arranque. La capa geoespacial y de IA MUST incluir, como mínimo:
Uber H3 (`h3`), ST-DBSCAN, Random Forest / XGBoost (`scikit-learn`, `xgboost`),
red híbrida CNN-LSTM (PyTorch), análisis de rezago espacial (Moran's I) y
métricas de evaluación PAI y PEI. La interfaz del MVP MUST ser un dashboard
interactivo en Streamlit con mapas geoespaciales (PyDeck o Folium) que combine
visualización analítica policial y un formulario simulador de denuncia ciudadana
anónima. Rationale: priorizar un stack demostrable en clase, reproducible entre
equipos y alineado al marco teórico del anteproyecto sin fricción de despliegue.

### II. Restricción de Alcance (Anti-Sobreingeniería)

La prioridad absoluta MUST ser que el pipeline de datos, los algoritmos de IA
y el mapa corran localmente con el mínimo de comandos (idealmente:
levantar PostGIS, instalar dependencias, generar datos, entrenar/evaluar y
abrir Streamlit). En esta fase quedan FUERA DE ALCANCE: aplicaciones móviles
nativas (Android/iOS), microservicios complejos y despliegues en la nube
(AWS/GCP u equivalentes). El repositorio MUST incluir un generador de datos
sintéticos georreferenciados dentro del área urbana de Villahermosa, Tabasco,
suficiente para entrenar, probar y demostrar el sistema sin depender de APIs
gubernamentales externas. Cualquier ampliación de alcance MUST justificarse
como enmienda constitucional o como especificación de fase posterior, no como
desviación silenciosa del MVP. Rationale: el entregable académico de
Fundamentos de Inteligencia Artificial valora el motor espacial/predictivo
funcionando, no la infraestructura de producto a escala.

### III. Ética y Privacidad Innegociables

Todo reporte ciudadano MUST atravesar una capa de K-anonimato espacial
(geomasking Voronoi / desplazamiento controlado) ANTES de persistirse en
base de datos o de visualizarse en mapas. El motor predictivo MUST entrenarse
únicamente con delitos de alto impacto: homicidios dolosos, incidentes con
armas de fuego y robo violento de vehículos. Queda estrictamente PROHIBIDO
usar variables demográficas, socioeconómicas o infracciones menores como
características de entrenamiento o ranking de riesgo, para evitar bucles de
retroalimentación y sesgos discriminatorios. El sistema MUST diseñarse y
documentarse siempre como herramienta de soporte visual a decisiones humanas;
NUNCA como automatizador de arrestos, órdenes policiales o sanciones. Las
salidas del modelo MUST presentarse como estimaciones probabilísticas
revisables, no como verdades operativas. Rationale: la legitimidad académica
y ciudadana del proyecto depende de privacidad demonstrable y de no reproducir
sesgos de vigilancia sobre comunidades vulnerables.

### IV. Calidad y Organización del Código

La arquitectura MUST ser modular y separar, como mínimo, estos paquetes o
capas: (1) ingesta / generador de datos sintéticos; (2) capa espacial
(PostGIS + H3 + geomasking); (3) detección (ST-DBSCAN); (4) predicción
(XGBoost + CNN-LSTM + procesos de Hawkes); (5) visualización (Streamlit).
Código fuente, comentarios y documentación de desarrollo MUST estar en
español. El repositorio MUST incluir pruebas unitarias básicas que verifiquen
al menos: geomasking (K-anonimato espacial), indexación H3 y cálculo de
métricas PAI/PEI. Los módulos de dominio MUST preferir interfaces claras y
funciones puras donde sea razonable, de modo que el dashboard sea un cliente
delgado sobre el pipeline, no el lugar donde vive la lógica de IA.
Rationale: modularidad y pruebas mínimas permiten demostrar el motor en clase,
revisar ética/privacidad con evidencia y evitar un monolito Streamlit opaco.

## Contexto Académico y Propósito del MVP

Este proyecto responde al anteproyecto institucional de la Universidad
Tecnológica de Tabasco (asignatura Fundamentos de Inteligencia Artificial):
coordinación policial y prevención comunitaria centradas en Villahermosa,
Tabasco, ante alta percepción de inseguridad y desconfianza ciudadana. El MVP
gobernado por esta constitución materializa el núcleo técnico del marco teórico
(PostGIS/GiST, H3, ST-DBSCAN, Hawkes, ensambles y CNN-LSTM, PAI/PEI, ética
espacial) en un entorno local demostrable. Objetivos de producto a largo plazo
(app móvil nativa, nube productiva, enlace institucional en tiempo real)
pertenecen a fases posteriores y NO invalidan las restricciones de esta
constitución mientras el alcance sea el MVP académico.

## Criterios de Cumplimiento Técnicos

Un incremento se considera conforme a la constitución solo si cumple TODO lo
siguiente aplicable a su cambio:

- Arranque local documentado: Docker Compose para PostGIS + entorno Python
  reproducible + comandos mínimos para demo.
- Ningún reporte ciudadano llega a persistencia o mapa sin geomasking previo.
- Ningún entrenamiento predictivo incorpora features demográficas,
  socioeconómicas o de infracciones menores.
- Los mapas y paneles presentan riesgo/pronóstico como apoyo a decisión humana,
  con lenguaje que no implique acción policial automatizada.
- Los cambios en geomasking, H3 o PAI/PEI incluyen o actualizan pruebas
  unitarias básicas correspondientes.
- El código y la documentación tocados permanecen en español y respetan la
  separación modular declarada.

## Governance

Esta constitución prevalece sobre preferencias ad hoc de implementación,
snippets de tutoriales y expansiones de alcance no especificadas. Toda
enmienda MUST: (1) documentar el cambio de principio o sección; (2) actualizar
`CONSTITUTION_VERSION` con semver (MAJOR: eliminación/redefinición incompatible
de principios; MINOR: nuevo principio o guía materialmente expandida; PATCH:
aclaraciones sin cambio normativo); (3) registrar `Last Amended` en formato
ISO `YYYY-MM-DD`; (4) incluir Sync Impact Report temporal en el diff para
revisión humana antes del commit definitivo. Las revisiones de código,
especificaciones (`/speckit-specify`), planes y tareas MUST verificar
cumplimiento de los cuatro principios; cualquier excepción MUST quedar
explícita en la especificación de la feature y no en comentarios de código
ocultos. En caso de conflicto entre la propuesta académica amplia (nube, app
móvil) y esta constitución del MVP, prevalece esta constitución hasta que una
enmienda ratificada abra esa fase.

**Version**: 1.0.0 | **Ratified**: 2026-11-27 | **Last Amended**: 2026-11-27
