import { fireEvent, render, screen } from '@testing-library/react-native';
import * as Linking from 'expo-linking';

import Creditos from '@/app/creditos';
import { ErrorApi } from '@/lib/api/errores';

import { envolver } from './utilidades';

const mockApi = { creditos: jest.fn() };

jest.mock('expo-linking', () => ({ openURL: jest.fn(async () => true) }));
jest.mock('expo-router', () => ({ router: { canGoBack: () => true, back: jest.fn(), replace: jest.fn() } }));
jest.mock('@/lib/api/rutas', () => ({
  get api() {
    return mockApi;
  },
}));

// Lo que devuelve GET /v1/creditos (backend/app/services/catalogo.py), con totales de ejemplo.
const CREDITOS = {
  fuentes: [
    {
      nombre: 'Paleobiology Database',
      url: 'https://paleobiodb.org',
      licencia: 'CC BY 4.0',
      uso: 'Lista de géneros, clasificación, periodo, dieta, autoría y registros fósiles',
    },
    { nombre: 'Wikidata', url: 'https://www.wikidata.org', licencia: 'CC0 1.0', uso: 'Identificadores, medidas, imagen principal y países' },
    {
      nombre: 'Wikipedia en español',
      url: 'https://es.wikipedia.org',
      licencia: 'CC BY-SA 4.0',
      uso: 'Descripciones (resumen de cada artículo, con enlace)',
    },
    {
      nombre: 'Natural Earth',
      url: 'https://www.naturalearthdata.com',
      licencia: 'Dominio público',
      uso: 'Contornos de los países del mapa (1:110m)',
    },
    { nombre: 'Wikimedia Commons', url: 'https://commons.wikimedia.org', licencia: 'La de cada imagen', uso: 'Imágenes, con su autor y licencia' },
  ],
  licencias_imagenes: [
    { licencia: 'CC BY-SA 4.0', imagenes: 600 },
    { licencia: 'CC0', imagenes: 1 },
  ],
  descripciones: 950,
  nota: 'Las siluetas de los dinosaurios sin imagen libre son dibujos originales de Taxodino.',
};

beforeEach(() => {
  jest.clearAllMocks();
});

describe('Créditos', () => {
  it('muestra las cinco fuentes con su uso y licencia', async () => {
    mockApi.creditos.mockResolvedValue(CREDITOS);
    await render(envolver(<Creditos />));
    for (const nombre of ['Paleobiology Database', 'Wikidata', 'Wikipedia en español', 'Natural Earth', 'Wikimedia Commons']) {
      expect(await screen.findByTestId(`fuente-${nombre}`)).toBeTruthy();
    }
    expect(screen.getByText('Licencia: CC BY 4.0')).toBeTruthy();
    expect(screen.getByText('Licencia: Dominio público')).toBeTruthy();
    expect(screen.getByText('Contornos de los países del mapa (1:110m)')).toBeTruthy();
  });

  it('explica que cada imagen muestra su autor y licencia, y cuenta las imágenes por licencia', async () => {
    mockApi.creditos.mockResolvedValue(CREDITOS);
    await render(envolver(<Creditos />));
    expect(await screen.findByText(/Cada imagen muestra su autor y su licencia/)).toBeTruthy();
    expect(screen.getByText('600 imágenes')).toBeTruthy();
    expect(screen.getByText('1 imagen')).toBeTruthy();
    expect(screen.getByText(/950 dinosaurios tienen una descripción tomada de Wikipedia/)).toBeTruthy();
    expect(screen.getByText(/territorios en disputa/)).toBeTruthy();
    expect(screen.getByText(CREDITOS.nota)).toBeTruthy();
  });

  it('el enlace de cada fuente abre su página', async () => {
    mockApi.creditos.mockResolvedValue(CREDITOS);
    await render(envolver(<Creditos />));
    await fireEvent.press(await screen.findByRole('link', { name: 'Abrir Natural Earth' }));
    expect(Linking.openURL).toHaveBeenCalledWith('https://www.naturalearthdata.com');
    expect(screen.getByText('www.naturalearthdata.com')).toBeTruthy();
  });

  it('sin imágenes ni descripciones no muestra totales en cero', async () => {
    mockApi.creditos.mockResolvedValue({ ...CREDITOS, licencias_imagenes: [], descripciones: 0 });
    await render(envolver(<Creditos />));
    await screen.findByTestId('fuente-Wikidata');
    expect(screen.queryByLabelText('Imágenes por licencia')).toBeNull();
    expect(screen.queryByText('Descripciones')).toBeNull();
  });

  it('muestra la carga', async () => {
    mockApi.creditos.mockReturnValue(new Promise(() => {}));
    await render(envolver(<Creditos />));
    expect(screen.getByLabelText('Cargando los créditos…')).toBeTruthy();
  });

  it('si la API falla muestra el error y «Reintentar» vuelve a pedirlos', async () => {
    mockApi.creditos.mockRejectedValueOnce(new ErrorApi('servidor', 'Algo salió mal.', 500)).mockResolvedValue(CREDITOS);
    await render(envolver(<Creditos />));
    await fireEvent.press(await screen.findByRole('button', { name: 'Reintentar' }));
    expect(await screen.findByTestId('fuente-Wikidata')).toBeTruthy();
    expect(mockApi.creditos).toHaveBeenCalledTimes(2);
  });
});
