// Datos que se guardan en el teléfono (no son sensibles): cuestionario del invitado, búsquedas
// recientes y si ya se vio la bienvenida. Los tokens NO van aquí: van en expo-secure-store (lib/sesion.ts).
import AsyncStorage from '@react-native-async-storage/async-storage';

import type { Gustos } from './api/tipos';

const CLAVE_GUSTOS = 'taxodino.gustos_locales';
const CLAVE_BIENVENIDA = 'taxodino.bienvenida_vista';

export const GUSTOS_VACIOS: Gustos = { dieta: [], periodo: [], grupo: [], region: [] };

export function hayGustos(g: Gustos | null | undefined): boolean {
  return !!g && (g.dieta.length + g.periodo.length + g.grupo.length + g.region.length > 0);
}

export async function leerGustosLocales(): Promise<Gustos | null> {
  try {
    const texto = await AsyncStorage.getItem(CLAVE_GUSTOS);
    if (!texto) return null;
    return { ...GUSTOS_VACIOS, ...(JSON.parse(texto) as Partial<Gustos>) };
  } catch {
    return null;
  }
}

export async function guardarGustosLocales(gustos: Gustos): Promise<void> {
  await AsyncStorage.setItem(CLAVE_GUSTOS, JSON.stringify(gustos));
}

export async function borrarGustosLocales(): Promise<void> {
  await AsyncStorage.removeItem(CLAVE_GUSTOS);
}

// Búsquedas recientes: nombres de los dinosaurios que se abrieron desde Buscar. Solo en el teléfono.
const CLAVE_RECIENTES = 'taxodino.busquedas_recientes';
export const MAX_RECIENTES = 8;

export async function leerBusquedasRecientes(): Promise<string[]> {
  try {
    const texto = await AsyncStorage.getItem(CLAVE_RECIENTES);
    const lista: unknown = texto ? JSON.parse(texto) : [];
    return Array.isArray(lista) ? lista.filter((x): x is string => typeof x === 'string') : [];
  } catch {
    return [];
  }
}

/** Pone el nombre al principio, sin repetirlo, y conserva solo los últimos 8. */
export async function guardarBusquedaReciente(nombre: string): Promise<string[]> {
  const limpio = nombre.trim();
  const actuales = await leerBusquedasRecientes();
  if (!limpio) return actuales;
  const nuevas = [limpio, ...actuales.filter((n) => n.toLowerCase() !== limpio.toLowerCase())].slice(
    0,
    MAX_RECIENTES,
  );
  await AsyncStorage.setItem(CLAVE_RECIENTES, JSON.stringify(nuevas));
  return nuevas;
}

export async function borrarBusquedasRecientes(): Promise<void> {
  await AsyncStorage.removeItem(CLAVE_RECIENTES);
}

export async function bienvenidaVista(): Promise<boolean> {
  try {
    return (await AsyncStorage.getItem(CLAVE_BIENVENIDA)) === 'si';
  } catch {
    return false;
  }
}

export async function marcarBienvenidaVista(): Promise<void> {
  await AsyncStorage.setItem(CLAVE_BIENVENIDA, 'si');
}
