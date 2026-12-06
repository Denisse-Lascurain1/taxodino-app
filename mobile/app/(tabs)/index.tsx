// Inicio: «Según tus gustos» arriba y el catálogo completo abajo (con filtros y carga continua).
import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { ActivityIndicator, FlatList, ScrollView, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Boton } from '@/components/Boton';
import { Chip } from '@/components/Chip';
import { EstadoCarga, EstadoError, EstadoVacio } from '@/components/Estados';
import { TarjetaDinoEncuesta } from '@/components/TarjetaDinoEncuesta';
import { TarjetaDinosaurio } from '@/components/TarjetaDinosaurio';
import { Texto } from '@/components/Texto';
import { useSesion } from '@/contexto/Sesion';
import { useCatalogo } from '@/hooks/useCatalogo';
import { useDietas, useGrupos, usePaises, usePeriodos } from '@/hooks/useCatalogos';
import { useRecomendaciones } from '@/hooks/useRecomendaciones';
import type { FiltrosCatalogo } from '@/lib/api/rutas';
import { colores, espacio, radio } from '@/lib/tema';

// Desde Inicio: al terminar regresa aquí, con los textos de la encuesta («¡Ver mis dinos!»).
const abrirEncuesta = () => router.push({ pathname: '/cuestionario', params: { desde: 'inicio' } });

function SeccionGustos() {
  const recomendaciones = useRecomendaciones();
  const datos = recomendaciones.data;
  const sinCuestionario = datos?.basado_en === 'fichas_completas';

  return (
    <View style={estilos.seccion} accessibilityLabel="Según tus gustos">
      {/* Sin cuestionario, la dino encuesta es lo primero que hay que hacer: tarjeta destacada. */}
      {sinCuestionario ? (
        <TarjetaDinoEncuesta
          destacada
          testID="tarjeta-dino-encuesta"
          antetitulo="Paso 1 · 4 preguntas rápidas"
          titulo="¿Qué dinos te gustan?"
          texto="Responde la dino encuesta y te mostramos los dinosaurios perfectos para ti."
          boton="¡Responde la dino encuesta!"
          alPresionar={abrirEncuesta}
        />
      ) : null}
      <View style={[estilos.filaTitulo, sinCuestionario && estilos.separado]}>
        <Texto variante="titulo2" style={estilos.flex}>
          {sinCuestionario ? 'Para empezar' : 'Según tus gustos'}
        </Texto>
        {sinCuestionario ? null : (
          <Boton
            titulo="Editar"
            variante="texto"
            accessibilityHint="Abre la dino encuesta para cambiar tus respuestas"
            onPress={abrirEncuesta}
          />
        )}
      </View>
      {sinCuestionario ? (
        <Texto variante="pequeno" color="textoSecundario">
          Mientras tanto, estos tienen la ficha completa.
        </Texto>
      ) : null}

      {recomendaciones.isPending ? (
        <ActivityIndicator color={colores.primario} accessibilityLabel="Cargando recomendaciones" />
      ) : recomendaciones.error ? (
        <View style={estilos.errorPequeno} accessibilityRole="alert">
          <Texto color="error">No pudimos cargar tus recomendaciones.</Texto>
          <Boton titulo="Reintentar" variante="secundario" onPress={() => void recomendaciones.refetch()} />
        </View>
      ) : datos && datos.elementos.length === 0 ? (
        <Texto color="textoSecundario">
          Ya marcaste todo lo que coincide con tus gustos. Prueba a ampliar tu dino encuesta.
        </Texto>
      ) : (
        <FlatList
          horizontal
          data={datos?.elementos ?? []}
          keyExtractor={(d) => String(d.id)}
          contentContainerStyle={estilos.carrusel}
          showsHorizontalScrollIndicator={false}
          renderItem={({ item }) => (
            <TarjetaDinosaurio
              dinosaurio={item}
              compacta
              explicacion={sinCuestionario ? undefined : item.explicacion}
            />
          )}
        />
      )}
    </View>
  );
}

function Filtros({
  filtros,
  cambiar,
}: {
  filtros: FiltrosCatalogo;
  cambiar: (f: FiltrosCatalogo) => void;
}) {
  const [abiertos, setAbiertos] = useState(false);
  const grupos = useGrupos();
  const periodos = usePeriodos();
  const dietas = useDietas();
  const paises = usePaises();
  // El país llega como código ISO (desde la ficha o el mapa); el chip muestra su nombre.
  const nombrePais = paises.data?.find((p) => p.iso === filtros.pais)?.nombre ?? filtros.pais;
  const activos = [filtros.grupo, filtros.periodo, filtros.dieta, filtros.pais].filter(Boolean).length;

  const alternar = (clave: 'grupo' | 'periodo' | 'dieta', valor: string) =>
    cambiar({ ...filtros, [clave]: filtros[clave] === valor ? undefined : valor });

  return (
    <View style={estilos.seccion}>
      <View style={estilos.filaTitulo}>
        <Texto variante="titulo2" style={estilos.flex}>
          Todos los dinosaurios
        </Texto>
        <Boton
          titulo={abiertos ? 'Ocultar filtros' : `Filtros${activos ? ` (${activos})` : ''}`}
          variante="texto"
          accessibilityState={{ expanded: abiertos }}
          onPress={() => setAbiertos((a) => !a)}
        />
      </View>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={estilos.chips}>
        <Chip
          etiqueta="Por nombre"
          activo={(filtros.orden ?? 'nombre') === 'nombre'}
          alPresionar={() => cambiar({ ...filtros, orden: 'nombre' })}
        />
        <Chip
          etiqueta="Del más antiguo"
          activo={filtros.orden === 'antiguedad'}
          alPresionar={() => cambiar({ ...filtros, orden: 'antiguedad' })}
        />
        {filtros.pais ? (
          <Chip
            etiqueta={`País: ${nombrePais} ✕`}
            activo
            pista="Quita el filtro de país"
            alPresionar={() => cambiar({ ...filtros, pais: undefined })}
          />
        ) : null}
      </ScrollView>
      {abiertos ? (
        <View style={estilos.panel}>
          {[
            { titulo: 'Grupo', clave: 'grupo' as const, opciones: (grupos.data ?? []).map((g) => [g.valor, g.nombre]) },
            { titulo: 'Periodo', clave: 'periodo' as const, opciones: (periodos.data ?? []).map((p) => [p.nombre, p.nombre]) },
            { titulo: 'Dieta', clave: 'dieta' as const, opciones: (dietas.data ?? []).map((d) => [d.nombre, d.nombre]) },
          ].map((f) => (
            <View key={f.clave} style={estilos.grupoFiltro}>
              <Texto variante="cuerpoNegrita">{f.titulo}</Texto>
              <View style={estilos.chipsEnvueltos}>
                {f.opciones.map(([valor, etiqueta]) => (
                  <Chip
                    key={valor}
                    etiqueta={etiqueta ?? ''}
                    activo={filtros[f.clave] === valor}
                    alPresionar={() => alternar(f.clave, valor ?? '')}
                  />
                ))}
              </View>
            </View>
          ))}
          {activos ? (
            <Boton
              titulo="Quitar todos los filtros"
              variante="secundario"
              onPress={() => cambiar({ orden: filtros.orden })}
            />
          ) : null}
        </View>
      ) : null}
    </View>
  );
}

export default function Inicio() {
  const { pais } = useLocalSearchParams<{ pais?: string }>();
  // Al llegar con otro país (desde la ficha o el mapa) se vuelve a montar con ese filtro.
  return <ContenidoInicio key={pais ?? 'todos'} paisInicial={pais} />;
}

function ContenidoInicio({ paisInicial }: { paisInicial?: string }) {
  const zona = useSafeAreaInsets();
  const { usuario } = useSesion();
  const [filtros, setFiltros] = useState<FiltrosCatalogo>(paisInicial ? { pais: paisInicial } : {});
  const catalogo = useCatalogo(filtros);

  const cabecera = (
    <View style={estilos.cabecera}>
      <Texto variante="titulo1">{usuario ? `Hola, ${usuario.nombre}` : 'Taxodino'}</Texto>
      <SeccionGustos />
      <Filtros filtros={filtros} cambiar={setFiltros} />
      {catalogo.data ? (
        <Texto variante="pequeno" color="textoSecundario" accessibilityLiveRegion="polite">
          {catalogo.data.total.toLocaleString('es-MX')} dinosaurios
        </Texto>
      ) : null}
    </View>
  );

  return (
    <FlatList
      testID="lista-inicio"
      style={estilos.fondo}
      contentContainerStyle={[
        estilos.contenido,
        { paddingTop: zona.top + espacio.l, paddingLeft: zona.left + espacio.l, paddingRight: zona.right + espacio.l },
      ]}
      data={catalogo.data?.elementos ?? []}
      keyExtractor={(d) => String(d.id)}
      ListHeaderComponent={cabecera}
      renderItem={({ item }) => <TarjetaDinosaurio dinosaurio={item} />}
      ItemSeparatorComponent={() => <View style={{ height: espacio.m }} />}
      onEndReachedThreshold={0.5}
      onEndReached={() => {
        if (catalogo.hasNextPage && !catalogo.isFetchingNextPage) void catalogo.fetchNextPage();
      }}
      ListEmptyComponent={
        catalogo.isPending ? (
          <EstadoCarga mensaje="Cargando dinosaurios…" />
        ) : catalogo.error ? (
          <EstadoError error={catalogo.error} alReintentar={() => void catalogo.refetch()} />
        ) : (
          <EstadoVacio
            titulo="Ningún dinosaurio coincide"
            mensaje="Prueba con menos filtros."
            accion={{ titulo: 'Quitar filtros', alPresionar: () => setFiltros({}) }}
          />
        )
      }
      ListFooterComponent={
        catalogo.isFetchingNextPage ? (
          <ActivityIndicator color={colores.primario} style={estilos.pie} accessibilityLabel="Cargando más" />
        ) : catalogo.error && catalogo.data ? (
          <EstadoError error={catalogo.error} alReintentar={() => void catalogo.fetchNextPage()} />
        ) : undefined
      }
    />
  );
}

const estilos = StyleSheet.create({
  fondo: { flex: 1, backgroundColor: colores.fondo },
  contenido: { paddingBottom: espacio.xxl, gap: 0 },
  cabecera: { gap: espacio.xl, marginBottom: espacio.m },
  seccion: { gap: espacio.s },
  filaTitulo: { flexDirection: 'row', alignItems: 'center', gap: espacio.s },
  separado: { marginTop: espacio.l },
  flex: { flex: 1 },
  carrusel: { gap: espacio.m, paddingVertical: espacio.xs },
  chips: { gap: espacio.s },
  chipsEnvueltos: { flexDirection: 'row', flexWrap: 'wrap', gap: espacio.s },
  panel: {
    gap: espacio.l,
    padding: espacio.l,
    backgroundColor: colores.superficie,
    borderRadius: radio.tarjeta,
    borderWidth: 1,
    borderColor: colores.bordeSuave,
  },
  grupoFiltro: { gap: espacio.s },
  errorPequeno: { gap: espacio.s, alignItems: 'flex-start' },
  pie: { marginVertical: espacio.l },
});
