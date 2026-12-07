// Enlace a una página externa (fuente o licencia): se abre en el navegador del teléfono.
import * as Linking from 'expo-linking';
import { Pressable, StyleSheet } from 'react-native';

import { Texto } from './Texto';

interface Props {
  texto: string;
  url: string;
  /** Lo que lee el lector de pantalla, si debe ser más explícito que el texto visible. */
  etiqueta?: string;
}

export function Enlace({ texto, url, etiqueta }: Props) {
  return (
    <Pressable
      accessibilityRole="link"
      accessibilityLabel={etiqueta ?? texto}
      accessibilityHint="Se abre en el navegador"
      // Si el teléfono no puede abrir el enlace no hay nada más que hacer: se ignora.
      onPress={() => void Linking.openURL(url).catch(() => undefined)}
      hitSlop={8}
      style={estilos.enlace}
    >
      <Texto variante="pequeno" color="primario" style={estilos.subrayado}>
        {texto}
      </Texto>
    </Pressable>
  );
}

const estilos = StyleSheet.create({
  enlace: { minHeight: 44, justifyContent: 'center', alignSelf: 'flex-start' },
  subrayado: { textDecorationLine: 'underline' },
});
