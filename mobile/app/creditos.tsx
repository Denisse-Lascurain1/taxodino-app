// Créditos y fuentes (grupo 5): las fuentes abiertas del catálogo con su licencia y uso, las licencias de
// las imágenes y el número de descripciones, todo desde GET /v1/creditos. Los textos fijos solo describen
// lo que la app ya hace (autor y licencia en cada imagen, enlaces en la ficha) y la nota de fronteras de
// Natural Earth (ADR-0016). Se puede abrir sin cuenta.
import { StyleSheet, View } from 'react-native';

import { Encabezado } from '@/components/Encabezado';
import { Enlace } from '@/components/Enlace';
import { EstadoCarga, EstadoError } from '@/components/Estados';
import { Pantalla } from '@/components/Pantalla';
import { Texto } from '@/components/Texto';
import { useCreditos } from '@/hooks/useCatalogos';
import type { Creditos as DatosCreditos } from '@/lib/api/tipos';
import { colores, espacio, radio } from '@/lib/tema';

type Fuente = DatosCreditos['fuentes'][number];

const dominio = (url: string) => url.replace(/^https?:\/\//, '').replace(/\/$/, '');
const textoImagenes = (n: number) => (n === 1 ? '1 imagen' : `${n.toLocaleString('es-MX')} imágenes`);

function TarjetaFuente({ fuente }: { fuente: Fuente }) {
  return (
    <View style={estilos.tarjeta} testID={`fuente-${fuente.nombre}`}>
      <Texto variante="titulo3" accessibilityRole="header">
        {fuente.nombre}
      </Texto>
      <Texto>{fuente.uso}</Texto>
      <Texto variante="pequeno" color="textoSecundario">
        Licencia: {fuente.licencia}
      </Texto>
      <Enlace texto={dominio(fuente.url)} url={fuente.url} etiqueta={`Abrir ${fuente.nombre}`} />
    </View>
  );
}

function Seccion({ titulo, children }: { titulo: string; children: React.ReactNode }) {
  return (
    <View style={estilos.seccion}>
      <Texto variante="titulo2" accessibilityRole="header">
        {titulo}
      </Texto>
      {children}
    </View>
  );
}

function Contenido({ datos }: { datos: DatosCreditos }) {
  return (
    <>
      <Texto>Taxodino usa solo datos abiertos y gratuitos. Gracias a estas fuentes:</Texto>
      <View style={estilos.lista}>
        {datos.fuentes.map((f) => (
          <TarjetaFuente key={f.nombre} fuente={f} />
        ))}
      </View>

      <Seccion titulo="Imágenes">
        <Texto>
          Cada imagen muestra su autor y su licencia en la ficha del dinosaurio, con un enlace a la imagen
          original en Wikimedia Commons.
        </Texto>
        {datos.licencias_imagenes.length ? (
          <View style={estilos.tarjeta} accessibilityLabel="Imágenes por licencia">
            {datos.licencias_imagenes.map((l) => (
              <View key={l.licencia} style={estilos.fila}>
                <Texto style={estilos.flex}>{l.licencia}</Texto>
                <Texto color="textoSecundario">{textoImagenes(l.imagenes)}</Texto>
              </View>
            ))}
          </View>
        ) : null}
      </Seccion>

      {datos.descripciones > 0 ? (
        <Seccion titulo="Descripciones">
          <Texto>
            {datos.descripciones === 1
              ? '1 dinosaurio tiene'
              : `${datos.descripciones.toLocaleString('es-MX')} dinosaurios tienen`}{' '}
            una descripción tomada de Wikipedia en español. Su ficha enlaza al artículo.
          </Texto>
        </Seccion>
      ) : null}

      <Seccion titulo="Mapa">
        <Texto>
          Las fronteras son las de Natural Earth, que sigue sus propios criterios para los territorios en
          disputa.
        </Texto>
      </Seccion>

      <Texto color="textoSecundario">{datos.nota}</Texto>
    </>
  );
}

export default function Creditos() {
  const creditos = useCreditos();
  return (
    <Pantalla desplazable testID="pantalla-creditos">
      <Encabezado titulo="Créditos y fuentes" volverA="/perfil" />
      {creditos.isPending ? (
        <EstadoCarga mensaje="Cargando los créditos…" />
      ) : creditos.error ? (
        <EstadoError error={creditos.error} alReintentar={() => void creditos.refetch()} />
      ) : (
        <Contenido datos={creditos.data} />
      )}
    </Pantalla>
  );
}

const estilos = StyleSheet.create({
  lista: { gap: espacio.m },
  seccion: { gap: espacio.s },
  tarjeta: {
    gap: espacio.xs,
    padding: espacio.l,
    borderRadius: radio.tarjeta,
    backgroundColor: colores.superficie,
    borderWidth: 1,
    borderColor: colores.bordeSuave,
  },
  fila: { flexDirection: 'row', flexWrap: 'wrap', columnGap: espacio.m, paddingVertical: espacio.xs },
  flex: { flex: 1 },
});
