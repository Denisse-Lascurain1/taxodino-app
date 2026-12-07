// Guarda el token de renovación en el almacenamiento seguro del teléfono (Keychain / Keystore).
// El token de acceso vive solo en memoria (lib/api/cliente.ts).
import * as SecureStore from 'expo-secure-store';

const CLAVE_REFRESH = 'taxodino.refresh_token';

export async function leerRefresh(): Promise<string | null> {
  try {
    return await SecureStore.getItemAsync(CLAVE_REFRESH);
  } catch {
    return null;
  }
}

export async function guardarRefresh(token: string): Promise<void> {
  await SecureStore.setItemAsync(CLAVE_REFRESH, token);
}

export async function borrarRefresh(): Promise<void> {
  try {
    await SecureStore.deleteItemAsync(CLAVE_REFRESH);
  } catch {
    // Si no existía, no pasa nada.
  }
}
