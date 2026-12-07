// Estados comunes de las pantallas: carga, vacío, error y sin conexión (siempre con «Reintentar»).
import { ActivityIndicator, StyleSheet, View } from 'react-native';

import { ErrorApi, mensajeDeError } from '@/lib/api/errores';
import { colores, espacio, radio } from '@/lib/tema';

import { Boton } from './Boton';
import { Huella } from './Huella';
import { Texto } from './Texto';

export function EstadoCarga({ mensaje = 'Cargando…' }: { mensaje?: string }) {
  return (
    <View style={estilos.centro} accessibilityRole="progressbar" accessibilityLabel={mensaje}>
      <ActivityIndicator size="large" color={colores.primario} />
      <Texto color="textoSecundario">{mensaje}</Texto>
    </View>
  );
}

interface PropsVacio {
  titulo: string;
  mensaje?: string;
  accion?: { titulo: string; alPresionar: () => void };
}

export function EstadoVacio({ titulo, mensaje, accion }: PropsVacio) {
  return (
    <View style={estilos.centro}>
      <Huella tamano={56} color={colores.silueta} />
      <Texto variante="titulo3" style={estilos.textoCentrado}>
        {titulo}
      </Texto>
      {mensaje ? (
        <Texto color="textoSecundario" style={estilos.textoCentrado}>
          {mensaje}
        </Texto>
      ) : null}
      {accion ? <Boton titulo={accion.titulo} onPress={accion.alPresionar} /> : null}
    </View>
  );
}

interface PropsError {
  error: unknown;
  alReintentar: () => void;
}

/** Error o sin conexión, con botón «Reintentar». El mensaje nunca muestra detalles técnicos. */
export function EstadoError({ error, alReintentar }: PropsError) {
  const sinConexion = error instanceof ErrorApi && error.tipo === 'sin_conexion';
  const titulo = sinConexion ? 'Sin conexión' : 'No pudimos cargar esto';
  return (
    <View style={estilos.centro}>
      <View style={[estilos.caja, estilos.cajaError]} accessibilityRole="alert">
        <Texto variante="titulo3" color="error">
          {titulo}
        </Texto>
        <Texto>{mensajeDeError(error)}</Texto>
        <Boton titulo="Reintentar" onPress={alReintentar} />
      </View>
    </View>
  );
}

const estilos = StyleSheet.create({
  centro: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: espacio.m,
    padding: espacio.xl,
  },
  textoCentrado: { textAlign: 'center' },
  caja: {
    gap: espacio.m,
    padding: espacio.xl,
    borderRadius: radio.tarjeta,
    borderWidth: 1,
    alignSelf: 'stretch',
    alignItems: 'flex-start',
  },
  cajaError: { backgroundColor: colores.errorFondo, borderColor: colores.error },
});
