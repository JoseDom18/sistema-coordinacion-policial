# Feature Specification: MVP Demostrable de Coordinación Policial (Villahermosa)

**Feature Branch**: `001-mvp-demo-policial`

**Created**: 2026-11-27

**Status**: Draft

**Input**: User description: "Construir el MVP demostrable del Sistema de Coordinación Policial y Prevención Comunitaria para Villahermosa, Tabasco, centrado en un flujo interactivo listo para demostración en vivo."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Precarga de escenario realista de Villahermosa (Priority: P1)

Como demostrador académico, necesito iniciar el sistema con un escenario ya cargado de incidentes sintéticos georreferenciados en el área urbana de Villahermosa (últimos 60 días), de modo que la demo comience con mapas y métricas visibles sin depender de APIs gubernamentales externas.

**Why this priority**: Sin datos precargados no hay demo viable; es la base de las demás historias.

**Independent Test**: Ejecutar el procedimiento de arranque documentado y verificar que existen incidentes de alto impacto con patrones de brote y ruido aislado, más atributos urbanos por celda territorial, listos para visualización.

**Acceptance Scenarios**:

1. **Given** un entorno local limpio con la guía de arranque, **When** se ejecuta el procedimiento de preparación (servicio espacial + precarga), **Then** el sistema dispone de un conjunto de incidentes sintéticos dentro del área urbana de Villahermosa correspondientes a los últimos 60 días.
2. **Given** la precarga completada, **When** se inspeccionan los tipos de incidente, **Then** solo existen delitos de alto impacto: homicidio doloso, incidente con arma de fuego y robo violento de vehículo.
3. **Given** la precarga completada, **When** se revisan los patrones espaciales y temporales, **Then** se observan brotes/olas concentrados en zonas concretas junto con incidentes aislados (ruido), y cada celda territorial hexagonal usada en el análisis tiene atributos urbanos (luminarias, paraderos, comercios nocturnos).
4. **Given** la precarga completada, **When** un evaluador abre el panel analítico, **Then** puede visualizar de inmediato el mapa y las métricas sin pasos manuales adicionales de carga de datos.

---

### User Story 2 - Panel policial de análisis y predicción (Priority: P2)

Como analista o mando en demostración, necesito un panel interactivo con mapa de Villahermosa, capas conmutables (calor hexagonal, zonas calientes espaciotemporales ajustables y riesgo predictivo) y métricas auditables, siempre con un aviso claro de que se trata de soporte probabilístico a la decisión humana.

**Why this priority**: Es el valor demonstrable de IA espacial/predictiva para la asignatura; depende de P1 pero entrega el núcleo analítico.

**Independent Test**: Con datos precargados, abrir el panel, conmutar capas, ajustar parámetros de detección de zonas calientes y verificar que las métricas y el aviso ético son visibles.

**Acceptance Scenarios**:

1. **Given** datos precargados, **When** se abre el panel policial, **Then** se muestra un mapa interactivo del área urbana de Villahermosa.
2. **Given** el panel abierto, **When** se activa la capa de calor hexagonal, **Then** los incidentes se visualizan agregados en celdas hexagonales equidistantes (discretización tipo H3) sobre el territorio.
3. **Given** el panel abierto, **When** se activa la capa de zonas calientes, **Then** se distinguen clústeres espaciotemporales reales del ruido descartado, y el usuario puede ajustar distancia espacial, ventana temporal y densidad mínima (eps1, eps2, minPts) viendo el efecto en el mapa.
4. **Given** el panel abierto, **When** se activa la capa de riesgo predictivo, **Then** se muestra un mapa de riesgo estimado para los próximos días producido por el pipeline híbrido (importancia de variables urbanas + contagio espacio-temporal tipo Hawkes + pronóstico secuencial espacial-temporal).
5. **Given** el panel abierto, **When** se consultan las métricas, **Then** son visibles y auditables: PAI, PEI, Moran's I y el ranking de variables urbanas con mayor peso en el modelo de importancia.
6. **Given** cualquier vista del panel, **When** el usuario observa la interfaz, **Then** hay un aviso permanente e inequívoco de que los mapas son soporte probabilístico para decisión humana y nunca órdenes policiales automatizadas.

---

### User Story 3 - Simulador de denuncia anónima con privacidad espacial (Priority: P3)

Como ciudadano en simulación (o demostrador actuando ese rol), necesito reportar un nuevo delito de alto impacto de forma anónima, ver confirmación de que la ubicación exacta fue protegida antes de guardarse, y observar de inmediato el impacto del reporte en el mapa y la detección de zonas calientes.

**Why this priority**: Cierra el flujo vivo de la demo (ingesta ética → actualización analítica); es el diferencial de prevención comunitaria, pero requiere P1 y se refuerza con P2.

**Independent Test**: Enviar un reporte válido desde el formulario, confirmar el mensaje de protección espacial, y verificar que el nuevo evento aparece ofuscado en el mapa con capas de calor y zonas calientes actualizadas.

**Acceptance Scenarios**:

1. **Given** el panel en ejecución, **When** el usuario abre el simulador de denuncia, **Then** puede indicar tipo de delito de alto impacto, ubicación (coordenadas o zona de la ciudad) y fecha/hora.
2. **Given** un formulario completo y válido, **When** el usuario confirma el envío, **Then** el sistema aplica K-anonimato espacial (geomasking / desplazamiento controlado) ANTES de persistir, y muestra una confirmación clara de que la ubicación exacta fue protegida.
3. **Given** un reporte recién guardado, **When** se observan mapa de calor y zonas calientes, **Then** la indexación hexagonal, la detección espaciotemporal y el mapa se refrescan para reflejar el nuevo evento sin reiniciar el sistema.
4. **Given** un intento de reportar un tipo de delito fuera de alto impacto, **When** el usuario intenta enviarlo, **Then** el sistema lo rechaza o no ofrece esa opción, manteniendo el catálogo restringido.

---

### Edge Cases

- ¿Qué ocurre si el servicio de datos espaciales no está disponible al arrancar? El sistema debe fallar con un mensaje claro orientado a seguir la guía de arranque, sin mostrar mapas vacíos como si fueran válidos.
- ¿Qué ocurre si el usuario envía coordenadas fuera del área urbana de Villahermosa? El sistema debe rechazar o advertir y no persistir el reporte.
- ¿Qué ocurre si fecha/hora del reporte están fuera de un rango razonable (futuro lejano o muy anterior a la ventana de análisis)? El sistema debe validar y solicitar corrección.
- ¿Qué ocurre si, tras ajustar eps1/eps2/minPts a valores extremos, no quedan clústeres? El mapa debe mostrar explícitamente “sin zonas calientes / todo ruido” sin error críptico.
- ¿Qué ocurre si el geomasking desplaza un punto cerca del borde del área urbana? El punto ofuscado debe permanecer dentro del área válida de análisis.
- ¿Qué ocurre si se intenta reentrenar o mostrar predicción sin suficientes incidentes? El panel debe indicar que el modelo/métricas no están disponibles en lugar de inventar valores.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST ofrecer un procedimiento de arranque local documentado que prepare el almacén espacial y precargue el escenario sintético de Villahermosa.
- **FR-002**: La precarga MUST generar incidentes sintéticos georreferenciados exclusivamente dentro del área urbana de Villahermosa, cubriendo una ventana de los últimos 60 días.
- **FR-003**: Los incidentes del escenario MUST incluir solo delitos de alto impacto: homicidio doloso, incidente con arma de fuego y robo violento de vehículo.
- **FR-004**: El escenario MUST exhibir patrones espaciotemporales realistas: al menos un brote/ola concentrado y ruido aislado.
- **FR-005**: Cada celda hexagonal de análisis MUST disponer de atributos urbanos no demográficos: luminarias, paraderos y comercios nocturnos.
- **FR-006**: El panel policial MUST mostrar un mapa interactivo de Villahermosa con capas conmutables independientes.
- **FR-007**: Una capa MUST visualizar densidad/calor agregada en hexágonos de discretización territorial equidistante (H3).
- **FR-008**: Una capa MUST visualizar zonas calientes detectadas por agrupamiento espaciotemporal por densidad (ST-DBSCAN), diferenciando clústeres de ruido, con controles de distancia espacial, ventana temporal y densidad mínima.
- **FR-009**: Una capa MUST visualizar riesgo predictivo para un horizonte de los próximos 7 días, producido por un pipeline híbrido que combine: (a) ranking de importancia de variables urbanas, (b) modelado de contagio/casi-repetición espaciotemporal y (c) pronóstico secuencial que incorpore estructura espacial y memoria temporal. El marco teórico del curso exige que estas capacidades correspondan, respectivamente, a ensambles Random Forest/XGBoost, procesos de Hawkes y red híbrida CNN-LSTM.
- **FR-010**: El panel MUST mostrar métricas auditables orientadas a evaluación predictiva y espacial: Índice de Precisión de Predicción (PAI), Índice de Eficiencia de Predicción (PEI), estadístico de rezago espacial Moran's I y ranking de variables urbanas por importancia.
- **FR-011**: El panel MUST mostrar de forma permanente un aviso de que las visualizaciones son soporte probabilístico a decisión humana y no órdenes automatizadas.
- **FR-012**: El sistema MUST incluir un simulador de denuncia anónima que capture tipo de delito de alto impacto, ubicación y fecha/hora.
- **FR-013**: Antes de persistir cualquier denuncia, el sistema MUST aplicar K-anonimato espacial mediante geomasking (desplazamiento controlado / Voronoi) y MUST confirmar al usuario que la ubicación exacta fue protegida.
- **FR-014**: Tras persistir una denuncia válida, el sistema MUST actualizar indexación hexagonal, recalcular detección de zonas calientes y refrescar el mapa de calor en la misma sesión de demostración.
- **FR-015**: El sistema MUST rechazar o impedir el uso de variables demográficas, socioeconómicas o infracciones menores en entrenamiento, ranking de riesgo o capas de predicción.
- **FR-016**: El repositorio MUST incluir pruebas automatizadas básicas que verifiquen geomasking, indexación hexagonal H3 y cálculo de PAI/PEI, y dichas pruebas MUST pasar en el estado entregable del MVP.
- **FR-017**: Quedan fuera de este MVP: aplicaciones móviles nativas, microservicios distribuidos y despliegue en nube pública.

### Key Entities

- **Incidente de alto impacto**: Evento criminal con tipo (homicidio doloso, arma de fuego, robo violento de vehículo), momento temporal y ubicación; la ubicación persistida es siempre la versión ofuscada tras geomasking cuando el origen es denuncia simulada.
- **Celda territorial hexagonal**: Unidad de agregación espacial del análisis; contiene conteos/riesgo e atributos urbanos (luminarias, paraderos, comercios nocturnos).
- **Zona caliente espaciotemporal**: Clúster detectado por proximidad en espacio y tiempo; se distingue del ruido no agrupado.
- **Pronóstico de riesgo**: Estimación probabilística por celda para los próximos días, acompañada de métricas PAI/PEI y diagnóstico de rezago espacial (Moran's I).
- **Denuncia anónima simulada**: Entrada ciudadana de demo que produce un incidente ofuscado; nunca almacena la coordenada exacta original tras el flujo de guardado.
- **Atributo urbano**: Característica del entorno físico por celda usada en importancia de variables; explícitamente no demográfica ni socioeconómica de personas.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Un evaluador que sigue la guía de arranque puede dejar el escenario precargado y el panel listo para demo en un entorno local sin depender de servicios gubernamentales externos.
- **SC-002**: En menos de 3 minutos de demostración en vivo (cronometrados desde panel ya abierto con datos precargados), se pueden mostrar: mapas con capas activas, métricas de evaluación del modelo, registro de una denuncia con confirmación de protección espacial y actualización visible del mapa.
- **SC-003**: El 100% de las denuncias simuladas exitosas muestran confirmación de geomasking antes o al momento de confirmar persistencia, y ninguna ubicación exacta original queda consultable en el mapa tras el guardado.
- **SC-004**: Tras guardar una denuncia válida dentro de Villahermosa, el mapa de calor y la capa de zonas calientes reflejan el cambio en la misma sesión, sin reinicio manual del panel.
- **SC-005**: Las pruebas automatizadas de geomasking, indexación hexagonal y métricas PAI/PEI pasan en su totalidad en el entregable del MVP.
- **SC-006**: Un observador no técnico puede identificar en el panel, sin explicación oral previa, el aviso de que el sistema no emite órdenes policiales automatizadas.
- **SC-007**: El escenario precargado contiene únicamente los tres tipos de alto impacto definidos y cubre una ventana de 60 días con evidencia visual de brote(s) y ruido aislado.

## Assumptions

- El público primario de la demo es académico (profesor/evaluadores de Fundamentos de Inteligencia Artificial); no se requiere autenticación multi-usuario ni roles productivos.
- El horizonte predictivo por defecto es de 7 días (“próximos días” interpretado como la semana operativa siguiente).
- El volumen sintético será suficiente para entrenar/demostrar (orden de cientos a pocos miles de incidentes en 60 días), con semilla reproducible documentada.
- La selección de zona en el formulario puede resolverse eligiendo un punto en el mapa o una zona nombrada que se traduzca a coordenada interna antes del geomasking.
- Los atributos urbanos sintéticos (luminarias, paraderos, comercios nocturnos) son proxies del entorno físico y no incluyen ingresos, educación, etnia ni similares.
- La restricción de stack y arranque local (incluidos contenedor espacial y panel interactivo) queda gobernada por la constitución del proyecto; esta especificación define el comportamiento observable del MVP, no el detalle de implementación.
- No se integran sistemas judiciales federales ni bases de datos del crimen organizado; el alcance geográfico es solo Villahermosa urbana.
- El reentrenamiento completo del modelo profundo tras cada denuncia individual no es obligatorio en la demo en vivo; sí lo es refrescar agregaciones H3, ST-DBSCAN y mapa de calor. El mapa de riesgo predictivo puede basarse en el último entrenamiento de precarga salvo que se documente un refresco ligero adicional.
