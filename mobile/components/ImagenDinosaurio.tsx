// Imagen libre de Commons o, si no hay, la silueta original del grupo. Nunca imágenes de relleno.
// La imagen se muestra siempre completa (contain), centrada sobre fondo blanco: así las de fondo
// blanco (esqueletos, diagramas, fósiles) no parecen un hueco y ninguna se recorta (ADR-0019).
import { Image } from 'expo-image';
import { StyleSheet, View } from 'react-native';

import { descripcionImagen, type TipoImagen } from '@/lib/imagenes';
import { colores, radio } from '@/lib/tema';

import { Silueta } from './Silueta';

interface Props {
  uri: string | null | undefined;
  grupo: string | null | undefined;
  nombre: string;
  alto: number;
  tipo?: TipoImagen | null;
  anchoSilueta?: number;
}

export function ImagenDinosaurio({ uri, grupo, nombre, alto, tipo, anchoSilueta = 150 }: Props) {
  if (uri) {
    return (
      <View style={[estilos.marco, estilos.fondoImagen, { height: alto }]}>
        <Image
          source={{ uri }}
          style={estilos.imagen}
          contentFit="contain"
          contentPosition="center"
          transition={150}
          accessibilityLabel={descripcionImagen(nombre, tipo)}
          accessible
          testID="imagen-dinosaurio"
        />
      </View>
    );
  }
  return (
    <View
      style={[estilos.marco, estilos.fondoSilueta, { height: alto }]}
      accessible
      accessibilityRole="image"
      accessibilityLabel={`Silueta de ${nombre} (sin imagen libre disponible)`}
    >
      <Silueta grupo={grupo} ancho={anchoSilueta} decorativa />
    </View>
  );
}

const estilos = StyleSheet.create({
  marco: {
    width: '100%',
    borderRadius: radio.tarjeta,
    overflow: 'hidden',
    alignItems: 'center',
    justifyContent: 'center',
  },
  fondoImagen: { backgroundColor: colores.fondoImagen },
  fondoSilueta: { backgroundColor: colores.primarioClaro },
  imagen: { width: '100%', height: '100%' },
});
