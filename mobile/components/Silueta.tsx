import Svg from 'react-native-svg';

import { colores } from '@/lib/tema';

import { SILUETAS, VIEWBOX_SILUETA } from './siluetas.generadas';

interface Props {
  grupo?: string | null; // sin grupo (o desconocido): silueta genérica
  ancho?: number;
  color?: string;
  decorativa?: boolean; // si es decorativa, los lectores de pantalla la ignoran
}

/** Silueta original de Taxodino por grupo (se usa cuando no hay imagen libre). */
export function Silueta({ grupo, ancho = 160, color = colores.silueta, decorativa = false }: Props) {
  const silueta = SILUETAS[grupo ?? ''] ?? SILUETAS.generica;
  if (!silueta) return null;
  return (
    <Svg
      width={ancho}
      height={(ancho * 140) / 230}
      viewBox={VIEWBOX_SILUETA}
      fill={color}
      accessible={!decorativa}
      accessibilityRole={decorativa ? undefined : 'image'}
      accessibilityLabel={decorativa ? undefined : silueta.titulo}
      importantForAccessibility={decorativa ? 'no-hide-descendants' : 'yes'}
    >
      {silueta.formas()}
    </Svg>
  );
}
