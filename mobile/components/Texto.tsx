import { Text, type TextProps } from 'react-native';

import { colores, texto, type NombreColor, type VarianteTexto } from '@/lib/tema';

interface Props extends TextProps {
  variante?: VarianteTexto;
  color?: NombreColor;
}

/** Texto con la escala tipográfica del tema. Respeta el tamaño de letra del sistema. */
export function Texto({ variante = 'cuerpo', color, style, ...resto }: Props) {
  const esTitulo = variante.startsWith('titulo');
  const tono = color ?? (esTitulo ? 'primarioOscuro' : 'texto');
  return (
    <Text
      accessibilityRole={esTitulo ? 'header' : undefined}
      {...resto}
      style={[texto[variante], { color: colores[tono] }, style]}
    />
  );
}
