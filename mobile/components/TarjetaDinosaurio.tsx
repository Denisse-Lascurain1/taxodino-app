import { router } from 'expo-router';
import { Pressable, StyleSheet, View } from 'react-native';

import type { DinosaurioResumen } from '@/lib/api/tipos';
import { colores, espacio, radio } from '@/lib/tema';

import { Etiqueta } from './Etiqueta';
import { ImagenDinosaurio } from './ImagenDinosaurio';
import { Texto } from './Texto';

interface Props {
  dinosaurio: DinosaurioResumen;
  explicacion?: string; // «Según tus gustos»
  compacta?: boolean; // carrusel horizontal
  alAbrir?: (id: number) => void; // p. ej. registrar una búsqueda antes de abrir
}

/** Tarjeta de un dinosaurio: imagen o silueta, nombre y datos principales. Abre su ficha. */
export function TarjetaDinosaurio({ dinosaurio: d, explicacion, compacta = false, alAbrir }: Props) {
  const detalles = [d.grupo_nombre, d.periodo_texto].filter(Boolean).join(' · ');
  const abrir = () => {
    alAbrir?.(d.id);
    router.push({ pathname: '/dinosaurio/[id]', params: { id: String(d.id) } });
  };
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={[d.nombre, detalles, d.ficha_completa ? 'ficha completa' : '', explicacion]
        .filter(Boolean)
        .join('. ')}
      accessibilityHint="Abre la ficha del dinosaurio"
      onPress={abrir}
      style={({ pressed }) => [estilos.tarjeta, compacta && estilos.compacta, pressed && estilos.presionada]}
    >
      <ImagenDinosaurio
        uri={d.miniatura}
        grupo={d.silueta}
        nombre={d.nombre}
        tipo={d.imagen_tipo}
        alto={compacta ? 116 : 170}
        anchoSilueta={compacta ? 120 : 160}
      />
      <View style={estilos.cuerpo} importantForAccessibility="no-hide-descendants">
        {d.ficha_completa ? <Etiqueta texto="Ficha completa" /> : null}
        <Texto variante="titulo3" style={estilos.nombre} numberOfLines={compacta ? 1 : undefined}>
          {d.nombre}
        </Texto>
        {detalles ? (
          <Texto variante="pequeno" color="textoSecundario" numberOfLines={compacta ? 2 : undefined}>
            {detalles}
          </Texto>
        ) : null}
        {d.dieta_texto && !compacta ? (
          <Texto variante="pequeno" color="textoSecundario">
            {d.dieta_texto}
          </Texto>
        ) : null}
        {explicacion ? (
          <Texto variante="pequeno" color="secundario" numberOfLines={compacta ? 3 : undefined}>
            {explicacion}
          </Texto>
        ) : null}
      </View>
    </Pressable>
  );
}

const estilos = StyleSheet.create({
  tarjeta: {
    backgroundColor: colores.superficie,
    borderRadius: radio.tarjeta,
    borderWidth: 1,
    borderColor: colores.bordeSuave,
    padding: espacio.s,
    gap: espacio.s,
  },
  compacta: { width: 220 },
  presionada: { opacity: 0.85 },
  cuerpo: { gap: espacio.xs, paddingHorizontal: espacio.xs, paddingBottom: espacio.xs },
  nombre: { fontStyle: 'italic' },
});
