import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { Pressable, StyleSheet, View } from 'react-native';

import { colores, espacio, TAMANO_TACTIL } from '@/lib/tema';

import { Texto } from './Texto';

interface Props {
  titulo: string;
  volverA?: '/bienvenida' | '/(auth)/login' | '/perfil';
}

/** Título de la pantalla con botón «Volver» (48×48) cuando hay a dónde volver. */
export function Encabezado({ titulo, volverA = '/bienvenida' }: Props) {
  const volver = () => (router.canGoBack() ? router.back() : router.replace(volverA));
  return (
    <View style={estilos.fila}>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Volver"
        onPress={volver}
        style={estilos.volver}
        hitSlop={4}
      >
        <Ionicons name="arrow-back" size={24} color={colores.primario} />
      </Pressable>
      <Texto variante="titulo2" style={estilos.titulo}>
        {titulo}
      </Texto>
    </View>
  );
}

const estilos = StyleSheet.create({
  fila: { flexDirection: 'row', alignItems: 'center', gap: espacio.s },
  volver: {
    minWidth: TAMANO_TACTIL,
    minHeight: TAMANO_TACTIL,
    alignItems: 'center',
    justifyContent: 'center',
    marginLeft: -espacio.m,
  },
  titulo: { flex: 1 },
});
