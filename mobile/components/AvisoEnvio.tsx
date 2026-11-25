// Mensaje de un envío fallido (formularios): claro, sin detalles técnicos y con «Reintentar» cuando
// sirve de algo (servidor despertando o sin conexión).
import { StyleSheet, View } from 'react-native';

import { ErrorApi, mensajeDeError } from '@/lib/api/errores';
import { colores, espacio, radio } from '@/lib/tema';

import { Boton } from './Boton';
import { Texto } from './Texto';

export function minutosDeEspera(segundos: number | undefined): string {
  if (!segundos || segundos <= 60) return 'un minuto';
  const minutos = Math.ceil(segundos / 60);
  return `${minutos} minutos`;
}

export function textoDelError(error: unknown): { titulo: string; mensaje: string; reintentable: boolean } {
  if (!(error instanceof ErrorApi)) {
    return { titulo: 'Algo salió mal', mensaje: mensajeDeError(error), reintentable: true };
  }
  switch (error.tipo) {
    case 'despertando':
      return {
        titulo: 'Despertando el servidor…',
        mensaje: 'El servidor gratuito estaba dormido y puede tardar hasta un minuto. Vuelve a intentarlo.',
        reintentable: true,
      };
    case 'sin_conexion':
      return { titulo: 'Sin conexión', mensaje: mensajeDeError(error), reintentable: true };
    case 'limite':
      return {
        titulo: 'Demasiados intentos',
        mensaje: `Por seguridad, espera ${minutosDeEspera(error.reintentarEnSeg)} antes de volver a intentarlo.`,
        reintentable: false,
      };
    case 'validacion':
      return { titulo: 'Revisa los datos', mensaje: 'Corrige los campos marcados.', reintentable: false };
    default:
      return { titulo: 'No se pudo completar', mensaje: error.message, reintentable: false };
  }
}

interface Props {
  error: unknown;
  alReintentar?: () => void;
}

export function AvisoEnvio({ error, alReintentar }: Props) {
  if (!error) return null;
  const { titulo, mensaje, reintentable } = textoDelError(error);
  const esAviso = error instanceof ErrorApi && error.tipo === 'despertando';
  return (
    <View
      style={[estilos.caja, esAviso ? estilos.aviso : estilos.error]}
      accessibilityRole="alert"
      accessibilityLiveRegion="assertive"
    >
      <Texto variante="cuerpoNegrita" color={esAviso ? 'aviso' : 'error'}>
        {titulo}
      </Texto>
      <Texto>{mensaje}</Texto>
      {reintentable && alReintentar ? (
        <Boton titulo="Reintentar" variante="secundario" onPress={alReintentar} />
      ) : null}
    </View>
  );
}

const estilos = StyleSheet.create({
  caja: { gap: espacio.s, padding: espacio.l, borderRadius: radio.tarjeta, borderWidth: 1 },
  error: { backgroundColor: colores.errorFondo, borderColor: colores.error },
  aviso: { backgroundColor: colores.avisoFondo, borderColor: colores.aviso },
});
