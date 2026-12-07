// Mapa por país (grupo 5, ADR-0016): países coloreados según sus dinosaurios (GET /v1/catalogos/paises)
// sobre el mapa de Natural Earth que va dentro de la app. Al tocar un país se ve cuántos dinosaurios
// tiene y «Ver sus dinosaurios» abre Inicio filtrado por ese país. La vista «Lista» es la alternativa
// para lectores de pantalla y para países pequeños o que no salen en el mapa.
import { router } from 'expo-router';
import { useMemo, useState } from 'react';
import { ActivityIndicator, FlatList, Pressable, StyleSheet, View } from 'react-native';

import { Boton } from '@/components/Boton';
import { Chip } from '@/components/Chip';
import { EstadoCarga, EstadoError, EstadoVacio } from '@/components/Estados';
import { MapaPaises } from '@/components/MapaPaises';
import { Pantalla } from '@/components/Pantalla';
import { Texto } from '@/components/Texto';
import { usePaises } from '@/hooks/useCatalogos';
import { mensajeDeError } from '@/lib/api/errores';
import type { PaisCatalogo } from '@/lib/api/tipos';
import { ETIQUETAS_TRAMOS, MAPA, textoDinosaurios, textoRegistros } from '@/lib/mapa';
import { colores, coloresMapa, espacio, radio, TAMANO_TACTIL } from '@/lib/tema';

type Vista = 'mapa' | 'lista';
type Orden = 'dinosaurios' | 'nombre';

const verDinosaurios = (iso: string) => router.push({ pathname: '/(tabs)', params: { pais: iso } });

function Leyenda() {
  return (
    <View style={estilos.leyenda} accessible accessibilityLabel="Leyenda: dinosaurios por país, de 1 a 30 o más">
      <Texto variante="pequeno" color="textoSecundario">
        Dinosaurios:
      </Texto>
      {ETIQUETAS_TRAMOS.map((etiqueta, i) => (
        <View key={etiqueta} style={estilos.tramo}>
          <View style={[estilos.muestra, { backgroundColor: coloresMapa.escala[i] }]} />
          <Texto variante="pequeno">{etiqueta}</Texto>
        </View>
      ))}
    </View>
  );
}

/** Debajo del mapa: el país elegido, la carga o el error de los datos. */
function Detalle({
  paises,
  seleccionado,
}: {
  paises: ReturnType<typeof usePaises>;
  seleccionado: string | null;
}) {
  if (paises.isPending) {
    return (
      <View style={[estilos.tarjeta, estilos.fila]} accessibilityRole="progressbar" accessibilityLabel="Cargando los dinosaurios por país…">
        <ActivityIndicator color={colores.primario} />
        <Texto color="textoSecundario">Cargando los dinosaurios por país…</Texto>
      </View>
    );
  }
  if (paises.error) {
    return (
      <View style={[estilos.tarjeta, estilos.tarjetaError]} accessibilityRole="alert">
        <Texto variante="cuerpoNegrita" color="error">
          No pudimos cargar los dinosaurios por país
        </Texto>
        <Texto>{mensajeDeError(paises.error)}</Texto>
        <Boton titulo="Reintentar" onPress={() => void paises.refetch()} />
      </View>
    );
  }
  if (!seleccionado) {
    return (
      <View style={estilos.tarjeta}>
        <Texto color="textoSecundario">
          Toca un país para ver sus dinosaurios. Pellizca o usa los botones para acercarte.
        </Texto>
      </View>
    );
  }
  const pais = paises.data.find((p) => p.iso === seleccionado);
  const nombre = pais?.nombre ?? MAPA.paises.find((p) => p.iso === seleccionado)?.nombre ?? seleccionado;
  return (
    <View style={estilos.tarjeta} accessibilityLiveRegion="polite" testID="detalle-pais">
      <Texto variante="titulo3" accessibilityRole="header">
        {nombre}
      </Texto>
      {pais && pais.dinosaurios > 0 ? (
        <>
          <Texto color="textoSecundario">
            {textoDinosaurios(pais.dinosaurios)} · {textoRegistros(pais.registros)}
          </Texto>
          <Boton titulo="Ver sus dinosaurios" onPress={() => verDinosaurios(pais.iso)} />
        </>
      ) : (
        <Texto color="textoSecundario">Todavía no hay dinosaurios de este país en el catálogo.</Texto>
      )}
    </View>
  );
}

function VistaMapa({ paises }: { paises: ReturnType<typeof usePaises> }) {
  const [seleccionado, setSeleccionado] = useState<string | null>(null);
  const conteos = useMemo(
    () => (paises.data ? new Map(paises.data.map((p) => [p.iso, p.dinosaurios])) : null),
    [paises.data],
  );
  return (
    <>
      <View style={estilos.mapa} testID="mapa">
        <MapaPaises
          conteos={conteos}
          seleccionado={seleccionado}
          alTocar={setSeleccionado}
          etiqueta="Mapa de países coloreados según su número de dinosaurios. Con lector de pantalla, usa la vista Lista."
        />
      </View>
      {paises.data ? <Leyenda /> : null}
      <Detalle paises={paises} seleccionado={seleccionado} />
      <Pressable
        accessibilityRole="link"
        accessibilityLabel="Mapa: Natural Earth, dominio público. Ver créditos y fuentes"
        onPress={() => router.push('/creditos')}
        hitSlop={8}
        style={estilos.atribucion}
      >
        <Texto variante="nota" color="textoSecundario">
          Mapa: Natural Earth, dominio público ·{' '}
          <Texto variante="nota" color="primario" style={estilos.subrayado}>
            Créditos
          </Texto>
        </Texto>
      </Pressable>
    </>
  );
}

function FilaPais({ pais }: { pais: PaisCatalogo }) {
  const resumen = `${textoDinosaurios(pais.dinosaurios)} · ${textoRegistros(pais.registros)}`;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${pais.nombre}, ${resumen}`}
      accessibilityHint="Muestra sus dinosaurios en Inicio"
      onPress={() => verDinosaurios(pais.iso)}
      style={({ pressed }) => [estilos.filaPais, pressed && estilos.presionado]}
    >
      <Texto variante="cuerpoNegrita" style={estilos.flex}>
        {pais.nombre}
      </Texto>
      <Texto variante="pequeno" color="textoSecundario">
        {resumen}
      </Texto>
    </Pressable>
  );
}

function VistaLista({ paises }: { paises: ReturnType<typeof usePaises> }) {
  const [orden, setOrden] = useState<Orden>('dinosaurios');
  const lista = useMemo(() => {
    const conDinosaurios = (paises.data ?? []).filter((p) => p.dinosaurios > 0);
    return conDinosaurios.sort((a, b) =>
      orden === 'nombre'
        ? a.nombre.localeCompare(b.nombre, 'es')
        : b.dinosaurios - a.dinosaurios || a.nombre.localeCompare(b.nombre, 'es'),
    );
  }, [paises.data, orden]);

  if (paises.isPending) return <EstadoCarga mensaje="Cargando los países…" />;
  if (paises.error) return <EstadoError error={paises.error} alReintentar={() => void paises.refetch()} />;
  if (!lista.length) return <EstadoVacio titulo="Todavía no hay países con dinosaurios" />;

  return (
    <FlatList
      testID="lista-paises"
      style={estilos.flex}
      data={lista}
      keyExtractor={(p) => p.iso}
      ListHeaderComponent={
        <View style={estilos.cabeceraLista}>
          <Texto color="textoSecundario" accessibilityLiveRegion="polite">
            {lista.length === 1 ? '1 país' : `${lista.length} países`} con dinosaurios
          </Texto>
          <View style={estilos.chips} accessibilityLabel="Ordenar">
            <Chip etiqueta="Más dinosaurios" activo={orden === 'dinosaurios'} alPresionar={() => setOrden('dinosaurios')} />
            <Chip etiqueta="A–Z" activo={orden === 'nombre'} alPresionar={() => setOrden('nombre')} />
          </View>
        </View>
      }
      renderItem={({ item }) => <FilaPais pais={item} />}
      ItemSeparatorComponent={() => <View style={estilos.separador} />}
    />
  );
}

export default function Mapa() {
  const paises = usePaises();
  const [vista, setVista] = useState<Vista>('mapa');
  return (
    <Pantalla estiloContenido={estilos.contenido}>
      <Texto variante="titulo1" color="primarioOscuro">
        Mapa
      </Texto>
      <View style={estilos.chips} accessibilityLabel="Vista">
        <Chip etiqueta="Mapa" activo={vista === 'mapa'} alPresionar={() => setVista('mapa')} />
        <Chip etiqueta="Lista" activo={vista === 'lista'} alPresionar={() => setVista('lista')} />
      </View>
      {vista === 'mapa' ? <VistaMapa paises={paises} /> : <VistaLista paises={paises} />}
    </Pantalla>
  );
}

const estilos = StyleSheet.create({
  contenido: { gap: espacio.m },
  flex: { flex: 1 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: espacio.s },
  mapa: {
    flex: 1,
    minHeight: 200,
    borderRadius: radio.tarjeta,
    overflow: 'hidden',
    backgroundColor: coloresMapa.mar,
    borderWidth: 1,
    borderColor: colores.bordeSuave,
  },
  leyenda: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: espacio.m, rowGap: espacio.xs },
  tramo: { flexDirection: 'row', alignItems: 'center', gap: espacio.xs },
  muestra: {
    width: 16,
    height: 16,
    borderRadius: 4,
    borderWidth: 1,
    borderColor: colores.bordeControl,
  },
  tarjeta: {
    gap: espacio.s,
    padding: espacio.l,
    borderRadius: radio.tarjeta,
    backgroundColor: colores.superficie,
    borderWidth: 1,
    borderColor: colores.bordeSuave,
  },
  tarjetaError: { backgroundColor: colores.errorFondo, borderColor: colores.error },
  fila: { flexDirection: 'row', alignItems: 'center' },
  cabeceraLista: { gap: espacio.m, paddingBottom: espacio.m },
  filaPais: {
    minHeight: TAMANO_TACTIL + espacio.s,
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    columnGap: espacio.m,
    paddingVertical: espacio.s,
  },
  separador: { height: 1, backgroundColor: colores.bordeSuave },
  presionado: { opacity: 0.7 },
  atribucion: { alignSelf: 'flex-start', minHeight: 32, justifyContent: 'center' },
  subrayado: { textDecorationLine: 'underline' },
});
