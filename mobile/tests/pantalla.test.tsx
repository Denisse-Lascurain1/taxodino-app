import { render, screen } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { Text } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { Pantalla } from '@/components/Pantalla';

import { METRICAS } from './utilidades';

function conZonaSegura(hijo: ReactNode) {
  return <SafeAreaProvider initialMetrics={METRICAS}>{hijo}</SafeAreaProvider>;
}

const estiloPlano = (estilo: unknown): Record<string, unknown> =>
  Object.assign({}, ...[estilo].flat(Infinity).filter(Boolean));

describe('Pantalla: zona segura', () => {
  it('deja libre la barra de estado y la barra de gestos', async () => {
    await render(
      conZonaSegura(
        <Pantalla testID="p">
          <Text>Hola</Text>
        </Pantalla>,
      ),
    );
    const estilo = estiloPlano(screen.getByTestId('p').props.style);
    expect(estilo.paddingTop).toBe(47 + 16);
    expect(estilo.paddingBottom).toBe(34 + 16);
  });

  it('también al desplazarse (formularios)', async () => {
    await render(
      conZonaSegura(
        <Pantalla testID="p" desplazable>
          <Text>Hola</Text>
        </Pantalla>,
      ),
    );
    const estilo = estiloPlano(screen.getByTestId('p').props.contentContainerStyle);
    expect(estilo.paddingTop).toBe(47 + 16);
    expect(screen.getByTestId('p').props.keyboardShouldPersistTaps).toBe('handled');
  });
});
