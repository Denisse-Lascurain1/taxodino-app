import { render, screen } from '@testing-library/react-native';

import Bienvenida from '@/app/index';

describe('Pantalla de bienvenida', () => {
  it('muestra el nombre de la app como encabezado', async () => {
    await render(<Bienvenida />);
    expect(screen.getByRole('header')).toHaveTextContent('Taxodino');
  });

  it('tiene etiqueta de accesibilidad', async () => {
    await render(<Bienvenida />);
    expect(screen.getByLabelText('Pantalla de bienvenida')).toBeTruthy();
  });
});
