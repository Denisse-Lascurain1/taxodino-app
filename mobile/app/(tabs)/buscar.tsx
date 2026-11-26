// Búsqueda difusa por nombre o especie (tolera errores: «tiranosaurus», «rex», «braquiosaurio»).
import { useQuery } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { ActivityIndicator, FlatList, StyleSheet, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { EstadoError, EstadoVacio } from '@/components/Estados';
import { TarjetaDinosaurio } from '@/components/TarjetaDinosaurio';
import { Texto } from '@/components/Texto';
import { useSesion } from '@/contexto/Sesion';
import { api } from '@/lib/api/rutas';
import { colores, espacio, radio, TAMANO_TACTIL, texto } from '@/lib/tema';

const ESPERA_MS = 300;
const MIN_CARACTERES = 2;

export default function Buscar() {
  const zona = useSafeAreaInsets();
  const { estado } = useSesion();
  const [escrito, setEscrito] = useState('');
  const [consulta, setConsulta] = useState('');

  // Espera 300 ms entre teclas antes de buscar.
  useEffect(() => {
    const temporizador = setTimeout(() => setConsulta(escrito.trim()), ESPERA_MS);
    return () => clearTimeout(temporizador);
  }, [escrito]);

  const activa = consulta.length >= MIN_CARACTERES;
  const busqueda = useQuery({
    queryKey: ['busqueda', consulta],
    queryFn: () => api.buscar(consulta),
    enabled: activa,
  });

  // Con sesión, abrir un resultado cuenta como señal de «búsqueda» (peso 2) para el recomendador.
  const registrarBusqueda = (id: number) => {
    if (estado === 'usuario') void api.interaccion(id, 'busqueda').catch(() => undefined);
  };

  let contenido;
  if (!activa) {
    contenido = (
      <EstadoVacio
        titulo="Busca un dinosaurio"
        mensaje="Escribe al menos 2 letras. No importa si no sabes cómo se escribe: prueba «tiranosaurus» o «rex»."
      />
    );
  } else if (busqueda.isPending) {
    contenido = <ActivityIndicator color={colores.primario} style={estilos.carga} accessibilityLabel="Buscando" />;
  } else if (busqueda.error) {
    contenido = <EstadoError error={busqueda.error} alReintentar={() => void busqueda.refetch()} />;
  } else if (busqueda.data?.length === 0) {
    contenido = <EstadoVacio titulo={`Sin resultados para «${consulta}»`} mensaje="Prueba con otra parte del nombre." />;
  } else {
    contenido = (
      <FlatList
        data={busqueda.data ?? []}
        keyExtractor={(d) => String(d.id)}
        keyboardShouldPersistTaps="handled"
        keyboardDismissMode="on-drag"
        contentContainerStyle={estilos.lista}
        ListHeaderComponent={
          <Texto variante="pequeno" color="textoSecundario" accessibilityLiveRegion="polite">
            {busqueda.data?.length} resultados
          </Texto>
        }
        renderItem={({ item }) => <TarjetaDinosaurio dinosaurio={item} alAbrir={registrarBusqueda} />}
      />
    );
  }

  return (
    <View style={[estilos.pantalla, { paddingTop: zona.top + espacio.l }]}>
      <View style={estilos.cabecera}>
        <Texto variante="titulo1">Buscar</Texto>
        <TextInput
          value={escrito}
          onChangeText={setEscrito}
          placeholder="Nombre o especie, p. ej. T. rex"
          placeholderTextColor={colores.textoSecundario}
          accessibilityLabel="Buscar dinosaurios por nombre o especie"
          autoCorrect={false}
          autoCapitalize="none"
          returnKeyType="search"
          clearButtonMode="while-editing"
          maxLength={50}
          style={estilos.campo}
        />
      </View>
      <View style={estilos.resultados}>{contenido}</View>
    </View>
  );
}

const estilos = StyleSheet.create({
  pantalla: { flex: 1, backgroundColor: colores.fondo },
  cabecera: { gap: espacio.m, paddingHorizontal: espacio.l, paddingBottom: espacio.m },
  campo: {
    ...texto.cuerpo,
    minHeight: TAMANO_TACTIL,
    paddingHorizontal: espacio.m,
    borderRadius: radio.campo,
    borderWidth: 1.5,
    borderColor: colores.bordeControl,
    backgroundColor: colores.superficie,
    color: colores.texto,
  },
  resultados: { flex: 1 },
  lista: { gap: espacio.m, padding: espacio.l },
  carga: { marginTop: espacio.xl },
});
