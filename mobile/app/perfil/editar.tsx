// Editar nombre y nombre de usuario (grupo 4). Solo se envía lo que cambió; si el usuario ya existe,
// el error aparece debajo de ese campo.
import { useMutation } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useRef, useState } from 'react';
import { StyleSheet, View, type TextInputInstance } from 'react-native';

import { AvisoEnvio } from '@/components/AvisoEnvio';
import { Boton } from '@/components/Boton';
import { CampoTexto } from '@/components/CampoTexto';
import { Encabezado } from '@/components/Encabezado';
import { EstadoCarga } from '@/components/Estados';
import { Pantalla } from '@/components/Pantalla';
import { Texto } from '@/components/Texto';
import { useSesion } from '@/contexto/Sesion';
import { ErrorApi } from '@/lib/api/errores';
import { api } from '@/lib/api/rutas';
import type { Usuario } from '@/lib/api/tipos';
import { espacio } from '@/lib/tema';
import { sinErrores, validarNombre, validarUsername } from '@/lib/validacion';

// Vuelve a Perfil aunque se haya llegado por un enlace (sin historial).
const volverAlPerfil = () => (router.canGoBack() ? router.back() : router.replace('/perfil'));

type Campo = 'nombre' | 'username';
type Errores = Partial<Record<Campo, string>>;

function Formulario({ usuario }: { usuario: Usuario }) {
  const { actualizarUsuario } = useSesion();
  const [datos, setDatos] = useState<Record<Campo, string>>({
    nombre: usuario.nombre,
    username: usuario.username,
  });
  const [errores, setErrores] = useState<Errores>({});
  const [sinCambios, setSinCambios] = useState(false);
  const refUsername = useRef<TextInputInstance>(null);

  const envio = useMutation({
    mutationFn: (cambios: { nombre?: string; username?: string }) => api.editarPerfil(cambios),
    onSuccess: (nuevo) => {
      actualizarUsuario(nuevo);
      volverAlPerfil();
    },
  });

  const cambiar = (campo: Campo) => (valor: string) => {
    setSinCambios(false);
    setDatos((d) => ({ ...d, [campo]: valor }));
  };

  const guardar = () => {
    const nombre = datos.nombre.trim();
    const username = datos.username.trim().toLowerCase();
    const nuevos: Errores = { nombre: validarNombre(nombre), username: validarUsername(username) };
    setErrores(nuevos);
    if (!sinErrores(nuevos)) return;
    const cambios = {
      ...(nombre !== usuario.nombre ? { nombre } : {}),
      ...(username !== usuario.username ? { username } : {}),
    };
    if (!Object.keys(cambios).length) {
      setSinCambios(true);
      return;
    }
    envio.mutate(cambios);
  };

  const errorApi = envio.error instanceof ErrorApi ? envio.error : null;
  // 409: el nombre de usuario ya está en uso; se muestra debajo de ese campo.
  const errorUsername =
    errores.username ?? errorApi?.errorDe('username') ?? (errorApi?.tipo === 'conflicto' ? errorApi.message : undefined);
  const errorGeneral = errorApi?.tipo === 'conflicto' ? null : envio.error;

  return (
    <View style={estilos.formulario}>
      <CampoTexto
        etiqueta="Nombre"
        value={datos.nombre}
        onChangeText={cambiar('nombre')}
        error={errores.nombre ?? errorApi?.errorDe('nombre')}
        autoComplete="name"
        textContentType="name"
        returnKeyType="next"
        onSubmitEditing={() => refUsername.current?.focus()}
      />
      <CampoTexto
        ref={refUsername}
        etiqueta="Nombre de usuario"
        ayuda="De 3 a 20 caracteres: letras, números, '_' o '.', sin espacios. Con él también puedes iniciar sesión."
        value={datos.username}
        onChangeText={cambiar('username')}
        error={errorUsername}
        autoCapitalize="none"
        autoComplete="username"
        textContentType="username"
        returnKeyType="done"
        onSubmitEditing={guardar}
      />
      {sinCambios ? (
        <Texto color="textoSecundario" accessibilityLiveRegion="polite">
          No cambiaste nada.
        </Texto>
      ) : null}
      <AvisoEnvio error={errorGeneral} alReintentar={guardar} />
      <Boton titulo="Guardar cambios" cargando={envio.isPending} onPress={guardar} />
      <Boton titulo="Cancelar" variante="texto" onPress={() => volverAlPerfil()} />
    </View>
  );
}

export default function EditarPerfil() {
  const { estado, usuario } = useSesion();
  if (estado === 'cargando') return <EstadoCarga />;
  return (
    <Pantalla desplazable testID="pantalla-editar-perfil">
      <Encabezado titulo="Tus datos" volverA="/perfil" />
      {usuario ? (
        <Formulario usuario={usuario} />
      ) : (
        <View style={estilos.formulario}>
          <Texto>Inicia sesión para editar tus datos.</Texto>
          <Boton titulo="Iniciar sesión" onPress={() => router.replace('/(auth)/login')} />
        </View>
      )}
    </Pantalla>
  );
}

const estilos = StyleSheet.create({ formulario: { gap: espacio.l } });
