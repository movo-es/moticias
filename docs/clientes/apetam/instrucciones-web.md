# Moticias Apetam en apetam.org: instrucciones para APETAM

Versión del 5 de diciembre de 2026 (cambio OpenSpec `edicion-apetam`). Para quien lleva la web de APETAM (WordPress). Cada paso dice dónde se hace y trae el texto o el código listo para copiar y pegar. Nada de esto toca los datos de los socios ni el área privada.

**Qué ganan los socios, en una línea:** noticias diarias de autobús, autocar y transporte público de Málaga y Andalucía, sin coste, y una ficha gratuita de su empresa en un directorio profesional.

## 0. Lo que necesitamos de APETAM (una sola vez)

1. ~~El logotipo~~ — recibido el 05-12-2026. Lo hemos preparado para el fondo oscuro de la edición. Si tenéis una versión en blanco o en SVG, la cambiamos.
2. ~~El color corporativo~~ — tomamos el azul petróleo de vuestro logo (`#38677D`). Si preferís otro, decídnoslo.
3. Una persona de contacto para las fichas de socios (solo para coordinar; no se publica).

Se mandan respondiendo al correo de MOTICIAS con el que llegan estas instrucciones.

## 1. Entrada en el menú principal

Dónde: Escritorio de WordPress → **Apariencia → Menús** (o **Apariencia → Editor → Navegación** si el tema es de bloques) → menú principal → **Enlaces personalizados**.

- URL:

```
https://www.moticias.com/apetam/
```

- Texto del enlace:

```
Noticias del sector
```

Colocadla justo después de «Noticias». Marcad «Abrir en una pestaña nueva» si el tema lo permite.

## 2. Las últimas noticias en la portada de apetam.org

Dónde: **Páginas → Inicio → Editar**. Añadid un bloque **HTML personalizado** (botón «+», buscad «HTML») debajo del bloque de ventajas y pegad esto tal cual:

```html
<div class="moticias-widget"
     data-feed="https://app.moticias.com/feed/apetam.json"
     data-title="Noticias del sector · con MOTICIAS"
     data-limit="5"
     data-accent="#0F3D6E"
     data-utm="apetam-portada"></div>
<script async src="https://app.moticias.com/widget.js"></script>
<p style="margin-top:8px"><a href="https://www.moticias.com/apetam/">Ver todas las noticias del sector →</a></p>
```

Pinta los cinco últimos titulares en su propio recuadro, sin tocar el diseño de la web. Se actualiza solo cada mañana. Si cambiáis el color corporativo, cambiad `#0F3D6E`.

## 3. En la página «Noticias» de APETAM

Dónde: **Páginas → Noticias → Editar**. Arriba de vuestras noticias, un bloque **Párrafo** con:

```
Además de las noticias de la asociación, cada día seleccionamos con MOTICIAS lo que pasa en el autobús, el autocar y el transporte público de Málaga y Andalucía: concesiones, contratos, transporte escolar y a la demanda, y normativa.
```

Y debajo un bloque **Botones** con el texto `Noticias del sector` y el enlace `https://www.moticias.com/apetam/`.

## 4. Ventaja nueva en «Hazte socio»

Dónde: **Páginas → Hazte socio → Editar**, en la lista de ventajas. Texto:

```
Ficha gratuita de tu empresa en el directorio de operadores socios de APETAM en MOTICIAS, con tu flota, tus servicios y tu zona, y la edición diaria «Moticias Apetam» con las noticias del sector.
```

## 5. Enlace para crear la ficha (área de socios)

Donde enseñáis información a los socios ya dados de alta, poned un botón o enlace:

```
https://www.moticias.com/apetam/socios/alta/
```

Texto del botón:

```
Crea gratis la ficha de tu empresa
```

La redacción prepara las fichas con datos públicos de cada empresa; la propia empresa puede completarla, corregirla o pedir que se retire cuando quiera. El directorio público está en `https://www.moticias.com/apetam/socios/`.

## 6. Correo a los socios (listo para enviar desde APETAM)

Asunto:

```
Nuevo para los socios: noticias diarias del sector y ficha gratuita de tu empresa
```

Texto:

```
Estimado socio:

Desde hoy, APETAM y MOTICIAS ponen en marcha «Moticias Apetam», una edición diaria con las noticias que importan a las empresas de autobús y autocar de Málaga y Andalucía: concesiones y contratos, transporte escolar, transporte a la demanda y normativa. Es gratuita y la puedes leer aquí:
https://www.moticias.com/apetam/

Además, cada empresa socia puede tener su ficha en el directorio de operadores de APETAM, con su flota, sus servicios y la zona en la que trabaja. Se completa en cinco minutos, y la puedes corregir o retirar cuando quieras:
https://www.moticias.com/apetam/socios/alta/

La redacción de MOTICIAS es independiente: APETAM no elige ni revisa las noticias.

Un saludo,
APETAM
```

## 7. Redes sociales (Facebook y X)

```
Los socios de APETAM ya tienen su edición diaria de noticias del sector con MOTICIAS: autobús, autocar y transporte público de Málaga y Andalucía. Y una ficha gratuita de su empresa en el directorio de operadores. 👉 https://www.moticias.com/apetam/
```

## Preguntas frecuentes

**¿Cuesta algo?** No para APETAM ni para sus socios (pendiente de confirmar por MOTICIAS).

**¿APETAM decide qué noticias salen?** No. La redacción de MOTICIAS es independiente. APETAM puede mandar sus comunicados a `prensa@moticias.com`; si se publican, van marcados como comunicado de APETAM.

**¿Qué datos de los socios recibe MOTICIAS?** Solo los que cada empresa escribe en su ficha. APETAM no tiene que mandar ninguna lista de socios.

**¿Y Movenbus?** Movenbus es una plataforma de operadores de autobús del mismo grupo que MOTICIAS. Solo recibe los datos de una ficha si la empresa lo acepta en una casilla aparte, y puede retirarlo cuando quiera.
