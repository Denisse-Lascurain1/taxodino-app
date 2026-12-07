// Cómo se muestran las imágenes de Commons (ADR-0019): siempre completas (contain), nunca recortadas,
// centradas sobre un fondo blanco; el alto en la ficha depende de la proporción del original.
import type { DinosaurioDetalle, DinosaurioResumen } from './api/tipos';

export type TipoImagen = NonNullable<DinosaurioResumen['imagen_tipo']>;
export type Orientacion = 'horizontal' | 'vertical' | 'cuadrada';

/** Lo que se antepone al crédito. Un mapa no se etiqueta (si no sirve, se marca como excepción). */
export const ETIQUETA_TIPO: Record<TipoImagen, string | null> = {
  fosil: 'Fósil',
  ilustracion: 'Ilustración',
  diagrama: 'Diagrama',
  modelo: 'Modelo',
  mapa: null,
};

/** Igual que en data/scripts/limpieza.py: horizontal desde 1,2:1, vertical desde 1:1,2. */
export function orientacion(ancho?: number | null, alto?: number | null): Orientacion | null {
  if (!ancho || !alto) return null;
  const proporcion = ancho / alto;
  if (proporcion >= 1.2) return 'horizontal';
  if (proporcion <= 1 / 1.2) return 'vertical';
  return 'cuadrada';
}

export const ALTO_FICHA_SIN_MEDIDAS = 240;
export const ALTO_FICHA_MINIMO = 180;
const TOPE_FICHA = 520; // las verticales crecen hasta aquí (o el 60 % de la pantalla)

/**
 * Alto del recuadro de la imagen en la ficha.
 * - Horizontales: el que les toca al ocupar todo el ancho (con un mínimo para las muy panorámicas).
 * - Cuadradas y verticales: más altas, hasta un tope, para que no queden diminutas.
 * El recuadro nunca deforma la imagen: se dibuja con contentFit="contain".
 */
export function altoEnFicha(
  ancho: number | null | undefined,
  alto: number | null | undefined,
  anchoDisponible: number,
  altoPantalla: number,
): number {
  if (!ancho || !alto || anchoDisponible <= 0) return ALTO_FICHA_SIN_MEDIDAS;
  const natural = (anchoDisponible * alto) / ancho;
  const tope = Math.max(ALTO_FICHA_MINIMO, Math.min(TOPE_FICHA, altoPantalla * 0.6));
  return Math.round(Math.min(tope, Math.max(ALTO_FICHA_MINIMO, natural)));
}

/** «Ilustración · Imagen: Autor, CC BY-SA 4.0, vía Wikimedia Commons.» */
export function creditoImagen(imagen: NonNullable<DinosaurioDetalle['imagen']>): string {
  const etiqueta = imagen.tipo ? ETIQUETA_TIPO[imagen.tipo] : null;
  const credito = `Imagen: ${imagen.autor}, ${imagen.licencia}, vía Wikimedia Commons.`;
  return etiqueta ? `${etiqueta} · ${credito}` : credito;
}

/** «Ilustración de Aardonyx» o «Imagen de Aardonyx», para lectores de pantalla. */
export function descripcionImagen(nombre: string, tipo?: TipoImagen | null): string {
  const etiqueta = tipo ? ETIQUETA_TIPO[tipo] : null;
  return `${etiqueta ?? 'Imagen'} de ${nombre}`;
}
