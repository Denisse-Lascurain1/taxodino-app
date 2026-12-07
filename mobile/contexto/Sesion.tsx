// Sesión de la app: invitado o con cuenta.
//
// - Al abrir, intenta renovar la sesión con el token guardado; si no hay, la persona es invitada.
// - Al iniciar sesión o registrarse, sincroniza el cuestionario guardado en el teléfono:
//   si la cuenta no tiene gustos, se envían los locales; si ya tiene, se conservan los de la cuenta
//   y `conflictoGustos` avisa a la interfaz para preguntar si se reemplazan.
import { useQueryClient } from '@tanstack/react-query';
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

import {
  cuandoSePierdaLaSesion,
  iniciarSesionConTokens,
  olvidarSesion,
  renovarSesion,
} from '@/lib/api/cliente';
import { api } from '@/lib/api/rutas';
import type { Gustos, Usuario } from '@/lib/api/tipos';
import {
  borrarBusquedasRecientes,
  borrarGustosLocales,
  hayGustos,
  leerGustosLocales,
} from '@/lib/almacenLocal';
import { leerRefresh } from '@/lib/sesion';

type Estado = 'cargando' | 'invitado' | 'usuario';

interface ValorSesion {
  estado: Estado;
  usuario: Usuario | null;
  /** Gustos locales que no se enviaron porque la cuenta ya tenía otros. */
  conflictoGustos: Gustos | null;
  /** Aviso cuando la sesión se perdió sola (token vencido o revocado). */
  sesionPerdida: boolean;
  iniciarSesion: (identificador: string, password: string) => Promise<void>;
  registrar: (datos: { nombre: string; username: string; email: string; password: string }) => Promise<void>;
  cerrarSesion: (todas?: boolean) => Promise<void>;
  resolverConflictoGustos: (reemplazar: boolean) => Promise<void>;
  recargarUsuario: () => Promise<void>;
  /** Tras editar el perfil: la API devuelve el usuario actualizado. */
  actualizarUsuario: (usuario: Usuario) => void;
  /** Cambia la contraseña: la API cierra las demás sesiones y da tokens nuevos para este teléfono. */
  cambiarContrasena: (actual: string, nueva: string) => Promise<void>;
  /** Borra la cuenta en la API (pide la contraseña), borra del teléfono la dino encuesta y las
   * búsquedas recientes, y sigue como invitado. */
  borrarCuenta: (password: string) => Promise<void>;
  /** La API ya revocó todas las sesiones (p. ej. al restablecer la contraseña con el código): olvida
   * la de este teléfono sin llamar a la API ni mostrar el aviso de «sesión perdida». */
  olvidarSesionLocal: () => Promise<void>;
  descartarAvisoSesion: () => void;
}

const ContextoSesion = createContext<ValorSesion | null>(null);

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [estado, setEstado] = useState<Estado>('cargando');
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [conflictoGustos, setConflicto] = useState<Gustos | null>(null);
  const [sesionPerdida, setSesionPerdida] = useState(false);
  const cliente = useQueryClient();

  const pasarAInvitado = useCallback(async () => {
    await olvidarSesion();
    setUsuario(null);
    setEstado('invitado');
    cliente.removeQueries({ queryKey: ['privado'] });
  }, [cliente]);

  const sincronizarGustos = useCallback(async () => {
    const locales = await leerGustosLocales();
    if (!hayGustos(locales) || !locales) return;
    try {
      const enCuenta = await api.gustos();
      if (!hayGustos(enCuenta)) {
        await api.guardarGustos(locales);
        await borrarGustosLocales();
      } else {
        setConflicto(locales);
      }
    } catch {
      // Se reintenta la próxima vez que se abra la app (los gustos siguen en el teléfono).
    }
  }, []);

  const entrar = useCallback(async () => {
    const perfil = await api.perfil();
    setUsuario(perfil);
    setEstado('usuario');
    setSesionPerdida(false);
    await sincronizarGustos();
    await cliente.invalidateQueries();
  }, [cliente, sincronizarGustos]);

  // Al abrir la app: ¿hay una sesión guardada?
  useEffect(() => {
    cuandoSePierdaLaSesion(() => {
      setSesionPerdida(true);
      void pasarAInvitado();
    });
    void (async () => {
      const hayRefresh = await leerRefresh();
      if (hayRefresh && (await renovarSesion())) {
        try {
          await entrar();
          return;
        } catch {
          // sigue como invitado
        }
      }
      setEstado('invitado');
    })();
    return () => cuandoSePierdaLaSesion(null);
  }, [entrar, pasarAInvitado]);

  const valor = useMemo<ValorSesion>(
    () => ({
      estado,
      usuario,
      conflictoGustos,
      sesionPerdida,
      iniciarSesion: async (identificador, password) => {
        await iniciarSesionConTokens(await api.login(identificador, password));
        await entrar();
      },
      registrar: async (datos) => {
        await api.registro(datos);
        await iniciarSesionConTokens(await api.login(datos.username, datos.password));
        await entrar();
      },
      cerrarSesion: async (todas = false) => {
        const refresh = await leerRefresh();
        if (refresh) await api.cerrarSesion(refresh, todas).catch(() => undefined);
        await pasarAInvitado();
      },
      resolverConflictoGustos: async (reemplazar) => {
        if (reemplazar && conflictoGustos) await api.guardarGustos(conflictoGustos);
        await borrarGustosLocales();
        setConflicto(null);
        await cliente.invalidateQueries({ queryKey: ['privado', 'gustos'] });
      },
      recargarUsuario: async () => setUsuario(await api.perfil()),
      actualizarUsuario: (nuevo) => setUsuario(nuevo),
      cambiarContrasena: async (actual, nueva) => {
        await iniciarSesionConTokens(await api.cambiarContrasena(actual, nueva));
      },
      borrarCuenta: async (password) => {
        await api.borrarCuenta(password);
        await Promise.all([borrarGustosLocales(), borrarBusquedasRecientes()]);
        await cliente.invalidateQueries({ queryKey: ['local'] });
        await pasarAInvitado();
      },
      olvidarSesionLocal: pasarAInvitado,
      descartarAvisoSesion: () => setSesionPerdida(false),
    }),
    [estado, usuario, conflictoGustos, sesionPerdida, entrar, pasarAInvitado, cliente],
  );

  return <ContextoSesion.Provider value={valor}>{children}</ContextoSesion.Provider>;
}

export function useSesion(): ValorSesion {
  const valor = useContext(ContextoSesion);
  if (!valor) throw new Error('useSesion debe usarse dentro de <ProveedorSesion>');
  return valor;
}
