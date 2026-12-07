// Mapa por país (ADR-0016): los trazos vienen de mobile/assets/mapa/paises.json (Natural Earth 1:110m,
// generado por data/scripts/generar_mapa.py; nunca se edita a mano). El número de dinosaurios de cada
// país viene de GET /v1/catalogos/paises.
import datos from '@/assets/mapa/paises.json';
import { coloresMapa } from '@/lib/tema';

export interface PaisMapa {
  /** Código ISO 3166-1 alfa-2; null en territorios sin código (se dibujan, pero no se pueden tocar). */
  iso: string | null;
  nombre: string;
  /** Trazo SVG en el viewBox del mapa. */
  d: string;
}

export const MAPA = datos as { viewBox: string; proyeccion: string; fuente: string; paises: PaisMapa[] };

/** Tramos de la escala de colores: desde cuántos dinosaurios empieza cada uno. Se eligieron con la
 * distribución del catálogo (de 1 a varios cientos por país) para que cada tramo tenga varios países. */
export const TRAMOS = [1, 3, 10, 30] as const;

export const ETIQUETAS_TRAMOS = ['1–2', '3–9', '10–29', '30 o más'] as const;

/** Índice del tramo de la escala (0–3), o -1 si el país no tiene dinosaurios. */
export function tramo(dinosaurios: number): number {
  for (let i = TRAMOS.length - 1; i >= 0; i--) {
    if (dinosaurios >= TRAMOS[i]!) return i;
  }
  return -1;
}

/** Color de un país: su tramo de la escala, o gris si no tiene dinosaurios o aún no hay datos. */
export function colorDePais(conteos: ReadonlyMap<string, number> | null, iso: string | null): string {
  const i = iso && conteos ? tramo(conteos.get(iso) ?? 0) : -1;
  return i >= 0 ? coloresMapa.escala[i]! : coloresMapa.sinDatos;
}

export const textoDinosaurios = (n: number) =>
  n === 1 ? '1 dinosaurio' : `${n.toLocaleString('es-MX')} dinosaurios`;

export const textoRegistros = (n: number) =>
  n === 1 ? '1 registro fósil' : `${n.toLocaleString('es-MX')} registros fósiles`;
