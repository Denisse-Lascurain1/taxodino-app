// Búsqueda difusa por nombre o especie (tolera errores: «tiranosaurus», «rex», «braquiosaurio»).
// Con el campo vacío: búsquedas recientes (solo en el teléfono) y atajos «Prueba con…». Sin
// resultados: consejos, atajos y «Explorar el catálogo». Los atajos son una lista elegida a mano de
// géneros del catálogo (lib/atajosBusqueda.json, comprobada en data/tests), no «los más populares».
import { Ionicons } from '@expo/vector-icons';
import { useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useEffect, useState } from 'react';
import { ActivityIndicator, FlatList, ScrollView, StyleSheet, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Boton } from '@/components/Boton';
import { Chip } from '@/components/Chip';
import { EstadoError } from '@/components/Estados';
import { Silueta } from '@/components/Silueta';
import { TarjetaDinosaurio } from '@/components/TarjetaDinosaurio';
import { Texto } from '@/components/Texto';
import { useSesion } from '@/contexto/Sesion';
import { useBusquedasRecientes } from '@/hooks/useBusquedasRecientes';
import { api } from '@/lib/api/rutas';
import type { DinosaurioResumen } from '@/lib/api/tipos';
import ATAJOS from '@/lib/atajosBusqueda.json';
import { colores, espacio, radio, TAMANO_TACTIL, texto } from '@/lib/tema';

const ESPERA_MS = 300;
const MIN_CARACTERES = 2;
const ATAJOS_SIN_RESULTADOS = 6;

function Atajos({ nombres, alElegir }: { nombres: string[]; alElegir: (n: string) => void }) {
  return (
    <View style={estilos.bloque}>
      <Texto variante="titulo3">Prueba con…</Texto>
      <View style={estilos.chips}>
        {nombres.map((n) => (
          <Chip
            key={n}
            etiqueta={n}
            activo={false}
            comoBoton
            cientifico
            pista={`Busca ${n}`}
            alPresionar={() => alElegir(n)}
          />
        ))}
      </View>
    </View>
  );
}

function Recientes({
  nombres,
  alElegir,
  alBorrar,
}: {
  nombres: string[];
  alElegir: (n: string) => void;
  alBorrar: () => void;
}) {
  if (!nombres.length) return null;
  return (
    <View style={estilos.bloque} testID="busquedas-recientes">
      <View style={estilos.filaTitulo}>
        <Texto variante="titulo3" style={estilos.flex}>
          Búsquedas recientes
        </Texto>
        <Boton titulo="Borrar historial" variante="texto" onPress={alBorrar} />
      </View>
      <View style={estilos.chips}>
        {nombres.map((n) => (
          <Chip
            key={n}
            etiqueta={n}
            activo={false}
            comoBoton
            cientifico
            pista={`Vuelve a buscar ${n}`}
            icono={<Ionicons name="time-outline" size={16} color={colores.textoSecundario} />}
            alPresionar={() => alElegir(n)}
          />
        ))}
      </View>
      <Texto variante="pequeno" color="textoSecundario">
        Solo se guardan en este teléfono.
      </Texto>
    </View>
  );
}

function SinResultados({ consulta, alElegir }: { consulta: string; alElegir: (n: string) => void }) {
  return (
    <ScrollView contentContainerStyle={estilos.contenido} keyboardShouldPersistTaps="handled">
      <View style={estilos.tarjetaVacia} accessibilityLiveRegion="polite">
        <View style={estilos.circulo}>
          <Silueta grupo="teropodo" ancho={44} decorativa />
        </View>
        <Texto variante="titulo3" accessibilityRole="header">
          Ningún dinosaurio coincide con «{consulta}»
        </Texto>
        {[
          'Revisa cómo se escribe; puedes escribirlo como suena.',
          'Prueba solo con la especie, como «rex».',
          'Usa menos palabras.',
        ].map((consejo) => (
          <Texto key={consejo}>• {consejo}</Texto>
        ))}
      </View>
      <Atajos nombres={ATAJOS.slice(0, ATAJOS_SIN_RESULTADOS)} alElegir={alElegir} />
      <Boton
        titulo="Explorar el catálogo"
        variante="secundario"
        accessibilityHint="Abre Inicio con todos los dinosaurios y sus filtros"
        onPress={() => router.push('/(tabs)')}
      />
    </ScrollView>
  );
}

export default function Buscar() {
  const zona = useSafeAreaInsets();
  const { estado } = useSesion();
  const recientes = useBusquedasRecientes();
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

  // Un atajo o una búsqueda reciente escribe el nombre y busca de inmediato.
  const buscarYa = (nombre: string) => {
    setEscrito(nombre);
    setConsulta(nombre);
  };

  // Al abrir un resultado se guarda en recientes (en el teléfono). Con sesión, además cuenta como
  // señal de «búsqueda» (peso 2) para el recomendador.
  const abrir = (d: DinosaurioResumen) => {
    recientes.guardar(d.nombre);
    if (estado === 'usuario') void api.interaccion(d.id, 'busqueda').catch(() => undefined);
  };

  let contenido;
  if (!activa) {
    contenido = (
      <ScrollView contentContainerStyle={estilos.contenido} keyboardShouldPersistTaps="handled">
        <Recientes nombres={recientes.lista} alElegir={buscarYa} alBorrar={recientes.borrar} />
        <Atajos nombres={ATAJOS} alElegir={buscarYa} />
        <Texto variante="pequeno" color="textoSecundario">
          No importa si no sabes cómo se escribe: prueba «tiranosaurus» o «rex».
        </Texto>
      </ScrollView>
    );
  } else if (busqueda.isPending) {
    contenido = <ActivityIndicator color={colores.primario} style={estilos.carga} accessibilityLabel="Buscando" />;
  } else if (busqueda.error) {
    contenido = <EstadoError error={busqueda.error} alReintentar={() => void busqueda.refetch()} />;
  } else if (busqueda.data?.length === 0) {
    contenido = <SinResultados consulta={consulta} alElegir={buscarYa} />;
  } else {
    const total = busqueda.data?.length ?? 0;
    contenido = (
      <FlatList
        data={busqueda.data ?? []}
        keyExtractor={(d) => String(d.id)}
        keyboardShouldPersistTaps="handled"
        keyboardDismissMode="on-drag"
        contentContainerStyle={estilos.lista}
        ListHeaderComponent={
          <Texto variante="pequeno" color="textoSecundario" accessibilityLiveRegion="polite">
            {total === 1 ? '1 resultado' : `${total} resultados`}
          </Texto>
        }
        renderItem={({ item }) => <TarjetaDinosaurio dinosaurio={item} alAbrir={() => abrir(item)} />}
      />
    );
  }

  return (
    <View style={[estilos.pantalla, { paddingTop: zona.top + espacio.l }]}>
      <View style={estilos.cabecera}>
        <Texto variante="titulo1">Busca un dinosaurio</Texto>
        <View style={estilos.campo}>
          <Ionicons name="search" size={20} color={colores.primario} importantForAccessibility="no" />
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
            style={estilos.entrada}
          />
        </View>
      </View>
      <View style={estilos.resultados}>{contenido}</View>
    </View>
  );
}

const estilos = StyleSheet.create({
  pantalla: { flex: 1, backgroundColor: colores.fondo },
  cabecera: { gap: espacio.m, paddingHorizontal: espacio.l, paddingBottom: espacio.m },
  campo: {
    minHeight: TAMANO_TACTIL + 4,
    flexDirection: 'row',
    alignItems: 'center',
    gap: espacio.s,
    paddingHorizontal: espacio.m,
    borderRadius: radio.boton,
    borderWidth: 2,
    borderColor: colores.primario,
    backgroundColor: colores.superficie,
  },
  entrada: { ...texto.cuerpo, flex: 1, minHeight: TAMANO_TACTIL, color: colores.texto },
  resultados: { flex: 1 },
  contenido: { gap: espacio.xl, padding: espacio.l, paddingBottom: espacio.xxl },
  bloque: { gap: espacio.s },
  filaTitulo: { flexDirection: 'row', alignItems: 'center', gap: espacio.s },
  flex: { flex: 1 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: espacio.s },
  tarjetaVacia: {
    gap: espacio.m,
    padding: espacio.xl - 4,
    borderRadius: radio.tarjeta,
    borderWidth: 1,
    borderColor: colores.bordeSuave,
    backgroundColor: colores.superficie,
  },
  circulo: {
    width: 64,
    height: 64,
    borderRadius: radio.pastilla,
    backgroundColor: colores.primarioClaro,
    alignItems: 'center',
    justifyContent: 'center',
  },
  lista: { gap: espacio.m, padding: espacio.l },
  carga: { marginTop: espacio.xl },
});
