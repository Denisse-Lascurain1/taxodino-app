// Imagen de la ficha: ocupa el ancho disponible y elige el alto según la proporción del original
// (horizontales a lo ancho; cuadradas y verticales más altas, con tope), sin recortar ni deformar.
import { useState } from 'react';
import { useWindowDimensions, View } from 'react-native';

import { altoEnFicha, type TipoImagen } from '@/lib/imagenes';

import { ImagenDinosaurio } from './ImagenDinosaurio';

interface Props {
  uri: string | null | undefined;
  ancho: number | null | undefined;
  alto: number | null | undefined;
  tipo?: TipoImagen | null;
  grupo: string | null | undefined;
  nombre: string;
}

export function ImagenFicha({ uri, ancho, alto, tipo, grupo, nombre }: Props) {
  const ventana = useWindowDimensions();
  // Hasta medir el contenedor se estima con el ancho de la ventana menos los márgenes de la pantalla.
  const [anchoCaja, setAnchoCaja] = useState(ventana.width - 32);
  const altoCaja = uri ? altoEnFicha(ancho, alto, anchoCaja, ventana.height) : 220;
  return (
    <View onLayout={(e) => setAnchoCaja(e.nativeEvent.layout.width)} testID="caja-imagen-ficha">
      <ImagenDinosaurio uri={uri} grupo={grupo} nombre={nombre} tipo={tipo} alto={altoCaja} anchoSilueta={230} />
    </View>
  );
}
