import type { ReactNode } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { colores, espacio, radio, TAMANO_TACTIL } from '@/lib/tema';

import { Texto } from './Texto';

interface Props {
  etiqueta: string;
  activo: boolean;
  alPresionar: () => void;
  icono?: ReactNode;
  deshabilitado?: boolean;
  pista?: string;
  /** Acción (atajo, búsqueda reciente) en lugar de opción marcable: se anuncia como botón. */
  comoBoton?: boolean;
  /** Nombre científico: en cursiva. */
  cientifico?: boolean;
}

/** Opción seleccionable (filtros y cuestionario). Su estado se anuncia como casilla marcada.
 * Con `comoBoton` es una acción (p. ej. un atajo de búsqueda) y se anuncia como botón. */
export function Chip({
  etiqueta,
  activo,
  alPresionar,
  icono,
  deshabilitado = false,
  pista,
  comoBoton = false,
  cientifico = false,
}: Props) {
  return (
    <Pressable
      accessibilityRole={comoBoton ? 'button' : 'checkbox'}
      accessibilityLabel={etiqueta}
      accessibilityHint={pista}
      accessibilityState={comoBoton ? { disabled: deshabilitado } : { checked: activo, disabled: deshabilitado }}
      disabled={deshabilitado}
      onPress={alPresionar}
      style={({ pressed }) => [
        estilos.chip,
        activo && estilos.activo,
        pressed && estilos.presionado,
        deshabilitado && estilos.deshabilitado,
      ]}
    >
      {icono ? <View importantForAccessibility="no-hide-descendants">{icono}</View> : null}
      <Texto
        variante={cientifico ? 'cientifico' : activo ? 'cuerpoNegrita' : 'cuerpo'}
        color={activo ? 'primarioOscuro' : 'texto'}
      >
        {etiqueta}
      </Texto>
    </Pressable>
  );
}

const estilos = StyleSheet.create({
  chip: {
    minHeight: TAMANO_TACTIL,
    paddingHorizontal: espacio.l,
    borderRadius: radio.pastilla,
    borderWidth: 1.5,
    borderColor: colores.bordeControl,
    backgroundColor: colores.superficie,
    flexDirection: 'row',
    alignItems: 'center',
    gap: espacio.s,
  },
  activo: { backgroundColor: colores.primarioClaro, borderColor: colores.primario },
  presionado: { opacity: 0.85 },
  deshabilitado: { opacity: 0.5 },
});
