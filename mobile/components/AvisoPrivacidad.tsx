// Cuerpo del aviso de privacidad (texto en lib/privacidad.ts). El correo del equipo llega como prop:
// la ruta app/privacidad.tsx le pasa CORREO_EQUIPO; sin correo se muestra «Correo por confirmar».
import { StyleSheet, View } from 'react-native';

import { Enlace } from './Enlace';
import { Texto } from './Texto';
import {
  type BloqueAviso,
  SECCIONES_AVISO,
  TITULO_AVISO,
  ULTIMA_ACTUALIZACION,
} from '@/lib/privacidad';
import { colores, espacio } from '@/lib/tema';

function Bloque({ bloque, correo }: { bloque: BloqueAviso; correo: string | null }) {
  if ('lista' in bloque) {
    return (
      <View style={estilos.lista}>
        {bloque.lista.map((elemento) => (
          <View key={elemento} style={estilos.elemento}>
            <Texto importantForAccessibility="no" accessibilityElementsHidden>
              •
            </Texto>
            <Texto style={estilos.flex}>{elemento}</Texto>
          </View>
        ))}
      </View>
    );
  }
  if ('conCorreo' in bloque) {
    const [antes, despues] = bloque.conCorreo.split('{correo}');
    return (
      <View style={estilos.bloqueCorreo}>
        <Texto>
          {antes}
          <Texto variante="cuerpoNegrita">{correo ?? 'Correo por confirmar'}</Texto>
          {despues}
        </Texto>
        {correo ? (
          <Enlace texto="Escribir al equipo" url={`mailto:${correo}`} etiqueta={`Escribir a ${correo}`} />
        ) : null}
      </View>
    );
  }
  return <Texto>{bloque.parrafo}</Texto>;
}

export function AvisoPrivacidad({ correo }: { correo: string | null }) {
  return (
    <>
      <Texto variante="titulo3" color="primarioOscuro">
        {TITULO_AVISO}
      </Texto>
      {SECCIONES_AVISO.map((seccion) => (
        <View key={seccion.titulo} style={estilos.seccion}>
          <Texto variante="titulo3" accessibilityRole="header">
            {seccion.titulo}
          </Texto>
          {seccion.bloques.map((bloque, i) => (
            <Bloque key={i} bloque={bloque} correo={correo} />
          ))}
        </View>
      ))}
      <Texto color="textoSecundario" style={estilos.fecha}>
        Última actualización: {ULTIMA_ACTUALIZACION}.
      </Texto>
    </>
  );
}

const estilos = StyleSheet.create({
  seccion: { gap: espacio.s },
  lista: { gap: espacio.xs },
  elemento: { flexDirection: 'row', gap: espacio.s },
  bloqueCorreo: { gap: espacio.xs },
  flex: { flex: 1 },
  fecha: { borderTopWidth: 1, borderTopColor: colores.bordeSuave, paddingTop: espacio.m },
});
