## ADDED Requirements

### Requisito: Menú en una sola fila
El gestor SHALL tener una sola barra arriba (marca · menú · cuenta) con el menú agrupado en Inicio, Redacción, Comercial y Ajustes; cada opción SHALL llevar una línea con su «para qué», y un grupo sin opciones para el rol de quien entra no SHALL pintarse. En el móvil, un botón «Menú» SHALL abrir todas las opciones.

#### Escenario: Oficina
- **WHEN** entra alguien con el rol «Oficina»
- **THEN** ve Inicio, Redacción y Comercial, y no ve Ajustes

#### Escenario: Móvil
- **WHEN** se abre el gestor a 390 px
- **THEN** la cabecera es una fila sin desplazamiento lateral y «Menú» enseña todas sus opciones agrupadas

#### Escenario: Direcciones de siempre
- **WHEN** se abre `?vista=crm` o un enlace de aviso
- **THEN** se abre esa pantalla y su grupo queda marcado
