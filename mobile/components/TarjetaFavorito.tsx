import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { Pressable, StyleSheet, View } from 'react-native';

import type { DinosaurioResumen } from '@/lib/api/tipos';
import { colores, espacio, radio, TAMANO_TACTIL } from '@/lib/tema';

import { ImagenDinosaurio } from './ImagenDinosaurio';
import { Texto } from './Texto';

interface Props {
  dinosaurio: DinosaurioResumen;
  alQuitar: (d: DinosaurioResumen) => void;
}

/** Tarjeta de la cuadrícula de Favoritos: abre la ficha y tiene la estrella para quitarlo. La estrella
 * es un botón aparte (hermano, no hijo) para que el lector de pantalla llegue a los dos. */
export function TarjetaFavorito({ dinosaurio: d, alQuitar }: Props) {
  const detalles = [d.grupo_nombre, d.periodo_texto].filter(Boolean).join(' · ');
  return (
    <View style={estilos.tarjeta}>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={[d.nombre, detalles].filter(Boolean).join('. ')}
        accessibilityHint="Abre la ficha del dinosaurio"
        onPress={() => router.push({ pathname: '/dinosaurio/[id]', params: { id: String(d.id) } })}
        style={({ pressed }) => [estilos.contenido, pressed && estilos.presionada]}
      >
        <ImagenDinosaurio
          uri={d.miniatura}
          grupo={d.silueta}
          nombre={d.nombre}
          tipo={d.imagen_tipo}
          alto={110}
          anchoSilueta={96}
        />
        <View style={estilos.cuerpo} importantForAccessibility="no-hide-descendants">
          <Texto variante="cientifico">
            {d.nombre}
          </Texto>
          {detalles ? (
            <Texto variante="pequeno" color="textoSecundario">
              {detalles}
            </Texto>
          ) : null}
        </View>
      </Pressable>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={`Quitar ${d.nombre} de favoritos`}
        accessibilityHint="Podrás deshacerlo durante unos segundos"
        onPress={() => alQuitar(d)}
        style={({ pressed }) => [estilos.estrella, pressed && estilos.presionada]}
      >
        <View style={estilos.fondoEstrella}>
          <Ionicons name="star" size={22} color={colores.favorito} importantForAccessibility="no" />
        </View>
      </Pressable>
    </View>
  );
}

const estilos = StyleSheet.create({
  tarjeta: {
    flex: 1,
    backgroundColor: colores.superficie,
    borderRadius: radio.tarjeta,
    borderWidth: 1,
    borderColor: colores.bordeSuave,
    overflow: 'hidden',
  },
  contenido: { flex: 1 },
  presionada: { opacity: 0.85 },
  cuerpo: { gap: 2, paddingHorizontal: espacio.m - 2, paddingTop: espacio.s, paddingBottom: espacio.m - 2 },
  estrella: {
    position: 'absolute',
    top: espacio.xs,
    right: espacio.xs,
    width: TAMANO_TACTIL,
    height: TAMANO_TACTIL,
    alignItems: 'center',
    justifyContent: 'center',
  },
  // Círculo claro detrás de la estrella: se distingue sobre cualquier imagen.
  fondoEstrella: {
    width: 36,
    height: 36,
    borderRadius: radio.pastilla,
    backgroundColor: colores.superficie,
    borderWidth: 1,
    borderColor: colores.bordeSuave,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
