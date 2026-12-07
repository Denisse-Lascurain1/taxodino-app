import Svg, { Path } from 'react-native-svg';

import { colores } from '@/lib/tema';

interface Props {
  tamano?: number;
  color?: string;
  etiqueta?: string; // sin etiqueta, es decorativa y los lectores de pantalla la ignoran
}

/** Huella de terópodo original de Taxodino (marca de la app, cargas y estados vacíos). */
export function Huella({ tamano = 48, color = colores.primario, etiqueta }: Props) {
  return (
    <Svg
      width={tamano}
      height={tamano}
      viewBox="0 0 64 64"
      fill={color}
      accessible={!!etiqueta}
      accessibilityLabel={etiqueta}
      importantForAccessibility={etiqueta ? 'yes' : 'no-hide-descendants'}
    >
      <Path d="M32 60c-7 0-12-5-12-11 0-5 3-8 6-11l2-14c.4-3 1.8-6 4-6s3.6 3 4 6l2 14c3 3 6 6 6 11 0 6-5 11-12 11z" />
      <Path d="M21 39 9 22c-1.6-2.4-1-5 1-6s4.2.2 5.4 2.6L24 34z" />
      <Path d="M43 39l12-17c1.6-2.4 1-5-1-6s-4.2.2-5.4 2.6L40 34z" />
    </Svg>
  );
}
