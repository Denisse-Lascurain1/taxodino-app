// Tarjeta que invita a responder o editar la «dino encuesta» (el cuestionario de gustos).
// En Inicio, sin cuestionario, es lo primero que se ve (destacada, con borde); en Perfil, una sección.
import { StyleSheet, View } from 'react-native';

import { colores, espacio, fuentes, radio } from '@/lib/tema';

import { Boton } from './Boton';
import { Silueta } from './Silueta';
import { Texto } from './Texto';

interface Props {
  titulo: string;
  texto: string;
  boton: string;
  alPresionar: () => void;
  /** Línea pequeña sobre el título (p. ej. «Paso 1 · 4 preguntas rápidas»). */
  antetitulo?: string;
  destacada?: boolean;
  testID?: string;
}

export function TarjetaDinoEncuesta({
  titulo,
  texto,
  boton,
  alPresionar,
  antetitulo,
  destacada = false,
  testID,
}: Props) {
  const circulo = destacada ? 72 : 52;
  return (
    <View style={[estilos.tarjeta, destacada && estilos.destacada]} testID={testID}>
      <View style={estilos.fila}>
        <View style={[estilos.circulo, { width: circulo, height: circulo }]}>
          <Silueta grupo="teropodo" ancho={destacada ? 56 : 40} decorativa />
        </View>
        <View style={estilos.titulos}>
          {antetitulo ? (
            // En mayúsculas solo se ve: el lector de pantalla lo lee como texto normal.
            <Texto variante="pequeno" color="secundario" style={estilos.antetitulo} accessibilityLabel={antetitulo}>
              {antetitulo}
            </Texto>
          ) : null}
          <Texto variante={destacada ? 'titulo2' : 'titulo3'} accessibilityRole="header">
            {titulo}
          </Texto>
        </View>
      </View>
      <Texto>{texto}</Texto>
      <Boton titulo={boton} onPress={alPresionar} />
    </View>
  );
}

const estilos = StyleSheet.create({
  tarjeta: {
    gap: espacio.m,
    padding: espacio.l,
    borderRadius: radio.tarjeta,
    backgroundColor: colores.primarioClaro,
  },
  destacada: { padding: espacio.xl - 4, borderRadius: 20, borderWidth: 2, borderColor: colores.primario },
  fila: { flexDirection: 'row', alignItems: 'center', gap: espacio.m },
  circulo: {
    borderRadius: radio.pastilla,
    backgroundColor: colores.superficie,
    alignItems: 'center',
    justifyContent: 'center',
  },
  titulos: { flex: 1, gap: espacio.xs },
  antetitulo: { textTransform: 'uppercase', letterSpacing: 0.5, fontFamily: fuentes.cuerpoNegrita },
});
