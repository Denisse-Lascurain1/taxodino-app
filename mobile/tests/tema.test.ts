import { contraste } from '@/lib/contraste';
import { colores } from '@/lib/tema';

// Todos los colores de texto deben pasar AA (4.5:1) sobre los fondos donde se usan.
const TEXTOS = [
  'primario',
  'primarioOscuro',
  'secundario',
  'texto',
  'textoSecundario',
  'error',
  'exito',
  'aviso',
  'meGusta',
  'favorito',
  'noMeInteresa',
] as const;

describe('Tema: contrastes', () => {
  it.each(TEXTOS)('%s ≥ 4.5:1 sobre el fondo y sobre blanco', (nombre) => {
    expect(contraste(colores[nombre], colores.fondo)).toBeGreaterThanOrEqual(4.5);
    expect(contraste(colores[nombre], colores.superficie)).toBeGreaterThanOrEqual(4.5);
  });

  it('texto sobre los fondos de aviso y error', () => {
    expect(contraste(colores.aviso, colores.avisoFondo)).toBeGreaterThanOrEqual(4.5);
    expect(contraste(colores.error, colores.errorFondo)).toBeGreaterThanOrEqual(4.5);
  });

  it('texto blanco sobre el primario y el ocre', () => {
    expect(contraste(colores.sobrePrimario, colores.primario)).toBeGreaterThanOrEqual(4.5);
    expect(contraste(colores.sobrePrimario, colores.secundario)).toBeGreaterThanOrEqual(4.5);
  });

  it('texto blanco sobre el botón de peligro (rojo de error)', () => {
    expect(contraste(colores.sobrePrimario, colores.error)).toBeGreaterThanOrEqual(4.5);
  });

  it('chips activos y bordes de controles', () => {
    expect(contraste(colores.primario, colores.primarioClaro)).toBeGreaterThanOrEqual(4.5);
    expect(contraste(colores.bordeControl, colores.fondo)).toBeGreaterThanOrEqual(3);
  });

  it('siluetas y huella (gráficos: ≥ 3:1) sobre sus fondos', () => {
    expect(contraste(colores.silueta, colores.primarioClaro)).toBeGreaterThanOrEqual(3);
    expect(contraste(colores.silueta, colores.fondo)).toBeGreaterThanOrEqual(3);
    expect(contraste(colores.primario, colores.fondo)).toBeGreaterThanOrEqual(3);
  });

  it('coincide con los valores medidos en la propuesta', () => {
    expect(contraste(colores.primario, colores.fondo)).toBeCloseTo(7.35, 1);
    expect(contraste(colores.texto, colores.fondo)).toBeCloseTo(14.5, 1);
  });
});
