// Pantalla mientras el servidor gratuito despierta (o sin conexión / si se agotan los reintentos).
import { useEffect, useState } from 'react';
import { AccessibilityInfo, Animated, StyleSheet, View } from 'react-native';

import type { Servidor } from '@/hooks/useServidor';
import { API_URL } from '@/lib/api/cliente';
import { colores, espacio, radio } from '@/lib/tema';

import { Boton } from './Boton';
import { Huella } from './Huella';
import { Pantalla } from './Pantalla';
import { Texto } from './Texto';

function HuellasAnimadas() {
  const [valores] = useState(() => [0, 1, 2].map(() => new Animated.Value(0.25)));
  useEffect(() => {
    let animacion: Animated.CompositeAnimation | undefined;
    let activo = true;
    void AccessibilityInfo.isReduceMotionEnabled().then((reducir) => {
      if (reducir || !activo) {
        valores.forEach((v) => v.setValue(1));
        return;
      }
      animacion = Animated.loop(
        Animated.stagger(
          200,
          valores.map((v) =>
            Animated.sequence([
              Animated.timing(v, { toValue: 1, duration: 500, useNativeDriver: true }),
              Animated.timing(v, { toValue: 0.25, duration: 500, useNativeDriver: true }),
            ]),
          ),
        ),
      );
      animacion.start();
    });
    return () => {
      activo = false;
      animacion?.stop();
    };
  }, [valores]);
  return (
    <View style={estilos.huellas} importantForAccessibility="no-hide-descendants">
      {valores.map((v, i) => (
        <Animated.View key={i} style={{ opacity: v }}>
          <Huella tamano={32} />
        </Animated.View>
      ))}
    </View>
  );
}

// Solo en desarrollo: la URL de la API que usa la app, para detectar rápido un mobile/.env equivocado.
export function UrlApiDesarrollo({ visible = __DEV__ }: { visible?: boolean }) {
  if (!visible) return null;
  return (
    <Texto variante="nota" color="textoSecundario" selectable>
      API (desarrollo): {API_URL}
    </Texto>
  );
}

export function DespertandoServidor({ servidor }: { servidor: Servidor }) {
  const { estado, intento, totalIntentos, proximoEnSeg, reintentar } = servidor;

  if (estado === 'sin_conexion' || estado === 'fallo') {
    const sinRed = estado === 'sin_conexion';
    return (
      <Pantalla centrado>
        <View style={[estilos.caja, estilos.cajaError]} accessibilityRole="alert">
          <Texto variante="titulo3" color="error">
            {sinRed ? 'Sin conexión' : 'El servidor no responde'}
          </Texto>
          <Texto>
            {sinRed
              ? 'Revisa tu conexión a internet. Volveremos a intentarlo en cuanto vuelva.'
              : 'Lo intentamos durante un minuto y medio sin respuesta. Vuelve a intentarlo en un momento.'}
          </Texto>
          <Boton titulo="Reintentar" onPress={reintentar} />
          <UrlApiDesarrollo />
        </View>
      </Pantalla>
    );
  }

  return (
    <Pantalla centrado>
      <View
        style={[estilos.caja, estilos.cajaAviso]}
        accessibilityRole="progressbar"
        accessibilityLiveRegion="polite"
        accessibilityLabel={
          estado === 'comprobando'
            ? 'Conectando con el servidor'
            : `Despertando el servidor. Intento ${intento} de ${totalIntentos}.`
        }
      >
        <HuellasAnimadas />
        <Texto variante="titulo3" color="aviso">
          {estado === 'comprobando' ? 'Conectando…' : 'Despertando el servidor…'}
        </Texto>
        {estado === 'despertando' ? (
          <>
            <Texto>
              El servidor gratuito se duerme cuando nadie lo usa y tarda hasta un minuto en
              despertar. Lo intentamos de nuevo solos.
            </Texto>
            <Texto variante="nota" color="textoSecundario">
              Intento {intento} de {totalIntentos} · próximo en {proximoEnSeg} s
            </Texto>
          </>
        ) : null}
        <UrlApiDesarrollo />
      </View>
    </Pantalla>
  );
}

const estilos = StyleSheet.create({
  caja: {
    gap: espacio.m,
    padding: espacio.xl,
    borderRadius: radio.tarjeta,
    borderWidth: 1,
    alignItems: 'flex-start',
  },
  cajaAviso: { backgroundColor: colores.avisoFondo, borderColor: colores.aviso },
  cajaError: { backgroundColor: colores.errorFondo, borderColor: colores.error },
  huellas: { flexDirection: 'row', gap: espacio.m },
});
