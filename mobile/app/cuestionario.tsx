// Cuestionario de gustos (ADR-0009): grupo, dieta, periodo y región, hasta 5 valores por pregunta.
// Se puede saltar (Inicio muestra entonces dinosaurios con ficha completa) y editar después desde
// Perfil (`/cuestionario?desde=perfil`) o desde Inicio (`?desde=inicio`): ambos regresan a donde se
// abrió, pero solo desde Perfil cambian los textos («¡Guardar mis gustos!», «Volver al perfil»).
// Invitados: se guarda en el teléfono; con cuenta, en la API.
// Tono amigable: saludo con el primer nombre, barra de progreso y pantalla de éxito. Los emojis solo se
// ven: cada texto que los lleva tiene un accessibilityLabel sin emoji.
import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, View, type TextStyle } from 'react-native';

import { AvisoEnvio } from '@/components/AvisoEnvio';
import { Boton } from '@/components/Boton';
import { Chip } from '@/components/Chip';
import { Encabezado } from '@/components/Encabezado';
import { EstadoCarga, EstadoError } from '@/components/Estados';
import { Pantalla } from '@/components/Pantalla';
import { Silueta } from '@/components/Silueta';
import { Texto } from '@/components/Texto';
import { useSesion } from '@/contexto/Sesion';
import { useContinentes, useDietas, useGrupos, usePeriodos } from '@/hooks/useCatalogos';
import { useGuardarGustos, useGustos } from '@/hooks/useGustos';
import type { Gustos } from '@/lib/api/tipos';
import { colores, espacio, fuentes, radio } from '@/lib/tema';

const MAX_POR_PREGUNTA = 5;
type Pregunta = keyof Gustos;

interface Opcion {
  valor: string;
  etiqueta: string;
  silueta?: string;
}

/** De dónde se abrió: tras la bienvenida (sin parámetro), desde Inicio o desde Perfil. */
type Origen = 'bienvenida' | 'inicio' | 'perfil';

function origenDe(desde: string | undefined): Origen {
  return desde === 'perfil' || desde === 'inicio' ? desde : 'bienvenida';
}

/** Desde Inicio o Perfil se regresa a esa pantalla; tras la bienvenida se va a Inicio. */
function terminar(origen: Origen) {
  if (origen !== 'bienvenida' && router.canGoBack()) router.back();
  else router.replace('/(tabs)');
}

/** Primera palabra del nombre de la cuenta («Aidee López» → «Aidee»); null si no hay. */
function primerNombre(nombre: string | null | undefined): string | null {
  return nombre?.trim().split(/\s+/)[0] || null;
}

export default function Cuestionario() {
  const { desde } = useLocalSearchParams<{ desde?: string }>();
  const grupos = useGrupos();
  const dietas = useDietas();
  const periodos = usePeriodos();
  const continentes = useContinentes();
  const gustos = useGustos();
  const consultas = [grupos, dietas, periodos, continentes, gustos];

  const error = consultas.find((c) => c.error)?.error;
  if (error) {
    return (
      <Pantalla centrado>
        <EstadoError error={error} alReintentar={() => consultas.forEach((c) => void c.refetch())} />
      </Pantalla>
    );
  }
  if (consultas.some((c) => c.isPending)) return <EstadoCarga mensaje="Desenterrando las preguntas…" />;

  const opciones: Record<Pregunta, Opcion[]> = {
    grupo: (grupos.data ?? []).map((g) => ({ valor: g.valor, etiqueta: g.nombre, silueta: g.silueta })),
    dieta: (dietas.data ?? []).map((d) => ({ valor: d.nombre, etiqueta: d.nombre })),
    periodo: (periodos.data ?? []).map((p) => ({ valor: p.nombre, etiqueta: p.nombre })),
    region: (continentes.data ?? []).map((c) => ({ valor: c, etiqueta: c })),
  };

  return (
    <Formulario
      opciones={opciones}
      inicial={gustos.data ?? { dieta: [], periodo: [], grupo: [], region: [] }}
      origen={origenDe(desde)}
    />
  );
}

const PREGUNTAS: { clave: Pregunta; emoji: string; titulo: string; ayuda: string }[] = [
  { clave: 'grupo', emoji: '🦖', titulo: '¿Cuál es tu tipo de dino?', ayuda: 'Por ejemplo, los terópodos como el T. rex.' },
  {
    clave: 'dieta',
    emoji: '🌿',
    titulo: '¿Qué comían tus dinos favoritos?',
    ayuda: 'Según lo que registra la Paleobiology Database.',
  },
  { clave: 'periodo', emoji: '⏳', titulo: '¿A qué época viajarías?', ayuda: 'Del más antiguo al más reciente.' },
  { clave: 'region', emoji: '🌎', titulo: '¿Dónde excavamos?', ayuda: 'Donde se han encontrado sus fósiles.' },
];
const TOTAL = PREGUNTAS.length;

/** Frase de la barra según cuántas preguntas tienen al menos una respuesta. */
function fraseProgreso(respondidas: number, nombre: string | null): string {
  const frases = [
    '¡empecemos a excavar!',
    '¡buen comienzo!',
    '¡vas rugiendo!',
    nombre ? `¡Ya casi, dino ${nombre}!` : '¡Ya casi!',
    '¡excavación completa!',
  ];
  return `${respondidas} de ${TOTAL}: ${frases[Math.min(respondidas, frases.length - 1)]}`;
}

/** Título con emoji visible; el lector de pantalla lee solo el texto. */
function TituloConEmoji({
  texto,
  emoji,
  emojiAntes = false,
  variante,
  lineas,
  style,
}: {
  texto: string;
  emoji: string;
  emojiAntes?: boolean;
  variante: 'titulo1' | 'titulo2' | 'titulo3';
  lineas?: number;
  style?: TextStyle;
}) {
  return (
    <Texto
      variante={variante}
      accessibilityRole="header"
      accessibilityLabel={texto}
      numberOfLines={lineas}
      ellipsizeMode="tail"
      style={style}
    >
      {/* Espacio sin corte: el emoji nunca queda solo en otra línea. */}
      {emojiAntes ? `${emoji}\u00A0${texto}` : `${texto}\u00A0${emoji}`}
    </Texto>
  );
}

function BarraProgreso({ respondidas, nombre }: { respondidas: number; nombre: string | null }) {
  const frase = fraseProgreso(respondidas, nombre);
  return (
    <View
      style={estilos.progreso}
      accessible
      accessibilityRole="progressbar"
      accessibilityLabel={`Preguntas respondidas: ${frase}`}
      accessibilityValue={{ min: 0, max: TOTAL, now: respondidas }}
      testID="progreso-cuestionario"
    >
      <View style={estilos.riel}>
        <View style={[estilos.relleno, { width: `${(respondidas / TOTAL) * 100}%` }]} />
      </View>
      <Texto variante="pequeno" color="textoSecundario" numberOfLines={2} ellipsizeMode="tail">
        {frase}
      </Texto>
    </View>
  );
}

/** Solo para invitados: sus gustos están en el teléfono; al crear cuenta o iniciar sesión, la sesión
 * los sube a la cuenta sin pisar los que ya tuviera (ADR-0017). Aquí solo se abren esas pantallas. */
function InvitacionCuenta() {
  return (
    <View style={estilos.invitacion} testID="invitacion-cuenta">
      <TituloConEmoji texto="¿Quieres conservar tus gustos?" emoji="🦴" emojiAntes variante="titulo3" />
      <Texto>
        Tus respuestas están solo en este teléfono. Crea una cuenta gratis y se guardan en ella, junto con
        tus favoritos.
      </Texto>
      <View style={estilos.fila}>
        <Boton titulo="Crear cuenta" variante="secundario" onPress={() => router.push('/(auth)/registro')} />
        <Boton titulo="Ya tengo cuenta" variante="texto" onPress={() => router.push('/(auth)/login')} />
      </View>
    </View>
  );
}

function Exito({ origen, invitado }: { origen: Origen; invitado: boolean }) {
  const desdePerfil = origen === 'perfil';
  const titulo = desdePerfil ? '¡Listo! Guardamos tus nuevos gustos' : '¡Listo! Ya sabemos qué te gusta';
  return (
    <Pantalla desplazable centrado testID="cuestionario-guardado">
      <View style={[estilos.circulo, estilos.circuloCentrado]}>
        <Silueta grupo="sauropodomorfo" ancho={96} decorativa />
      </View>
      <View accessibilityLiveRegion="polite">
        <TituloConEmoji texto={titulo} emoji="🦕" variante="titulo2" />
      </View>
      {desdePerfil ? null : <Texto>Ya te preparamos dinosaurios según tus gustos.</Texto>}
      {invitado && !desdePerfil ? <InvitacionCuenta /> : null}
      <Boton titulo={desdePerfil ? 'Volver al perfil' : '¡Vámonos!'} onPress={() => terminar(origen)} />
    </Pantalla>
  );
}

function Formulario({
  opciones,
  inicial,
  origen,
}: {
  opciones: Record<Pregunta, Opcion[]>;
  inicial: Gustos;
  origen: Origen;
}) {
  const desdePerfil = origen === 'perfil';
  const { estado, usuario } = useSesion();
  const [seleccion, setSeleccion] = useState<Gustos>(inicial);
  const guardar = useGuardarGustos();

  const alternar = (pregunta: Pregunta, valor: string) =>
    setSeleccion((s) => {
      const actuales = s[pregunta];
      return {
        ...s,
        [pregunta]: actuales.includes(valor)
          ? actuales.filter((v) => v !== valor)
          : [...actuales, valor].slice(0, MAX_POR_PREGUNTA),
      };
    });

  const enviar = () => guardar.mutate(seleccion);

  if (guardar.isSuccess) return <Exito origen={origen} invitado={estado !== 'usuario'} />;

  const nombre = estado === 'usuario' ? primerNombre(usuario?.nombre) : null;
  const saludo = nombre ? `¡Hola, dino ${nombre}!` : '¡Hola, futuro paleontólogo!';
  const respondidas = PREGUNTAS.filter(({ clave }) => seleccion[clave].length > 0).length;

  return (
    <Pantalla desplazable testID="pantalla-cuestionario">
      {desdePerfil ? <Encabezado titulo="Tus gustos" volverA="/perfil" /> : null}
      <View style={estilos.cabecera}>
        <View style={[estilos.circulo, estilos.circuloCentrado]}>
          <Silueta grupo="teropodo" ancho={88} decorativa />
        </View>
        <TituloConEmoji texto={saludo} emoji="🦖" variante="titulo1" lineas={2} style={estilos.saludo} />
        <Texto>
          {desdePerfil
            ? 'Cambia tus respuestas cuando quieras y ajustamos tus recomendaciones.'
            : 'Responde esta dino encuesta y te recomendaremos los dinosaurios perfectos para ti.'}
        </Texto>
        <Texto variante="pequeno" color="textoSecundario">
          Elige hasta {MAX_POR_PREGUNTA} en cada pregunta.{' '}
          {estado === 'usuario' ? 'Se guarda en tu cuenta.' : 'Se guarda en este teléfono.'}
        </Texto>
      </View>

      <BarraProgreso respondidas={respondidas} nombre={nombre} />

      {PREGUNTAS.map(({ clave, emoji, titulo, ayuda }, i) => {
        const elegidos = seleccion[clave];
        const lleno = elegidos.length >= MAX_POR_PREGUNTA;
        return (
          <View key={clave} style={estilos.tarjeta} accessibilityRole="list">
            <Texto variante="pequeno" color="secundario" style={estilos.numero}>
              Pregunta {i + 1} de {TOTAL}
            </Texto>
            <TituloConEmoji texto={titulo} emoji={emoji} emojiAntes variante="titulo3" />
            <Texto variante="pequeno" color="textoSecundario">
              {ayuda} {elegidos.length} de {MAX_POR_PREGUNTA} elegidos.
            </Texto>
            <View style={estilos.opciones}>
              {opciones[clave].map((o) => {
                const activo = elegidos.includes(o.valor);
                return (
                  <Chip
                    key={o.valor}
                    etiqueta={o.etiqueta}
                    activo={activo}
                    deshabilitado={!activo && lleno}
                    pista={!activo && lleno ? `¡Ya elegiste ${MAX_POR_PREGUNTA}! Quita uno para elegir otro.` : undefined}
                    alPresionar={() => alternar(clave, o.valor)}
                    icono={o.silueta ? <Silueta grupo={o.silueta} ancho={44} decorativa color={colores.silueta} /> : undefined}
                  />
                );
              })}
            </View>
          </View>
        );
      })}

      <AvisoEnvio error={guardar.error} alReintentar={enviar} />
      <View style={estilos.acciones}>
        <Boton
          titulo={desdePerfil ? '¡Guardar mis gustos!' : '¡Ver mis dinos!'}
          cargando={guardar.isPending}
          onPress={enviar}
        />
        <Boton
          titulo={desdePerfil ? 'Cancelar' : 'Saltar'}
          variante="texto"
          accessibilityHint={
            desdePerfil
              ? 'Vuelve sin guardar cambios.'
              : 'Sin cuestionario te mostraremos dinosaurios con la ficha completa. Puedes responderlo después desde Perfil.'
          }
          onPress={() => terminar(origen)}
        />
      </View>
    </Pantalla>
  );
}

const estilos = StyleSheet.create({
  cabecera: { gap: espacio.s },
  circulo: {
    alignSelf: 'flex-start',
    padding: espacio.m,
    borderRadius: radio.pastilla,
    backgroundColor: colores.primarioClaro,
  },
  circuloCentrado: { alignSelf: 'center' },
  // Un poco menor que titulo1 (30/36) para que el saludo quepa completo en 2 líneas con el emoji.
  saludo: { fontSize: 26, lineHeight: 32 },
  progreso: { gap: espacio.xs },
  riel: { height: 10, borderRadius: radio.pastilla, backgroundColor: colores.bordeSuave, overflow: 'hidden' },
  relleno: { height: '100%', borderRadius: radio.pastilla, backgroundColor: colores.primario },
  tarjeta: {
    gap: espacio.s,
    padding: espacio.l,
    borderRadius: radio.tarjeta,
    borderWidth: 1,
    borderColor: colores.bordeSuave,
    backgroundColor: colores.superficie,
  },
  numero: { fontFamily: fuentes.cuerpoNegrita },
  // Misma tarjeta de aviso que en Perfil (correo sin verificar).
  invitacion: {
    gap: espacio.s,
    padding: espacio.l,
    borderRadius: radio.tarjeta,
    borderWidth: 1,
    borderColor: colores.aviso,
    backgroundColor: colores.avisoFondo,
  },
  fila: { flexDirection: 'row', flexWrap: 'wrap', gap: espacio.s, alignItems: 'center' },
  opciones: { flexDirection: 'row', flexWrap: 'wrap', gap: espacio.s },
  acciones: { gap: espacio.s },
});
