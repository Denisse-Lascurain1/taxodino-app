import { Ionicons } from '@expo/vector-icons';
import { Tabs } from 'expo-router';

import { colores, fuentes } from '@/lib/tema';

type Icono = keyof typeof Ionicons.glyphMap;

const PESTANAS: { nombre: string; titulo: string; icono: Icono; iconoActivo: Icono }[] = [
  { nombre: 'index', titulo: 'Inicio', icono: 'home-outline', iconoActivo: 'home' },
  { nombre: 'buscar', titulo: 'Buscar', icono: 'search-outline', iconoActivo: 'search' },
  { nombre: 'mapa', titulo: 'Mapa', icono: 'earth-outline', iconoActivo: 'earth' },
  { nombre: 'favoritos', titulo: 'Favoritos', icono: 'star-outline', iconoActivo: 'star' },
  { nombre: 'perfil', titulo: 'Perfil', icono: 'person-outline', iconoActivo: 'person' },
];

// Cinco pestañas con ícono y etiqueta (el estado activo se ve por el ícono relleno, no solo el color).
export default function DisenoPestanas() {
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: colores.primario,
        tabBarInactiveTintColor: colores.textoSecundario,
        tabBarStyle: { backgroundColor: colores.superficie, borderTopColor: colores.bordeSuave },
        tabBarLabelStyle: { fontFamily: fuentes.cuerpoNegrita, fontSize: 12 },
        sceneStyle: { backgroundColor: colores.fondo },
      }}
    >
      {PESTANAS.map((p) => (
        <Tabs.Screen
          key={p.nombre}
          name={p.nombre}
          options={{
            title: p.titulo,
            tabBarAccessibilityLabel: p.titulo,
            tabBarIcon: ({ focused, color, size }) => (
              <Ionicons name={focused ? p.iconoActivo : p.icono} color={color as string} size={size} />
            ),
          }}
        />
      ))}
    </Tabs>
  );
}
