import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import EditarPerfil from '@/app/perfil/editar';
import { ErrorApi } from '@/lib/api/errores';

import { envolver } from './utilidades';

const USUARIO = {
  id: 1,
  nombre: 'Ana',
  username: 'ana',
  email: 'ana@ejemplo.com',
  email_verificado: true,
  rol: 'usuario',
  created_at: '2026-11-25T00:00:00Z',
};

const mockActualizar = jest.fn();
const mockBack = jest.fn();
const mockApi = { editarPerfil: jest.fn() };

jest.mock('expo-router', () => ({
  router: { back: () => mockBack(), canGoBack: () => true, replace: jest.fn() },
}));
jest.mock('@/contexto/Sesion', () => ({
  useSesion: () => ({ estado: 'usuario', usuario: USUARIO, actualizarUsuario: mockActualizar }),
}));
jest.mock('@/lib/api/rutas', () => ({
  get api() {
    return mockApi;
  },
}));

const guardar = () => fireEvent.press(screen.getByRole('button', { name: 'Guardar cambios' }));

beforeEach(() => jest.clearAllMocks());

describe('Editar nombre y usuario', () => {
  it('envía solo lo que cambió, actualiza la sesión y vuelve', async () => {
    mockApi.editarPerfil.mockResolvedValue({ ...USUARIO, username: 'ana.rex' });
    await render(envolver(<EditarPerfil />));
    await fireEvent.changeText(screen.getByLabelText('Nombre de usuario'), ' Ana.Rex ');
    await guardar();
    await waitFor(() => expect(mockApi.editarPerfil).toHaveBeenCalledWith({ username: 'ana.rex' }));
    expect(mockActualizar).toHaveBeenCalledWith(expect.objectContaining({ username: 'ana.rex' }));
    expect(mockBack).toHaveBeenCalled();
  });

  it('valida antes de enviar', async () => {
    await render(envolver(<EditarPerfil />));
    await fireEvent.changeText(screen.getByLabelText('Nombre'), '  ');
    await fireEvent.changeText(screen.getByLabelText('Nombre de usuario'), 'a b');
    await guardar();
    expect(screen.getByText('Escribe tu nombre.')).toBeTruthy();
    expect(screen.getByText(/de 3 a 20 caracteres/)).toBeTruthy();
    expect(mockApi.editarPerfil).not.toHaveBeenCalled();
  });

  it('si no cambió nada, lo dice y no llama a la API', async () => {
    await render(envolver(<EditarPerfil />));
    await guardar();
    expect(screen.getByText('No cambiaste nada.')).toBeTruthy();
    expect(mockApi.editarPerfil).not.toHaveBeenCalled();
  });

  it('si el usuario ya existe, lo muestra debajo de ese campo', async () => {
    mockApi.editarPerfil.mockRejectedValue(
      new ErrorApi('conflicto', 'Ese nombre de usuario no está disponible.', 409),
    );
    await render(envolver(<EditarPerfil />));
    await fireEvent.changeText(screen.getByLabelText('Nombre de usuario'), 'rex');
    await guardar();
    expect(await screen.findByText('Ese nombre de usuario no está disponible.')).toBeTruthy();
    expect(mockBack).not.toHaveBeenCalled();
  });
});
