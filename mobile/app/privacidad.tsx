// Aviso de privacidad (grupo 5): se lee sin cuenta y sin conexión; el texto está en lib/privacidad.ts.
// Se abre desde Bienvenida, Crear cuenta y Perfil («Acerca de Taxodino»).
import { AvisoPrivacidad } from '@/components/AvisoPrivacidad';
import { Encabezado } from '@/components/Encabezado';
import { Pantalla } from '@/components/Pantalla';
import { CORREO_EQUIPO } from '@/lib/privacidad';

export default function Privacidad() {
  return (
    <Pantalla desplazable testID="pantalla-privacidad">
      <Encabezado titulo="Aviso de privacidad" volverA="/perfil" />
      <AvisoPrivacidad correo={CORREO_EQUIPO} />
    </Pantalla>
  );
}
