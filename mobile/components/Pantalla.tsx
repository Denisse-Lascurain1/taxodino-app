// Contenedor de toda pantalla: respeta la zona segura (barra de estado, muesca, barra de gestos),
// usa el fondo del tema y, con `desplazable`, evita que el teclado tape los campos.
import type { ReactNode } from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  View,
  type StyleProp,
  type ViewStyle,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { colores, espacio } from '@/lib/tema';

interface Props {
  children: ReactNode;
  desplazable?: boolean; // ScrollView + teclado (formularios y pantallas largas)
  centrado?: boolean;
  estiloContenido?: StyleProp<ViewStyle>;
  testID?: string;
}

export function Pantalla({ children, desplazable = false, centrado = false, estiloContenido, testID }: Props) {
  const zona = useSafeAreaInsets();
  const relleno = {
    paddingTop: zona.top + espacio.l,
    paddingBottom: zona.bottom + espacio.l,
    paddingLeft: zona.left + espacio.xl,
    paddingRight: zona.right + espacio.xl,
  };

  if (!desplazable) {
    return (
      <View
        testID={testID}
        style={[estilos.base, relleno, centrado && estilos.centrado, estiloContenido]}
      >
        {children}
      </View>
    );
  }

  return (
    <KeyboardAvoidingView
      style={estilos.base}
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
    >
      <ScrollView
        testID={testID}
        style={estilos.base}
        contentContainerStyle={[relleno, estilos.desplazable, centrado && estilos.centrado, estiloContenido]}
        keyboardShouldPersistTaps="handled"
        keyboardDismissMode="on-drag"
      >
        {children}
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const estilos = StyleSheet.create({
  base: { flex: 1, backgroundColor: colores.fondo },
  desplazable: { flexGrow: 1, gap: espacio.xl },
  centrado: { justifyContent: 'center' },
});
