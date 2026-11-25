// Cliente base de la API de Taxodino.
// La URL se toma de EXPO_PUBLIC_API_URL (ver .env.example en la raíz).

export const API_URL: string =
  process.env.EXPO_PUBLIC_API_URL ?? 'http://10.0.2.2:8000';

/** Respuesta de GET /health. */
export interface EstadoServidor {
  estado: string;
  version: string;
}

/** Consulta el estado del servidor (sirve para detectar si Render está "despertando"). */
export async function obtenerEstado(): Promise<EstadoServidor> {
  const respuesta = await fetch(`${API_URL}/health`);
  if (!respuesta.ok) {
    throw new Error('No se pudo contactar al servidor');
  }
  return (await respuesta.json()) as EstadoServidor;
}
