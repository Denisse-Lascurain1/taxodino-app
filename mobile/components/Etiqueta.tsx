import { StyleSheet, View } from 'react-native';

import { colores, espacio, radio } from '@/lib/tema';

import { Texto } from './Texto';

/** Insignia pequeña, p. ej. «Ficha completa» (solo indicador visual; nunca filtra, ADR-0010). */
export function Etiqueta({ texto }: { texto: string }) {
  return (
    <View style={estilos.etiqueta}>
      <Texto variante="nota" color="primarioOscuro" style={estilos.negrita}>
        {texto}
      </Texto>
    </View>
  );
}

const estilos = StyleSheet.create({
  etiqueta: {
    alignSelf: 'flex-start',
    backgroundColor: colores.primarioClaro,
    borderRadius: radio.pastilla,
    paddingHorizontal: espacio.s,
    paddingVertical: 2,
  },
  negrita: { fontWeight: '700' },
});
