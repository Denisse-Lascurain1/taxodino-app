// Reglas de presentación en la app (complementan las de la API, ADR-0010).
import type { DinosaurioDetalle } from './api/tipos';

const numero = (n: number, decimales = 1) =>
  n.toLocaleString('es-MX', { maximumFractionDigits: decimales });

/** Solo las medidas que existen (ADR-0010): nunca se muestra un hueco ni un valor estimado. */
export function medidasVisibles(m: DinosaurioDetalle['medidas']): { etiqueta: string; valor: string }[] {
  const lista: { etiqueta: string; valor: string }[] = [];
  if (m.longitud_m != null) lista.push({ etiqueta: 'Longitud', valor: `${numero(m.longitud_m)} m` });
  if (m.altura_m != null) lista.push({ etiqueta: 'Altura', valor: `${numero(m.altura_m)} m` });
  if (m.peso_kg != null) {
    lista.push({
      etiqueta: 'Peso',
      valor: m.peso_kg >= 1000 ? `${numero(m.peso_kg / 1000)} t` : `${numero(m.peso_kg, 0)} kg`,
    });
  }
  return lista;
}
