import { Ionicons } from '@expo/vector-icons';
import { Pressable, StyleSheet } from 'react-native';

import type { Senal } from '@/hooks/useSenales';
import { colores, espacio, radio, TAMANO_TACTIL } from '@/lib/tema';

import { Texto } from './Texto';

const CONFIG: Record<
  Senal,
  { texto: string; activo: keyof typeof Ionicons.glyphMap; inactivo: keyof typeof Ionicons.glyphMap; color: string }
> = {
  me_gusta: { texto: 'Me gusta', activo: 'heart', inactivo: 'heart-outline', color: colores.meGusta },
  favorito: { texto: 'Favorito', activo: 'star', inactivo: 'star-outline', color: colores.favorito },
  no_me_interesa: {
    texto: 'No me interesa',
    activo: 'close-circle',
    inactivo: 'close-circle-outline',
    color: colores.noMeInteresa,
  },
};

interface Props {
  senal: Senal;
  activo: boolean;
  alPresionar: () => void;
  ocupado?: boolean;
}

/** Botón de señal: el estado se ve por el ícono relleno o vacío (no solo por el color) y se anuncia. */
export function BotonSenal({ senal, activo, alPresionar, ocupado = false }: Props) {
  const c = CONFIG[senal];
  return (
    <Pressable
      accessibilityRole="togglebutton"
      accessibilityLabel={c.texto}
      accessibilityState={{ checked: activo, busy: ocupado }}
      onPress={alPresionar}
      style={({ pressed }) => [
        estilos.boton,
        { borderColor: activo ? c.color : colores.bordeControl },
        pressed && estilos.presionado,
      ]}
    >
      <Ionicons name={activo ? c.activo : c.inactivo} size={22} color={c.color} />
      <Texto variante="pequeno" color={activo ? 'texto' : 'textoSecundario'} style={estilos.texto}>
        {c.texto}
      </Texto>
    </Pressable>
  );
}

const estilos = StyleSheet.create({
  boton: {
    flex: 1,
    minHeight: TAMANO_TACTIL + 8,
    borderWidth: 1.5,
    borderRadius: radio.boton,
    backgroundColor: colores.superficie,
    alignItems: 'center',
    justifyContent: 'center',
    gap: espacio.xs,
    paddingVertical: espacio.s,
    paddingHorizontal: espacio.xs,
  },
  presionado: { opacity: 0.85 },
  texto: { textAlign: 'center' },
});
