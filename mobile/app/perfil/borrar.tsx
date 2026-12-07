// Borrar la cuenta (grupo 5). Explica qué se borra (lo que borra DELETE /v1/perfil: la cuenta con sus
// gustos, favoritos, interacciones, recomendaciones y sesiones), pide la contraseña y confirma con un
// diálogo antes de enviar. Al terminar se borran también la dino encuesta y las búsquedas recientes del
// teléfono, y la app sigue como invitado.
import { useMutation } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useState } from 'react';
import { Alert, StyleSheet, View } from 'react-native';

import { AvisoEnvio } from '@/components/AvisoEnvio';
import { Boton } from '@/components/Boton';
import { CampoTexto } from '@/components/CampoTexto';
import { Encabezado } from '@/components/Encabezado';
import { Huella } from '@/components/Huella';
import { Pantalla } from '@/components/Pantalla';
import { Texto } from '@/components/Texto';
import { useSesion } from '@/contexto/Sesion';
import { ErrorApi } from '@/lib/api/errores';
import { colores, espacio, radio } from '@/lib/tema';
import { requerido } from '@/lib/validacion';

// Vuelve a Perfil aunque se haya llegado por un enlace (sin historial).
const volverAlPerfil = () => (router.canGoBack() ? router.back() : router.replace('/perfil'));

const SE_BORRA = [
  'Tu cuenta: nombre, nombre de usuario, correo y contraseña.',
  'Tu dino encuesta y tus favoritos.',
  'Tus «Me gusta», tus «No me interesa», las fichas que abriste y lo que buscaste.',
  'Tus recomendaciones y tus sesiones en todos tus teléfonos.',
];

export default function BorrarCuenta() {
  const { estado, usuario, borrarCuenta } = useSesion();
  const [password, setPassword] = useState('');
  const [errorCampo, setErrorCampo] = useState<string | undefined>();

  const envio = useMutation({ mutationFn: () => borrarCuenta(password) });

  const confirmar = () => {
    const error = requerido(password, 'Escribe tu contraseña.');
    setErrorCampo(error);
    if (error) return;
    Alert.alert(
      '¿Borrar tu cuenta para siempre?',
      'Se borrarán tu cuenta y todos tus datos. No se puede deshacer.',
      [
        { text: 'Cancelar', style: 'cancel' },
        { text: 'Borrar mi cuenta', style: 'destructive', onPress: () => envio.mutate() },
      ],
    );
  };

  // Va antes de revisar la sesión: al borrar la cuenta la app ya pasó a invitado.
  if (envio.isSuccess) {
    return (
      <Pantalla desplazable centrado testID="cuenta-borrada">
        <Huella tamano={56} etiqueta="Cuenta borrada" />
        <Texto variante="titulo2">Tu cuenta se borró</Texto>
        <Texto>
          Borramos tu cuenta y todos tus datos. Puedes seguir explorando Taxodino sin cuenta o crear una nueva
          cuando quieras.
        </Texto>
        <Boton titulo="Ir a Inicio" onPress={() => router.replace('/(tabs)')} />
      </Pantalla>
    );
  }

  if (estado !== 'usuario') {
    return (
      <Pantalla desplazable testID="pantalla-borrar-cuenta">
        <Encabezado titulo="Borrar cuenta" volverA="/perfil" />
        <Texto>Inicia sesión para borrar tu cuenta.</Texto>
        <Boton titulo="Iniciar sesión" onPress={() => router.replace('/(auth)/login')} />
      </Pantalla>
    );
  }

  const errorApi = envio.error instanceof ErrorApi ? envio.error : null;
  // 403: la contraseña no es correcta; se muestra debajo del campo.
  const errorPassword = errorCampo ?? (errorApi?.tipo === 'prohibido' ? errorApi.message : undefined);
  const errorGeneral = errorApi?.tipo === 'prohibido' ? null : envio.error;

  return (
    <Pantalla desplazable testID="pantalla-borrar-cuenta">
      <Encabezado titulo="Borrar cuenta" volverA="/perfil" />
      <View style={estilos.aviso} accessibilityRole="alert">
        <Texto variante="cuerpoNegrita" color="error">
          Esto no se puede deshacer
        </Texto>
        <Texto>Se borrarán para siempre:</Texto>
        {SE_BORRA.map((elemento) => (
          <View key={elemento} style={estilos.elemento}>
            <Texto importantForAccessibility="no" accessibilityElementsHidden>
              •
            </Texto>
            <Texto style={estilos.flex}>{elemento}</Texto>
          </View>
        ))}
        <Texto>
          También borraremos de este teléfono tu dino encuesta y tus búsquedas recientes.
        </Texto>
      </View>

      <View style={estilos.formulario}>
        <CampoTexto
          etiqueta="Contraseña"
          ayuda="Para confirmar que eres tú."
          contrasena
          value={password}
          onChangeText={(valor) => {
            setPassword(valor);
            setErrorCampo(undefined);
          }}
          error={errorPassword}
          autoCapitalize="none"
          autoComplete="current-password"
          textContentType="password"
          returnKeyType="go"
          onSubmitEditing={confirmar}
        />
        <Boton
          titulo="¿Olvidaste tu contraseña?"
          variante="texto"
          accessibilityHint="Te enviamos un código a tu correo para crear una contraseña nueva"
          style={estilos.enlace}
          onPress={() =>
            router.push({ pathname: '/(auth)/recuperar', params: usuario ? { email: usuario.email } : {} })
          }
        />
        <AvisoEnvio error={errorGeneral} alReintentar={() => envio.mutate()} />
        <Boton
          titulo="Borrar mi cuenta"
          variante="peligro"
          cargando={envio.isPending}
          accessibilityHint="Pide confirmación antes de borrar"
          onPress={confirmar}
        />
        <Boton titulo="Cancelar" variante="secundario" onPress={volverAlPerfil} />
      </View>
    </Pantalla>
  );
}

const estilos = StyleSheet.create({
  aviso: {
    gap: espacio.s,
    padding: espacio.l,
    borderRadius: radio.tarjeta,
    borderWidth: 1,
    borderColor: colores.error,
    backgroundColor: colores.errorFondo,
  },
  elemento: { flexDirection: 'row', gap: espacio.s },
  flex: { flex: 1 },
  formulario: { gap: espacio.l },
  enlace: { alignSelf: 'flex-start' },
});
