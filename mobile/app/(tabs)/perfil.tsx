// Perfil (versión inicial del grupo 3): editar el cuestionario y entrar o salir de la cuenta.
// El resto (editar datos, contraseña, verificación de correo, créditos y privacidad) llega en el grupo 4.
import { router } from 'expo-router';
import { StyleSheet, View } from 'react-native';

import { Boton } from '@/components/Boton';
import { Pantalla } from '@/components/Pantalla';
import { Texto } from '@/components/Texto';
import { useSesion } from '@/contexto/Sesion';
import { espacio } from '@/lib/tema';

export default function Perfil() {
  const { estado, usuario, cerrarSesion } = useSesion();
  const editarGustos = () => router.push({ pathname: '/cuestionario', params: { desde: 'perfil' } });

  return (
    <Pantalla desplazable testID="pantalla-perfil">
      <Texto variante="titulo1">Perfil</Texto>
      {estado === 'usuario' && usuario ? (
        <View style={estilos.bloque}>
          <Texto variante="titulo3">{usuario.nombre}</Texto>
          <Texto color="textoSecundario">
            @{usuario.username} · {usuario.email}
          </Texto>
        </View>
      ) : (
        <View style={estilos.bloque}>
          <Texto>Estás usando Taxodino sin cuenta. Tus gustos se guardan solo en este teléfono.</Texto>
          <Boton titulo="Crear cuenta" onPress={() => router.push('/(auth)/registro')} />
          <Boton titulo="Iniciar sesión" variante="secundario" onPress={() => router.push('/(auth)/login')} />
        </View>
      )}

      <View style={estilos.bloque}>
        <Texto variante="titulo3">Tus gustos</Texto>
        <Texto color="textoSecundario">Cambia tus respuestas del cuestionario cuando quieras.</Texto>
        <Boton titulo="Editar mis gustos" variante="secundario" onPress={editarGustos} />
      </View>

      {estado === 'usuario' ? (
        <Boton titulo="Cerrar sesión" variante="texto" onPress={() => void cerrarSesion()} />
      ) : null}

      {__DEV__ ? (
        <View style={estilos.bloque}>
          <Texto variante="titulo3">Desarrollo</Texto>
          <Boton
            titulo="Galería de imágenes"
            variante="secundario"
            accessibilityHint="Revisa cómo se ven las imágenes de todos los dinosaurios"
            onPress={() => router.push('/galeria')}
          />
        </View>
      ) : null}
    </Pantalla>
  );
}

const estilos = StyleSheet.create({ bloque: { gap: espacio.s } });
