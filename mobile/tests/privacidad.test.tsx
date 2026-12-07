import { render, screen } from '@testing-library/react-native';

import Privacidad from '@/app/privacidad';
import { AvisoPrivacidad } from '@/components/AvisoPrivacidad';
import { SECCIONES_AVISO } from '@/lib/privacidad';

import { envolver } from './utilidades';

// Sin simular la sesión ni la API: el aviso se lee sin cuenta y sin conexión.
jest.mock('expo-router', () => ({ router: { canGoBack: () => true, back: jest.fn(), replace: jest.fn() } }));
jest.mock('expo-linking', () => ({ openURL: jest.fn(async () => true) }));

describe('Aviso de privacidad', () => {
  it('se muestra completo, con un encabezado por sección', async () => {
    await render(envolver(<Privacidad />));
    expect(screen.getByText('Aviso de privacidad integral de Taxodino')).toBeTruthy();
    for (const { titulo } of SECCIONES_AVISO) {
      expect(screen.getByRole('header', { name: titulo })).toBeTruthy();
    }
    expect(screen.getByText(/Instituto Tecnológico de Iztapalapa/)).toBeTruthy();
    expect(screen.getByText('No recabamos datos de pago, ubicación, fotos ni contactos.')).toBeTruthy();
  });

  it('dice que las búsquedas recientes y la dino encuesta del invitado se quedan en el teléfono', async () => {
    await render(envolver(<Privacidad />));
    expect(screen.getByText(/tus respuestas de la dino encuesta se guardan solo en tu teléfono/)).toBeTruthy();
    expect(screen.getByText(/Tus búsquedas recientes \(hasta 8\) se guardan solo en tu teléfono y nunca se envían/)).toBeTruthy();
    expect(screen.getByText(/Buscar → «Borrar historial»/)).toBeTruthy();
  });

  it('mientras no haya correo del equipo muestra «Correo por confirmar», sin enlace', async () => {
    await render(envolver(<AvisoPrivacidad correo={null} />));
    expect(screen.getByText('Correo por confirmar')).toBeTruthy();
    expect(screen.queryByRole('link')).toBeNull();
    expect(screen.queryByText(/@/)).toBeNull();
  });

  it('cuando se confirme el correo, lo muestra con un enlace para escribir', async () => {
    // Dominio reservado para ejemplos: no es el correo del equipo.
    await render(envolver(<AvisoPrivacidad correo="equipo@ejemplo.org" />));
    expect(screen.getByText('equipo@ejemplo.org')).toBeTruthy();
    expect(screen.getByRole('link', { name: 'Escribir a equipo@ejemplo.org' })).toBeTruthy();
    expect(screen.queryByText('Correo por confirmar')).toBeNull();
  });

  it('muestra la fecha de la última actualización', async () => {
    await render(envolver(<Privacidad />));
    expect(screen.getByText('Última actualización: 6 de diciembre de 2026.')).toBeTruthy();
  });
});
