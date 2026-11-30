import {
  ALTO_FICHA_MINIMO,
  ALTO_FICHA_SIN_MEDIDAS,
  altoEnFicha,
  creditoImagen,
  descripcionImagen,
  orientacion,
} from '@/lib/imagenes';

import { TREX } from './datos';

const IMAGEN = TREX.imagen!;

describe('orientacion', () => {
  it('usa los mismos umbrales que el reporte de datos', () => {
    expect(orientacion(2800, 1000)).toBe('horizontal');
    expect(orientacion(361, 481)).toBe('vertical');
    expect(orientacion(500, 480)).toBe('cuadrada');
    expect(orientacion(null, 480)).toBeNull();
  });
});

describe('altoEnFicha', () => {
  const ANCHO = 360;
  const PANTALLA = 800;

  it('las horizontales ocupan el ancho con su alto natural', () => {
    expect(altoEnFicha(1600, 1000, ANCHO, PANTALLA)).toBe(225);
  });

  it('las muy panorámicas no bajan del mínimo (la imagen se centra completa)', () => {
    expect(altoEnFicha(4000, 800, ANCHO, PANTALLA)).toBe(ALTO_FICHA_MINIMO);
  });

  it('las cuadradas y verticales son más altas, con tope del 60 % de la pantalla', () => {
    expect(altoEnFicha(1000, 1000, ANCHO, PANTALLA)).toBe(360);
    expect(altoEnFicha(1000, 2000, ANCHO, PANTALLA)).toBe(480);
    expect(altoEnFicha(1000, 2000, ANCHO, 2000)).toBe(520); // tope absoluto en pantallas altas
  });

  it('sin medidas usa un recuadro fijo', () => {
    expect(altoEnFicha(null, null, ANCHO, PANTALLA)).toBe(ALTO_FICHA_SIN_MEDIDAS);
  });
});

describe('crédito', () => {
  it('dice «Imagen:» y antepone el tipo cuando se conoce', () => {
    expect(creditoImagen(IMAGEN)).toBe('Fósil · Imagen: ScottRobertAnselmo, CC BY-SA 3.0, vía Wikimedia Commons.');
    expect(creditoImagen({ ...IMAGEN, tipo: 'ilustracion' })).toMatch(/^Ilustración · Imagen:/);
  });

  it('sin tipo (o si es un mapa) solo el crédito', () => {
    expect(creditoImagen({ ...IMAGEN, tipo: null })).toBe(
      'Imagen: ScottRobertAnselmo, CC BY-SA 3.0, vía Wikimedia Commons.',
    );
    expect(creditoImagen({ ...IMAGEN, tipo: 'mapa' })).toMatch(/^Imagen:/);
  });

  it('la etiqueta accesible dice qué es', () => {
    expect(descripcionImagen('Aardonyx', 'ilustracion')).toBe('Ilustración de Aardonyx');
    expect(descripcionImagen('Aardonyx', null)).toBe('Imagen de Aardonyx');
  });
});
