// Validación de formularios con las MISMAS reglas que el backend (app/schemas/auth.py), para avisar
// antes de enviar. El backend vuelve a validar: estas reglas solo mejoran la experiencia.

export const MIN_PASSWORD = 8;
export const MAX_PASSWORD = 64;
export const MAX_BYTES_BCRYPT = 72;
const PATRON_USERNAME = /^[a-z0-9_.]{3,20}$/;
// Formato básico de correo; el backend hace la validación completa.
const PATRON_EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** Bytes en UTF-8 (bcrypt solo usa los primeros 72). */
export function bytesUtf8(texto: string): number {
  let bytes = 0;
  for (const caracter of texto) {
    const codigo = caracter.codePointAt(0) ?? 0;
    bytes += codigo < 0x80 ? 1 : codigo < 0x800 ? 2 : codigo < 0x10000 ? 3 : 4;
  }
  return bytes;
}

export function validarNombre(valor: string): string | undefined {
  const limpio = valor.trim();
  if (!limpio) return 'Escribe tu nombre.';
  if (limpio.length > 100) return 'El nombre es demasiado largo (máximo 100 caracteres).';
  return undefined;
}

export function validarUsername(valor: string): string | undefined {
  if (!PATRON_USERNAME.test(valor.trim().toLowerCase())) {
    return "El nombre de usuario debe tener de 3 a 20 caracteres: letras, números, '_' o '.', sin espacios.";
  }
  return undefined;
}

export function validarEmail(valor: string): string | undefined {
  if (!PATRON_EMAIL.test(valor.trim())) return 'Escribe un correo válido, por ejemplo ana@ejemplo.com.';
  return undefined;
}

export function validarPassword(valor: string): string | undefined {
  const caracteres = [...valor].length;
  if (caracteres < MIN_PASSWORD || caracteres > MAX_PASSWORD) {
    return `La contraseña debe tener de ${MIN_PASSWORD} a ${MAX_PASSWORD} caracteres.`;
  }
  if (bytesUtf8(valor) > MAX_BYTES_BCRYPT) {
    return 'La contraseña es demasiado larga (usa menos caracteres especiales o emojis).';
  }
  return undefined;
}

export function validarConfirmacion(password: string, confirmacion: string): string | undefined {
  return password === confirmacion ? undefined : 'Las contraseñas no coinciden.';
}

export function validarCodigo(valor: string): string | undefined {
  return /^\d{6}$/.test(valor.trim()) ? undefined : 'El código tiene 6 dígitos.';
}

export function requerido(valor: string, mensaje: string): string | undefined {
  return valor.trim() ? undefined : mensaje;
}

/** Quita los campos sin error; un objeto vacío significa "todo bien". */
export function sinErrores<T extends Record<string, string | undefined>>(errores: T): boolean {
  return Object.values(errores).every((e) => !e);
}
