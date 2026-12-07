import { fireEvent, render, screen } from '@testing-library/react-native';

import Inicio from '@/app/(tabs)/index';
import { ErrorApi } from '@/lib/api/errores';

import { DIETAS, GRUPOS, PAISES, PERIODOS, resumen } from './datos';
import { envolver } from './utilidades';

let mockEstado = 'invitado';
const mockApi = {
  grupos: jest.fn(async () => GRUPOS),
  dietas: jest.fn(async () => DIETAS),
  periodos: jest.fn(async () => PERIODOS),
  paises: jest.fn(async () => PAISES),
  gustos: jest.fn(),
  segunMisGustos: jest.fn(),
  segunGustosInvitado: jest.fn(),
  dinosaurios: jest.fn(),
};

let mockParametros: Record<string, string> = {};
const mockPush = jest.fn();
jest.mock('expo-router', () => ({
  router: { push: (r: unknown) => mockPush(r) },
  useLocalSearchParams: () => mockParametros,
}));
jest.mock('@/contexto/Sesion', () => ({
  useSesion: () => ({
    estado: mockEstado,
    usuario: mockEstado === 'usuario' ? { nombre: 'Ana' } : null,
  }),
}));
jest.mock('@/lib/api/rutas', () => ({
  get api() {
    return mockApi;
  },
}));
jest.mock('@/lib/almacenLocal', () => ({
  GUSTOS_VACIOS: { dieta: [], periodo: [], grupo: [], region: [] },
  leerGustosLocales: jest.fn(async () => null),
}));

const pagina = (elementos: ReturnType<typeof resumen>[], total = elementos.length) => ({
  elementos,
  total,
  pagina: 1,
  por_pagina: 20,
});

beforeEach(() => {
  jest.clearAllMocks();
  mockEstado = 'invitado';
  mockParametros = {};
  mockApi.dinosaurios.mockResolvedValue(pagina([resumen(1, 'Abelisaurus'), resumen(2, 'Allosaurus')], 1349));
});

describe('Inicio', () => {
  it('sin cuestionario: tarjeta destacada de la dino encuesta y luego «Para empezar»', async () => {
    mockApi.segunGustosInvitado.mockResolvedValue({
      basado_en: 'fichas_completas',
      elementos: [{ ...resumen(7, 'Tyrannosaurus', { ficha_completa: true }), puntuacion: 0, explicacion: 'x' }],
    });
    await render(envolver(<Inicio />));
    expect(await screen.findByText('Para empezar')).toBeTruthy();
    // Lo primero que hay que hacer: la tarjeta, con su botón grande (ya no el enlace «Responder»).
    expect(screen.getByTestId('tarjeta-dino-encuesta')).toBeTruthy();
    expect(screen.getByRole('header', { name: '¿Qué dinos te gustan?' })).toBeTruthy();
    expect(screen.getByText('Paso 1 · 4 preguntas rápidas')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Responder' })).toBeNull();
    expect(screen.getByText('Mientras tanto, estos tienen la ficha completa.')).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: '¡Responde la dino encuesta!' }));
    expect(mockPush).toHaveBeenCalledWith({ pathname: '/cuestionario', params: { desde: 'inicio' } });
    expect(await screen.findByLabelText(/Tyrannosaurus.*ficha completa/)).toBeTruthy();
    expect(mockApi.segunGustosInvitado).toHaveBeenCalledWith({ dieta: [], periodo: [], grupo: [], region: [] }, 10);
  });

  it('con cuenta: «Según tus gustos» con la explicación de cada uno', async () => {
    mockEstado = 'usuario';
    mockApi.segunMisGustos.mockResolvedValue({
      basado_en: 'gustos',
      elementos: [
        { ...resumen(3, 'Velociraptor'), puntuacion: 1, explicacion: 'Porque te gustan los terópodos del Cretácico Superior.' },
      ],
    });
    await render(envolver(<Inicio />));
    expect(await screen.findByText('Hola, Ana')).toBeTruthy();
    expect(await screen.findByText('Según tus gustos')).toBeTruthy();
    // Con cuestionario no hay tarjeta: solo «Editar».
    expect(screen.queryByTestId('tarjeta-dino-encuesta')).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: 'Editar' }));
    expect(mockPush).toHaveBeenCalledWith({ pathname: '/cuestionario', params: { desde: 'inicio' } });
    // La explicación forma parte de la etiqueta accesible de la tarjeta.
    expect(await screen.findByLabelText(/Velociraptor.*Porque te gustan los terópodos del Cretácico Superior\./)).toBeTruthy();
  });

  it('muestra el catálogo completo con su total', async () => {
    mockApi.segunGustosInvitado.mockResolvedValue({ basado_en: 'gustos', elementos: [] });
    await render(envolver(<Inicio />));
    expect(await screen.findByText('1,349 dinosaurios')).toBeTruthy();
    expect(screen.getByLabelText(/^Abelisaurus/)).toBeTruthy();
  });

  it('filtrar por grupo vuelve a pedir el catálogo con el filtro', async () => {
    mockApi.segunGustosInvitado.mockResolvedValue({ basado_en: 'gustos', elementos: [] });
    await render(envolver(<Inicio />));
    await screen.findByText('1,349 dinosaurios');
    await fireEvent.press(screen.getByRole('button', { name: 'Filtros' }));
    await fireEvent.press(await screen.findByRole('checkbox', { name: 'Ceratopsio' }));
    expect(mockApi.dinosaurios).toHaveBeenLastCalledWith(1, { grupo: 'ceratopsio' }, 20);
  });

  it('si las recomendaciones fallan, el catálogo sigue y hay «Reintentar»', async () => {
    mockApi.segunGustosInvitado.mockRejectedValue(new ErrorApi('servidor', 'x', 500));
    await render(envolver(<Inicio />));
    expect(await screen.findByText('No pudimos cargar tus recomendaciones.')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Reintentar' })).toBeTruthy();
    expect(await screen.findByText('1,349 dinosaurios')).toBeTruthy();
  });

  it('sin conexión, el catálogo muestra el error con «Reintentar»', async () => {
    mockApi.segunGustosInvitado.mockResolvedValue({ basado_en: 'gustos', elementos: [] });
    mockApi.dinosaurios.mockRejectedValue(new ErrorApi('sin_conexion', 'No hay conexión a internet.'));
    await render(envolver(<Inicio />));
    expect(await screen.findByText('Sin conexión')).toBeTruthy();
    expect(screen.getByText('No hay conexión a internet.')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Reintentar' })).toBeTruthy();
  });

  it('sin resultados con filtros ofrece quitarlos', async () => {
    mockApi.segunGustosInvitado.mockResolvedValue({ basado_en: 'gustos', elementos: [] });
    mockApi.dinosaurios.mockResolvedValue(pagina([], 0));
    await render(envolver(<Inicio />));
    expect(await screen.findByText('Ningún dinosaurio coincide')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Quitar filtros' })).toBeTruthy();
  });

  it('al llegar con un país (desde la ficha o el mapa) filtra por ese país y muestra su nombre, también si Inicio ya estaba abierto', async () => {
    mockApi.segunGustosInvitado.mockResolvedValue({ basado_en: 'gustos', elementos: [] });
    const vista = await render(envolver(<Inicio />));
    await screen.findByText('1,349 dinosaurios');
    mockParametros = { pais: 'MX' };
    await vista.rerender(envolver(<Inicio />));
    expect(await screen.findByRole('checkbox', { name: 'País: México ✕' })).toBeTruthy();
    expect(mockApi.dinosaurios).toHaveBeenLastCalledWith(1, { pais: 'MX' }, 20);
  });
});
