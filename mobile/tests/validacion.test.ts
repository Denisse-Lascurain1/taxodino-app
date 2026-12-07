import {
  bytesUtf8,
  validarCodigo,
  validarConfirmacion,
  validarEmail,
  validarPassword,
  validarUsername,
} from '@/lib/validacion';

describe('Validación (mismas reglas que el backend)', () => {
  it.each(['ana', 'Ana.Rex_1', 'a'.repeat(20)])('usuario válido: %s', (u) => {
    expect(validarUsername(u)).toBeUndefined();
  });

  it.each(['ab', 'a'.repeat(21), 'ana maria', 'ana-maria', 'ñandú'])('usuario inválido: %s', (u) => {
    expect(validarUsername(u)).toMatch(/3 a 20 caracteres/);
  });

  it('contraseña: de 8 a 64 caracteres y hasta 72 bytes', () => {
    expect(validarPassword('a'.repeat(8))).toBeUndefined();
    expect(validarPassword('a'.repeat(64))).toBeUndefined();
    expect(validarPassword('ñ'.repeat(36))).toBeUndefined(); // 72 bytes
    expect(validarPassword('a'.repeat(7))).toMatch(/8 a 64/);
    expect(validarPassword('a'.repeat(65))).toMatch(/8 a 64/);
    expect(validarPassword('ñ'.repeat(37))).toMatch(/demasiado larga/); // 74 bytes
    expect(validarPassword('🦖'.repeat(19))).toMatch(/demasiado larga/); // 19 caracteres, 76 bytes
  });

  it('cuenta los bytes como UTF-8', () => {
    expect(bytesUtf8('abc')).toBe(3);
    expect(bytesUtf8('ñ')).toBe(2);
    expect(bytesUtf8('€')).toBe(3);
    expect(bytesUtf8('🦖')).toBe(4);
  });

  it('correo, confirmación y código', () => {
    expect(validarEmail('ana@ejemplo.com')).toBeUndefined();
    expect(validarEmail('no-es-correo')).toBeDefined();
    expect(validarConfirmacion('abc12345', 'abc12345')).toBeUndefined();
    expect(validarConfirmacion('abc12345', 'abc12346')).toMatch(/no coinciden/);
    expect(validarCodigo('012345')).toBeUndefined();
    expect(validarCodigo('12345')).toBeDefined();
    expect(validarCodigo('12a456')).toBeDefined();
  });
});
