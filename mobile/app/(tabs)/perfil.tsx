// Perfil (grupo 4): datos de la cuenta, aviso de correo sin verificar con «Reenviar», editar nombre y
// usuario, la dino encuesta, cambiar contraseña, cerrar sesión en este teléfono o en todos y borrar la
// cuenta (grupo 5, en su propia pantalla).
// Sin cuenta: invita a crearla y deja editar los gustos guardados en el teléfono.
// Con cuenta o sin ella: «Acerca de Taxodino» con Créditos y fuentes y el Aviso de privacidad.
import { useMutation } from '@tanstack/react-query';
import { router, useFocusEffect } from 'expo-router';
import { useCallback, type ReactNode } from 'react';
import { Alert, StyleSheet, View } from 'react-native';

import { AvisoEnvio } from '@/components/AvisoEnvio';
import { Boton } from '@/components/Boton';
import { Pantalla } from '@/components/Pantalla';
import { TarjetaDinoEncuesta } from '@/components/TarjetaDinoEncuesta';
import { Texto } from '@/components/Texto';
import { useSesion } from '@/contexto/Sesion';
import { api } from '@/lib/api/rutas';
import type { Usuario } from '@/lib/api/tipos';
import { colores, espacio, radio } from '@/lib/tema';

function Seccion({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <View style={estilos.seccion}>
      <Texto variante="titulo3" accessibilityRole="header">
        {titulo}
      </Texto>
      {children}
    </View>
  );
}

// «Dino encuesta»: el cuestionario de gustos, con cuenta y sin ella.
function SeccionDinoEncuesta() {
  return (
    <TarjetaDinoEncuesta
      testID="seccion-dino-encuesta"
      titulo="Dino encuesta"
      texto="Cambia tus respuestas cuando quieras y ajustamos tus recomendaciones."
      boton="Editar mi dino encuesta"
      alPresionar={() => router.push({ pathname: '/cuestionario', params: { desde: 'perfil' } })}
    />
  );
}

function AvisoCorreo({ usuario }: { usuario: Usuario }) {
  const { recargarUsuario } = useSesion();
  const reenvio = useMutation({ mutationFn: api.reenviarVerificacion });
  const comprobacion = useMutation({ mutationFn: recargarUsuario });

  return (
    <View style={estilos.aviso} accessibilityRole="alert" testID="aviso-correo">
      <Texto variante="cuerpoNegrita" color="aviso">
        Tu correo no está verificado
      </Texto>
      <Texto>
        Te enviamos un enlace a <Texto variante="cuerpoNegrita">{usuario.email}</Texto>. Puedes usar la app
        sin verificarlo, pero lo necesitarás para recuperar tu contraseña.
      </Texto>
      {reenvio.isSuccess ? (
        <Texto accessibilityLiveRegion="polite">
          {reenvio.data.detalle} Si no lo ves en unos minutos, revisa la carpeta de spam o correo no deseado.
        </Texto>
      ) : null}
      <AvisoEnvio error={reenvio.error} alReintentar={() => reenvio.mutate()} />
      {comprobacion.isSuccess && !usuario.email_verificado ? (
        <Texto accessibilityLiveRegion="polite">
          Todavía aparece sin verificar. Abre el enlace del correo y vuelve a intentarlo.
        </Texto>
      ) : null}
      <AvisoEnvio error={comprobacion.error} alReintentar={() => comprobacion.mutate()} />
      <View style={estilos.fila}>
        <Boton
          titulo="Reenviar correo"
          variante="secundario"
          cargando={reenvio.isPending}
          onPress={() => reenvio.mutate()}
        />
        <Boton
          titulo="Ya lo verifiqué"
          variante="texto"
          cargando={comprobacion.isPending}
          onPress={() => comprobacion.mutate()}
        />
      </View>
    </View>
  );
}

function ConCuenta({ usuario }: { usuario: Usuario }) {
  const { cerrarSesion, recargarUsuario } = useSesion();

  // Al volver a Perfil se actualizan los datos (p. ej. si verificó el correo desde el navegador).
  useFocusEffect(
    useCallback(() => {
      void recargarUsuario().catch(() => undefined);
    }, [recargarUsuario]),
  );

  const confirmarCierre = (todas: boolean) =>
    Alert.alert(
      todas ? 'Cerrar sesión en todos los dispositivos' : 'Cerrar sesión',
      todas
        ? 'Se cerrará tu sesión en todos los teléfonos donde entraste, también en este. Tus favoritos y gustos se conservan en tu cuenta.'
        : 'Tus favoritos y gustos se conservan en tu cuenta. Podrás volver a entrar cuando quieras.',
      [
        { text: 'Cancelar', style: 'cancel' },
        { text: 'Cerrar sesión', style: 'destructive', onPress: () => void cerrarSesion(todas) },
      ],
    );

  return (
    <>
      <View style={estilos.bloque}>
        <Texto variante="titulo2">{usuario.nombre}</Texto>
        <Texto color="textoSecundario">@{usuario.username}</Texto>
        <Texto color="textoSecundario">{usuario.email}</Texto>
      </View>

      {usuario.email_verificado ? null : <AvisoCorreo usuario={usuario} />}

      <Seccion titulo="Tus datos">
        <Boton
          titulo="Editar nombre y usuario"
          variante="secundario"
          onPress={() => router.push('/perfil/editar')}
        />
      </Seccion>

      <SeccionDinoEncuesta />

      <Seccion titulo="Seguridad">
        <Boton titulo="Cambiar contraseña" variante="secundario" onPress={() => router.push('/perfil/contrasena')} />
      </Seccion>

      <Seccion titulo="Sesión">
        <Boton titulo="Cerrar sesión" variante="secundario" onPress={() => confirmarCierre(false)} />
        <Boton
          titulo="Cerrar sesión en todos los dispositivos"
          variante="texto"
          accessibilityHint="Pide confirmación antes de cerrar la sesión en todos tus teléfonos"
          onPress={() => confirmarCierre(true)}
        />
      </Seccion>

      <Seccion titulo="Borrar cuenta">
        <Texto color="textoSecundario">Borra tu cuenta y todos tus datos. No se puede deshacer.</Texto>
        <Boton
          titulo="Borrar cuenta"
          variante="secundario"
          accessibilityHint="Abre una pantalla que explica qué se borra y pide tu contraseña"
          onPress={() => router.push('/perfil/borrar')}
        />
      </Seccion>
    </>
  );
}

function SinCuenta() {
  return (
    <>
      <View style={estilos.bloque}>
        <Texto>Estás usando Taxodino sin cuenta. Tus gustos se guardan solo en este teléfono.</Texto>
        <Boton titulo="Crear cuenta" onPress={() => router.push('/(auth)/registro')} />
        <Boton titulo="Iniciar sesión" variante="secundario" onPress={() => router.push('/(auth)/login')} />
      </View>
      <SeccionDinoEncuesta />
    </>
  );
}

export default function Perfil() {
  const { estado, usuario } = useSesion();

  return (
    <Pantalla desplazable testID="pantalla-perfil">
      <Texto variante="titulo1">Perfil</Texto>
      {estado === 'usuario' && usuario ? <ConCuenta usuario={usuario} /> : <SinCuenta />}

      <Seccion titulo="Acerca de Taxodino">
        <Boton titulo="Créditos y fuentes" variante="secundario" onPress={() => router.push('/creditos')} />
        <Boton titulo="Aviso de privacidad" variante="secundario" onPress={() => router.push('/privacidad')} />
      </Seccion>

      {__DEV__ ? (
        <Seccion titulo="Desarrollo">
          <Boton
            titulo="Galería de imágenes"
            variante="secundario"
            accessibilityHint="Revisa cómo se ven las imágenes de todos los dinosaurios"
            onPress={() => router.push('/galeria')}
          />
        </Seccion>
      ) : null}
    </Pantalla>
  );
}

const estilos = StyleSheet.create({
  bloque: { gap: espacio.s },
  seccion: { gap: espacio.s },
  fila: { flexDirection: 'row', flexWrap: 'wrap', gap: espacio.s, alignItems: 'center' },
  aviso: {
    gap: espacio.s,
    padding: espacio.l,
    borderRadius: radio.tarjeta,
    borderWidth: 1,
    borderColor: colores.aviso,
    backgroundColor: colores.avisoFondo,
  },
});
