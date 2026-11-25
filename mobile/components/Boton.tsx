import { ActivityIndicator, Pressable, StyleSheet, type PressableProps } from 'react-native';

import { colores, espacio, radio, TAMANO_TACTIL, texto } from '@/lib/tema';

import { Texto } from './Texto';

type Variante = 'primario' | 'secundario' | 'texto';

interface Props extends Omit<PressableProps, 'children'> {
  titulo: string;
  variante?: Variante;
  cargando?: boolean;
}

/** Botón con zona táctil de 48 pt como mínimo y estado de carga accesible. */
export function Boton({ titulo, variante = 'primario', cargando = false, disabled, style, ...resto }: Props) {
  const inactivo = disabled || cargando;
  const colorTexto =
    variante === 'primario' ? 'sobrePrimario' : ('primario' as const);
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={titulo}
      accessibilityState={{ disabled: !!inactivo, busy: cargando }}
      disabled={inactivo}
      hitSlop={variante === 'texto' ? 8 : undefined}
      style={(estado) => [
        estilos.base,
        estilos[variante],
        estado.pressed && estilos.presionado,
        inactivo && estilos.inactivo,
        typeof style === 'function' ? style(estado) : style,
      ]}
      {...resto}
    >
      {cargando ? (
        <ActivityIndicator color={colores[colorTexto]} />
      ) : (
        <Texto
          style={[texto.boton, variante === 'texto' && estilos.subrayado]}
          color={colorTexto}
        >
          {titulo}
        </Texto>
      )}
    </Pressable>
  );
}

const estilos = StyleSheet.create({
  base: {
    minHeight: TAMANO_TACTIL,
    minWidth: TAMANO_TACTIL,
    paddingHorizontal: espacio.xl,
    borderRadius: radio.boton,
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 2,
    borderColor: 'transparent',
  },
  primario: { backgroundColor: colores.primario },
  secundario: { backgroundColor: colores.superficie, borderColor: colores.primario },
  texto: { backgroundColor: 'transparent', paddingHorizontal: espacio.s },
  subrayado: { textDecorationLine: 'underline' },
  presionado: { opacity: 0.85 },
  inactivo: { opacity: 0.5 },
});
