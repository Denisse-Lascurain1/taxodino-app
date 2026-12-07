// «Galería de imágenes» (solo en desarrollo): muchas tarjetas seguidas para revisar en el celular cómo
// se ven todas las imágenes. Si una no sirve, se marca en data/scripts/excepciones.json (ADR-0019).
import { Redirect } from 'expo-router';
import { useMemo, useState } from 'react';
import { ActivityIndicator, FlatList, ScrollView, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Chip } from '@/components/Chip';
import { Encabezado } from '@/components/Encabezado';
import { EstadoCarga, EstadoError, EstadoVacio } from '@/components/Estados';
import { ImagenFicha } from '@/components/ImagenFicha';
import { TarjetaDinosaurio } from '@/components/TarjetaDinosaurio';
import { Texto } from '@/components/Texto';
import { useGaleria } from '@/hooks/useGaleria';
import type { DinosaurioResumen } from '@/lib/api/tipos';
import { ETIQUETA_TIPO, orientacion } from '@/lib/imagenes';
import { colores, espacio } from '@/lib/tema';

type Vista = 'tarjeta' | 'ficha';
type Filtro =
  | 'todas'
  | 'horizontal'
  | 'vertical'
  | 'cuadrada'
  | 'fosil'
  | 'ilustracion'
  | 'diagrama'
  | 'modelo'
  | 'sin_tipo'
  | 'pequenas'
  | 'silueta';

const MUY_PEQUENA_PX = 600; // igual que data/clean/reporte_imagenes.md

const FILTROS: { valor: Filtro; etiqueta: string; cumple: (d: DinosaurioResumen) => boolean }[] = [
  { valor: 'todas', etiqueta: 'Con imagen', cumple: (d) => !!d.miniatura },
  { valor: 'horizontal', etiqueta: 'Horizontales', cumple: (d) => orientacion(d.imagen_ancho, d.imagen_alto) === 'horizontal' },
  { valor: 'vertical', etiqueta: 'Verticales', cumple: (d) => orientacion(d.imagen_ancho, d.imagen_alto) === 'vertical' },
  { valor: 'cuadrada', etiqueta: 'Cuadradas', cumple: (d) => orientacion(d.imagen_ancho, d.imagen_alto) === 'cuadrada' },
  { valor: 'fosil', etiqueta: 'Fósiles', cumple: (d) => d.imagen_tipo === 'fosil' },
  { valor: 'ilustracion', etiqueta: 'Ilustraciones', cumple: (d) => d.imagen_tipo === 'ilustracion' },
  { valor: 'diagrama', etiqueta: 'Diagramas', cumple: (d) => d.imagen_tipo === 'diagrama' },
  { valor: 'modelo', etiqueta: 'Modelos', cumple: (d) => d.imagen_tipo === 'modelo' },
  { valor: 'sin_tipo', etiqueta: 'Sin tipo', cumple: (d) => !!d.miniatura && !d.imagen_tipo },
  {
    valor: 'pequenas',
    etiqueta: `Muy pequeñas (< ${MUY_PEQUENA_PX} px)`,
    cumple: (d) => !!d.miniatura && Math.max(d.imagen_ancho ?? 0, d.imagen_alto ?? 0) < MUY_PEQUENA_PX,
  },
  { valor: 'silueta', etiqueta: 'Sin imagen (silueta)', cumple: (d) => !d.miniatura },
];

function Datos({ d }: { d: DinosaurioResumen }) {
  const forma = orientacion(d.imagen_ancho, d.imagen_alto);
  const tipo = d.imagen_tipo ? (ETIQUETA_TIPO[d.imagen_tipo] ?? d.imagen_tipo) : 'sin tipo';
  return (
    <Texto variante="nota" color="textoSecundario" selectable>
      {d.miniatura
        ? `${d.nombre} · ${d.imagen_ancho ?? '?'}×${d.imagen_alto ?? '?'} px · ${forma ?? 'sin medidas'} · ${tipo}`
        : `${d.nombre} · silueta`}
    </Texto>
  );
}

function Elemento({ d, vista }: { d: DinosaurioResumen; vista: Vista }) {
  return (
    <View style={estilos.elemento}>
      {vista === 'tarjeta' ? (
        <TarjetaDinosaurio dinosaurio={d} />
      ) : (
        <ImagenFicha
          uri={d.miniatura}
          ancho={d.imagen_ancho}
          alto={d.imagen_alto}
          tipo={d.imagen_tipo}
          grupo={d.silueta}
          nombre={d.nombre}
        />
      )}
      <Datos d={d} />
    </View>
  );
}

function GaleriaImagenes() {
  const zona = useSafeAreaInsets();
  const galeria = useGaleria();
  const [vista, setVista] = useState<Vista>('tarjeta');
  const [filtro, setFiltro] = useState<Filtro>('todas');
  const elementos = useMemo(() => {
    const cumple = FILTROS.find((f) => f.valor === filtro)?.cumple ?? (() => true);
    return (galeria.data?.elementos ?? []).filter(cumple);
  }, [galeria.data, filtro]);
  const cargados = galeria.data?.elementos.length ?? 0;
  const total = galeria.data?.total ?? 0;

  const cabecera = (
    <View style={estilos.cabecera}>
      <Encabezado titulo="Galería de imágenes" />
      <Texto color="textoSecundario">
        Solo en desarrollo. Si una imagen no sirve (un mapa, un texto, un fragmento ilegible), márcala en
        data/scripts/excepciones.json y se usará la silueta.
      </Texto>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={estilos.chips}>
        <Chip etiqueta="Como tarjeta" activo={vista === 'tarjeta'} alPresionar={() => setVista('tarjeta')} />
        <Chip etiqueta="Como en la ficha" activo={vista === 'ficha'} alPresionar={() => setVista('ficha')} />
      </ScrollView>
      <View style={estilos.chipsEnvueltos}>
        {FILTROS.map((f) => (
          <Chip key={f.valor} etiqueta={f.etiqueta} activo={filtro === f.valor} alPresionar={() => setFiltro(f.valor)} />
        ))}
      </View>
      {galeria.data ? (
        <Texto variante="pequeno" color="textoSecundario" accessibilityLiveRegion="polite">
          {elementos.length} que coinciden · {cargados} de {total} dinosaurios cargados
        </Texto>
      ) : null}
    </View>
  );

  return (
    <FlatList
      testID="lista-galeria"
      style={estilos.fondo}
      contentContainerStyle={[
        estilos.contenido,
        { paddingTop: zona.top + espacio.l, paddingLeft: zona.left + espacio.l, paddingRight: zona.right + espacio.l },
      ]}
      data={elementos}
      keyExtractor={(d) => String(d.id)}
      ListHeaderComponent={cabecera}
      renderItem={({ item }) => <Elemento d={item} vista={vista} />}
      initialNumToRender={6}
      windowSize={7}
      onEndReachedThreshold={1}
      onEndReached={() => {
        if (galeria.hasNextPage && !galeria.isFetchingNextPage) void galeria.fetchNextPage();
      }}
      ListEmptyComponent={
        galeria.isPending ? (
          <EstadoCarga mensaje="Cargando el catálogo…" />
        ) : galeria.error ? (
          <EstadoError error={galeria.error} alReintentar={() => void galeria.refetch()} />
        ) : galeria.hasNextPage ? (
          <ActivityIndicator color={colores.primario} accessibilityLabel="Cargando más dinosaurios" />
        ) : (
          <EstadoVacio
            titulo="Ninguna imagen coincide"
            mensaje="Prueba con otro filtro."
            accion={{ titulo: 'Ver todas', alPresionar: () => setFiltro('todas') }}
          />
        )
      }
      ListFooterComponent={
        galeria.isFetchingNextPage ? (
          <ActivityIndicator color={colores.primario} style={estilos.pie} accessibilityLabel="Cargando más" />
        ) : galeria.error && galeria.data ? (
          <EstadoError error={galeria.error} alReintentar={() => void galeria.fetchNextPage()} />
        ) : undefined
      }
    />
  );
}

export default function PantallaGaleria() {
  // Herramienta de revisión: no existe en la app publicada.
  if (!__DEV__) return <Redirect href="/" />;
  return <GaleriaImagenes />;
}

const estilos = StyleSheet.create({
  fondo: { flex: 1, backgroundColor: colores.fondo },
  contenido: { paddingBottom: 48, gap: espacio.l },
  cabecera: { gap: espacio.m, marginBottom: espacio.s },
  chips: { gap: espacio.s },
  chipsEnvueltos: { flexDirection: 'row', flexWrap: 'wrap', gap: espacio.s },
  elemento: { gap: espacio.xs, marginBottom: espacio.l },
  pie: { marginVertical: espacio.l },
});
