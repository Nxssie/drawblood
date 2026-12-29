# drawblood

DAW nativo para Linux escrito en Blood. El paquete y los namespaces siguen siendo `daw`; el binario es `build/drawblood`.

## Por qué

- REAPER: la UI no gusta. Bitwig: no se quiere una UI sobre la JVM (su motor de audio sí es C++).
- FL Studio y Ableton no funcionan bien en Linux.
- El diferencial es la UI, no el motor. Referencia: el piano roll de FL Studio.
- Blood es una decisión tomada, aunque sea pre-alpha. "Puro Blood" salvo el FFI imprescindible.

## Primer experimento: piano roll

Alcance:
- Dibujar, mover y estirar notas, con zoom y scroll fluidos.
- Un solo sinte de `pkg/audio` en bucle por PipeWire, con el playhead sincronizado.

Pasa si, mientras se edita:
- La UI va a la tasa de refresco del monitor con unas 2.000 notas en pantalla.
- No hay xruns durante 10 minutos con buffer de 128 samples a 48 kHz (unos 2,7 ms).

Fuera del experimento: plugins, mixer y guardar proyectos (esto último ya está hecho). Después: hosting CLAP.

## Lo que se sabe (leído en la documentación, sin probar)

- `pkg/audio`: DSP, sintes y WAV en memoria, sin allocs en caliente. Su README no menciona salida a un dispositivo; habrá que hacerla por FFI.
- `pkg/ui`: ventanas nativas por GPU y `v.canvas`. En Linux necesita `wgpu-native` v29 y un wrapper de Clang (ver su README).
- FFI: `extern service` para importar C, `@c_fn` para callbacks (`blood guide ffi`).
- `@budget(max_heap_allocs: 0)` en wrappers de test comprueba que el código de audio no aloca.

## Lo comprobado en este equipo (2026-12-28)

- `src/daw.blood` abre una ventana Wayland y dibuja con Vulkan. `drawblood probe tone|mono|strings SEGUNDOS GANANCIA QUANTUM [SINK]` mide el audio sin ventana.
- Audio por `pw_stream` sin C propio (`src/pipewire.blood`, `src/output.blood`). `pw_filter` funciona, pero WirePlumber no lo enlaza solo.
- El estado del callback vive en una caja compartida de `std.hot`; solo la toma el hilo de audio. Con la interfaz se comparten atómicos.
- Solo `daw.main` puede abrir `std.Unsafe`: los programas de prueba son subcomandos.
- `AnalogPolySynth` con 8 notas gasta de media unos 0,5 ms (`mono`) o 1,1 ms (`strings`) de los 2,7 ms del ciclo. Ni `--opt 3`, ni LTO, ni `BLOOD_CPU=native` lo bajan.

- 10 minutos a 128 samples por la salida de la placa, con el parche `strings`: 0 ciclos tarde, perdidos o con huecos (`drawblood probe`).
- El reloj de animación de `pkg/ui` en Linux va a 120 Hz. `src/window.blood` tiene un bucle propio que no lo usa: 143 fps en el monitor de 144 Hz.
- Las notas se pintan con `v.paint_rect` en un solo nodo. `drawblood bench SEGUNDOS NOTAS`: preparar un frame cuesta unos 0,4 ms con 2.000 notas y 1,7 ms con 10.000.
- `src/song.blood`: secuenciador del hilo de audio (con su propia copia de las notas), cola sin bloqueos de la interfaz al audio y reloj del audio a la interfaz. Hoy el bucle es de 8 compases a 120 bpm fijos.
- `drawblood bench SEGUNDOS NOTAS SINK` mide dibujo y audio a la vez: 143 fps y 0 xruns en 20 s, y el bucle repite con 0 ms de desfase.
- Prueba final (2026-12-28), 10 minutos con 2.000 notas a la vista, bucle sonando y edición automática por la salida de la placa: 143 fps, 4 frames lentos de 86.383 (el peor, 83 ms, sin explicar) y 0 xruns en 225.398 ciclos.
- Para medir sin ruido usa ganancia 0 (`drawblood bench SEGUNDOS NOTAS SINK 0`). No silencies el stream con `pactl`: WirePlumber lo recuerda y la app se queda muda la próxima vez.
- Los fps siguen al monitor donde está la ventana: en DP-2 (60 Hz) da 60. Para medir, que esté en DP-1.
- `src/edit.blood`: edición con el ratón. Las notas se cambian solo con `Roll.set`, que también avisa al audio. Una nota conserva su hueco (`slot`); borrar deja `len` a 0 y el hueco se reutiliza.
- Deshacer (`Roll.step_back`) va por gestos: todo lo que cambia entre pulsar y soltar el botón es un paso. En Wayland, una letra con Shift llega en mayúscula.
- `src/vein.blood`: archivos `.vein`, de texto y con versión. `drawblood cancion` abre o empieza `cancion.vein`; Ctrl+S guarda. Al cerrar con cambios se escribe `cancion.vein.recovered`; al abrir esa copia se sigue trabajando en `cancion.vein`, y al guardar se borra la copia. El archivo guarda los bpm, pero de momento solo se aceptan 120.
- `src/vst3.blood`: carga un instrumento VST3 y lo toca dentro del proceso (si el plugin se cae, la app también). Las llamadas a C++ van por puntero con `@indirect`; los tamaños de las estructuras se compararon con los de Clang. Los cambios de mandos solo se cuentan: a plugins de una pieza, como Vital, les llegan solos, pero a los demás habría que mandárselos a su procesador. El `.vein` guarda la ruta del plugin y su estado en base64 (unos 230 KB con Vital); si el plugin falta, la canción se abre con nuestro sinte y conserva los dos. Vital escribe un estado algo distinto cada vez que lo restaura (desplaza su muestra de ruido): por eso `Doc.hear` compara con lo que dijo al abrir, no con el archivo.
- `drawblood CANCION --vst RUTA.vst3` suena con el plugin; `drawblood vst RUTA.vst3` lo prueba sin ventana ni sonido. Con Vital 1.x y 2.000 notas: 0,1 ms de media por ciclo, máximo 1,3 ms, 0 xruns y 143 fps en 18 s.
- `src/editor.blood`: ventana del plugin, en X11 (XWayland) y aparte de la nuestra. El plugin usa nuestro hilo de interfaz a través de `IRunLoop`; `Editor.pump` lo atiende entre frames. Con Vital abierto: 143 fps, 12 frames lentos de 2.156 (el peor, 23 ms) y 0 xruns en 15 s. Su ventana va al ritmo de su monitor (144 o 60 fps), igual que Vital suelto: XWayland no la frena. Cada clic en Vital son varias idas y vueltas entre sus hilos y el nuestro: por eso `Editor.pump` se queda 3-4 ms esperando sus avisos en vez de dormir en `poll_inputs_with`. Con eso, un clic en su piano se ve en 10 ms con la canción parada (antes, 51 de mediana y hasta 413). Cambiar de preset bloquea el hilo unos 300 ms, y con él el piano roll: es una sola llamada de Vital, y solo se evitaría con la ventana del plugin en otro hilo.
- Vital está en `vst/` (fuera de git). Necesita `libcurl-gnutls`, ya instalada con pacman.
- `drawblood sync` abre una nota por negra para juzgar la sincronía y `drawblood empty` abre vacío.
- En `pkg/ui`, lee el tamaño de la ventana con `v.width()` y `v.height()`. Con `v.vp()` no se repinta al redimensionar.

## Entorno (2026-12-28)

- Blood 0.0.25, Clang 23.1.7, PipeWire 1.6.12 con cabeceras de desarrollo.
- Están las dependencias de Wayland, XCB, xkbcommon, FreeType, HarfBuzz y Fontconfig.
- `wgpu-native` 29.0.1.1 instalado desde AUR en `/usr`. El wrapper de Clang del README de `pkg/ui` no vale para un proyecto externo.
- Si se instala una cabecera que `pkg/ui` detecta con `__has_include`, Blood puede reutilizar el `.o` viejo: borra `k2-objects` de este proyecto en `~/.cache/blood/v1/ws/`.
- Hay una carpeta `~/Projects/oss/blood-lang`, sin revisar.

## Reglas

- Usa la skill `blood` antes de tocar `.blood`.
- El callback de audio no aloca, no bloquea y no hace I/O.
- Pregunta antes de instalar paquetes del sistema.
- El brainstorming va en `~/Projects/scratch`; aquí solo el proyecto.
