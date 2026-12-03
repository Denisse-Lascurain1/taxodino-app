// Ficha del dinosaurio: imagen libre (o silueta), datos con su origen, curiosidades con fuente,
// países de los hallazgos y señales (me gusta, favorito, no me interesa).
import { useQuery } from '@tanstack/react-query';
import * as Linking from 'expo-linking';
import { router, useLocalSearchParams } from 'expo-router';
import { useEffect, useState, type ReactNode } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { AvisoInvitado } from '@/components/AvisoInvitado';
import { BotonSenal } from '@/components/BotonSenal';
import { Encabezado } from '@/components/Encabezado';
import { EstadoCarga, EstadoError } from '@/components/Estados';
import { Etiqueta } from '@/components/Etiqueta';
import { ImagenFicha } from '@/components/ImagenFicha';
import { Pantalla } from '@/components/Pantalla';
import { Texto } from '@/components/Texto';
import { useSesion } from '@/contexto/Sesion';
import { useSenal, type Senal } from '@/hooks/useSenales';
import { api } from '@/lib/api/rutas';
import type { DinosaurioDetalle } from '@/lib/api/tipos';
import { creditoImagen } from '@/lib/imagenes';
import { medidasVisibles } from '@/lib/presentacion';
import { colores, espacio, radio } from '@/lib/tema';

const VISTA_MAXIMA_SEG = 3600;

function Enlace({ texto, url }: { texto: string; url: string }) {
  return (
    <Pressable
      accessibilityRole="link"
      accessibilityLabel={texto}
      accessibilityHint="Se abre en el navegador"
      onPress={() => void Linking.openURL(url)}
      hitSlop={8}
      style={estilos.enlace}
    >
      <Texto variante="pequeno" color="primario" style={estilos.subrayado}>
        {texto}
      </Texto>
    </Pressable>
  );
}

function Seccion({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <View style={estilos.seccion}>
      <Texto variante="titulo3">{titulo}</Texto>
      {children}
    </View>
  );
}

function Dato({ etiqueta, valor }: { etiqueta: string; valor: string }) {
  return (
    <View style={estilos.dato} accessible accessibilityLabel={`${etiqueta}: ${valor}`}>
      <Texto variante="pequeno" color="textoSecundario">
        {etiqueta}
      </Texto>
      <Texto variante="cuerpoNegrita">{valor}</Texto>
    </View>
  );
}

function Ficha({ d, clave }: { d: DinosaurioDetalle; clave: readonly unknown[] }) {
  const { estado } = useSesion();
  const [avisoInvitado, setAvisoInvitado] = useState(false);
  const senal = useSenal(clave, d.id);
  const mi = d.mi_estado;

  const tocar = (s: Senal) => {
    if (estado !== 'usuario' || !mi) {
      setAvisoInvitado(true);
      return;
    }
    senal.mutate({ senal: s, marcar: !mi[s] });
  };

  const datos = [
    d.grupo_nombre && { etiqueta: 'Grupo', valor: d.grupo_nombre },
    d.periodo_texto && { etiqueta: 'Periodo', valor: d.periodo_texto },
    // Sin dieta no se oculta el campo: se dice que no hay datos confiables (ADR-0010, actualización).
    { etiqueta: 'Dieta', valor: d.dieta_texto ?? 'Sin datos confiables' },
    ...medidasVisibles(d.medidas),
    d.descubridor && {
      etiqueta: 'Descrito por',
      valor: d.anio_descubrimiento ? `${d.descubridor}, ${d.anio_descubrimiento}` : d.descubridor,
    },
  ].filter((x): x is { etiqueta: string; valor: string } => !!x);

  return (
    <Pantalla desplazable testID="pantalla-ficha">
      <Encabezado titulo="" />
      <View style={estilos.cabecera}>
        <ImagenFicha
          uri={d.imagen ? (d.imagen.miniatura_grande ?? d.imagen.url) : null}
          ancho={d.imagen?.ancho}
          alto={d.imagen?.alto}
          tipo={d.imagen?.tipo}
          grupo={d.silueta}
          nombre={d.nombre}
        />
        {d.imagen ? (
          <View style={estilos.atribucion}>
            <Texto variante="nota" color="textoSecundario">
              {creditoImagen(d.imagen)}
            </Texto>
            <Enlace texto="Ver la imagen original" url={d.imagen.url_fuente} />
          </View>
        ) : (
          <Texto variante="nota" color="textoSecundario">
            Silueta original de Taxodino: no hay una imagen con licencia libre de este dinosaurio.
          </Texto>
        )}
        {d.ficha_completa ? <Etiqueta texto="Ficha completa" /> : null}
        <Texto variante="titulo1" style={estilos.cursiva}>
          {d.nombre}
        </Texto>
      </View>

      <View style={estilos.senales} accessibilityRole="toolbar" accessibilityLabel="Tus señales">
        <BotonSenal senal="me_gusta" activo={!!mi?.me_gusta} alPresionar={() => tocar('me_gusta')} />
        <BotonSenal senal="favorito" activo={!!mi?.favorito} alPresionar={() => tocar('favorito')} />
        <BotonSenal senal="no_me_interesa" activo={!!mi?.no_me_interesa} alPresionar={() => tocar('no_me_interesa')} />
      </View>
      {senal.error ? (
        <Texto color="error" accessibilityRole="alert">
          No se pudo guardar tu señal. Vuelve a intentarlo.
        </Texto>
      ) : null}

      <View style={estilos.datos}>
        {datos.map((x) => (
          <Dato key={x.etiqueta} etiqueta={x.etiqueta} valor={x.valor} />
        ))}
        {d.dieta_nota ? (
          <Texto variante="pequeno" color="textoSecundario" style={estilos.notaDatos}>
            Dieta: {d.dieta_nota}
          </Texto>
        ) : null}
      </View>

      {d.descripcion ? (
        <Seccion titulo="Descripción">
          <Texto>{d.descripcion}</Texto>
          {d.fuente_descripcion ? (
            <Texto variante="nota" color="textoSecundario">
              Texto: Wikipedia en español, CC BY-SA 4.0.
            </Texto>
          ) : null}
        </Seccion>
      ) : null}

      {d.especies.length ? (
        <Seccion titulo={d.especies.length === 1 ? 'Especie' : 'Especies'}>
          {d.especies.map((e) => (
            <Texto key={e} style={estilos.cursiva}>
              {e}
              {e === d.especie_tipo ? <Texto color="textoSecundario"> (especie tipo)</Texto> : null}
            </Texto>
          ))}
        </Seccion>
      ) : null}

      {d.curiosidades.length ? (
        <Seccion titulo="Curiosidades">
          {d.curiosidades.map((c) => (
            <View key={c.texto} style={estilos.curiosidad}>
              <Texto>{c.texto}</Texto>
              <Texto variante="nota" color="textoSecundario">
                Fuente: {c.fuente.split(':')[0]}
              </Texto>
            </View>
          ))}
        </Seccion>
      ) : null}

      {d.paises.length ? (
        <Seccion titulo="Dónde se encontraron sus fósiles">
          {d.paises.map((p) => (
            <Pressable
              key={p.iso}
              accessibilityRole="button"
              accessibilityLabel={`${p.nombre}: ${p.registros} ${p.registros === 1 ? 'registro' : 'registros'}. Ver dinosaurios de ${p.nombre}`}
              onPress={() => router.push({ pathname: '/(tabs)', params: { pais: p.iso } })}
              style={estilos.pais}
            >
              <Texto style={estilos.flex}>{p.nombre}</Texto>
              <Texto color="textoSecundario">
                {p.registros} {p.registros === 1 ? 'registro' : 'registros'}
              </Texto>
            </Pressable>
          ))}
        </Seccion>
      ) : null}

      <Seccion titulo="Fuentes">
        {d.fuente_descripcion ? <Enlace texto="Artículo en Wikipedia" url={d.fuente_descripcion.split(': ').pop() ?? ''} /> : null}
        {d.url_pbdb ? <Enlace texto="Paleobiology Database (CC BY 4.0)" url={d.url_pbdb} /> : null}
        {d.url_wikidata ? <Enlace texto="Wikidata (CC0)" url={d.url_wikidata} /> : null}
      </Seccion>

      <AvisoInvitado visible={avisoInvitado} alCerrar={() => setAvisoInvitado(false)} />
    </Pantalla>
  );
}

export default function PantallaFicha() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const dinosaurioId = Number(id);
  const { estado } = useSesion();
  const clave = ['dinosaurio', dinosaurioId, estado === 'usuario' ? 'con-sesion' : 'invitado'] as const;
  const ficha = useQuery({
    queryKey: clave,
    queryFn: () => api.dinosaurio(dinosaurioId),
    enabled: Number.isInteger(dinosaurioId) && dinosaurioId > 0 && estado !== 'cargando',
  });

  // Con sesión, al salir se registra la «vista» con su duración (peso 1 para el recomendador).
  useEffect(() => {
    if (estado !== 'usuario' || !Number.isInteger(dinosaurioId)) return;
    const inicio = Date.now();
    return () => {
      const segundos = Math.min(VISTA_MAXIMA_SEG, Math.round((Date.now() - inicio) / 1000));
      void api.interaccion(dinosaurioId, 'vista', segundos).catch(() => undefined);
    };
  }, [estado, dinosaurioId]);

  if (ficha.error) {
    return (
      <Pantalla centrado>
        <Encabezado titulo="" />
        <EstadoError error={ficha.error} alReintentar={() => void ficha.refetch()} />
      </Pantalla>
    );
  }
  if (!ficha.data) return <EstadoCarga mensaje="Cargando la ficha…" />;
  return <Ficha d={ficha.data} clave={clave} />;
}

const estilos = StyleSheet.create({
  cabecera: { gap: espacio.s },
  cursiva: { fontStyle: 'italic' },
  atribucion: { gap: 2 },
  senales: { flexDirection: 'row', gap: espacio.s },
  datos: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: espacio.m,
    padding: espacio.l,
    backgroundColor: colores.superficie,
    borderRadius: radio.tarjeta,
    borderWidth: 1,
    borderColor: colores.bordeSuave,
  },
  dato: { minWidth: '40%', flexGrow: 1, gap: 2 },
  notaDatos: { width: '100%' },
  seccion: { gap: espacio.s },
  curiosidad: { gap: 2, paddingLeft: espacio.m, borderLeftWidth: 3, borderLeftColor: colores.secundario },
  pais: {
    flexDirection: 'row',
    alignItems: 'center',
    minHeight: 48,
    paddingHorizontal: espacio.m,
    backgroundColor: colores.superficie,
    borderRadius: radio.campo,
    borderWidth: 1,
    borderColor: colores.bordeSuave,
  },
  flex: { flex: 1 },
  enlace: { minHeight: 44, justifyContent: 'center', alignSelf: 'flex-start' },
  subrayado: { textDecorationLine: 'underline' },
});
