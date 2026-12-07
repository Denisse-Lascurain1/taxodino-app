import { Stack } from 'expo-router';

import { colores } from '@/lib/tema';

// Pantallas de cuenta: pila sin pestañas ni encabezado del sistema (cada pantalla trae el suyo).
export default function DisenoCuenta() {
  return (
    <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: colores.fondo } }} />
  );
}
