// Al iniciar sesión, si el teléfono tiene gustos de invitado y la cuenta ya tenía otros, se pregunta
// cuáles conservar (no se reemplazan en silencio).
import { useState } from 'react';
import { Modal, StyleSheet, View } from 'react-native';

import { useSesion } from '@/contexto/Sesion';
import { colores, espacio, radio } from '@/lib/tema';

import { Boton } from './Boton';
import { Texto } from './Texto';

export function DialogoConflictoGustos() {
  const { conflictoGustos, resolverConflictoGustos } = useSesion();
  const [guardando, setGuardando] = useState(false);
  if (!conflictoGustos) return null;

  const elegir = async (reemplazar: boolean) => {
    setGuardando(true);
    try {
      await resolverConflictoGustos(reemplazar);
    } finally {
      setGuardando(false);
    }
  };

  return (
    <Modal transparent animationType="fade" visible onRequestClose={() => void elegir(false)}>
      <View style={estilos.fondo}>
        <View style={estilos.dialogo} accessibilityViewIsModal accessibilityRole="alert">
          <Texto variante="titulo3">¿Qué gustos quieres usar?</Texto>
          <Texto>
            Respondiste el cuestionario en este teléfono, pero tu cuenta ya tenía otras respuestas.
          </Texto>
          <Boton
            titulo="Usar los de este teléfono"
            cargando={guardando}
            onPress={() => void elegir(true)}
          />
          <Boton
            titulo="Conservar los de mi cuenta"
            variante="secundario"
            disabled={guardando}
            onPress={() => void elegir(false)}
          />
        </View>
      </View>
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
});
