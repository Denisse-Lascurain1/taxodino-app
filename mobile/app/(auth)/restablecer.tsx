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
import { api } from '@/lib/api/rutas';
import { espacio } from '@/lib/tema';
import { sinErrores, validarCodigo, validarConfirmacion, validarPassword } from '@/lib/validacion';

type Errores = { codigo?: string; nueva?: string; confirmacion?: string };

/** Paso 2 de 2: código de 6 dígitos (vence en 15 min, máximo 5 intentos) y contraseña nueva. */
export default function Restablecer() {
  const { email = '' } = useLocalSearchParams<{ email?: string }>();
  const { estado, olvidarSesionLocal } = useSesion();
  const [codigo, setCodigo] = useState('');
  const [nueva, setNueva] = useState('');
  const [confirmacion, setConfirmacion] = useState('');
  const [errores, setErrores] = useState<Errores>({});
  const campoNueva = useRef<TextInputInstance>(null);
  const campoConfirmacion = useRef<TextInputInstance>(null);

  const envio = useMutation({
    mutationFn: () => api.restablecer(email, codigo.trim(), nueva),
    // La API cierra todas las sesiones al restablecer. Si se llegó con sesión (desde «Cambiar
    // contraseña»), se olvida la de este teléfono para no quedar con tokens revocados.
    onSuccess: async () => {
      if (estado === 'usuario') await olvidarSesionLocal();
      router.replace({ pathname: '/(auth)/login', params: { aviso: 'contrasena' } });
    },
  });
  const reenvio = useMutation({ mutationFn: () => api.recuperar(email) });

  const enviar = () => {
    const nuevos: Errores = {
      codigo: validarCodigo(codigo),
      nueva: validarPassword(nueva),
      confirmacion: validarConfirmacion(nueva, confirmacion),
    };
    setErrores(nuevos);
    if (sinErrores(nuevos)) envio.mutate();
  };

  const errorApi = envio.error instanceof ErrorApi ? envio.error : null;
  // La API responde 400 «Código inválido o vencido.»: se muestra junto al campo del código.
  const errorCodigo =
    errores.codigo ??
    errorApi?.errorDe('codigo') ??
    (errorApi && errorApi.estado === 400 ? errorApi.message : undefined);

  return (
    <Pantalla desplazable testID="pantalla-restablecer">
      <Encabezado titulo="Nueva contraseña" volverA="/(auth)/login" />
      <Texto variante="nota" color="textoSecundario" accessibilityRole="text">
        Paso 2 de 2
      </Texto>
      <Texto>
        Si <Texto variante="cuerpoNegrita">{email}</Texto> tiene una cuenta, le enviamos un código de 6
        dígitos. Vence en 15 minutos.
      </Texto>
      <View style={estilos.formulario}>
        <CampoTexto
          etiqueta="Código"
          value={codigo}
          onChangeText={(v) => setCodigo(v.replace(/\D/g, '').slice(0, 6))}
          error={errorCodigo}
          keyboardType="number-pad"
          maxLength={6}
          autoComplete="one-time-code"
          textContentType="oneTimeCode"
          returnKeyType="next"
          onSubmitEditing={() => campoNueva.current?.focus()}
        />
        <CampoTexto
          ref={campoNueva}
          etiqueta="Contraseña nueva"
          ayuda="De 8 a 64 caracteres."
          contrasena
          value={nueva}
          onChangeText={setNueva}
          error={errores.nueva ?? errorApi?.errorDe('password_nueva')}
          autoCapitalize="none"
          autoComplete="new-password"
          textContentType="newPassword"
          returnKeyType="next"
          onSubmitEditing={() => campoConfirmacion.current?.focus()}
        />
        <CampoTexto
          ref={campoConfirmacion}
          etiqueta="Repite la contraseña nueva"
          contrasena
          value={confirmacion}
          onChangeText={setConfirmacion}
          error={errores.confirmacion}
          autoCapitalize="none"
          autoComplete="new-password"
          textContentType="newPassword"
          returnKeyType="go"
          onSubmitEditing={enviar}
        />
        {errorApi?.estado === 400 ? null : <AvisoEnvio error={envio.error} alReintentar={enviar} />}
        <Boton titulo="Cambiar contraseña" cargando={envio.isPending} onPress={enviar} />

        <Boton
          titulo="Enviarme otro código"
          variante="texto"
          cargando={reenvio.isPending}
          onPress={() => reenvio.mutate()}
        />
        {reenvio.isSuccess ? (
          <Texto color="exito" accessibilityLiveRegion="polite">
            Te enviamos un código nuevo. El anterior ya no sirve.
          </Texto>
        ) : null}
        <AvisoEnvio error={reenvio.error} alReintentar={() => reenvio.mutate()} />
      </View>
    </Pantalla>
  );
}

const estilos = StyleSheet.create({ formulario: { gap: espacio.l } });
