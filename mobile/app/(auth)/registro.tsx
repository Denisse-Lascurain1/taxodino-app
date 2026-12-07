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
import { colores, espacio, radio } from '@/lib/tema';
import {
  sinErrores,
  validarConfirmacion,
  validarEmail,
  validarNombre,
  validarPassword,
  validarUsername,
} from '@/lib/validacion';

type Campo = 'nombre' | 'username' | 'email' | 'password' | 'confirmacion';
type Errores = Partial<Record<Campo, string>>;

const AVISO_SPAM =
  'Te enviaremos un correo para verificar tu cuenta. Si no lo ves en unos minutos, revisa la carpeta de spam o correo no deseado. Puedes usar la app aunque todavía no lo verifiques.';

export default function Registro() {
  const { registrar } = useSesion();
  const [datos, setDatos] = useState<Record<Campo, string>>({
    nombre: '',
    username: '',
    email: '',
    password: '',
    confirmacion: '',
  });
  const [errores, setErrores] = useState<Errores>({});
  const refUsername = useRef<TextInputInstance>(null);
  const refEmail = useRef<TextInputInstance>(null);
  const refPassword = useRef<TextInputInstance>(null);
  const refConfirmacion = useRef<TextInputInstance>(null);

  const envio = useMutation({
    mutationFn: () =>
      registrar({
        nombre: datos.nombre.trim(),
        username: datos.username.trim().toLowerCase(),
        email: datos.email.trim(),
        password: datos.password,
      }),
  });

  const cambiar = (campo: Campo) => (valor: string) => setDatos((d) => ({ ...d, [campo]: valor }));

  const enviar = () => {
    const nuevos: Errores = {
      nombre: validarNombre(datos.nombre),
      username: validarUsername(datos.username),
      email: validarEmail(datos.email),
      password: validarPassword(datos.password),
      confirmacion: validarConfirmacion(datos.password, datos.confirmacion),
    };
    setErrores(nuevos);
    if (sinErrores(nuevos)) envio.mutate();
  };

  if (envio.isSuccess) {
    return (
      <Pantalla desplazable centrado testID="registro-listo">
        <Huella tamano={56} etiqueta="Cuenta creada" />
        <Texto variante="titulo2">¡Bienvenida o bienvenido, {datos.nombre.trim()}!</Texto>
        <Texto>
          Tu cuenta está lista. Enviamos un enlace de verificación a{' '}
          <Texto variante="cuerpoNegrita">{datos.email.trim()}</Texto>.
        </Texto>
        <View style={estilos.aviso}>
          <Texto color="aviso">
            Si no lo ves en unos minutos, revisa la carpeta de spam o correo no deseado.
          </Texto>
        </View>
        <Boton titulo="Continuar" onPress={() => router.replace('/(tabs)')} />
      </Pantalla>
    );
  }

  const errorApi = envio.error instanceof ErrorApi ? envio.error : null;
  const error = (campo: Campo) => errores[campo] ?? errorApi?.errorDe(campo);

  return (
    <Pantalla desplazable testID="pantalla-registro">
      <Encabezado titulo="Crear cuenta" />
      <View style={estilos.aviso}>
        <Texto color="aviso">{AVISO_SPAM}</Texto>
      </View>

      <View style={estilos.formulario}>
        <CampoTexto
          etiqueta="Nombre"
          value={datos.nombre}
          onChangeText={cambiar('nombre')}
          error={error('nombre')}
          autoComplete="name"
          textContentType="name"
          returnKeyType="next"
          onSubmitEditing={() => refUsername.current?.focus()}
        />
        <CampoTexto
          ref={refUsername}
          etiqueta="Nombre de usuario"
          ayuda="De 3 a 20 caracteres: letras, números, '_' o '.', sin espacios."
          value={datos.username}
          onChangeText={cambiar('username')}
          error={error('username')}
          autoCapitalize="none"
          autoComplete="username-new"
          textContentType="username"
          returnKeyType="next"
          onSubmitEditing={() => refEmail.current?.focus()}
        />
        <CampoTexto
          ref={refEmail}
          etiqueta="Correo"
          value={datos.email}
          onChangeText={cambiar('email')}
          error={error('email')}
          autoCapitalize="none"
          keyboardType="email-address"
          autoComplete="email"
          textContentType="emailAddress"
          returnKeyType="next"
          onSubmitEditing={() => refPassword.current?.focus()}
        />
        <CampoTexto
          ref={refPassword}
          etiqueta="Contraseña"
          ayuda="De 8 a 64 caracteres."
          contrasena
          value={datos.password}
          onChangeText={cambiar('password')}
          error={error('password')}
          autoCapitalize="none"
          autoComplete="new-password"
          textContentType="newPassword"
          returnKeyType="next"
          onSubmitEditing={() => refConfirmacion.current?.focus()}
        />
        <CampoTexto
          ref={refConfirmacion}
          etiqueta="Repite la contraseña"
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
        <AvisoEnvio error={envio.error} alReintentar={enviar} />
        <Boton
          titulo="Lee el aviso de privacidad"
          variante="texto"
          accessibilityHint="Qué datos guardamos y para qué"
          onPress={() => router.push('/privacidad')}
        />
        <Boton titulo="Crear cuenta" cargando={envio.isPending} onPress={enviar} />
      </View>

      <View style={estilos.alPie}>
        <Texto color="textoSecundario">¿Ya tienes cuenta?</Texto>
        <Boton titulo="Iniciar sesión" variante="secundario" onPress={() => router.replace('/(auth)/login')} />
      </View>
    </Pantalla>
  );
}

const estilos = StyleSheet.create({
  formulario: { gap: espacio.l },
  alPie: { gap: espacio.s },
  aviso: {
    padding: espacio.l,
    borderRadius: radio.tarjeta,
    borderWidth: 1,
    borderColor: colores.aviso,
    backgroundColor: colores.avisoFondo,
  },
});
