import { useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';
import { StyleSheet, View } from 'react-native';

import { Boton } from '@/components/Boton';
import { Huella } from '@/components/Huella';
import { Pantalla } from '@/components/Pantalla';
import { Silueta } from '@/components/Silueta';
import { Texto } from '@/components/Texto';
import { api } from '@/lib/api/rutas';
import { marcarBienvenidaVista } from '@/lib/almacenLocal';
import { colores, espacio, radio } from '@/lib/tema';

const PUNTOS = [
  {
    titulo: 'Datos reales',
    texto: 'Cada ficha viene de fuentes abiertas (Paleobiology Database, Wikidata y Wikipedia) y cita su origen.',
  },
  {
    titulo: 'Según tus gustos',
    texto: 'Responde unas preguntas y te mostramos los dinosaurios que más se parecen a lo que te gusta.',
  },
  {
    titulo: 'Por todo el mundo',
    texto: 'Explora en un mapa en qué países se han encontrado sus fósiles.',
  },
];

export default function Bienvenida() {
  // El total sale de la API; si no llega, el texto funciona sin número.
  const total = useQuery({
    queryKey: ['catalogo', 'total'],
    queryFn: () => api.dinosaurios(1, {}, 1),
    select: (p) => p.total,
  });

  const ir = async (ruta: '/(auth)/registro' | '/(auth)/login' | '/cuestionario') => {
    await marcarBienvenidaVista();
    router.replace(ruta);
  };

  return (
    <Pantalla desplazable centrado testID="pantalla-bienvenida">
      <View style={estilos.cabecera}>
        <View style={estilos.marca}>
          <Huella tamano={48} etiqueta="Huella de Taxodino" />
          <Texto variante="titulo1">Taxodino</Texto>
        </View>
        <View style={estilos.ilustracion}>
          <Silueta grupo="sauropodomorfo" ancho={150} decorativa />
          <Silueta grupo="teropodo" ancho={120} decorativa />
        </View>
        <Texto variante="titulo3" color="texto" accessibilityRole="text">
          {total.data
            ? `Descubre ${total.data.toLocaleString('es-MX')} dinosaurios reales, elegidos para ti.`
            : 'Descubre dinosaurios reales, elegidos para ti.'}
        </Texto>
      </View>

      <View style={estilos.puntos}>
        {PUNTOS.map((p) => (
          <View key={p.titulo} style={estilos.punto}>
            <Texto variante="cuerpoNegrita" color="primarioOscuro">
              {p.titulo}
            </Texto>
            <Texto color="textoSecundario">{p.texto}</Texto>
          </View>
        ))}
      </View>

      <View style={estilos.acciones}>
        <Boton titulo="Crear cuenta" onPress={() => void ir('/(auth)/registro')} />
        <Boton titulo="Iniciar sesión" variante="secundario" onPress={() => void ir('/(auth)/login')} />
        <Boton
          titulo="Explorar sin cuenta"
          variante="texto"
          accessibilityHint="Puedes ver el catálogo, buscar y el mapa. Para guardar favoritos necesitarás una cuenta."
          onPress={() => void ir('/cuestionario')}
        />
        {/* Se puede leer antes de elegir: no marca la bienvenida como vista. */}
        <Boton titulo="Aviso de privacidad" variante="texto" onPress={() => router.push('/privacidad')} />
      </View>
    </Pantalla>
  );
}

const estilos = StyleSheet.create({
  cabecera: { gap: espacio.l },
  marca: { flexDirection: 'row', alignItems: 'center', gap: espacio.m },
  ilustracion: {
    backgroundColor: colores.primarioClaro,
    borderRadius: radio.tarjeta,
    paddingVertical: espacio.l,
    flexDirection: 'row',
    alignItems: 'flex-end',
    justifyContent: 'center',
    gap: espacio.s,
    overflow: 'hidden',
  },
  puntos: { gap: espacio.m },
  punto: {
    backgroundColor: colores.superficie,
    borderRadius: radio.tarjeta,
    borderWidth: 1,
    borderColor: colores.bordeSuave,
    padding: espacio.l,
    gap: espacio.xs,
  },
  acciones: { gap: espacio.m },
});
