// Cliente HTTP de la API de Taxodino (todas las rutas bajo /v1, ADR-0014).
//
// - Distingue "sin conexión", "servidor despertando" (plan gratuito de Render) y errores de la API.
// - Agrega el token de acceso y, si la API responde 401, renueva la sesión UNA sola vez aunque
//   varias peticiones fallen a la vez; si la renovación falla, avisa para pasar a modo invitado.
import NetInfo from '@react-native-community/netinfo';

import { borrarRefresh, guardarRefresh, leerRefresh } from '../sesion';
import { ErrorApi, desdeRespuesta, mensajePorDefecto } from './errores';
import type { Tokens } from './tipos';

export const API_URL: string = process.env.EXPO_PUBLIC_API_URL ?? 'http://10.0.2.2:8000';
export const API_V1 = `${API_URL}/v1`;

const TIEMPO_LIMITE_MS = 15_000;

type Autenticacion = 'no' | 'opcional' | 'requerida';

export interface OpcionesPeticion {
  metodo?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  cuerpo?: unknown;
  consulta?: Record<string, string | number | undefined | null>;
  autenticacion?: Autenticacion;
  tiempoLimiteMs?: number;
}

// --- Estado de la sesión (lo maneja contexto/Sesion.tsx) ---------------------------------------

let tokenAcceso: string | null = null;
let alPerderSesion: (() => void) | null = null;
let renovacionEnCurso: Promise<boolean> | null = null;

export function tieneSesion(): boolean {
  return tokenAcceso !== null;
}

export async function iniciarSesionConTokens(tokens: Tokens): Promise<void> {
  tokenAcceso = tokens.access_token;
  await guardarRefresh(tokens.refresh_token);
}

export async function olvidarSesion(): Promise<void> {
  tokenAcceso = null;
  await borrarRefresh();
}

export function cuandoSePierdaLaSesion(callback: (() => void) | null): void {
  alPerderSesion = callback;
}

/** Renueva con el token guardado. Si ya hay una renovación en curso, espera esa misma. */
export function renovarSesion(): Promise<boolean> {
  renovacionEnCurso ??= (async () => {
    try {
      const refresh = await leerRefresh();
      if (!refresh) return false;
      const tokens = await peticion<Tokens>('/auth/renovar', {
        metodo: 'POST',
        cuerpo: { refresh_token: refresh },
      });
      await iniciarSesionConTokens(tokens);
      return true;
    } catch (error) {
      // Solo se descarta la sesión si la API la rechazó; sin red se conserva para reintentar.
      if (error instanceof ErrorApi && error.tipo === 'sesion') await olvidarSesion();
      return false;
    } finally {
      renovacionEnCurso = null;
    }
  })();
  return renovacionEnCurso;
}

// --- Petición -----------------------------------------------------------------------------------

function construirUrl(ruta: string, consulta?: OpcionesPeticion['consulta']): string {
  const parametros = Object.entries(consulta ?? {})
    .filter(([, v]) => v !== undefined && v !== null && v !== '')
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`)
    .join('&');
  return `${API_V1}${ruta}${parametros ? `?${parametros}` : ''}`;
}

async function errorDeRed(): Promise<ErrorApi> {
  const estado = await NetInfo.fetch().catch(() => null);
  if (estado && estado.isConnected === false) {
    return new ErrorApi('sin_conexion', mensajePorDefecto('sin_conexion'));
  }
  // Con red pero sin respuesta: casi siempre es el servidor gratuito despertando.
  return new ErrorApi('despertando', mensajePorDefecto('despertando'));
}

async function ejecutar(url: string, opciones: OpcionesPeticion): Promise<Response> {
  const control = new AbortController();
  const temporizador = setTimeout(() => control.abort(), opciones.tiempoLimiteMs ?? TIEMPO_LIMITE_MS);
  const cabeceras: Record<string, string> = { Accept: 'application/json' };
  if (opciones.cuerpo !== undefined) cabeceras['Content-Type'] = 'application/json';
  if (opciones.autenticacion !== 'no' && tokenAcceso) {
    cabeceras.Authorization = `Bearer ${tokenAcceso}`;
  }
  try {
    return await fetch(url, {
      method: opciones.metodo ?? 'GET',
      headers: cabeceras,
      body: opciones.cuerpo === undefined ? undefined : JSON.stringify(opciones.cuerpo),
      signal: control.signal,
    });
  } catch {
    throw await errorDeRed();
  } finally {
    clearTimeout(temporizador);
  }
}

export async function peticion<T>(ruta: string, opciones: OpcionesPeticion = {}): Promise<T> {
  const autenticacion = opciones.autenticacion ?? 'no';
  if (autenticacion === 'requerida' && !tokenAcceso) {
    const renovada = await renovarSesion();
    if (!renovada) throw new ErrorApi('sesion', mensajePorDefecto('sesion'), 401);
  }
  const url = construirUrl(ruta, opciones.consulta);
  let respuesta = await ejecutar(url, opciones);

  if (respuesta.status === 401 && autenticacion !== 'no' && ruta !== '/auth/renovar') {
    const renovada = await renovarSesion();
    if (renovada) {
      respuesta = await ejecutar(url, opciones);
    } else {
      alPerderSesion?.();
      // Si la sesión era opcional (p. ej. la ficha), se sigue como invitado.
      if (autenticacion === 'opcional') {
        respuesta = await ejecutar(url, { ...opciones, autenticacion: 'no' });
      }
    }
  }
  if (!respuesta.ok) throw await desdeRespuesta(respuesta);
  if (respuesta.status === 204 || respuesta.status === 202) {
    const texto = await respuesta.text();
    return (texto ? JSON.parse(texto) : undefined) as T;
  }
  return (await respuesta.json()) as T;
}
