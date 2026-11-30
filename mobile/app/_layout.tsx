import { Nunito_700Bold, Nunito_800ExtraBold } from '@expo-google-fonts/nunito';
import { QueryClientProvider } from '@tanstack/react-query';
import { useFonts } from 'expo-font';
import { Stack } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';
import { GestureHandlerRootView } from 'react-native-gesture-handler';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { DespertandoServidor } from '@/components/DespertandoServidor';
import { DialogoConflictoGustos } from '@/components/DialogoConflictoGustos';
import { ProveedorSesion } from '@/contexto/Sesion';
import { useServidor } from '@/hooks/useServidor';
import { queryClient } from '@/lib/queryClient';
import { colores } from '@/lib/tema';

void SplashScreen.preventAutoHideAsync();

/** No muestra la app hasta que la API responde (el servidor gratuito puede estar dormido). */
function PuertaServidor() {
  const servidor = useServidor();
  if (servidor.estado !== 'listo') return <DespertandoServidor servidor={servidor} />;
  return (
    <ProveedorSesion>
      <Stack
        screenOptions={{
          headerShown: false,
          contentStyle: { backgroundColor: colores.fondo },
        }}
      />
      <DialogoConflictoGustos />
    </ProveedorSesion>
  );
}

// Diseño raíz: fuentes del tema, gestos, áreas seguras, TanStack Query y sesión.
export default function DisenoRaiz() {
  const [fuentesListas, errorFuentes] = useFonts({
    Nunito_700Bold,
    Nunito_800ExtraBold,
    // Atkinson Hyperlegible con el cero sin diagonal (scripts/fuentes/quitar_cero_tachado.py).
    AtkinsonTaxodino_400Regular: require('@/assets/fuentes/AtkinsonHyperlegibleTaxodino-Regular.ttf'),
    AtkinsonTaxodino_400Regular_Italic: require('@/assets/fuentes/AtkinsonHyperlegibleTaxodino-Italic.ttf'),
    AtkinsonTaxodino_700Bold: require('@/assets/fuentes/AtkinsonHyperlegibleTaxodino-Bold.ttf'),
  });

  useEffect(() => {
    if (fuentesListas || errorFuentes) void SplashScreen.hideAsync();
  }, [fuentesListas, errorFuentes]);

  // Si una fuente no carga, se sigue con la del sistema en lugar de bloquear la app.
  if (!fuentesListas && !errorFuentes) return null;

  return (
    <GestureHandlerRootView style={{ flex: 1, backgroundColor: colores.fondo }}>
      <SafeAreaProvider>
        <QueryClientProvider client={queryClient}>
          <PuertaServidor />
          <StatusBar style="dark" />
        </QueryClientProvider>
      </SafeAreaProvider>
    </GestureHandlerRootView>
  );
}
