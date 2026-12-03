// Favoritos (grupo 4): los dinosaurios que la persona marcó con la estrella, paginados con carga
// continua. Sin cuenta no hay favoritos: se explica y se ofrece crear cuenta o iniciar sesión.
import { router } from 'expo-router';
import { ActivityIndicator, FlatList, RefreshControl, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Boton } from '@/components/Boton';
import { EstadoCarga, EstadoError, EstadoVacio } from '@/components/Estados';
import { Pantalla } from '@/components/Pantalla';
import { TarjetaDinosaurio } from '@/components/TarjetaDinosaurio';
import { Texto } from '@/components/Texto';
import { useSesion } from '@/contexto/Sesion';
import { useFavoritos } from '@/hooks/useFavoritos';
import { colores, espacio } from '@/lib/tema';

function SinCuenta() {
  return (
    <Pantalla centrado testID="favoritos-invitado">
      <View style={estilos.bloque}>
        <Texto variante="titulo1">Favoritos</Texto>
        <Texto>
          Guarda aquí los dinosaurios que más te gustan tocando la estrella en su ficha. Para tener
          favoritos necesitas una cuenta; así no se pierden si cambias de teléfono.
        </Texto>
        <Boton titulo="Crear cuenta" onPress={() => router.push('/(auth)/registro')} />
        <Boton titulo="Iniciar sesión" variante="secundario" onPress={() => router.push('/(auth)/login')} />
      </View>
    </Pantalla>
  );
}

function ListaFavoritos() {
  const zona = useSafeAreaInsets();
  const favoritos = useFavoritos();
  const total = favoritos.data?.total ?? 0;

  return (
    <FlatList
      testID="lista-favoritos"
      style={estilos.fondo}
      contentContainerStyle={[
        estilos.contenido,
        { paddingTop: zona.top + espacio.l, paddingLeft: zona.left + espacio.l, paddingRight: zona.right + espacio.l },
      ]}
      data={favoritos.data?.elementos ?? []}
      keyExtractor={(d) => String(d.id)}
      ListHeaderComponent={
        <View style={estilos.cabecera}>
          <Texto variante="titulo1">Favoritos</Texto>
          {favoritos.data && total > 0 ? (
            <Texto variante="pequeno" color="textoSecundario" accessibilityLiveRegion="polite">
              {total === 1 ? '1 dinosaurio' : `${total.toLocaleString('es-MX')} dinosaurios`}
            </Texto>
          ) : null}
        </View>
      }
      renderItem={({ item }) => <TarjetaDinosaurio dinosaurio={item} />}
      ItemSeparatorComponent={() => <View style={{ height: espacio.m }} />}
      refreshControl={
        <RefreshControl
          refreshing={favoritos.isRefetching && !favoritos.isFetchingNextPage}
          onRefresh={() => void favoritos.refetch()}
          colors={[colores.primario]}
          accessibilityLabel="Actualizar favoritos"
        />
      }
      onEndReachedThreshold={0.5}
      onEndReached={() => {
        if (favoritos.hasNextPage && !favoritos.isFetchingNextPage) void favoritos.fetchNextPage();
      }}
      ListEmptyComponent={
        favoritos.isPending ? (
          <EstadoCarga mensaje="Cargando tus favoritos…" />
        ) : favoritos.error ? (
          <EstadoError error={favoritos.error} alReintentar={() => void favoritos.refetch()} />
        ) : (
          <EstadoVacio
            titulo="Todavía no tienes favoritos"
            mensaje="Abre la ficha de un dinosaurio y toca la estrella «Favorito» para guardarlo aquí."
            accion={{ titulo: 'Explorar dinosaurios', alPresionar: () => router.push('/(tabs)') }}
          />
        )
      }
      ListFooterComponent={
        favoritos.isFetchingNextPage ? (
          <ActivityIndicator color={colores.primario} style={estilos.pie} accessibilityLabel="Cargando más favoritos" />
        ) : favoritos.error && favoritos.data ? (
          <EstadoError error={favoritos.error} alReintentar={() => void favoritos.fetchNextPage()} />
        ) : undefined
      }
    />
  );
}

export default function Favoritos() {
  const { estado } = useSesion();
  if (estado === 'cargando') return <EstadoCarga />;
  return estado === 'usuario' ? <ListaFavoritos /> : <SinCuenta />;
}

const estilos = StyleSheet.create({
  fondo: { flex: 1, backgroundColor: colores.fondo },
  contenido: { flexGrow: 1, paddingBottom: espacio.xxl },
  cabecera: { gap: espacio.xs, marginBottom: espacio.l },
  bloque: { gap: espacio.l },
  pie: { marginVertical: espacio.l },
});
