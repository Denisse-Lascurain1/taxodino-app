// Cambiar la contraseña (grupo 4). La API pide la actual, cierra las demás sesiones y entrega tokens
// nuevos para este teléfono (se guardan en expo-secure-store a través del contexto de sesión).
import { useMutation } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useRef, useState } from 'react';
import { StyleSheet, View, type TextInputInstance } from 'react-native';

import { AvisoEnvio } from '@/components/AvisoEnvio';
import { Boton } from '@/components/Boton';
import { CampoTexto } from '@/components/CampoTexto';
import { Encabezado } from '@/components/Encabezado';
import { Huella } from '@/components/Huella';
import { Pantalla } from '@/components/Pantalla';
import { Texto } from '@/components/Texto';
import { useSesion } from '@/contexto/Sesion';
import { ErrorApi } from '@/lib/api/errores';
import { espacio } from '@/lib/tema';
import { requerido, sinErrores, validarConfirmacion, validarPassword } from '@/lib/validacion';

// Vuelve a Perfil aunque se haya llegado por un enlace (sin historial).
const volverAlPerfil = () => (router.canGoBack() ? router.back() : router.replace('/perfil'));

type Campo = 'actual' | 'nueva' | 'confirmacion';
type Errores = Partial<Record<Campo, string>>;

export default function CambiarContrasena() {
  const { estado, usuario, cambiarContrasena } = useSesion();
  const [datos, setDatos] = useState<Record<Campo, string>>({ actual: '', nueva: '', confirmacion: '' });
  const [errores, setErrores] = useState<Errores>({});
  const refNueva = useRef<TextInputInstance>(null);
  const refConfirmacion = useRef<TextInputInstance>(null);

  const envio = useMutation({ mutationFn: () => cambiarContrasena(datos.actual, datos.nueva) });
  const cambiar = (campo: Campo) => (valor: string) => setDatos((d) => ({ ...d, [campo]: valor }));

  const enviar = () => {
    const nuevos: Errores = {
      actual: requerido(datos.actual, 'Escribe tu contraseña actual.'),
      nueva:
        validarPassword(datos.nueva) ??
        (datos.nueva && datos.nueva === datos.actual ? 'La nueva contraseña debe ser distinta de la actual.' : undefined),
      confirmacion: validarConfirmacion(datos.nueva, datos.confirmacion),
    };
    setErrores(nuevos);
    if (sinErrores(nuevos)) envio.mutate();
  };

  if (envio.isSuccess) {
    return (
      <Pantalla desplazable centrado testID="contrasena-cambiada">
        <Huella tamano={56} etiqueta="Contraseña cambiada" />
        <Texto variante="titulo2">Contraseña cambiada</Texto>
        <Texto>
          Por seguridad cerramos tu sesión en los demás dispositivos. En este teléfono sigues dentro.
        </Texto>
        <Boton titulo="Volver al perfil" onPress={() => volverAlPerfil()} />
      </Pantalla>
    );
  }

  if (estado !== 'usuario') {
    return (
      <Pantalla desplazable testID="pantalla-contrasena">
        <Encabezado titulo="Cambiar contraseña" volverA="/perfil" />
        <Texto>Inicia sesión para cambiar tu contraseña.</Texto>
        <Boton titulo="Iniciar sesión" onPress={() => router.replace('/(auth)/login')} />
      </Pantalla>
    );
  }

  const errorApi = envio.error instanceof ErrorApi ? envio.error : null;
  // 403: la contraseña actual no es correcta; se muestra debajo de ese campo.
  const errorActual = errores.actual ?? (errorApi?.tipo === 'prohibido' ? errorApi.message : undefined);
  const errorGeneral = errorApi?.tipo === 'prohibido' ? null : envio.error;

  return (
    <Pantalla desplazable testID="pantalla-contrasena">
      <Encabezado titulo="Cambiar contraseña" volverA="/perfil" />
      <Texto color="textoSecundario">
        Al cambiarla se cerrará tu sesión en los demás dispositivos.
      </Texto>
      <View style={estilos.formulario}>
        <CampoTexto
          etiqueta="Contraseña actual"
          contrasena
          value={datos.actual}
          onChangeText={cambiar('actual')}
          error={errorActual}
          autoCapitalize="none"
          autoComplete="current-password"
          textContentType="password"
          returnKeyType="next"
          onSubmitEditing={() => refNueva.current?.focus()}
        />
        {/* Si no recuerda la actual: recuperación con código por correo (con su correo ya escrito). */}
        <Boton
          titulo="¿Olvidaste tu contraseña?"
          variante="texto"
          accessibilityHint="Te enviamos un código a tu correo para crear una contraseña nueva"
          style={estilos.enlace}
          onPress={() =>
            router.push({ pathname: '/(auth)/recuperar', params: usuario ? { email: usuario.email } : {} })
          }
        />
        <CampoTexto
          ref={refNueva}
          etiqueta="Contraseña nueva"
          ayuda="De 8 a 64 caracteres."
          contrasena
          value={datos.nueva}
          onChangeText={cambiar('nueva')}
          error={errores.nueva ?? errorApi?.errorDe('nueva')}
          autoCapitalize="none"
          autoComplete="new-password"
          textContentType="newPassword"
          returnKeyType="next"
          onSubmitEditing={() => refConfirmacion.current?.focus()}
        />
        <CampoTexto
          ref={refConfirmacion}
          etiqueta="Repite la contraseña nueva"
          contrasena
          value={datos.confirmacion}
          onChangeText={cambiar('confirmacion')}
          error={errores.confirmacion}
          autoCapitalize="none"
          autoComplete="new-password"
          textContentType="newPassword"
          returnKeyType="go"
          onSubmitEditing={enviar}
        />
        <AvisoEnvio error={errorGeneral} alReintentar={enviar} />
        <Boton titulo="Cambiar contraseña" cargando={envio.isPending} onPress={enviar} />
      </View>
    </Pantalla>
  );
}

const estilos = StyleSheet.create({ formulario: { gap: espacio.l }, enlace: { alignSelf: 'flex-start' } });
