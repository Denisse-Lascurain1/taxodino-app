// Dibujo del mapa por país (ADR-0016) con react-native-svg, dentro de ZonaZoom. Cada país se colorea
// según su número de dinosaurios; el elegido se dibuja al final, con borde ocre, para que se vea completo.
// Los bordes no engordan con el zoom (non-scaling-stroke): su grosor está en píxeles.
// Los trazos no son accesibles uno por uno: la vista «Lista» de la pantalla Mapa es la alternativa.
import { memo } from 'react';
import { Path } from 'react-native-svg';

import { ZonaZoom } from '@/components/ZonaZoom';

import { colorDePais, MAPA, type PaisMapa } from '@/lib/mapa';
import { coloresMapa } from '@/lib/tema';

interface Props {
  /** Dinosaurios por código ISO. Sin datos (cargando o error) todos los países van en gris y no se tocan. */
  conteos: ReadonlyMap<string, number> | null;
  seleccionado: string | null;
  alTocar: (iso: string) => void;
  etiqueta: string;
}

// viewBox «0 0 1000 487» del JSON generado.
const [, , ANCHO, ALTO] = MAPA.viewBox.split(' ').map(Number) as [number, number, number, number];

const TrazoPais = memo(function TrazoPais({
  pais,
  relleno,
  elegido,
  alTocar,
}: {
  pais: PaisMapa;
  relleno: string;
  elegido: boolean;
  alTocar?: (iso: string) => void;
}) {
  const { iso } = pais;
  return (
    <Path
      testID={iso ? `pais-${iso}` : undefined}
      d={pais.d}
      fill={relleno}
      stroke={elegido ? coloresMapa.seleccion : coloresMapa.borde}
      strokeWidth={elegido ? 2.5 : 0.75}
      strokeLinejoin="round"
      vectorEffect="non-scaling-stroke"
      onPress={iso && alTocar ? () => alTocar(iso) : undefined}
    />
  );
});

export function MapaPaises({ conteos, seleccionado, alTocar, etiqueta }: Props) {
  const tocable = conteos ? alTocar : undefined;
  const elegido = MAPA.paises.find((p) => p.iso && p.iso === seleccionado);
  return (
    <ZonaZoom anchoContenido={ANCHO} altoContenido={ALTO} etiqueta={etiqueta}>
      {MAPA.paises.map((p) =>
        p === elegido ? null : (
          <TrazoPais key={p.iso ?? p.nombre} pais={p} relleno={colorDePais(conteos, p.iso)} elegido={false} alTocar={tocable} />
        ),
      )}
      {elegido ? (
        <TrazoPais pais={elegido} relleno={colorDePais(conteos, elegido.iso)} elegido alTocar={tocable} />
      ) : null}
    </ZonaZoom>
  );
}
