# Fortune para Home Assistant

[![Validate](https://github.com/jensstark/ha-fortune/actions/workflows/validate.yml/badge.svg)](https://github.com/jensstark/ha-fortune/actions/workflows/validate.yml)
[![Tests](https://github.com/jensstark/ha-fortune/actions/workflows/tests.yml/badge.svg)](https://github.com/jensstark/ha-fortune/actions/workflows/tests.yml)

*[English](README.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Italiano](README.it.md) · Español*

El clásico programa Unix **fortune(6)** como integración de Home Assistant,
con las bases de datos inglesas completas de
[fortune-mod](https://github.com/shlomif/fortune-mod).

- 45 bases de datos con 16.299 citas (art, computers, startrek, pratchett,
  rules-of-acquisition, zippy …)
- 26 bases ofensivas con 6.392 citas en `off/`, codificadas en ROT13 como en el
  original y usadas solo con `-a` u `-o`
- todas las opciones de la página de manual: `-a -c -e -f -i -l -m -n -s -w` y
  `[n%] archivo/carpeta/all`, además de `-o` de fortune-mod
- tus propias bases de datos en el formato strfile clásico
- interfaz en inglés, francés, italiano, alemán y español, según el idioma de
  tu Home Assistant

Las citas en sí están en inglés, como en fortune-mod; tus propias bases pueden
estar en cualquier idioma.

## Qué crea la integración

| Dispositivo | Entidad | Contenido |
|---|---|---|
| cada **perfil** | `sensor.<perfil>_fortune` | la cita actual (estado: una línea, como máximo 255 caracteres, cortada al final de una palabra con `…`) |
| | atributos | `text` (completo), `truncated` (el estado se acortó), `file`, `length`, `offensive`, `wait_seconds`, `formatted` (con el nombre del archivo si `-c` está activo) |
| | `button.<perfil>_…` | saca ahora una nueva cita |
| | `select.<perfil>_…` | *Estándar*, *Todas las listas (-a)* o *Solo ofensivas (-o)* para el perfil (configuración) |
| | `sensor.<perfil>_…` | archivo de la cita actual (desactivado por defecto) |
| **Bases de datos de Fortune** | 3 sensores | número de bases, de citas y de citas ofensivas (diagnóstico) |

Los ID de entidad dependen del idioma de Home Assistant en el momento de la
configuración; en inglés el sensor es, por ejemplo, `sensor.fortune_fortune`.

Un **perfil** es una línea de comandos de fortune guardada, por ejemplo «Star
Trek, solo citas cortas, cada hora». Puedes crear tantos como quieras; cada uno
se convierte en un dispositivo.

## Instalación

Requiere Home Assistant 2026.3 o posterior.

### Marketplace (recomendado)

Con un clic:

[![Abrir Fortune en el Marketplace de tu Home Assistant](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=jensstark&repository=ha-fortune&category=integration)

El botón abre Fortune en el Marketplace de tu propio Home Assistant (a través
de my.home-assistant.io; tu dirección se queda en tu navegador). Elige
**Descargar** y reinicia Home Assistant. Sin el botón:

1. **Ajustes → Marketplace → ⋮ → Añadir desde enlace**, introduce
   `https://github.com/jensstark/ha-fortune`, tipo *Integración*.
   (Cuando el repositorio esté en el catálogo predeterminado, basta con buscar
   *Fortune*.)
2. Instala *Fortune* y reinicia Home Assistant.

### Manualmente

1. Copia `custom_components/fortune` en `/config/custom_components/fortune`
   (File editor, Samba, SSH …).
2. Reinicia Home Assistant.

### Configuración

[![Configurar Fortune en tu Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fortune)

1. O bien: **Ajustes → Dispositivos y servicios → Añadir integración →
   Fortune**.
2. Confirma la carpeta para tus propias bases. Fortune crea un primer perfil,
   «Fortune», que saca cada hora de todas las bases inofensivas.

| Parámetro | Significado |
|---|---|
| Carpeta para tus propias bases de datos | relativa a `/config` o absoluta, por defecto `fortune`. Se crea si no existe, junto con `off/` dentro. Se puede cambiar más tarde con **Reconfigurar**. |

## Perfiles

**Fortune → Añadir perfil de fortune**; cambia uno con el engranaje.

| Campo | fortune | Significado |
|---|---|---|
| Nombre | | nombre del perfil y de su dispositivo |
| Bases de datos | `archivo …` | selección múltiple de las bases inofensivas con su número de citas, incluidas las tuyas; ponderadas por tamaño (por igual con `-e`) |
| Bases de datos ofensivas | `off/archivo …` | selección múltiple de las bases ofensivas de `off/`; junto con la lista de arriba y usadas sea cual sea *Listas* |
| Selección rápida | | *Seleccionar todas las inofensivas*, *todas las ofensivas*, *Seleccionar todo* o *No seleccionar nada*; al confirmarlo, el formulario vuelve con las listas rellenas, listas para ajustar |
| Definir porcentajes | `[n%] archivo …` | abre una segunda página con un campo de porcentaje por cada base seleccionada; los campos vacíos se reparten el resto. La página tiene también *Otras fuentes* para carpetas o `all`, como en la línea de comandos. Sin porcentajes, las bases seleccionadas se ponderan por tamaño; si ambas listas están vacías, se usan todas las bases estándar. |
| Listas | `-a` / `-o` | desplegable: *Estándar* (solo inofensivas), *Todas las listas* (`-a`: inofensivas y ofensivas; un nombre simple como `art` usa `art` y `off/art` juntas) o *Solo ofensivas* (`-o`: solo `off/`) |
| Archivos de igual tamaño | `-e` | cada archivo tiene la misma probabilidad en lugar de ponderarse por su número de citas |
| Longitud | `-s` / `-l` | solo cortas, solo largas o cualquiera |
| Límite corta/larga | `-n` | 160 caracteres por defecto |
| Como máximo 255 caracteres | `-s -n 255` | solo citas que caben completas en el estado del sensor, para que nada se corte; un límite menor de arriba sigue aplicándose; no junto con *solo largas* |
| Sin repeticiones | | las últimas N citas (20 por defecto) no se vuelven a sacar; 0 = desactivado. Se guardan en memoria, así que se olvidan al reiniciar; con muy pocas citas que encajen aún puede haber una repetición |
| Mostrar el archivo de origen | `-c` | `formatted` empieza con `(archivo)` y `%` |
| Intervalo de extracción | | minutos; 0 = solo mediante el botón, `homeassistant.update_entity` o una acción |
| Hora de extracción diaria | | opcional: sacar también cada día a esta hora, p. ej. una cita del día a las 07:00; con intervalo 0 solo entonces |

La elección de listas existe también como desplegable en el dispositivo del
perfil. Cambiarla guarda el perfil y saca enseguida una nueva cita. Solo puede estar activa una de `-a` y
`-o`.

Los porcentajes siguen la página de manual: las fuentes sin porcentaje se
reparten el resto según su tamaño (por igual con `-e`). Se rechaza un total
superior al 100 %, un total inferior al 100 % sin fuente para el resto, o el
100 % junto con fuentes sin porcentaje.

### Tarjeta de perfil

Más cómoda que el diálogo: añade la tarjeta **Fortune profile** a un panel
(editar panel → añadir tarjeta → *Fortune profile*, o en YAML):

```yaml
type: custom:fortune-profile-card
profile: Star Trek   # opcional: solo este perfil (nombre o id)
```

Arriba gestiona los perfiles: cambiar con las fichas, *+ Nuevo perfil*, renombrar en el campo *Nombre*, *Copiar* y *Eliminar perfil* (dos clics). Debajo, las bases de datos como fichas en dos grupos (inofensivas y ofensivas),
cada uno con *Todas* y *Ninguna*. *Cuotas* abre un campo de porcentaje para cada
base seleccionada; *Ajustes* contiene listas, longitud, sin repeticiones,
intervalo, hora diaria, las opciones y las fuentes libres. Cada cambio se comprueba con una tirada
de prueba y se guarda al momento (*Guardado* arriba a la derecha); un ajuste no
válido aparece en rojo y no se guarda. La tarjeta viene con la integración y se
carga sola; tras una actualización, recarga el navegador una vez. Solo los
administradores pueden usarla. El diálogo de ajustes sigue funcionando; ambos
cambian el mismo perfil.

## Acciones

Todas las acciones devuelven su resultado como respuesta
(`response_variable`). `config_entry_id` se puede omitir; solo existe una
configuración de Fortune.

| Acción | equivalente | Respuesta |
|---|---|---|
| `fortune.get` | `fortune [-a] [-o] [-c] [-e] [-s\|-l] [-n] [-w] [fuentes]` | `text`, `file`, `length`, `offensive`, `wait_seconds`, `formatted`. Con `wait: true` la acción espera `wait_seconds` (longitud/20, al menos 6 s) antes de responder. |
| `fortune.search` | `fortune -m patrón [-i]` | `total`, `returned`, `truncated`, `matches` (archivo y texto), `database` (un archivo de fortune válido) |
| `fortune.list_files` | `fortune -f` | `files` (nombre, porcentaje, citas, profundidad, tipo) y `text` |
| `fortune.strfile` | `strfile [-x] archivo` | crea el índice `.dat` de una de tus propias bases |

`fortune.search` acepta expresiones regulares básicas como `grep`. Busca entre
las citas que seleccionan las demás opciones, así que se aplican `-s`, `-l`,
`-a` y `-o`.

## Tus propias bases de datos

Una base es un simple archivo de texto con un índice `.dat` al lado,
exactamente como en `/usr/share/games/fortunes` en Linux. Tus bases están en
la carpeta elegida al configurar (por defecto `fortune`, es decir
`/config/fortune/`); las ofensivas van en su subcarpeta `off/`. La integración
crea ambas carpetas.

### 1. Escribir o conseguir el archivo de texto

- Texto plano en **UTF-8**, una cita tras otra, separadas por líneas que solo
  contienen `%`. El nombre del archivo, sin extensión, es el nombre de la base:

  ```
  La mejor manera de predecir el futuro es inventarlo.
  		-- Alan Kay
  %
  ¡Hola!
  ```

- Los saltos de línea y las sangrías se conservan tal cual. Los finales de
  línea de Windows (CRLF) no son un problema.
- También sirven bases existentes: cópialas desde un ordenador Linux
  (`/usr/share/games/fortunes/`, por ejemplo del paquete Debian
  `fortunes-es`) o desde las fuentes de fortune-mod.

### 2. Copiarlo a Home Assistant

| Vía | Destino |
|---|---|
| App Samba share | `\\homeassistant\config\fortune\` (Windows) o `smb://homeassistant/config/fortune/` |
| App File editor o Studio Code Server | `/config/fortune/` (subir el archivo) |
| SSH / app Terminal | `/config/fortune/` (`scp mis-citas root@homeassistant:/config/fortune/`) |

Las bases ofensivas van en `off/`.

### 3. Crear el índice

Ejecuta la acción `fortune.strfile` una vez por archivo, por ejemplo en
**Herramientas para desarrolladores → Acciones** en modo YAML:

```yaml
action: fortune.strfile
data:
  file: mis-citas
```

Para un archivo en `off/` indica `file: off/mis-citas`; añade
`rotated: true` si el texto está codificado en ROT13. La acción responde con
el número de citas y carga la base en el acto.

Si copiaste una base **junto con su archivo `.dat`** desde Linux sin cambiar
el texto, puedes saltarte este paso: recarga en su lugar la integración
(**Ajustes → Dispositivos y servicios → Fortune → ⋮ → Recargar**).

### 4. Usarla

La base está disponible como fuente `mis-citas`, aparece en la lista de bases
de los perfiles y forma parte de «todas las bases». Tus archivos tienen
prioridad sobre los incluidos con el mismo nombre. `fortune.list_files` lista
todas las bases con su número de citas.

Como dice la página de manual: **borra el archivo `.dat` y la base se
ignora**, el texto se queda. **Vuelve a ejecutar `fortune.strfile` tras cada
cambio en un archivo de texto**; un índice desactualizado corta las citas en
sitios equivocados.

## Blueprint: una cita como notificación

[![Importar el blueprint en tu Home Assistant](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fjensstark%2Fha-fortune%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffortune%2Ffortune_notification.yaml)

El blueprint envía una cita como notificación – por defecto cada mañana a las
07:00, o con cualquier desencadenante, por ejemplo cuando alguien llega a
casa. En la acción de notificación, `{{ fortune }}` es el texto y
`{{ fortune_file }}` su base. El blueprint en sí está en inglés.

## Mostrar la cita completa

Las tarjetas de entidad y los mosaicos muestran el estado del sensor: una
línea, como máximo 255 caracteres. Para ver una cita completa y con el formato
que imprime `fortune`, pon el atributo `text` en una tarjeta Markdown como
bloque de código:

````yaml
title: Fortune
path: fortune
cards:
  - type: markdown
    title: Fortune
    content: |
      ```text
      {{ state_attr('sensor.fortune_fortune', 'text') }}
      ```
  - type: button
    entity: button.fortune_draw_new_fortune
    show_state: false
    tap_action:
      action: perform-action
      perform_action: button.press
      target:
        entity_id: button.fortune_draw_new_fortune
    hold_action:
      action: none
  - type: tile
    entity: select.fortune_lists
    features:
      - type: select-options
````

Sustituye los ID de entidad por los de tu perfil (Ajustes → Dispositivos y
servicios → Fortune). Las tarjetas toman su nombre de las entidades, así que
siguen el idioma de Home Assistant.

## Limitaciones conocidas

- El estado de un sensor admite como máximo 255 caracteres (límite de Home
  Assistant). Las citas más largas terminan con `…` en el estado; el texto
  completo está en el atributo `text`. Muéstralo con la tarjeta Markdown de
  arriba, o activa *Como máximo 255 caracteres*.
- Solo se incluyen bases en inglés; las tuyas pueden estar en cualquier
  idioma.
- Las longitudes se cuentan en bytes, incluido el salto de línea final, como
  en fortune.c.

## Solución de problemas

- **Reparación «El perfil de fortune … no funciona»**: una fuente del perfil
  ya no existe o el límite de longitud lo excluye todo. Vuelve a configurar el
  perfil.
- **Tu archivo no aparece**: ejecuta `fortune.strfile` y comprueba que el
  archivo está en la carpeta configurada.
- **La integración no arranca**: descarga los diagnósticos (integración → ⋮ →
  Descargar diagnósticos).

## Desinstalación

1. **Ajustes → Dispositivos y servicios → Fortune → ⋮ → Eliminar**.
2. Quita la integración en el Marketplace (o la carpeta
   `/config/custom_components/fortune`) y reinicia Home Assistant.
3. Opcionalmente borra la carpeta de tus propias bases (`/config/fortune`).

## Licencias

Código bajo [licencia MIT](LICENSE) (ver también [NOTICE](NOTICE)). Las bases
de datos proceden de fortune-mod (licencia BSD). Como en el original, las bases
ofensivas contienen chistes racistas, sexistas y ofensivos de otras formas.
