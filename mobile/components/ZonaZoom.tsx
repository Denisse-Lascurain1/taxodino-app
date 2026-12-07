// Dibujo SVG con zoom: pellizcar para acercar (hacia los dedos), arrastrar para moverse y botones
// «Acercar», «Alejar» y «Ver todo» para quien no puede o no quiere usar dos dedos.
// Los gestos corren en el hilo de la interfaz (react-native-gesture-handler 3 + Reanimated, ADR-0016).
// El zoom NO escala la vista (Android estiraría el dibujo ya rasterizado y se vería borroso): anima la
// matriz de un <G>, así que react-native-svg vuelve a trazar los vectores nítidos en cada cuadro.
// Un toque corto no activa el arrastre, así que los trazos siguen recibiendo sus toques.
import { Ionicons } from '@expo/vector-icons';
import type { ComponentClass, ReactNode } from 'react';
import { Pressable, StyleSheet, View, type LayoutChangeEvent } from 'react-native';
import {
  GestureDetector,
  usePanGesture,
  usePinchGesture,
  useSimultaneousGestures,
} from 'react-native-gesture-handler';
import Animated, { useAnimatedProps, useSharedValue, withTiming } from 'react-native-reanimated';
import Svg, { G, type GProps } from 'react-native-svg';

import { colores, espacio, radio, TAMANO_TACTIL } from '@/lib/tema';

const ESCALA_MIN = 1;
const ESCALA_MAX = 8;
const PASO = 2;

function limitar(valor: number, min: number, max: number) {
  'worklet';
  return Math.min(max, Math.max(min, valor));
}

/** Cuánto se puede mover el contenido sin que se vaya del todo de la zona. */
function desplazamientoMax(tamano: number, escala: number) {
  'worklet';
  return (tamano * (escala - 1)) / 2;
}

// G acepta `matrix` (la usa en lugar de `transform`), aunque sus tipos públicos no lo declaran.
const GAnimado = Animated.createAnimatedComponent(G as unknown as ComponentClass<GProps & { matrix?: number[] }>);

interface Props {
  /** Trazos SVG en las unidades del contenido (0…anchoContenido × 0…altoContenido). */
  children: ReactNode;
  anchoContenido: number;
  altoContenido: number;
  etiqueta: string;
}

function BotonZoom({ icono, etiqueta, alPresionar }: { icono: keyof typeof Ionicons.glyphMap; etiqueta: string; alPresionar: () => void }) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={etiqueta}
      onPress={alPresionar}
      style={({ pressed }) => [estilos.boton, pressed && estilos.presionado]}
    >
      <Ionicons name={icono} size={22} color={colores.primario} />
    </Pressable>
  );
}

export function ZonaZoom({ children, anchoContenido, altoContenido, etiqueta }: Props) {
  const escala = useSharedValue(1);
  const x = useSharedValue(0);
  const y = useSharedValue(0);
  const ancho = useSharedValue(0);
  const alto = useSharedValue(0);

  const pellizco = usePinchGesture({
    onUpdate: (e) => {
      'worklet';
      const nueva = limitar(escala.get() * e.scaleChange, ESCALA_MIN, ESCALA_MAX);
      const k = nueva / escala.get();
      // El punto bajo los dedos se queda en su lugar: p = t + s·c  ⇒  t' = p − k·(p − t).
      const fx = e.focalX - ancho.get() / 2;
      const fy = e.focalY - alto.get() / 2;
      const mx = desplazamientoMax(ancho.get(), nueva);
      const my = desplazamientoMax(alto.get(), nueva);
      x.set(limitar(fx - k * (fx - x.get()), -mx, mx));
      y.set(limitar(fy - k * (fy - y.get()), -my, my));
      escala.set(nueva);
    },
  });

  const arrastre = usePanGesture({
    onUpdate: (e) => {
      'worklet';
      const mx = desplazamientoMax(ancho.get(), escala.get());
      const my = desplazamientoMax(alto.get(), escala.get());
      x.set(limitar(x.get() + e.changeX, -mx, mx));
      y.set(limitar(y.get() + e.changeY, -my, my));
    },
  });

  const gestos = useSimultaneousGestures(pellizco, arrastre);

  // De unidades del contenido a píxeles: primero se ajusta el contenido completo a la zona y se centra
  // (como preserveAspectRatio="xMidYMid meet"); luego se aplica el zoom s alrededor del centro C y el
  // desplazamiento t:  p = C + t + s·(o − C) + s·f·u.
  const propsGrupo = useAnimatedProps(() => {
    const w = ancho.get();
    const h = alto.get();
    const s = escala.get();
    const f = w && h ? Math.min(w / anchoContenido, h / altoContenido) : 0;
    const ox = (w - anchoContenido * f) / 2;
    const oy = (h - altoContenido * f) / 2;
    return {
      matrix: [s * f, 0, 0, s * f, w / 2 + x.get() + s * (ox - w / 2), h / 2 + y.get() + s * (oy - h / 2)],
    };
  });

  const medir = (e: LayoutChangeEvent) => {
    ancho.set(e.nativeEvent.layout.width);
    alto.set(e.nativeEvent.layout.height);
  };

  // Con los botones se acerca o aleja hacia el centro de la zona.
  const zoom = (factor: number) => {
    const nueva = limitar(escala.get() * factor, ESCALA_MIN, ESCALA_MAX);
    const k = nueva / escala.get();
    const mx = desplazamientoMax(ancho.get(), nueva);
    const my = desplazamientoMax(alto.get(), nueva);
    x.set(withTiming(limitar(x.get() * k, -mx, mx)));
    y.set(withTiming(limitar(y.get() * k, -my, my)));
    escala.set(withTiming(nueva));
  };

  const verTodo = () => {
    escala.set(withTiming(1));
    x.set(withTiming(0));
    y.set(withTiming(0));
  };

  return (
    <View style={estilos.zona} onLayout={medir}>
      <GestureDetector gesture={gestos}>
        <View style={estilos.zona} accessible accessibilityLabel={etiqueta}>
          <Svg width="100%" height="100%" accessible={false} importantForAccessibility="no-hide-descendants">
            <GAnimado animatedProps={propsGrupo}>{children}</GAnimado>
          </Svg>
        </View>
      </GestureDetector>
      <View style={estilos.botones}>
        <BotonZoom icono="add" etiqueta="Acercar el mapa" alPresionar={() => zoom(PASO)} />
        <BotonZoom icono="remove" etiqueta="Alejar el mapa" alPresionar={() => zoom(1 / PASO)} />
        <BotonZoom icono="contract-outline" etiqueta="Ver el mapa completo" alPresionar={verTodo} />
      </View>
    </View>
  );
}

const estilos = StyleSheet.create({
  zona: { flex: 1, overflow: 'hidden' },
  botones: {
    position: 'absolute',
    top: espacio.s,
    right: espacio.s,
    gap: espacio.xs,
  },
  boton: {
    width: TAMANO_TACTIL,
    height: TAMANO_TACTIL,
    borderRadius: radio.boton,
    borderWidth: 1,
    borderColor: colores.bordeControl,
    backgroundColor: colores.superficie,
    alignItems: 'center',
    justifyContent: 'center',
  },
  presionado: { opacity: 0.8 },
});
