# drawblood

DAW nativo para Linux escrito en Blood. El paquete y los namespaces siguen siendo `daw`; el binario es `build/drawblood`.

## Por qué

- Un DAW nativo para Linux, sin capas de compatibilidad ni máquinas virtuales por debajo.
- El diferencial es la UI, no el motor. Por defecto se parece a Ableton; la otra disposición, a FL Studio.
- Blood es una decisión tomada, aunque sea pre-alpha. "Puro Blood" salvo el FFI imprescindible.
- Licencia GPL-3.0-or-later. No se acepta código de otros hasta decidir cómo se licencia.
- Si existe `AGENTS.local.md`, léelo: son las notas de este equipo y no se suben.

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

- 10 minutos a 128 samples, con el parche `strings`: 0 ciclos tarde, perdidos o con huecos (`drawblood probe`).
- El reloj de animación de `pkg/ui` en Linux va a 120 Hz. `src/window.blood` tiene un bucle propio que no lo usa: 143 fps en un monitor de 144 Hz.
- Las notas se pintan con `v.paint_rect` en un solo nodo. `drawblood bench SEGUNDOS NOTAS`: preparar un frame cuesta unos 0,4 ms con 2.000 notas y 1,7 ms con 10.000.
- `src/song.blood`: secuenciador del hilo de audio (con su propia copia de las notas), cola sin bloqueos de la interfaz al audio y reloj del audio a la interfaz. Hasta 16 pistas (`Part`). El tempo va en centésimas de bpm y las notas en ticks; `Song.next` es el primer tick pendiente, para que cambiar el tempo no salte ni repita notas.
- `drawblood bench SEGUNDOS NOTAS SINK` mide dibujo y audio a la vez: 143 fps y 0 xruns en 20 s, y el bucle repite con 0 ms de desfase.
- Prueba final (2026-12-28), 10 minutos con 2.000 notas a la vista, bucle sonando y edición automática: 143 fps, 4 frames lentos de 86.383 (el peor, 83 ms, sin explicar) y 0 xruns en 225.398 ciclos.
- Para medir sin ruido usa ganancia 0 (`drawblood bench SEGUNDOS NOTAS SINK 0`). No silencies el stream con `pactl`: WirePlumber lo recuerda y la app se queda muda la próxima vez.
- `src/edit.blood`: edición con el ratón, selección (Ctrl), copiar, pegar y repetir (Ctrl+B). Las notas se cambian solo con `Roll.set`, que también avisa al audio. Una nota conserva su hueco (`slot`); borrar deja `len` a 0 y el hueco se reutiliza. Alt ignora la rejilla.
- `src/bar.blood`: barra (tempo y bucle: arrastrar, rueda o clic y escribir), regla y tarjetas de pistas. `src/paint.blood` lo dibuja todo en un nodo; el texto siempre queda encima de los rectángulos, así que no se puede tapar.
- Deshacer (`Roll.step_back`) va por gestos: todo lo que cambia entre pulsar y soltar el botón es un paso. Incluye tempo, bucle y añadir o quitar pistas (`Globals`); no volumen, M, S ni instrumento. Una pista quitada sigue en memoria hasta cerrar, y cuenta para las 16. En Wayland, una letra con Shift llega en mayúscula.
- `src/vein.blood`: archivos `.vein`, de texto y con versión. `drawblood cancion` abre o empieza `cancion.vein`; Ctrl+S guarda. Cada minuto con cambios, y si algo la cierra de golpe, se escribe `cancion.vein.recovered`; al abrir esa copia se sigue trabajando en `cancion.vein`, y al guardar se borra la copia. La versión 3 guarda mezcla, clips, mandos y efectos; la 1 y la 2 se siguen abriendo.
- `src/vst3.blood`: carga un instrumento VST3 y lo toca dentro del proceso (si el plugin se cae, la app también). Las llamadas a C++ van por puntero con `@indirect`; los tamaños de las estructuras se compararon con los de Clang. Los cambios de mandos solo se cuentan: a plugins de una pieza, como Vital, les llegan solos, pero a los demás habría que mandárselos a su procesador. El `.vein` guarda la ruta del plugin y su estado en base64 (unos 230 KB con Vital); si el plugin falta, la canción se abre con nuestro sinte y conserva los dos. Vital escribe un estado algo distinto cada vez que lo restaura (desplaza su muestra de ruido): por eso `Track.hear` compara con lo que dijo al abrir, no con el archivo. También guarda en él el tempo de la canción, así que esa referencia se toma 200 ms después de empezar a sonar.
- `drawblood CANCION --vst RUTA.vst3` suena con el plugin; `drawblood vst RUTA.vst3` lo prueba sin ventana ni sonido. Con Vital 1.x y 2.000 notas: 0,1 ms de media por ciclo, máximo 1,3 ms, 0 xruns y 143 fps en 18 s.
- `src/host.blood`: el hilo de los plugins. Carga, ventanas y estado van todos en él; la ventana le manda `Ask` y recoge `Told` sin esperar (`Desk`). El audio recibe el plugin por `Link.hosts` y `Cmd.Host`, solo con la cola vacía; el viejo se cierra cuando el audio ya lo ha soltado.
- Cambiar 10 presets de Vital con 2.000 notas: el peor frame es de 10 ms (antes, con todo en un hilo, 300). El audio sí llega tarde 2 ciclos: Vital frena su propio sonido al cargar.
- `src/editor.blood`: ventana del plugin, en X11 (XWayland) y aparte de la nuestra. El plugin pide avisos por `IRunLoop` y `serve` los atiende. Un clic en el piano de Vital se ve en unos 12 ms. Su ventana va al ritmo de su monitor (144 o 60 fps), igual que Vital suelto.
- La lista de instrumentos sale de `~/.vst3`, `/usr/lib/vst3` y `/usr/local/lib/vst3`, más los de la canción y `--vst`.
- `ui.SurfaceMode.Headless` con `sh.screenshot(ruta)` guarda un PNG de la interfaz sin abrir ventana; con ventana normal no funciona. Úsalo en vez de capturar la pantalla del usuario.
- Vital está en `vst/` (fuera de git). Necesita `libcurl-gnutls`, ya instalada con pacman.
- `drawblood sync` abre una nota por negra para juzgar la sincronía y `drawblood empty` abre vacío.
- En `pkg/ui`, lee el tamaño de la ventana con `v.width()` y `v.height()`. Con `v.vp()` no se repinta al redimensionar.

## La 0.1.0 (2026-12-29)

- Dos disposiciones, Ctrl+L: `Layout.Split` (tipo Ableton, por defecto) y `Layout.Full` (tipo FL). `Roll.place(Area)` dice dónde va cada parte; el ancho de una parte es `r.parts_w()`, nunca `r.w`. Paleta y medidas en `src/look.blood`, que toma los colores de `ui.tokens` (el kit de Blood): no escribas colores sueltos.
- Los clips (`src/clips.blood`) son regiones que poseen notas en posición absoluta; el motor solo ve notas. Toda canción que entre por otra vía que `vein.read` o `Files.adopt` tiene que llamar a `Roll.settle`, o sus notas se quedan sin clip.
- Qué suena en una pista lo dice `sound.path`: vacío (nuestro sinte), `builtin:drums`, `*.wav` o `*.vst3`. Instrumentos, mandos y presets en `src/inst.blood`. Para cambiarlo, `Roll.play_on`.
- `src/crew.blood`: reparte las pistas entre hilos con prioridad de tiempo real. `Voice.perform` usa el reparto, `Voice.cycle` un solo hilo; suenan igual, bit a bit (sin probar con plugins). `DRAWBLOOD_THREADS=0` lo apaga. Exportar usa hilos de prioridad normal.
- Medido con `drawblood load 16 4 5` (acordes de 4 notas, 128 samples): 16 pistas de nuestro sinte, 65 us de media y 114 de máximo (un hilo: 197 y 279). 8 Vital: unos 140 us de media y 0,7 ms de máximo (un hilo: 510 us y 1,8 ms).
- Los números pequeños casi inaudibles frenan la CPU: cada hilo de audio los trata como 0 (`flush_denormals`).
- `src/files.blood`: abrir, guardar, copia de recuperación y navegador, en un hilo propio. Cambiar de canción manda al audio un `Song` entero (`Cmd.Load`) y espera a que suelte el anterior.
- `src/midi.blood`: hilo de ALSA que manda las teclas directas al audio. `src/wl.blood`: `pkg/ui` no avisa en Linux de cuándo se suelta una tecla, así que se redefine `wl_display_connect` para oír el teclado por nuestra cuenta. Revisar al actualizar Blood.
- `pkg/ui` descarta sin avisar los atajos (`v.key`) que pasan de un límite: al añadir uno, probar los últimos.
- `drawblood drive GUION [CANCION]` maneja la app sin ventana y saca capturas (órdenes en `src/drive.blood`). Quita `DISPLAY` y `WAYLAND_DISPLAY`, o los diálogos de archivo se abren en la pantalla del usuario.
- En reposo: menos del 1 % de CPU y unos 116 MB.
- `demo/make.py` genera `demo/demo.vein`.

## La 0.1.1 (2026-12-29)

- `packaging/appimage/build.sh` hace el AppImage del último commit en un contenedor (Ubuntu 24.04, Clang 19). `wgpu-native` va dentro, estático; lo demás es del sistema. Pide glibc 2.38. Blood solo busca `wgpu-native` en las rutas del sistema y, si no lo encuentra, compila igual pero sin ventana: el script lo comprueba.
- Probado en contenedores limpios de Ubuntu 24.04, Debian 13 y Fedora, con Xvfb y un PipeWire propio.
- `packaging/aur/`: los dos PKGBUILD del AUR. `drawblood-bin` saca el programa del AppImage. Las sumas se ponen después de publicar la versión, y falta subirlos: el AUR tiene cerrado el registro de cuentas (2026-12-29).
- Los hilos de PipeWire se piden por la tabla de `pw_thread_utils_get`: antes de la 1.4 no exporta las funciones sueltas.
- `Output.retune` cambia el búfer mientras suena: de 64 a 1024, un hueco como mucho en cada cambio.
- PipeWire lee la tabla de eventos hasta que se destruye el stream, también si no pudo conectar (`errdefer keep(events)`).
- El banco dice cuándo fue cada frame lento (`slow:`).

## La 0.2.0 (2026-12-30)

- `src/tune.blood`: escala, acordes, humanizar y los botones sobre las notas. Solo se ajustan a la escala las notas nuevas o que cambian de altura; las escritas no se tocan solas y Alt la ignora. El kit de batería no tiene escala. El acorde elegido no se guarda en la canción.
- El swing (`Swing` en `src/song.blood`) no cambia las notas, solo cuándo suenan. Lo que mire cuándo suena una nota tiene que pasar por `Swing.at`; lo que se graba, por `Swing.undo`. En el MIDI exportado va aplicado.
- `src/grit.blood`: distorsión por pista, al final de `Part.perform`. `src/duck.blood`: una pista cede cuando toca otra (`Roll.key`; si no, los bombos del primer kit). Sigue las notas, no el sonido: funciona aunque esa pista esté en silencio.
- `.vein` se escribe en la 3 si no se usa nada nuevo (la abre la 0.1), en la 5 si hay escala, swing, drive, duck, key o curvas, y en la 6 si hay pistas de audio. La 4 es histórica; con audio, la 5 y la 6 entienden `curve`.
- `src/tools.blood`: lo que otro programa puede hacer con la canción. Se comprueba todo antes de cambiar nada, y cada cambio es un paso de deshacer. `src/remix.blood` guarda la mezcla y el instrumento para eso; los mandos que mueve el usuario siguen fuera de deshacer.
- `drawblood mcp` (`src/mcp.blood`) habla MCP por la entrada estándar y pasa cada llamada a la ventana por `$XDG_RUNTIME_DIR/drawblood/PID.sock` (`src/port.blood`, un hilo). `Files.attend_calls` las hace de una en una, y espera si el usuario arrastra, escribe o tiene un menú abierto (`Roll.at_rest`); a los 29 s caducan sin hacerse. `drive` y `bench` no abren el puerto.
- `checks/run.sh APPIMAGE` usa la app de verdad en un contenedor (ratón, teclado, sonido, diálogo de archivos y MCP) sin abrir ventanas aquí; `checks/sound.py` mide `Drive`, `Duck` y swing. Pasar los dos antes de publicar.
- `Drive` iguala la potencia de salida a la de entrada: con una compensación fija, el bajo subía 13 dB.
- `Roll.alone`: se oye solo la pista elegida, sin tocar M ni S, hasta parar (Mayús+Espacio o el botón junto a su nombre). No es parte de la canción: `snapshot` lo quita al exportar.
- Los iconos (`icons`) se dibujan al final de cada parte: el texto que va después no se ve.
- `Duck` se recupera en tres cuartos de negra. En una pista floja no se oye en la mezcla: en la demo, el pad entero son 0,1 dB; pruébalo en el bajo o los acordes.
- Medido en DP-1 el 2026-12-30 con la 0.2.0 (`build/drawblood bench 120 2000 SINK 0`): 143 fps, 17.280 frames, 0 perdidos, intervalo p50 6,94 ms, p99 7,32 ms, peor 8,44 ms; frame 340 µs de media, 889 de máximo. Audio: 45.399 ciclos, 22 µs de media, 75 de máximo, 0 tardes, 0 allocs, 0 huecos.
- Automatización (`src/auto.blood`): una curva por mando, numerada en `src/curve.blood` (0..95 mandos de pista, 96 master, 97..102 efectos, 103.. mandos del instrumento). La ventana manda la curva entera en `Cmd.ClearCurve` y `Cmd.Curve` (la cola de `Link` es de 3 palabras desde entonces), y el motor la evalúa en `Song.mix` sobre `Song.curves` (`Auto`, con puntos ya reservados: nada aloca en el hilo de audio). `Roll.curves` va en `Step.curves` para deshacer; al quitar una curva se devuelven los mandos estáticos. La banda se edita bajo las pistas (tecla A, o clic derecho en un mando del mezclador); `vein 5` escribe `curve <target> <tick> <value>...`.
- `yabridge` 5.1.1 con Wine 11.23 funciona sin cambios: Dexed para Windows suena. Su ventana, sin probar.
- Edición de clips de audio en la vista de canción (`src/clips.blood`, `src/arrange.blood`, `src/lanes.blood`): clic, Ctrl o caja seleccionan (`AudioClip.picked`, que no va en `.vein`); arrastrar mueve en el tiempo con la rejilla (Alt la ignora), parando en el tick 0 y en el clip vecino, sin cambiar de pista; los bordes recortan (el izquierdo mueve `offset` con `frames_of` sin bajar de 0; el mínimo es 240 ticks con rejilla o 30 con Alt); Ctrl+E parte por el puntero o en el playhead si está seleccionado; clic derecho (o arrastrando) y Delete borran. Todo hace `Roll.touch`/`Look.audio_clips` para deshacer y empuja 64 `Cmd.Clip`. Copiar, cortar, pegar y repetir con teclado todavía no valen para clips de audio.
- Pistas de audio (`v0.2-audio`): `Track.audio` toca un solo WAV con `Track.audio_clips` (`daw.song.AudioClip`: `start`, `len` en ticks, `offset` en frames). `Cmd.Clip` es el código 25 de `Link` (23/24 son de automatización). La cola de `Link` es de 3 palabras (`a`, `b`, `d`): `Clip` va en `a` y `b` y deja `d` a 0. El WAV se abre con `sampler.open` y el hilo de audio lee el primer bloque con `sampler.data` (`FIRST`) dentro de `Part.walk`; sin alocar ni bloquear. `Part.quiet` calla la pista si ningún clip la toca. `Roll.play_on` con un `.wav` hace pista de audio (`sound_on` permite forzar sampler); al llegar el `Loaded`, `Desk.hear` pone un clip entero desde el tick 0 (`audio_for` evita repetirlo) y manda 64 `Cmd.Clip`. Límite 64 clips por pista; se editan con el ratón (siguiente línea). `vein 6` escribe `audio RUTA` (relativa si está dentro de la carpeta de la canción; `write_in`/`read_in`) y `audio_clip START LEN OFFSET`; sin audio se sigue escribiendo 3 o 4. La 5 queda para automatización (`curve`). `get_song` dice `Audio <archivo>` y `set_track` rechaza instrumento o preset en esas pistas. `drawblood audio [CANCIÓN] SONIDO.wav` y `--wav SONIDO.wav`.
- Stems (`src/export.blood`): `drawblood stems CANCIÓN [BASE]` (sin ventana, síncrono) y "Export stems..." en File (diálogo de guardar como .wav, luego `Order.Stems` en el hilo de exportar). Un WAV por pista audible (`Roll.level_of(i) != 0` y viva), con las demás en mute y sus curvas de nivel quitadas; se conserva máster, efectos, pan, envíos, drive, duck y automatización de la pista, y la duración sale del `last_tick` de la canción entera. Nombres `BASE - NOMBRE.wav` con `/` y NUL cambiados por `_`, espacios recortados y un número si se repiten. Una canción de una sola pista da un stem idéntico al export normal.
- Marcadores (`src/markers.blood`): `Marker { tick, name }` en `Roll.markers`, ordenados, sin dos en el mismo tick y hasta 64; los nombres van recortados y miden como mucho 60 bytes. `Roll.was_markers` y `Step.markers` los devuelven con deshacer; `settle` los fija. La tecla M (sin piano) pone uno en el playhead, redondeado a tick, con el primer nombre «Marker N» libre y abre la escritura del nombre; clic en la regla lleva el playhead, doble clic renombra, arrastrar mueve con la rejilla de la canción (Alt la ignora; si cae sobre otro, lo sustituye) y clic derecho lo quita. `vein 8` escribe `marker <tick> <nombre>` (sin marcadores sigue saliendo 3, 5 o 6) y `get_song` los da como `markers: [{beat, name}]`. No cambia lo que suena.
- `src/tools_edit.blood`: legato (G), strum (U) y arpegio (I) sobre las notas seleccionadas de la pista actual, o todas si no hay selección. Legato alarga cada nota hasta la siguiente del mismo tono si hay hueco; strum separa los acordes de grave a agudo 15 ticks; arpegio los reparte desde su inicio con notas de un múltiplo de `SNAP` que quepa en la más larga. Cada uno es un paso de deshacer, avisa en `r.says` y espera si `r.busy()`. Teclas dentro de `if !r.piano.on`; `Msg.Legato`, `Msg.Strum` y `Msg.Arpeggio`.
- Cuenta atrás antes de grabar (`src/record.blood`, `src/countin_tests.blood`): `Roll.count_in` (por defecto sí; se guarda en `settings` como `count_in on|off`). Con `R` estando parado, `Roll.toggle_record` no arranca: manda `Cmd.Countdown { frames }` (código 27 de `Link`; el 26 es del compresor), pone `r.record = true` y `r.playing` sigue false; `Roll.count_left` son segundos de una barra (`frames_of(3840, tempo) / 48000`) y `Roll.tick_countin(dt)` (junto a `tick_preview`/`tick_jam` en `daw.win.sync`) la baja y al llegar a 0 llama a `play()` con `record` (el playhead no se mueve durante la cuenta y la barra enseña REC encendido). `Song` guarda `countdown`/`countdown_at`; `Song.advance` emite los clics (uno por negra, paso 0.035 en la primera del compás y 0.023 en las demás) y `Walk.counting` hace que `Part.quiet` no procese pistas, ni notas ni audio ni plugins; `.Play` y `.Stop`/`.Seek` (vía `jump`) ponen `countdown` a 0, y `.Countdown` se ignora si ya suena o durante la cuenta. `R`, Espacio o Escape durante la cuenta la cancelan (`.Stop`), y `seek`, `Files.adopt`/`come` también; `R` con la canción sonando entra al momento sin cuenta. "Count-in before recording" en File (`.CountIn`) lo enciende o apaga y escribe `on`/`off`; `drive say` dice `playing=`, `record=`, `count_in=` y `counting=`.
- Compresor por pista (`src/comp.blood`, `daw.comp.Comp`): `Part.comp.render` va en `Part.perform` (tras `grit`), detector de pico con los dos canales juntos, umbral -20 dBFS, rodilla de 14 dB y ratio 1:1..8:1; ataque 5 ms y caída 150 ms; compensación para que un seno de 0.5 a 1000 quede a -1,2 dB RMS y baje el pico, y a 0 no toca nada (bit a bit). `Cmd.Comp` es el código 26 de `Link` (`a` = 26 | pista<<8, `d` = valor). En el motor es `Part.comp` y `Part.comp_at`, y el objetivo de automatización es `487 + pista` (487..502; `CURVE_SLOTS` = 503, los parámetros del instrumento siguen en 103..486). En la ventana: `Track.comp`, `Roll.set_comp`, `Aim.Comp`, `Roll.strip_of`, `Mixed.comp`, y MCP `comp` en `get_song`/`set_track` y `track N comp` en `set_automation`. Mezclador: `Strip.comp`; en tiras altas (>=380) Drive, Duck y Comp van en tres columnas de 22 y Pan centrado debajo; en medianas (>=250) la segunda fila es Drive, Duck y Comp; las cortas no cambian. `vein 7` (`COMPRESSED`) escribe `comp N` (0..1000) solo si es > 0, y una curva de compresor también lo pide; la 5 y la 6 se siguen abriendo. Pruebas en `src/comp_tests.blood` y en song/auto/auto_song/controls/tools/vein/vein_fuzz.

## Entorno (2026-12-28)

- Blood 0.0.26, Clang 23.1.7, PipeWire 1.6.12 con cabeceras de desarrollo.
- Están las dependencias de Wayland, XCB, xkbcommon, FreeType, HarfBuzz y Fontconfig.
- `wgpu-native` 29.0.1.1 instalado desde AUR en `/usr`. El wrapper de Clang del README de `pkg/ui` no vale para un proyecto externo.
- Si se instala una cabecera que `pkg/ui` detecta con `__has_include`, Blood puede reutilizar el `.o` viejo: borra `k2-objects` de este proyecto en `~/.cache/blood/v1/ws/`.

## Reglas

- Usa la skill `blood` antes de tocar `.blood`.
- El callback de audio no aloca, no bloquea y no hace I/O.
- Pregunta antes de instalar paquetes del sistema.

## Sonido, escucha y jam (2026-12-30, rama `v0.2-sound`)

- `src/synth.blood`: un LFO lento (`life`) mueve el ancho de pulso y la deriva de cada copia (`tone.pwm`, `tone.drift` por voz); la velocidad además oscurece el filtro. Presets retocados: Warm Keys, Round Bass, Saw Lead, Pluck, Muted Pluck, Bell y Air Pad. Sus números están también en `demo/make.py`: si cambian en `presets()`, regenera `demo/demo.vein`.
- `src/preview.blood`: clic simple en un preset del navegador lo suena en una pista que use ese instrumento (la actual si vale; si no, la primera viva y audible). Manda los `Cmd.Param` del preset y un `Cmd.Preview`, y devuelve los mandos a los 0,26 s (`Roll.tick_preview` se llama desde `daw.win.sync`), al elegir otro preset, al cambiar de instrumento o al mover un control (`Roll.set_param`). No toca `Roll.tracks`, ni `undo`, ni `dirty`. `drive` `say` muestra `dirty=` y `preview=`; `engine` muestra `sounding=`.
- `src/zoom.blood`: `Z` (sin Ctrl) encuadra lo que se ve: en el piano roll el clip mostrado (`Roll.frame_notes`, ahora público) y en la canción todos los clips (o el bucle si no hay clips). En el mezclador no hace nada. `Msg.Fit` en `src/roll.blood`.
- `src/jam.blood`: `J` enciende o apaga un patrón de corcheas con `Cmd.Preview` en la pista actual: en nuestro sinte sigue la raíz y la escala de la canción; en la batería alterna bombo, caja y charles. No toca notas, undo ni `dirty`, y se apaga al darle a Play, al sonar la canción, si la pista se calla (M/S/solo) o se quita. `Msg.Jam` y campo `Roll.jam`; `tick_jam` va junto a `tick_preview` en `daw.win.sync`. No toca `vein`: no añade líneas ni versiones.
- Cambios mínimos en `src/roll.blood`: campos `preview` y `jam`; `Msg.Fit` y `Msg.Jam`; `set_param` cancela la escucha; `play` apaga el jam. En `src/paint.blood` las teclas `z`, `Z` y `j` van dentro de `if !r.piano.on` para no pisar el piano de letras. `src/drive.blood` añade `dirty=`, `preview=`, `jam=` a `say` y `sounding=` a `engine`.
- Las probé con `drive` (capturas y `say`/`engine`): el preset no cambia `dirty` ni crea undo; `Z` encuadra clip y canción; el jam suena y se apaga. El sinte nuevo sonó en la demo a -18,1 LUFS (antes -18,5), sin clipping.


## Sesión (v0.3, rama `v0.3-session`)

- `src/views.blood`: `View.Session`; `Roll.tabs` tiene pestaña Session (Song, Mixer, Session, Notes, Sound, Browser en Split; Notes, Song, Mixer, Session, Sound, Browser en Full). En `place`, la vista Session usa el área `.Song` entera, como Song; dentro, `views.blood` manda pintar `session_paint` y el ratón a `session_down`. `paint.blood` hace que Tab recorra Song → Mixer → Session en Split y Notes → Song → Mixer → Session en Full; Mayús+Escape manda `Msg.SessionStop`.
- `src/session.blood`: rejilla una fila por pista viva (cabecera con nombre y color, alto 40) y columnas = escenas 1..N, N = max(8, máx clips de pista); celda `c` de una pista es su clip `c` (`r.tracks[t].clips` en orden); las pistas de audio salen vacías con «audio». Cabecera de escena = lanzar toda la columna (el clip `c` de cada pista, o parar la pista si no tiene clip allí); clic en celda = si ese clip está sonando o en cola, parar la pista; si no, lanzarlo; clic en la cabecera de pista = parar su sesión y enfocarla; «Stop all» = parar todo. Estado solo de ventana en `Roll.session` (`Session { lanes: Vec<Stage>, head: f32 }`, `Stage = Idle | Pending { clip, at } | Playing { clip } | Stopping { clip, at }`, uno por pista) y `Roll.tick_session()` (en `daw.win.sync`) pasa Pending a Playing y Stopping a Idle cuando `r.head` llega a `at` (o da la vuelta al bucle). `at` = 0 si está parado (lanza con `seek(0)` + `play` y el clip suena ya) o el siguiente compás tras `head` (`floor(head/BAR)*BAR + BAR`, topado al fin del bucle para esperar la vuelta). `Roll.clear_session` (en `play()` al parar y en `seek()`) vacía las pistas y manda `.SessionClear` si había algo; `Roll.give` no manda nada de sesión y `daw.files.snapshot` llama `drop_session` para exportar el arreglo. No toca `.vein`, ni undo ni `dirty`.
- Motor (`src/song.blood`): `Cmd.Session { track, start, len, at }` (código 40 de `Link`), `Cmd.SessionStop { track, at }` (41) y `Cmd.SessionClear` (42). `Song.apply` convierte `at` en espera en frames (`session_wait`: 0 si `at` es 0 o ya pasó; si no frames hasta `frames_of(at)`; `at` al final o más allá espera al fin del bucle) y la guarda en `Part.session: SessionPlay { on, start, len, phase, armed, arm_on, arm_start, arm_len, wait }`. `SessionStop` con `at` futuro sustituye cualquier lanzamiento armado. `Song.jump` (`.Stop`, `.Seek`) borra `Part.session` de todas las pistas. `Part.walk` separa `walk_session` cuando `session.on || session.armed`; alli los tramos son de arreglo (`arrange_sound`, mismo `collect`/`play` con `Walk.span`) o de clip (`session_sound`, `collect`/`play` con `from = frames_of(clip.start) + phase` y ticks limitados a `[clip.start, clip.start + clip.len)`), cortando exactamente en `wait` y en el fin del bucle del clip; `phase` es un contador en frames del clip que no mira el bucle de la canción (la fase no se rompe al dar la vuelta el bucle). Un cambio armado se aplica en el frame exacto en que `wait` llega a 0. Un clip de sesión suena solo su bucle y tapa el arreglo de esa pista; al pararlo (`SessionStop` o `SessionClear`) vuelve el arreglo; una pista sin clip de sesión sigue con el arreglo. `Part.quiet` devuelve `false` si `session.on || session.armed`. Nada aloca en el hilo de audio (`@budget(max_heap_allocs: 0)` en `session_wait`, `Walk.turned`, `session_sound`, `arrange_sound`, `walk_session`). `src/session_tests.blood`: pruebas del motor (onsets por `beats`, wrap del bucle, dos pistas, quiet, Stop/Seek, cola de `Link`) y de la rejilla (rectángulos, clics por `Roll.update`, `outbox`, escenas, Stop all, snapshot/give).
