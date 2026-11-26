// Cuestionario de gustos (ADR-0009): grupo, dieta, periodo y región, hasta 5 valores por pregunta.
// Se puede saltar (Inicio muestra entonces dinosaurios con ficha completa) y editar después desde
// Perfil (`/cuestionario?desde=perfil`). Invitados: se guarda en el teléfono; con cuenta, en la API.
import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { AvisoEnvio } from '@/components/AvisoEnvio';
import { Boton } from '@/components/Boton';
import { Chip } from '@/components/Chip';
import { EstadoCarga, EstadoError } from '@/components/Estados';
import { Pantalla } from '@/components/Pantalla';
import { Silueta } from '@/components/Silueta';
import { Texto } from '@/components/Texto';
import { useSesion } from '@/contexto/Sesion';
import { useContinentes, useDietas, useGrupos, usePeriodos } from '@/hooks/useCatalogos';
import { useGuardarGustos, useGustos } from '@/hooks/useGustos';
import type { Gustos } from '@/lib/api/tipos';
import { colores, espacio } from '@/lib/tema';

const MAX_POR_PREGUNTA = 5;
type Pregunta = keyof Gustos;

interface Opcion {
  valor: string;
  etiqueta: string;
  silueta?: string;
}

function terminar(desdePerfil: boolean) {
  if (desdePerfil && router.canGoBack()) router.back();
  else router.replace('/(tabs)');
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
  if (consultas.some((c) => c.isPending)) return <EstadoCarga mensaje="Preparando las preguntas…" />;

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
      desdePerfil={desde === 'perfil'}
    />
  );
}

const PREGUNTAS: { clave: Pregunta; titulo: string; ayuda: string }[] = [
  { clave: 'grupo', titulo: '¿Qué tipo de dinosaurios te gustan?', ayuda: 'Por ejemplo, los terópodos como el T. rex.' },
  { clave: 'dieta', titulo: '¿Qué comían?', ayuda: 'Según los datos de su grupo.' },
  { clave: 'periodo', titulo: '¿De qué época?', ayuda: 'Del más antiguo al más reciente.' },
  { clave: 'region', titulo: '¿De qué parte del mundo?', ayuda: 'Donde se encontraron sus fósiles.' },
];

function Formulario({
  opciones,
  inicial,
  desdePerfil,
}: {
  opciones: Record<Pregunta, Opcion[]>;
  inicial: Gustos;
  desdePerfil: boolean;
}) {
  const { estado } = useSesion();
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

  const enviar = () => guardar.mutate(seleccion, { onSuccess: () => terminar(desdePerfil) });

  return (
    <Pantalla desplazable testID="pantalla-cuestionario">
      <View style={estilos.cabecera}>
        <Texto variante="titulo1">{desdePerfil ? 'Tus gustos' : 'Cuéntanos qué te gusta'}</Texto>
        <Texto color="textoSecundario">
          Elige lo que quieras en cada pregunta (hasta {MAX_POR_PREGUNTA}). Con esto armamos «Según tus
          gustos». {estado === 'usuario' ? 'Se guarda en tu cuenta.' : 'Se guarda en este teléfono.'}
        </Texto>
      </View>

      {PREGUNTAS.map(({ clave, titulo, ayuda }) => {
        const elegidos = seleccion[clave];
        const lleno = elegidos.length >= MAX_POR_PREGUNTA;
        return (
          <View key={clave} style={estilos.pregunta} accessibilityRole="list">
            <Texto variante="titulo3">{titulo}</Texto>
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
                    pista={!activo && lleno ? `Ya elegiste ${MAX_POR_PREGUNTA}; quita uno para elegir otro.` : undefined}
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
        <Boton titulo={desdePerfil ? 'Guardar cambios' : 'Guardar y continuar'} cargando={guardar.isPending} onPress={enviar} />
        <Boton
          titulo={desdePerfil ? 'Cancelar' : 'Saltar'}
          variante="texto"
          accessibilityHint={
            desdePerfil
              ? 'Vuelve sin guardar cambios.'
              : 'Sin cuestionario te mostraremos dinosaurios con la ficha completa. Puedes responderlo después desde Perfil.'
          }
          onPress={() => terminar(desdePerfil)}
        />
      </View>
    </Pantalla>
  );
}

const estilos = StyleSheet.create({
  cabecera: { gap: espacio.s },
  pregunta: { gap: espacio.s },
  opciones: { flexDirection: 'row', flexWrap: 'wrap', gap: espacio.s },
  acciones: { gap: espacio.s },
});
