# Capacidad: firma-del-editor-jefe

Lo que el sistema hace hoy. Cada bloque dice de qué cambio viene.

<!-- Del cambio `editor-jefe-y-crm`, archivado el 2026-12-07 -->

### Requisito: cupo
El nombre del editor jefe firma como mucho el `max_pct` (10 %) de las piezas publicadas o pendientes de los últimos `ventana_dias` (30) días; la rutina apunta al `objetivo_pct` (7 %). `python3 -I src/firma.py informe` lo mide y sale con error si se pasa.

#### Escenario: análisis corriente
- CUANDO la rutina escribe el análisis del día y el tema no cumple ningún `motivo_importante`
- ENTONCES lo firma «G. Jordan, Redactor responsable», con la nota de intereses sin nombre.

#### Escenario: análisis importante con cupo
- CUANDO el análisis es de relevancia ALTA, tiene `motivo_importante` y queda cupo hasta el objetivo
- ENTONCES lo firma «Rainer Uphoff, Editor jefe de MOTICIAS» y se publica, con aviso al editor jefe para que pueda retirarla (18-12-2026).

#### Escenario: el editor jefe quiere firmar sin cupo
- CUANDO el editor jefe pide en el gestor su firma y ya está en el tope del 10 %
- ENTONCES el gestor se niega y lo dice; la firma sigue siendo de la redacción.

### Requisito: nada espera aprobación
Una pieza crítica (`risk: critica`) se publica sin esperar al editor jefe, la firme quien la firme, y se le avisa para que pueda retirarla (cambio `publicacion-automatica-con-aviso`, 18-12-2026).
