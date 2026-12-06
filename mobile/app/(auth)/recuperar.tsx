import { useMutation } from '@tanstack/react-query';
import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { AvisoEnvio } from '@/components/AvisoEnvio';
import { Boton } from '@/components/Boton';
import { CampoTexto } from '@/components/CampoTexto';
import { Encabezado } from '@/components/Encabezado';
import { Pantalla } from '@/components/Pantalla';
import { Texto } from '@/components/Texto';
import { api } from '@/lib/api/rutas';
import { espacio } from '@/lib/tema';
import { validarEmail } from '@/lib/validacion';

/** Paso 1 de 2: pedir el código. La API responde igual exista o no la cuenta.
 * Desde «Cambiar contraseña» llega con el correo de la cuenta ya escrito (parámetro `email`). */
export default function Recuperar() {
  const { email: emailInicial = '' } = useLocalSearchParams<{ email?: string }>();
  const [email, setEmail] = useState(emailInicial);
  const [error, setError] = useState<string>();

  const envio = useMutation({
    mutationFn: () => api.recuperar(email.trim()),
    onSuccess: () =>
      router.push({ pathname: '/(auth)/restablecer', params: { email: email.trim() } }),
  });

  const enviar = () => {
    const e = validarEmail(email);
    setError(e);
    if (!e) envio.mutate();
  };

  return (
    <Pantalla desplazable testID="pantalla-recuperar">
      <Encabezado titulo="Recuperar contraseña" volverA="/(auth)/login" />
      <Texto variante="nota" color="textoSecundario" accessibilityRole="text">
        Paso 1 de 2
      </Texto>
      <Texto>
        Escribe el correo de tu cuenta. Te enviaremos un código de 6 dígitos para crear una contraseña
        nueva. Si no lo ves, revisa la carpeta de spam.
      </Texto>
      <View style={estilos.formulario}>
        <CampoTexto
          etiqueta="Correo"
          value={email}
          onChangeText={setEmail}
          error={error}
          autoCapitalize="none"
          keyboardType="email-address"
          autoComplete="email"
          textContentType="emailAddress"
          returnKeyType="send"
          onSubmitEditing={enviar}
        />
        <AvisoEnvio error={envio.error} alReintentar={enviar} />
        <Boton titulo="Enviar código" cargando={envio.isPending} onPress={enviar} />
      </View>
    </Pantalla>
  );
}

const estilos = StyleSheet.create({ formulario: { gap: espacio.l } });
