# Registro de cambios

Todos los cambios importantes de este proyecto se documentan en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el proyecto usa [Versionado Semántico](https://semver.org/lang/es/).

## [Sin publicar]

### Agregado

- ML (etapa 1 de la v0.5.0): usuarios sintéticos para entrenar el recomendador (ADR-0021), **solo en
  archivos** de `ml/data/` (fuera de git), nunca en la base. `ml/generar_datos.py` genera 2000 usuarios
  con semilla 42 a partir de los 1349 dinosaurios reales de `data/clean/`: gusto real con combinaciones
  que existen en el catálogo, afinidad por los dinosaurios conocidos y curiosidad (que el cuestionario no
  recoge), cuestionario declarado imperfecto, e interacciones de todos los tipos. División por usuario
  70/15/15 escondiendo el 20 % de los me gusta y favoritos en validación y prueba. Reglas y números en
  `docs/ml/datos-sinteticos.md`; pruebas en `ml/tests/`.
- ML (etapa 2 de la v0.5.0): modelo de dos torres (`ml/src/modelo.py`, dimensión 64, unos 70 mil
  parámetros) y `ml/train.py`: softmax sobre todo el catálogo ponderada por la señal, término logístico
  para «no me interesa», arranque en frío, parada temprana y selección entre 5 semillas solo con
  validación, y ablación sin dieta / sin grupo / sin ambos. Escribe los metadatos en
  `ml/models/modelo_v1.json` y la torre de usuario en `backend/app/recomendador/modelo_v1.json`, que se
  calcula en Python puro (`torre_usuario.py`, sin PyTorch); los pesos `.pt` y los embeddings `.csv`
  quedan fuera de git. Diseño en `docs/ml/index.md`.
- ML (etapa 3 de la v0.5.0): `ml/evaluate.py` evalúa una sola vez en prueba el modelo, populares,
  «Según tus gustos» (`ml/src/lineas_base.py`, la misma regla que la app) y un oráculo con el gusto real.
  El modelo v1 **no supera** a «Según tus gustos» (Recall@10 0.066 contra 0.098, NDCG@10 0.048 contra
  0.064, cobertura 0.323 contra 0.343) y **queda inactivo**. Resultados en `docs/ml/resultados-v1.md`.
- ML: venv propio `ml/.venv` (Python 3.12, torch solo CPU) y `ml/requirements.txt` reducido a torch,
  numpy, matplotlib, pytest y ruff.

### Cambiado

- App: `expo` 58.1.1 y `expo-router` 58.0.34 (`npx expo install --fix`), los dos paquetes que
  `npx expo-doctor` marcó al cerrar la v0.4.0; ahora pasa sus 20 comprobaciones.

## [0.4.0] - 2026-12-06

### Agregado

- «Según tus gustos» (ADR-0015): función reutilizable `recomendar_por_gustos` y rutas
  `GET` (con sesión) y `POST` (invitados) `/v1/recomendaciones/segun-gustos`; excluye favoritos, me gusta y
  no me interesa; sin cuestionario devuelve dinosaurios con ficha completa.
- Mapa de países desde Natural Earth 1:110m con proyección Equal Earth (ADR-0016):
  `data/scripts/generar_mapa.py` → `mobile/assets/mapa/paises.json`. Natural Earth en Créditos y atribución.
- App: tema visual aprobado (colores con contraste verificado en pruebas, Nunito y Atkinson Hyperlegible,
  espaciados de 4 pt, zonas táctiles de 48 pt), componentes base, siluetas como componentes de
  `react-native-svg` y huella original.
- App: cliente de la API con tipos generados desde el OpenAPI, errores tipados (sin conexión, servidor
  despertando, validación…), renovación única de la sesión y sesión opcional que sigue como invitado.
- App: pantalla «Despertando el servidor» con reintento automático (~90 s) y espera de la red cuando no hay
  conexión; sesión de invitado o con cuenta; cuestionario guardado en el teléfono que se sincroniza al
  iniciar sesión.
- App: pantalla de bienvenida (grupo 1 de pantallas), con la huella junto al título y siluetas de
  dinosaurios.
- App: componente `Pantalla` que respeta la zona segura (barra de estado y de gestos) y evita que el
  teclado tape los campos; lo usan todas las pantallas.
- App (grupo 2): iniciar sesión con usuario o correo, crear cuenta (con aviso de que el correo puede llegar
  a spam) y recuperar la contraseña en dos pasos (correo, y código de 6 dígitos con contraseña nueva).
  Mensajes claros para credenciales inválidas, usuario o correo en uso, código incorrecto y límite de
  intentos con el tiempo de espera; «Reintentar» si el servidor despierta o no hay conexión.
- App: al iniciar sesión o registrarse se sincroniza el cuestionario del invitado; si la cuenta ya tenía
  gustos, un diálogo pregunta cuáles conservar.
- ADR-0017 (sesión en la app) y ADR-0018 (tipos generados desde el OpenAPI).
- App (grupo 3): cuestionario de gustos (grupo con silueta, dieta, periodo y región; hasta 5 por
  pregunta; «Saltar»; editable desde Perfil), Inicio con «Según tus gustos» (o «Para empezar» con fichas
  completas si no hay cuestionario) y el catálogo completo con filtros, orden y carga continua, Buscar
  (espera 300 ms entre teclas, por nombre o especie) y la ficha del dinosaurio (imagen con autor y
  licencia o silueta, dieta «inferida por su grupo», periodo «Entre…», medidas solo si existen, especies,
  curiosidades y fuentes).
- App: me gusta, favorito y no me interesa en la ficha, con cambio inmediato que se revierte si la API
  falla; los invitados ven un aviso amable para crear cuenta. Con sesión se registran la vista (con su
  duración) y la búsqueda.
- App: pestañas Inicio, Buscar, Mapa, Favoritos y Perfil (Perfil inicial con «Editar mis gustos»).
- Manual «Probar en el celular»: IP correcta con `ipconfig`, firewall solo en redes privadas, hotspot y
  cómo levantar la API desde `backend`.
- Desarrollo por cable USB en un solo comando, `npm run dev` (`scripts/dev-usb.ps1`): comprueba adb y el
  celular, cierra un uvicorn o Metro viejo en los puertos 8000 y 8081, arranca la API con el Python de
  `backend\.venv` y Expo con `--localhost`, crea y confirma los `adb reverse`, los recrea al reconectar el
  cable y cierra todo con Ctrl+C. Reemplaza a `npm run android:usb`.
- `npm run diagnostico` (`scripts/diagnostico-usb.ps1`): revisa adb, túneles, la API desde la PC y desde el
  celular, la URL de `mobile/.env` y los puertos, y dice qué falla y cómo arreglarlo.
- App: en desarrollo, la pantalla «Despertando el servidor» muestra la URL de la API que usa.
- Manual «Probar en el celular»: secciones «Problemas conocidos» (los nueve que pasaron) y «Problemas
  posibles».
- Imágenes (ADR-0019): ancho, alto, tipo (fósil, ilustración, diagrama, modelo o mapa, según las categorías
  de Commons) y miniatura grande en `imagenes` (migración `0006`); la API los expone en el resumen y en la
  ficha. `data/clean/reporte_imagenes.md` con forma, tamaño y tipo de las 1168 imágenes.
- Excepción `imagen` en `data/scripts/excepciones.json` para usar la silueta cuando una imagen no sirve.
- App: «Galería de imágenes» (solo en desarrollo, desde Perfil) para revisar todas las imágenes como
  tarjeta o como en la ficha, con filtros por forma, tipo y tamaño.
- `npm run dev` revisa los túneles cada 10 s y recrea el que falte (`expo start --android` borra el del
  8000), y avisa si la computadora estuvo suspendida.
- App (grupo 4): Favoritos con carga continua, «jalar para actualizar», estados de carga, error y vacío
  («Explorar dinosaurios»); se actualiza al marcar o quitar un favorito en la ficha. Sin cuenta explica
  que los favoritos necesitan una y ofrece crearla o iniciar sesión.
- App (grupo 4): Perfil completo con los datos de la cuenta, aviso de correo sin verificar («Reenviar
  correo», con aviso de spam, y «Ya lo verifiqué»), editar gustos, y cerrar sesión en este teléfono o en
  todos los dispositivos, con confirmación. Los datos se recargan al volver a la pestaña.
- App (grupo 4): «Tus datos» para editar nombre y nombre de usuario (solo envía lo que cambió; el usuario
  en uso se indica bajo su campo) y «Cambiar contraseña» (pide la actual; cierra las demás sesiones y
  guarda los tokens nuevos de este teléfono en `expo-secure-store`).
- API: campo `dieta_nota` en la ficha del dinosaurio; explica por qué falta la dieta cuando PBDB no la
  registra (nota propia para los sauropodomorfos tempranos). Actualización del ADR-0010 y sección
  «“Dieta desconocida” es un valor válido» en `docs/ml/index.md` para la v0.5.0.
- API: `GET /v1/favoritos` acepta `orden` (`reciente`, por defecto, o `nombre`) y `grupo`; el total
  cuenta solo los del grupo. Nueva ruta `GET /v1/favoritos/grupos` con los grupos presentes en los
  favoritos del usuario y cuántos hay de cada uno, para los filtros de la pantalla Favoritos.
- App: Favoritos en cuadrícula de dos columnas con contador, orden «Más recientes» o «A–Z» y filtro por
  los grupos que hay en la colección (los resuelve la API). La estrella de cada tarjeta (48 pt) quita el
  favorito con un aviso «Deshacer» de 8 s que se anuncia al lector de pantalla: el envío a la API espera a
  que pase el tiempo, se quite otro o se salga de la pestaña, así que deshacer conserva la fecha. Nuevo
  estado vacío «Tu colección de dinos está vacía» con «Explorar dinosaurios» y «Buscar».
- App (grupo 5): Mapa por país (ADR-0016) con los 177 países de Natural Earth coloreados en cuatro tramos
  según sus dinosaurios (`GET /v1/catalogos/paises`), con leyenda y atribución. Zoom con dos dedos hacia
  los dedos, arrastre y botones «Acercar», «Alejar» y «Ver el mapa completo». Al tocar un país se ven sus
  dinosaurios y registros fósiles, y «Ver sus dinosaurios» abre Inicio filtrado; los países sin
  dinosaurios lo dicen. Vista «Lista» (más dinosaurios o A–Z) para lectores de pantalla y países
  pequeños. Mientras carga o si la API falla, el mapa se dibuja en gris, con «Reintentar».
- App (grupo 5): Créditos y fuentes (`GET /v1/creditos`), sin cuenta: PBDB, Wikidata, Wikipedia en
  español, Natural Earth y Wikimedia Commons con su uso, licencia y enlace; explicación de que cada imagen
  muestra su autor y licencia, imágenes por licencia, número de descripciones de Wikipedia, criterio de
  fronteras de Natural Earth y la nota sobre siluetas y licencias. Se abre desde Perfil («Acerca de
  Taxodino») y desde la atribución del Mapa.
- App (grupo 5): Aviso de privacidad integral, que se lee sin cuenta y sin conexión (el texto va en
  `lib/privacidad.ts`), con la fecha de última actualización. Incluye que la dino encuesta del invitado y
  las búsquedas recientes se guardan solo en el teléfono. El correo del equipo es la constante
  `CORREO_EQUIPO`: mientras esté pendiente se muestra «Correo por confirmar». Se abre desde Bienvenida,
  Crear cuenta y Perfil.
- App (grupo 5): «Borrar cuenta» en Perfil, en su propia pantalla. Explica qué se borra
  (`DELETE /v1/perfil`: cuenta, dino encuesta, favoritos, señales, recomendaciones y sesiones), pide la
  contraseña (error bajo el campo si no es correcta, aviso de espera con demasiados intentos y
  «¿Olvidaste tu contraseña?») y confirma con un diálogo. Al terminar también borra del teléfono la dino
  encuesta y las búsquedas recientes, y sigue como invitado. Nueva variante «peligro» del botón (blanco
  sobre el rojo de error, contraste verificado).

### Cambiado

- App: el filtro de país de Inicio muestra el nombre del país («País: México») en lugar de su código.

- `EXPO_PUBLIC_API_URL` para el cable USB es `http://127.0.0.1:8000`, nunca `localhost` (en algunos
  celulares resuelve a IPv6 y el túnel de adb solo cubre IPv4).
- App: las imágenes se muestran completas (sin recortar), centradas sobre fondo blanco; en la ficha el alto
  depende de la proporción. Miniaturas de 960 px (listas) y 1280 px (ficha) en lugar de 500 px.
- App: el crédito dice «Imagen:» en lugar de «Foto:», precedido del tipo cuando se conoce.
- App: el texto usa una copia de Atkinson Hyperlegible con el cero sin diagonal (ADR-0020).
- API: «Carnívoro (insectívoro)» o «Carnívoro (piscívoro e insectívoro)» cuando PBDB lo precisa; la
  categoría sigue siendo «Carnívoro».
- App: la ficha ya no oculta la dieta cuando falta; muestra «Dieta: Sin datos confiables» y la nota de
  `dieta_nota`. La dieta sigue vacía en la base: no se infiere por el grupo.
- App: cuestionario de gustos más amigable, solo en textos y diseño (las respuestas se guardan igual):
  saludo con el primer nombre («¡Hola, dino Aidee!») o «¡Hola, futuro paleontólogo!» para invitados,
  hasta en 2 líneas; silueta en el encabezado; barra de progreso con frases según las preguntas
  respondidas; cada pregunta en una tarjeta numerada; botón «¡Ver mis dinos!» y pantalla de éxito con
  «¡Vámonos!». Los emojis no los lee el lector de pantalla. La ayuda de Dieta dice «Según lo que
  registra la Paleobiology Database.».
- App: la pantalla de éxito del cuestionario, para invitados, invita a crear cuenta o iniciar sesión para
  conservar sus gustos (se suben a la cuenta al entrar, sin pisar los que ya tuviera; ADR-0017).
  «¡Vámonos!» sigue siendo el botón principal.
- App: «¿Olvidaste tu contraseña?» en Perfil → Cambiar contraseña lleva a la recuperación con código por
  correo, con el correo de la cuenta ya escrito. La pantalla sigue pidiendo la contraseña actual.
- App: «Dino encuesta». En Inicio, sin cuestionario, una tarjeta destacada («¿Qué dinos te gustan?»,
  silueta y botón «¡Responde la dino encuesta!») reemplaza al enlace «Responder» y va antes de «Para
  empezar». En Perfil, la sección «Tus gustos» se llama «Dino encuesta» («Editar mi dino encuesta»).
  Desde Inicio, el cuestionario muestra «¡Ver mis dinos!» y «¡Vámonos!» y regresa a Inicio (antes se
  abría como desde Perfil y decía «Volver al perfil»).
- App: Buscar con «Búsquedas recientes» (los últimos 8 dinosaurios abiertos, guardados solo en el
  teléfono, con «Borrar historial»), atajos «Prueba con…» (12 géneros del catálogo elegidos a mano, en
  `mobile/lib/atajosBusqueda.json`; `data/tests` comprueba que existan) y, sin resultados, consejos,
  atajos y «Explorar el catálogo». Título «Busca un dinosaurio» y campo con lupa.

### Corregido

- *Supersaurus* ya no muestra la foto del paleontólogo James A. Jensen, que lo describió:
  excepción `imagen` en `data/scripts/excepciones.json`; usa la silueta de su grupo. `data/clean`
  regenerado.
- `npm run dev` no reconocía que Metro estaba listo (en PowerShell 5.1 la respuesta de `/status` llega como
  bytes) y cerraba la API a los 3 minutos. Ahora la salida de Expo se guarda en `mobile/.expo-dev.log`, se
  detectan sus preguntas (puerto ocupado, actualizar Expo Go, iniciar sesión) con qué contestar, y si Metro
  no queda listo o se cierra una ventana se muestra el log y se pregunta antes de cerrar. Teclas `r`
  (recargar la app) y `l` (ver el log).
- `npm run dev` y el diagnóstico ya no se quedan colgados si el servicio de adb no responde: le dan 15 s,
  y `npm run dev` lo reinicia.
- Pruebas de la app: un archivo corrido solo (`npx jest tests/x.test.tsx`) ya no se queda unos 5 min
  esperando antes de salir; el `QueryClient` de las pruebas usa `gcTime: Infinity` para que TanStack
  Query no deje el temporizador de limpieza del caché. También desaparece el aviso «A worker process
  has failed to exit gracefully» al correr todas.
- App: al restablecer la contraseña con el código teniendo la sesión iniciada, la app olvida la sesión del
  teléfono (la API ya las cerró todas) y lleva a «Iniciar sesión», en lugar de quedarse con tokens
  revocados y mostrar el aviso de «sesión perdida».

- Texto con doble codificación UTF-8 en `mobile/package.json` y en la migración `0001`.
- Los archivos Markdown generados por `construir_catalogo.py` se escriben con LF también en Windows.

## [0.3.0] - 2026-11-25

### Agregado

- API versionada bajo `/v1` (ADR-0014); `/health` también en la raíz para Render.
- Autenticación: registro, login con usuario o correo, renovación con rotación y detección de reutilización,
  cierre de sesión, verificación de correo por enlace y recuperación por código de 6 dígitos.
- Seguridad: bcrypt (contraseñas de 8 a 64 caracteres y máximo 72 bytes), hash falso en login para que el
  tiempo no revele qué cuentas existen, errores genéricos en español sin repetir valores enviados, y el
  servidor no arranca si `JWT_SECRET` falta o tiene menos de 32 caracteres.
- Límite de intentos en memoria con IP del cliente detrás del proxy de Render (ADR-0011), con pruebas de que
  un `X-Forwarded-For` falso no lo evita.
- Correo con Brevo en segundo plano y consola en desarrollo (ADR-0012); el correo sin verificar no bloquea
  la app.
- Catálogo: listado paginado con filtros, ficha con atribución, `periodo_texto`, `dieta_texto` y
  `ficha_completa`, catálogos de grupos, periodos, dietas y países, y créditos.
- Búsqueda difusa normalizada (sin acentos, y→i, sin letras dobles) con índice trigram (ADR-0013).
- Búsqueda por especie: "rex", "t rex" y "tyrannosaurus rex" encuentran a *Tyrannosaurus*. Migración
  `0005` con `especie_tipo` (solo si una fuente la da: PBDB, Wikidata P427 o única especie válida; 1281
  géneros), `especies` (especies válidas de PBDB; 1333) y `texto_busqueda` con su índice.
- Perfil, cambio de contraseña, gustos por grupo validados contra los catálogos y borrado de cuenta en
  cascada, con pruebas de que no queda nada del usuario.
- Favoritos, me gusta, no me interesa (estados excluyentes e idempotentes) e interacciones (eventos).
- Migraciones `0003` (tokens de correo y un estado por usuario, dinosaurio y tipo) y `0004` (búsqueda).
- `render.yaml` y manual de despliegue con la mitigación del servidor dormido y los respaldos de Neon.
- Pruebas de la API contra PostgreSQL: cada archivo carga el catálogo de prueba una vez y cada prueba corre
  en un SAVEPOINT.

### Cambiado

- Regla 6 de CLAUDE.md: el correo es la única llamada externa desde la API, siempre en segundo plano.
- La app móvil usa la URL base con `/v1`.

## [0.2.0] - 2026-11-25

### Agregado

- Modelos SQLAlchemy de las 14 tablas: catálogos, dinosaurios, usuarios y recomendaciones.
- Migración inicial `0001`: extensiones `vector` y `pg_trgm`, todo el esquema e índices trigram
  sobre `nombre` y `nombre_cientifico`.
- Columnas `grupo`, `pbdb_id` y `fuentes` (atribución por campo) en `dinosaurios`.
- Conexión a la base para la app (`app/core/db.py`) con la URL pooled de Neon.
- Pruebas del esquema y pruebas `db` de la migración con PostgreSQL + pgvector en CI.
- ADR-0006 (PostgreSQL con pgvector en CI), ADR-0007 (dimensión 64 del embedding) y
  ADR-0008 (catálogo inicial desde fuentes abiertas).
- `.gitattributes` para usar finales de línea LF.
- Cliente HTTP para fuentes externas con User-Agent, límite de velocidad, reintentos y caché local.
- Construcción del catálogo desde PBDB, Wikidata, Wikimedia Commons y Wikipedia en español, con
  reglas de limpieza, atribución por campo y `reporte_limpieza.md` (ADR-0008).
- Catálogo limpio en `data/clean/` (dinosaurios, imágenes, registros fósiles, curiosidades,
  periodos, dietas y países).
- Siluetas SVG originales por grupo para dinosaurios sin imagen libre.
- Script `seed` idempotente que carga `data/clean/` en la base.
- Página de documentación del catálogo y pruebas de las reglas de limpieza y del `seed`.
- Artículo de Wikipedia ES por el sitelink `eswiki` de Wikidata (con P842 = id de PBDB) y búsqueda por
  título solo como respaldo: el catálogo pasa de 1309 a 1349 dinosaurios (40 recuperados, ninguno perdido).
- Excepciones documentadas a las reglas de limpieza (`data/scripts/excepciones.json`): *Changchunsaurus*
  y *Balaur*.
- Nivel de la dieta (confirmada en el género o inferida por clado) y reporte de cobertura con "ficha
  completa".
- `data/clean/ATRIBUCION.md` con fuentes y licencias, incluido en la documentación.
- Migración `0002`: el cuestionario de gustos pregunta por grupo en lugar de tamaño; `preferencias_usuario`
  solo admite dieta, periodo, grupo y región (ADR-0009).
- Periodo "Entre <época 1> y <época 2>" cuando la primera aparición cruza dos épocas (43 dinosaurios),
  guardado en `fuentes.periodo.entre`.
- Reglas de presentación (`app/services/presentacion.py`): dieta "(inferida por su grupo)", periodo entre
  épocas e indicador de ficha completa, que no filtra (ADR-0010).
- Plan del recomendador actualizado: entradas sin medidas obligatorias y nota sobre la correlación entre
  dieta y grupo.
- Opción `--podar` del `seed` y protección de las pruebas `db` contra apuntar a `dev` o `main`
  (`TEST_DATABASE_URL`).

## [0.1.0] - 2026-11-24

### Agregado

- Estructura del repositorio: `backend/`, `mobile/`, `ml/`, `data/` y `docs/`.
- `CLAUDE.md` con las reglas del proyecto y skills `taxodino-release`, `taxodino-adr`,
  `taxodino-datos`, `taxodino-endpoint`, `taxodino-pantalla` y `taxodino-modelo`.
- Backend FastAPI con la ruta `GET /health`, configuración por `.env` y Alembic inicializado.
- App Expo (Expo Router, TanStack Query, expo-secure-store) con la pantalla de bienvenida.
- Documentación en MkDocs Material con `mike`, diagrama entidad-relación y ADR 0001 a 0005.
- Integración continua en GitHub Actions: pruebas, lint y build de la documentación.
- `README.md`, `LICENSE` (MIT), `.gitignore` y `.env.example`.
