import { StyleSheet, Text, View } from 'react-native';

// Pantalla de bienvenida (v0.1.0). El cuestionario de gustos llega en la v0.4.0.
export default function Bienvenida() {
  return (
    <View style={estilos.contenedor} accessibilityLabel="Pantalla de bienvenida">
      <Text style={estilos.titulo} accessibilityRole="header">
        Taxodino
      </Text>
      <Text style={estilos.subtitulo}>
        Descubre dinosaurios reales, elegidos para ti.
      </Text>
    </View>
  );
}

const estilos = StyleSheet.create({
  contenedor: {
    flex: 1,
    backgroundColor: '#FFFFFF',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
  },
  titulo: {
    fontSize: 36,
    fontWeight: '700',
    color: '#1B3A2B',
  },
  subtitulo: {
    marginTop: 12,
    fontSize: 18,
    color: '#333333',
    textAlign: 'center',
  },
});
