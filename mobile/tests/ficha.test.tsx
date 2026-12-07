import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import PantallaFicha from '@/app/dinosaurio/[id]';
import { aplicarSenal } from '@/hooks/useSenales';
import { ErrorApi } from '@/lib/api/errores';
import { medidasVisibles } from '@/lib/presentacion';

import { TREX } from './datos';
import { envolver } from './utilidades';

let mockEstado = 'invitado';
const mockApi = {
  dinosaurio: jest.fn(),
  senal: jest.fn(async () => undefined),
  interaccion: jest.fn(async () => undefined),
};

jest.mock('expo-router', () => ({
  router: { push: jest.fn(), back: jest.fn(), canGoBack: () => true, replace: jest.fn() },
  useLocalSearchParams: () => ({ id: '7' }),
}));
jest.mock('expo-linking', () => ({ openURL: jest.fn(async () => true) }));
jest.mock('@/contexto/Sesion', () => ({ useSesion: () => ({ estado: mockEstado }) }));
jest.mock('@/lib/api/rutas', () => ({
  get api() {
    return mockApi;
  },
}));

const SIN_SENALES = { favorito: false, me_gusta: false, no_me_interesa: false };

beforeEach(() => {
  jest.clearAllMocks();
  mockEstado = 'invitado';
  mockApi.dinosaurio.mockResolvedValue(TREX);
});

describe('Ficha del dinosaurio', () => {
  it('muestra los datos con su origen y la atribución de la imagen', async () => {
    await render(envolver(<PantallaFicha />));
    expect(await screen.findByText('Tyrannosaurus')).toBeTruthy();
    expect(screen.getByLabelText('Dieta: Carnívoro (inferida por su grupo)')).toBeTruthy();
    expect(screen.getByLabelText('Periodo: Cretácico Superior')).toBeTruthy();
    expect(
      screen.getByText('Fósil · Imagen: ScottRobertAnselmo, CC BY-SA 3.0, vía Wikimedia Commons.'),
    ).toBeTruthy();
    // La ficha usa la miniatura grande, completa (contain) y con su tipo en la etiqueta accesible.
    const imagen = screen.getByLabelText('Fósil de Tyrannosaurus');
    expect(imagen.props.source).toEqual([expect.objectContaining({ uri: 'https://upload.wikimedia.org/t-1280.jpg' })]);
    expect(screen.getByText('Texto: Wikipedia en español, CC BY-SA 4.0.')).toBeTruthy();
    expect(screen.getByText('Fuente: Paleobiology Database (CC BY 4.0)')).toBeTruthy();
    expect(screen.getByText('Ficha completa')).toBeTruthy();
  });

  it('solo muestra las medidas que existen', async () => {
    await render(envolver(<PantallaFicha />));
    expect(await screen.findByLabelText('Longitud: 12 m')).toBeTruthy();
    expect(screen.getByLabelText('Peso: 8 t')).toBeTruthy();
    expect(screen.queryByText('Altura')).toBeNull();
  });

  it('sin dieta dice «Sin datos confiables» con la nota, en lugar de ocultar el campo', async () => {
    mockApi.dinosaurio.mockResolvedValue({
      ...TREX,
      dieta_texto: null,
      dieta_nota: 'Para los primeros sauropodomorfos se discute si eran herbívoros u omnívoros.',
    });
    await render(envolver(<PantallaFicha />));
    expect(await screen.findByLabelText('Dieta: Sin datos confiables')).toBeTruthy();
    expect(screen.getByText(/se discute si eran herbívoros u omnívoros/)).toBeTruthy();
  });

  it('sin imagen libre usa la silueta y lo explica', async () => {
    mockApi.dinosaurio.mockResolvedValue({ ...TREX, imagen: null, miniatura: null });
    await render(envolver(<PantallaFicha />));
    expect(await screen.findByLabelText('Silueta de Tyrannosaurus (sin imagen libre disponible)')).toBeTruthy();
    expect(screen.getByText(/Silueta original de Taxodino/)).toBeTruthy();
  });

  it('invitado: tocar «Me gusta» muestra el aviso para crear cuenta y no llama a la API', async () => {
    await render(envolver(<PantallaFicha />));
    await fireEvent.press(await screen.findByRole('togglebutton', { name: 'Me gusta' }));
    expect(screen.getByText('Guarda lo que te gusta')).toBeTruthy();
    expect(mockApi.senal).not.toHaveBeenCalled();
  });

  it('con cuenta: marca al instante y llama a la API', async () => {
    mockEstado = 'usuario';
    mockApi.dinosaurio.mockResolvedValue({ ...TREX, mi_estado: SIN_SENALES });
    await render(envolver(<PantallaFicha />));
    const boton = await screen.findByRole('togglebutton', { name: 'Favorito' });
    expect(boton.props.accessibilityState.checked).toBe(false);
    mockApi.dinosaurio.mockResolvedValue({ ...TREX, mi_estado: { ...SIN_SENALES, favorito: true } });
    await fireEvent.press(boton);
    await waitFor(() =>
      expect(screen.getByRole('togglebutton', { name: 'Favorito' }).props.accessibilityState.checked).toBe(true),
    );
    expect(mockApi.senal).toHaveBeenCalledWith('favorito', 7, true);
  });

  it('si la API falla, la señal vuelve a su estado anterior', async () => {
    mockEstado = 'usuario';
    mockApi.dinosaurio.mockResolvedValue({ ...TREX, mi_estado: SIN_SENALES });
    mockApi.senal.mockRejectedValueOnce(new ErrorApi('servidor', 'x', 500));
    await render(envolver(<PantallaFicha />));
    await fireEvent.press(await screen.findByRole('togglebutton', { name: 'Me gusta' }));
    expect(await screen.findByText('No se pudo guardar tu señal. Vuelve a intentarlo.')).toBeTruthy();
    expect(screen.getByRole('togglebutton', { name: 'Me gusta' }).props.accessibilityState.checked).toBe(false);
  });

  it('con cuenta, al salir registra la vista con su duración', async () => {
    mockEstado = 'usuario';
    mockApi.dinosaurio.mockResolvedValue({ ...TREX, mi_estado: SIN_SENALES });
    const { unmount } = await render(envolver(<PantallaFicha />));
    await screen.findByText('Tyrannosaurus');
    await unmount();
    expect(mockApi.interaccion).toHaveBeenCalledWith(7, 'vista', expect.any(Number));
  });

  it('si no carga, ofrece «Reintentar»', async () => {
    mockApi.dinosaurio.mockRejectedValue(new ErrorApi('no_encontrado', 'Dinosaurio no encontrado.', 404));
    await render(envolver(<PantallaFicha />));
    expect(await screen.findByText('Dinosaurio no encontrado.')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Reintentar' })).toBeTruthy();
  });
});

describe('Reglas de las señales (iguales a las del backend)', () => {
  it('«No me interesa» quita me gusta y favorito', () => {
    expect(aplicarSenal({ favorito: true, me_gusta: true, no_me_interesa: false }, 'no_me_interesa', true)).toEqual({
      favorito: false,
      me_gusta: false,
      no_me_interesa: true,
    });
  });

  it('me gusta o favorito quitan «no me interesa»', () => {
    expect(aplicarSenal({ ...SIN_SENALES, no_me_interesa: true }, 'me_gusta', true)).toEqual({
      ...SIN_SENALES,
      me_gusta: true,
    });
    expect(aplicarSenal({ ...SIN_SENALES, no_me_interesa: true }, 'favorito', true).no_me_interesa).toBe(false);
  });

  it('desmarcar solo cambia esa señal', () => {
    expect(aplicarSenal({ favorito: true, me_gusta: true, no_me_interesa: false }, 'me_gusta', false)).toEqual({
      favorito: true,
      me_gusta: false,
      no_me_interesa: false,
    });
  });
});

describe('Medidas visibles', () => {
  it('ninguna medida: lista vacía', () => {
    expect(medidasVisibles({ longitud_m: null, peso_kg: null, altura_m: null })).toEqual([]);
  });

  it('peso en kilos si es menor a una tonelada', () => {
    expect(medidasVisibles({ longitud_m: 0.5, peso_kg: 0.9, altura_m: null })).toEqual([
      { etiqueta: 'Longitud', valor: '0.5 m' },
      { etiqueta: 'Peso', valor: '1 kg' },
    ]);
  });
});
