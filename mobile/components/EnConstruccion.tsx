// Pantalla provisional durante la v0.4.0: se reemplaza al terminar cada grupo de pantallas.
import { router } from 'expo-router';
import { StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { colores, espacio } from '@/lib/tema';

import { Boton } from './Boton';
import { Huella } from './Huella';
import { Texto } from './Texto';

export function EnConstruccion({ titulo, grupo }: { titulo: string; grupo: number }) {
  return (
    <SafeAreaView style={estilos.area}>
      <View style={estilos.centro}>
        <Huella tamano={56} color={colores.silueta} />
        <Texto variante="titulo2">{titulo}</Texto>
        <Texto color="textoSecundario">Esta pantalla llega en el grupo {grupo} de la v0.4.0.</Texto>
        <Boton titulo="Volver" variante="secundario" onPress={() => router.canGoBack() ? router.back() : router.replace('/bienvenida')} />
      </View>
    </SafeAreaView>
  );
}

const estilos = StyleSheet.create({
  area: { flex: 1, backgroundColor: colores.fondo },
  centro: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: espacio.m, padding: espacio.xl },
});
