// Aviso amable cuando un invitado toca me gusta, favorito o no me interesa: no se llama a la API.
import { router } from 'expo-router';
import { Modal, Pressable, StyleSheet, View } from 'react-native';

import { colores, espacio, radio } from '@/lib/tema';

import { Boton } from './Boton';
import { Huella } from './Huella';
import { Texto } from './Texto';

interface Props {
  visible: boolean;
  alCerrar: () => void;
}

export function AvisoInvitado({ visible, alCerrar }: Props) {
  const ir = (ruta: '/(auth)/registro' | '/(auth)/login') => {
    alCerrar();
    router.push(ruta);
  };
  return (
    <Modal transparent animationType="fade" visible={visible} onRequestClose={alCerrar}>
      <Pressable style={estilos.fondo} onPress={alCerrar} accessibilityLabel="Cerrar aviso">
        <Pressable style={estilos.dialogo} accessibilityViewIsModal onPress={() => undefined}>
          <View style={estilos.encabezado}>
            <Huella tamano={40} />
            <Texto variante="titulo3" style={estilos.flex}>
              Guarda lo que te gusta
            </Texto>
          </View>
          <Texto>
            Crea una cuenta gratis para marcar «me gusta», guardar favoritos y afinar lo que te mostramos.
            Tus respuestas del cuestionario se guardarán en tu cuenta.
          </Texto>
          <Boton titulo="Crear cuenta" onPress={() => ir('/(auth)/registro')} />
          <Boton titulo="Ya tengo cuenta" variante="secundario" onPress={() => ir('/(auth)/login')} />
          <Boton titulo="Ahora no" variante="texto" onPress={alCerrar} />
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const estilos = StyleSheet.create({
  fondo: {
    flex: 1,
    backgroundColor: 'rgba(30, 38, 34, 0.5)',
    justifyContent: 'center',
    padding: espacio.xl,
  },
  dialogo: {
    backgroundColor: colores.superficie,
    borderRadius: radio.tarjeta,
    padding: espacio.xl,
    gap: espacio.m,
  },
  encabezado: { flexDirection: 'row', alignItems: 'center', gap: espacio.m },
  flex: { flex: 1 },
});
