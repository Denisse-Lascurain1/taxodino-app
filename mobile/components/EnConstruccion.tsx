// Pantalla provisional durante la v0.4.0: se reemplaza al terminar cada grupo de pantallas.
import { router } from 'expo-router';
import { StyleSheet, View } from 'react-native';

import { colores, espacio } from '@/lib/tema';

import { Boton } from './Boton';
import { Huella } from './Huella';
import { Pantalla } from './Pantalla';
import { Texto } from './Texto';

export function EnConstruccion({ titulo, grupo }: { titulo: string; grupo: number }) {
  return (
    <Pantalla centrado>
      <View style={estilos.centro}>
        <Huella tamano={56} color={colores.silueta} />
        <Texto variante="titulo2">{titulo}</Texto>
        <Texto color="textoSecundario">Esta pantalla llega en el grupo {grupo} de la v0.4.0.</Texto>
        <Boton titulo="Volver" variante="secundario" onPress={() => router.canGoBack() ? router.back() : router.replace('/bienvenida')} />
      </View>
    </Pantalla>
  );
}

const estilos = StyleSheet.create({
  centro: { alignItems: 'center', gap: espacio.m },
});
