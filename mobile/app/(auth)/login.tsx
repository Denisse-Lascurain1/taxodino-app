import { useMutation } from '@tanstack/react-query';
import { router, useLocalSearchParams } from 'expo-router';
import { useRef, useState } from 'react';
import { StyleSheet, View, type TextInputInstance } from 'react-native';

import { AvisoEnvio } from '@/components/AvisoEnvio';
import { Boton } from '@/components/Boton';
import { CampoTexto } from '@/components/CampoTexto';
import { Encabezado } from '@/components/Encabezado';
import { Pantalla } from '@/components/Pantalla';
import { Texto } from '@/components/Texto';
import { useSesion } from '@/contexto/Sesion';
import { ErrorApi } from '@/lib/api/errores';
import { colores, espacio, radio } from '@/lib/tema';
import { requerido, sinErrores } from '@/lib/validacion';

type Errores = { identificador?: string; password?: string };

export default function Login() {
  const { iniciarSesion } = useSesion();
  const { aviso } = useLocalSearchParams<{ aviso?: string }>();
  const [identificador, setIdentificador] = useState('');
  const [password, setPassword] = useState('');
  const [errores, setErrores] = useState<Errores>({});
  const campoPassword = useRef<TextInputInstance>(null);

  const envio = useMutation({
    mutationFn: () => iniciarSesion(identificador.trim(), password),
    onSuccess: () => router.replace('/(tabs)'),
  });

  const enviar = () => {
    const nuevos: Errores = {
      identificador: requerido(identificador, 'Escribe tu nombre de usuario o correo.'),
      password: requerido(password, 'Escribe tu contraseña.'),
    };
    setErrores(nuevos);
    if (sinErrores(nuevos)) envio.mutate();
  };

  const errorApi = envio.error instanceof ErrorApi ? envio.error : null;

  return (
    <Pantalla desplazable testID="pantalla-login">
      <Encabezado titulo="Iniciar sesión" />
      {aviso === 'contrasena' ? (
        <View style={estilos.exito} accessibilityRole="alert">
          <Texto color="exito">Tu contraseña se cambió. Inicia sesión con la nueva.</Texto>
        </View>
      ) : null}

      <View style={estilos.formulario}>
        <CampoTexto
          etiqueta="Usuario o correo"
          value={identificador}
          onChangeText={setIdentificador}
          error={errores.identificador ?? errorApi?.errorDe('identificador')}
          autoCapitalize="none"
          autoComplete="username"
          textContentType="username"
          returnKeyType="next"
          onSubmitEditing={() => campoPassword.current?.focus()}
        />
        <CampoTexto
          ref={campoPassword}
          etiqueta="Contraseña"
          contrasena
          value={password}
          onChangeText={setPassword}
          error={errores.password ?? errorApi?.errorDe('password')}
          autoCapitalize="none"
          autoComplete="current-password"
          textContentType="password"
          returnKeyType="go"
          onSubmitEditing={enviar}
        />
        <AvisoEnvio error={envio.error} alReintentar={enviar} />
        <Boton titulo="Iniciar sesión" cargando={envio.isPending} onPress={enviar} />
        <Boton
          titulo="¿Olvidaste tu contraseña?"
          variante="texto"
          onPress={() => router.push('/(auth)/recuperar')}
        />
      </View>

      <View style={estilos.alPie}>
        <Texto color="textoSecundario">¿No tienes cuenta?</Texto>
        <Boton titulo="Crear cuenta" variante="secundario" onPress={() => router.replace('/(auth)/registro')} />
      </View>
    </Pantalla>
  );
}

const estilos = StyleSheet.create({
  formulario: { gap: espacio.l },
  alPie: { gap: espacio.s, marginTop: 'auto' },
  exito: {
    padding: espacio.l,
    borderRadius: radio.tarjeta,
    borderWidth: 1,
    borderColor: colores.exito,
    backgroundColor: colores.primarioClaro,
  },
});
