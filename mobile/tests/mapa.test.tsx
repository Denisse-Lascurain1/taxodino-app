import { fireEvent, render, screen } from '@testing-library/react-native';

import Mapa from '@/app/(tabs)/mapa';
import { ErrorApi } from '@/lib/api/errores';
import { colorDePais, MAPA, tramo } from '@/lib/mapa';
import { coloresMapa } from '@/lib/tema';

import { PAISES } from './datos';
import { envolver } from './utilidades';

const mockPush = jest.fn();
const mockApi = { paises: jest.fn() };

jest.mock('expo-router', () => ({ router: { push: (r: unknown) => mockPush(r) } }));
jest.mock('@/lib/api/rutas', () => ({
  get api() {
    return mockApi;
  },
}));
// Los gestos (pellizco y arrastre) y Reanimated son nativos: en las pruebas la zona solo dibuja los trazos.
jest.mock('@/components/ZonaZoom', () => {
  const { default: Svg } = jest.requireActual<typeof import('react-native-svg')>('react-native-svg');
  return {
    ZonaZoom: ({ children, etiqueta }: { children: React.ReactNode; etiqueta: string }) => (
      <Svg accessible accessibilityLabel={etiqueta}>
        {children}
      </Svg>
    ),
  };
});

// Los trazos están ocultos al lector de pantalla (la alternativa es la Lista).
const trazo = (iso: string) => screen.getByTestId(`pais-${iso}`, { includeHiddenElements: true });

beforeEach(() => {
  jest.clearAllMocks();
});

describe('Escala del mapa', () => {
  it.each([
    [0, -1],
    [1, 0],
    [2, 0],
    [3, 1],
    [9, 1],
    [10, 2],
    [29, 2],
    [30, 3],
    [364, 3],
  ])('%i dinosaurios → tramo %i', (n, esperado) => {
    expect(tramo(n)).toBe(esperado);
  });

  it('cada país toma el color de su tramo; sin dinosaurios o sin datos, gris', () => {
    const conteos = new Map([
      ['MN', 90],
      ['MX', 5],
      ['AQ', 0],
    ]);
    expect(colorDePais(conteos, 'MN')).toBe(coloresMapa.escala[3]);
    expect(colorDePais(conteos, 'MX')).toBe(coloresMapa.escala[1]);
    expect(colorDePais(conteos, 'AQ')).toBe(coloresMapa.sinDatos);
    expect(colorDePais(conteos, 'FR')).toBe(coloresMapa.sinDatos);
    expect(colorDePais(conteos, null)).toBe(coloresMapa.sinDatos);
    expect(colorDePais(null, 'MN')).toBe(coloresMapa.sinDatos);
  });

  it('el mapa trae los países de Natural Earth con su código ISO', () => {
    expect(MAPA.paises).toHaveLength(177);
    expect(MAPA.paises.find((p) => p.iso === 'MX')?.nombre).toBe('México');
  });
});

describe('Mapa', () => {
  it('dibuja los países, pide al lector de pantalla usar la Lista y muestra leyenda y atribución', async () => {
    mockApi.paises.mockResolvedValue(PAISES);
    await render(envolver(<Mapa />));
    expect(await screen.findByText('30 o más')).toBeTruthy();
    expect(trazo('MN')).toBeTruthy();
    expect(
      screen.getByLabelText(
        'Mapa de países coloreados según su número de dinosaurios. Con lector de pantalla, usa la vista Lista.',
      ),
    ).toBeTruthy();
    expect(screen.getByText(/Mapa: Natural Earth, dominio público/)).toBeTruthy();
  });

  it('la atribución lleva a Créditos', async () => {
    mockApi.paises.mockResolvedValue(PAISES);
    await render(envolver(<Mapa />));
    await fireEvent.press(screen.getByRole('link', { name: /Ver créditos y fuentes/ }));
    expect(mockPush).toHaveBeenCalledWith('/creditos');
  });

  it('al tocar un país muestra sus dinosaurios y «Ver sus dinosaurios» abre Inicio filtrado', async () => {
    mockApi.paises.mockResolvedValue(PAISES);
    await render(envolver(<Mapa />));
    await screen.findByText('30 o más');
    await fireEvent.press(trazo('MX'));
    expect(screen.getByText('México')).toBeTruthy();
    expect(screen.getByText('20 dinosaurios · 40 registros fósiles')).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Ver sus dinosaurios' }));
    expect(mockPush).toHaveBeenCalledWith({ pathname: '/(tabs)', params: { pais: 'MX' } });
  });

  it('un país sin dinosaurios lo dice y no ofrece abrir el catálogo', async () => {
    mockApi.paises.mockResolvedValue(PAISES);
    await render(envolver(<Mapa />));
    await screen.findByText('30 o más');
    await fireEvent.press(trazo('FR'));
    expect(screen.getByText('Francia')).toBeTruthy();
    expect(screen.getByText('Todavía no hay dinosaurios de este país en el catálogo.')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Ver sus dinosaurios' })).toBeNull();
  });

  it('mientras carga dibuja el mapa en gris, sin países que tocar', async () => {
    mockApi.paises.mockReturnValue(new Promise(() => {}));
    await render(envolver(<Mapa />));
    expect(screen.getByLabelText('Cargando los dinosaurios por país…')).toBeTruthy();
    await fireEvent.press(trazo('MX'));
    expect(screen.queryByTestId('detalle-pais')).toBeNull();
  });

  it('si la API falla muestra el error y «Reintentar» vuelve a pedir los países', async () => {
    mockApi.paises.mockRejectedValueOnce(new ErrorApi('servidor', 'Algo salió mal.', 500)).mockResolvedValue(PAISES);
    await render(envolver(<Mapa />));
    expect(await screen.findByText('No pudimos cargar los dinosaurios por país')).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Reintentar' }));
    expect(await screen.findByText('30 o más')).toBeTruthy();
    expect(mockApi.paises).toHaveBeenCalledTimes(2);
  });

  it('la vista Lista muestra solo los países con dinosaurios, de más a menos, y se ordena A–Z', async () => {
    mockApi.paises.mockResolvedValue(PAISES);
    await render(envolver(<Mapa />));
    await fireEvent.press(screen.getByRole('checkbox', { name: 'Lista' }));
    expect(await screen.findByText('2 países con dinosaurios')).toBeTruthy();
    const nombres = () => screen.getAllByRole('button', { name: /dinosaurios ·/ }).map((b) => b.props.accessibilityLabel);
    expect(nombres()).toEqual([
      'Mongolia, 90 dinosaurios · 300 registros fósiles',
      'México, 20 dinosaurios · 40 registros fósiles',
    ]);
    expect(screen.queryByText('Antártida')).toBeNull();
    await fireEvent.press(screen.getByRole('checkbox', { name: 'A–Z' }));
    expect(nombres()[0]).toMatch(/^México/);
    await fireEvent.press(screen.getByRole('button', { name: /^Mongolia/ }));
    expect(mockPush).toHaveBeenCalledWith({ pathname: '/(tabs)', params: { pais: 'MN' } });
  });

  it('la vista Lista muestra el error con «Reintentar»', async () => {
    mockApi.paises.mockRejectedValue(new ErrorApi('sin_conexion', 'No hay conexión a internet.'));
    await render(envolver(<Mapa />));
    await fireEvent.press(screen.getByRole('checkbox', { name: 'Lista' }));
    expect(await screen.findByText('Sin conexión')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Reintentar' })).toBeTruthy();
  });

  it('la vista Lista explica cuando no hay países con dinosaurios', async () => {
    mockApi.paises.mockResolvedValue([PAISES[2]]);
    await render(envolver(<Mapa />));
    await fireEvent.press(screen.getByRole('checkbox', { name: 'Lista' }));
    expect(await screen.findByText('Todavía no hay países con dinosaurios')).toBeTruthy();
  });
});
