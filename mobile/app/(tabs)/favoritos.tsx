// Favoritos (grupo 4): los dinosaurios que la persona marcó con la estrella, en cuadrícula de dos
// columnas con carga continua. Orden «Más recientes» o «A–Z» y filtro por grupo (los resuelve la API).
// La estrella de cada tarjeta lo quita con «Deshacer» durante 8 s (useQuitarFavorito).
// Sin cuenta no hay favoritos: se explica y se ofrece crear cuenta o iniciar sesión.
import { router, useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { ActivityIndicator, FlatList, Pressable, RefreshControl, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Boton } from '@/components/Boton';
import { Chip } from '@/components/Chip';
import { EstadoCarga, EstadoError, EstadoVacio } from '@/components/Estados';
import { Pantalla } from '@/components/Pantalla';
import { Silueta } from '@/components/Silueta';
import { TarjetaFavorito } from '@/components/TarjetaFavorito';
import { Texto } from '@/components/Texto';
import { useSesion } from '@/contexto/Sesion';
import { type OrdenFavoritos, useFavoritos, useGruposFavoritos } from '@/hooks/useFavoritos';
import { type AvisoQuitar, useQuitarFavorito } from '@/hooks/useQuitarFavorito';
import { colores, espacio, radio, TAMANO_TACTIL } from '@/lib/tema';

const ORDENES: { valor: OrdenFavoritos; etiqueta: string }[] = [
  { valor: 'reciente', etiqueta: 'Más recientes' },
  { valor: 'nombre', etiqueta: 'A–Z' },
];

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

function ColeccionVacia() {
  return (
    <View style={estilos.vacio} testID="favoritos-vacio">
      <View style={estilos.circulo}>
        <Silueta grupo="teropodo" ancho={130} decorativa />
      </View>
      <Texto variante="titulo2" color="primarioOscuro" accessibilityRole="header" style={estilos.centrado}>
        Tu colección de dinos está vacía
      </Texto>
      <Texto color="textoSecundario" style={estilos.centrado}>
        Toca la estrella en la ficha de un dinosaurio para guardarlo aquí.
      </Texto>
      <View style={estilos.botonesVacio}>
        <Boton titulo="Explorar dinosaurios" onPress={() => router.push('/(tabs)')} />
        <Boton titulo="Buscar" variante="secundario" onPress={() => router.push('/(tabs)/buscar')} />
      </View>
    </View>
  );
}

/** Aviso oscuro abajo de la pantalla, de 48 pt o más, que se anuncia al lector de pantalla. */
function Aviso({ aviso, alDeshacer }: { aviso: AvisoQuitar; alDeshacer: () => void }) {
  const { nombre } = aviso.dinosaurio;
  return (
    <View style={estilos.aviso} accessibilityLiveRegion="polite" testID="aviso-favoritos">
      <Texto color="sobrePrimario" style={estilos.flex}>
        {aviso.tipo === 'quitado' ? (
          <>
            Quitaste <Texto variante="cientifico" color="sobrePrimario">{nombre}</Texto> de favoritos
          </>
        ) : (
          <>
            No pudimos quitar <Texto variante="cientifico" color="sobrePrimario">{nombre}</Texto>. Revisa tu
            conexión e inténtalo de nuevo.
          </>
        )}
      </Texto>
      {aviso.tipo === 'quitado' ? (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Deshacer"
          accessibilityHint={`Deja a ${nombre} en tus favoritos`}
          onPress={alDeshacer}
          style={({ pressed }) => [estilos.deshacer, pressed && estilos.presionado]}
        >
          <Texto variante="boton" color="primarioClaro">
            Deshacer
          </Texto>
        </Pressable>
      ) : null}
    </View>
  );
}

function ListaFavoritos() {
  const zona = useSafeAreaInsets();
  const [orden, setOrden] = useState<OrdenFavoritos>('reciente');
  const [grupoElegido, setGrupo] = useState<string | null>(null);
  const grupos = useGruposFavoritos();
  const listaGrupos = grupos.data ?? [];
  // Si el grupo elegido ya no está en los favoritos (se quitó el último), se muestra «Todos».
  const grupo =
    grupoElegido && grupos.data && !grupos.data.some((g) => g.valor === grupoElegido) ? null : grupoElegido;
  const favoritos = useFavoritos(orden, grupo);
  const { ocultos, aviso, quitar, deshacer, confirmar } = useQuitarFavorito();

  // Al salir de la pestaña se envía el favorito que quedó pendiente de «Deshacer».
  useFocusEffect(useCallback(() => () => confirmar(), [confirmar]));

  const todos = favoritos.data?.elementos ?? [];
  const visibles = todos.filter((d) => !ocultos.has(d.id));
  const total = Math.max(0, (favoritos.data?.total ?? 0) - (todos.length - visibles.length));
  const conFavoritos = total > 0 || grupo !== null;

  return (
    <View style={estilos.fondo}>
      <FlatList
        testID="lista-favoritos"
        style={estilos.fondo}
        contentContainerStyle={[
          estilos.contenido,
          {
            paddingTop: zona.top + espacio.xl,
            paddingLeft: zona.left + espacio.l,
            paddingRight: zona.right + espacio.l,
          },
          aviso ? estilos.espacioAviso : null,
        ]}
        data={visibles}
        numColumns={2}
        columnWrapperStyle={estilos.fila}
        keyExtractor={(d) => String(d.id)}
        ListHeaderComponent={
          <View style={estilos.cabecera}>
            <View style={estilos.titulo}>
              <Texto variante="titulo1" color="primarioOscuro" accessibilityRole="header">
                Favoritos
              </Texto>
              {favoritos.data && total > 0 ? (
                <Texto color="textoSecundario" accessibilityLiveRegion="polite">
                  {total === 1 ? '1 dinosaurio' : `${total.toLocaleString('es-MX')} dinosaurios`}
                </Texto>
              ) : null}
            </View>
            {favoritos.data && conFavoritos ? (
              <>
                <View style={estilos.chips} accessibilityLabel="Ordenar">
                  {ORDENES.map((o) => (
                    <Chip
                      key={o.valor}
                      etiqueta={o.etiqueta}
                      activo={orden === o.valor}
                      pista={o.valor === 'reciente' ? 'Los últimos que guardaste, primero' : 'Por nombre'}
                      alPresionar={() => setOrden(o.valor)}
                    />
                  ))}
                </View>
                {listaGrupos.length > 1 ? (
                  <View style={estilos.chips} accessibilityLabel="Filtrar por grupo">
                    <Chip etiqueta="Todos" activo={grupo === null} alPresionar={() => setGrupo(null)} />
                    {listaGrupos.map((g) => (
                      <Chip
                        key={g.valor}
                        etiqueta={g.nombre}
                        activo={grupo === g.valor}
                        pista={g.favoritos === 1 ? '1 favorito' : `${g.favoritos} favoritos`}
                        alPresionar={() => setGrupo(grupo === g.valor ? null : g.valor)}
                      />
                    ))}
                  </View>
                ) : null}
              </>
            ) : null}
          </View>
        }
        renderItem={({ item }) => (
          <View style={estilos.celda}>
            <TarjetaFavorito dinosaurio={item} alQuitar={quitar} />
          </View>
        )}
        refreshControl={
          <RefreshControl
            refreshing={favoritos.isRefetching && !favoritos.isFetchingNextPage}
            onRefresh={() => {
              void favoritos.refetch();
              void grupos.refetch();
            }}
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
          ) : favoritos.error && !favoritos.data ? (
            <EstadoError error={favoritos.error} alReintentar={() => void favoritos.refetch()} />
          ) : grupo ? (
            <EstadoVacio
              titulo="Ya no quedan favoritos de este grupo"
              accion={{ titulo: 'Ver todos', alPresionar: () => setGrupo(null) }}
            />
          ) : (
            <ColeccionVacia />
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
      {aviso ? (
        <View style={[estilos.zonaAviso, { left: zona.left + espacio.l, right: zona.right + espacio.l }]}>
          <Aviso aviso={aviso} alDeshacer={deshacer} />
        </View>
      ) : null}
    </View>
  );
}

export default function Favoritos() {
  const { estado } = useSesion();
  if (estado === 'cargando') return <EstadoCarga />;
  return estado === 'usuario' ? <ListaFavoritos /> : <SinCuenta />;
}

const estilos = StyleSheet.create({
  fondo: { flex: 1, backgroundColor: colores.fondo },
  contenido: { flexGrow: 1, gap: espacio.m, paddingBottom: espacio.xxl },
  espacioAviso: { paddingBottom: espacio.xxl + TAMANO_TACTIL + espacio.xl },
  cabecera: { gap: espacio.m, marginBottom: espacio.xs },
  titulo: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    alignItems: 'baseline',
    columnGap: espacio.s,
  },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: espacio.s },
  fila: { gap: espacio.m },
  // Cada celda ocupa media fila; con un número impar, la última no se estira a todo el ancho.
  celda: { flex: 1, maxWidth: '50%' },
  bloque: { gap: espacio.l },
  pie: { marginVertical: espacio.l },
  vacio: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: espacio.l,
    paddingHorizontal: espacio.m,
    paddingBottom: espacio.xxxl,
  },
  circulo: {
    width: 168,
    height: 168,
    borderRadius: radio.pastilla,
    backgroundColor: colores.primarioClaro,
    alignItems: 'center',
    justifyContent: 'center',
  },
  centrado: { textAlign: 'center' },
  botonesVacio: { alignSelf: 'stretch', gap: espacio.m - 2 },
  zonaAviso: { position: 'absolute', bottom: espacio.m },
  aviso: {
    minHeight: 52,
    flexDirection: 'row',
    alignItems: 'center',
    gap: espacio.s,
    paddingLeft: espacio.l,
    paddingRight: espacio.s,
    paddingVertical: espacio.xs,
    borderRadius: radio.boton,
    backgroundColor: colores.texto,
  },
  flex: { flex: 1 },
  deshacer: {
    minHeight: TAMANO_TACTIL,
    minWidth: TAMANO_TACTIL,
    paddingHorizontal: espacio.m,
    alignItems: 'center',
    justifyContent: 'center',
  },
  presionado: { opacity: 0.8 },
});
