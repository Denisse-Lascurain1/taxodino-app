import {
  act,
  fireEvent,
  render,
  renderHook,
  screen,
  waitFor,
} from '@testing-library/react-native';

import { AccessibilityInfo } from 'react-native';

import { DespertandoServidor, UrlApiDesarrollo } from '@/components/DespertandoServidor';
import { useServidor, type Servidor } from '@/hooks/useServidor';
import { API_URL } from '@/lib/api/cliente';
import { ErrorApi } from '@/lib/api/errores';

import { envolver } from './utilidades';

jest.mock('@react-native-community/netinfo', () => ({
  addEventListener: jest.fn(() => jest.fn()),
  fetch: jest.fn(async () => ({ isConnected: true })),
}));

const base: Servidor = {
  estado: 'despertando',
  intento: 3,
  totalIntentos: 11,
  proximoEnSeg: 6,
  reintentar: jest.fn(),
};

describe('useServidor', () => {
  beforeEach(() => jest.useFakeTimers());
  afterEach(() => jest.useRealTimers());

  it('queda listo si la API responde a la primera', async () => {
    const { result } = await renderHook(() => useServidor(async () => ({ estado: 'ok' })));
    await waitFor(() => expect(result.current.estado).toBe('listo'));
  });

  it('pasa a «despertando» y reintenta solo hasta que responde', async () => {
    let llamadas = 0;
    const comprobar = async () => {
      llamadas += 1;
      if (llamadas < 3) throw new ErrorApi('despertando', 'dormido');
      return { estado: 'ok' };
    };
    const { result } = await renderHook(() => useServidor(comprobar));
    await waitFor(() => expect(result.current.estado).toBe('despertando'));
    expect(result.current.intento).toBe(1);
    await act(async () => {
      await jest.advanceTimersByTimeAsync(2000 + 4000);
    });
    await waitFor(() => expect(result.current.estado).toBe('listo'));
    expect(llamadas).toBe(3);
  });

  it('sin red muestra «sin conexión» y no sigue reintentando', async () => {
    const comprobar = jest.fn(async () => {
      throw new ErrorApi('sin_conexion', 'sin red');
    });
    const { result } = await renderHook(() => useServidor(comprobar));
    await waitFor(() => expect(result.current.estado).toBe('sin_conexion'));
    await act(async () => {
      await jest.advanceTimersByTimeAsync(30_000);
    });
    expect(comprobar).toHaveBeenCalledTimes(1);
  });

  it('se rinde tras ~90 s y permite reintentar', async () => {
    const comprobar = jest.fn(async () => {
      throw new ErrorApi('despertando', 'dormido');
    });
    const { result } = await renderHook(() => useServidor(comprobar));
    await act(async () => {
      await jest.advanceTimersByTimeAsync(95_000);
    });
    await waitFor(() => expect(result.current.estado).toBe('fallo'));
    await act(async () => result.current.reintentar());
    expect(['comprobando', 'despertando']).toContain(result.current.estado);
  });
});

describe('DespertandoServidor', () => {
  // Con «reducir movimiento» activo las huellas no se animan (y la prueba no espera un bucle).
  beforeEach(() => {
    jest.spyOn(AccessibilityInfo, 'isReduceMotionEnabled').mockResolvedValue(true);
  });

  it('explica la espera y muestra el intento', async () => {
    await render(envolver(<DespertandoServidor servidor={base} />));
    expect(screen.getByText('Despertando el servidor…')).toBeTruthy();
    expect(screen.getByText('Intento 3 de 11 · próximo en 6 s')).toBeTruthy();
    expect(screen.getByLabelText('Despertando el servidor. Intento 3 de 11.')).toBeTruthy();
  });

  it('sin conexión ofrece «Reintentar»', async () => {
    const reintentar = jest.fn();
    await render(envolver(<DespertandoServidor servidor={{ ...base, estado: 'sin_conexion', reintentar }} />));
    expect(screen.getByText('Sin conexión')).toBeTruthy();
    await fireEvent.press(screen.getByRole('button', { name: 'Reintentar' }));
    expect(reintentar).toHaveBeenCalledTimes(1);
  });

  it('si se agotan los intentos lo dice y ofrece «Reintentar»', async () => {
    await render(envolver(<DespertandoServidor servidor={{ ...base, estado: 'fallo' }} />));
    expect(screen.getByText('El servidor no responde')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Reintentar' })).toBeTruthy();
  });

  it('en desarrollo muestra la URL de la API que usa la app', async () => {
    await render(envolver(<DespertandoServidor servidor={base} />));
    expect(screen.getByText(`API (desarrollo): ${API_URL}`)).toBeTruthy();
    await render(envolver(<DespertandoServidor servidor={{ ...base, estado: 'fallo' }} />));
    expect(screen.getByText(`API (desarrollo): ${API_URL}`)).toBeTruthy();
  });

  it('fuera de desarrollo no muestra la URL', async () => {
    await render(envolver(<UrlApiDesarrollo visible={false} />));
    expect(screen.queryByText(/API \(desarrollo\)/)).toBeNull();
  });
});
