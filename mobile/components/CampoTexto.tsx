import { forwardRef, useState } from 'react';
import {
  Pressable,
  StyleSheet,
  TextInput,
  View,
  type TextInputInstance,
  type TextInputProps,
} from 'react-native';

import { colores, espacio, radio, TAMANO_TACTIL, texto } from '@/lib/tema';

import { Texto } from './Texto';

interface Props extends TextInputProps {
  etiqueta: string;
  error?: string;
  ayuda?: string;
  contrasena?: boolean; // muestra el botón «Mostrar / Ocultar»
}

/** Campo con etiqueta visible, ayuda y error asociado (los lectores de pantalla lo leen juntos). */
export const CampoTexto = forwardRef<TextInputInstance, Props>(function CampoTexto(
  { etiqueta, error, ayuda, contrasena = false, style, ...resto },
  ref,
) {
  const [visible, setVisible] = useState(false);
  const descripcion = [error, ayuda].filter(Boolean).join('. ');
  return (
    <View style={estilos.contenedor}>
      <Texto variante="cuerpoNegrita" nativeID={`etiqueta-${etiqueta}`}>
        {etiqueta}
      </Texto>
      <View style={estilos.fila}>
        <TextInput
          ref={ref}
          accessibilityLabel={etiqueta}
          accessibilityHint={descripcion || undefined}
          accessibilityLabelledBy={`etiqueta-${etiqueta}`}
          aria-invalid={!!error}
          placeholderTextColor={colores.textoSecundario}
          secureTextEntry={contrasena && !visible}
          autoCorrect={false}
          style={[estilos.campo, error ? estilos.campoError : null, style]}
          {...resto}
        />
        {contrasena ? (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel={visible ? `Ocultar ${etiqueta.toLowerCase()}` : `Mostrar ${etiqueta.toLowerCase()}`}
            onPress={() => setVisible((v) => !v)}
            style={estilos.mostrar}
            hitSlop={4}
          >
            <Texto variante="pequeno" color="primario" style={estilos.subrayado}>
              {visible ? 'Ocultar' : 'Mostrar'}
            </Texto>
          </Pressable>
        ) : null}
      </View>
      {error ? (
        <Texto variante="pequeno" color="error" accessibilityLiveRegion="polite">
          {error}
        </Texto>
      ) : ayuda ? (
        <Texto variante="pequeno" color="textoSecundario">
          {ayuda}
        </Texto>
      ) : null}
    </View>
  );
});

const estilos = StyleSheet.create({
  contenedor: { gap: espacio.xs },
  fila: { flexDirection: 'row', alignItems: 'center', gap: espacio.s },
  campo: {
    ...texto.cuerpo,
    flex: 1,
    minHeight: TAMANO_TACTIL,
    paddingHorizontal: espacio.m,
    borderRadius: radio.campo,
    borderWidth: 1.5,
    borderColor: colores.bordeControl,
    backgroundColor: colores.superficie,
    color: colores.texto,
  },
  campoError: { borderColor: colores.error },
  mostrar: {
    minHeight: TAMANO_TACTIL,
    minWidth: TAMANO_TACTIL,
    alignItems: 'center',
    justifyContent: 'center',
  },
  subrayado: { textDecorationLine: 'underline' },
});
