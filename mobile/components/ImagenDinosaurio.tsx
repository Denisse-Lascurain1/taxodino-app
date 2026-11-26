// Imagen libre de Commons o, si no hay, la silueta original del grupo. Nunca imágenes de relleno.
import { Image } from 'expo-image';
import { StyleSheet, View } from 'react-native';

import { colores, radio } from '@/lib/tema';

import { Silueta } from './Silueta';

interface Props {
  uri: string | null | undefined;
  grupo: string | null | undefined;
  nombre: string;
  alto: number;
  anchoSilueta?: number;
}

export function ImagenDinosaurio({ uri, grupo, nombre, alto, anchoSilueta = 150 }: Props) {
  if (uri) {
    return (
      <Image
        source={{ uri }}
        style={[estilos.imagen, { height: alto }]}
        contentFit="cover"
        transition={150}
        accessibilityLabel={`Imagen de ${nombre}`}
        accessible
      />
    );
  }
  return (
    <View
      style={[estilos.marco, { height: alto }]}
      accessible
      accessibilityRole="image"
      accessibilityLabel={`Silueta de ${nombre} (sin imagen libre disponible)`}
    >
      <Silueta grupo={grupo} ancho={anchoSilueta} decorativa />
    </View>
  );
}

const estilos = StyleSheet.create({
  imagen: { width: '100%', backgroundColor: colores.primarioClaro, borderRadius: radio.tarjeta },
  marco: {
    width: '100%',
    backgroundColor: colores.primarioClaro,
    borderRadius: radio.tarjeta,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
