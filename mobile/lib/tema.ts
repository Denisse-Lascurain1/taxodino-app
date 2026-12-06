// Tema visual de Taxodino (aprobado por la usuaria en la v0.4.0).
// Solo tema claro en la v0.4.0; la estructura deja listo el modo oscuro para la v0.6.0:
// las pantallas usan siempre estos nombres, nunca colores sueltos.

export const colores = {
  fondo: '#FBF7EF', // arena
  superficie: '#FFFFFF',
  fondoImagen: '#FFFFFF', // detrás de las imágenes (contain): las de fondo blanco no parecen un hueco
  primario: '#1F5C45', // helecho
  primarioOscuro: '#163F31', // títulos
  primarioClaro: '#E3EFE8', // chips activos y fondo de siluetas
  secundario: '#9A4A0B', // ocre: acentos y anillo de foco
  texto: '#1E2622',
  textoSecundario: '#4D5751',
  sobrePrimario: '#FFFFFF',
  bordeControl: '#8C8574', // ≥ 3:1 contra el fondo (campos, chips, botones redondos)
  bordeSuave: '#D8D0BF', // separadores decorativos
  error: '#B3261E',
  errorFondo: '#FDECEA',
  exito: '#1E6B43',
  aviso: '#7A4F00',
  avisoFondo: '#FFF3D6',
  meGusta: '#B0124E',
  favorito: '#8A5A00',
  noMeInteresa: '#56615B',
  silueta: '#3F5E4E',
} as const;

export type NombreColor = keyof typeof colores;

// Mapa por país (ADR-0016): mar, países sin dinosaurios y escala de verdes de menos a más dinosaurios.
// La escala termina en el primario; el país elegido se marca con el ocre.
export const coloresMapa = {
  mar: '#E3EDF0',
  sinDatos: '#DCD5C6',
  borde: '#FFFFFF',
  seleccion: colores.secundario,
  escala: ['#C3DFCC', '#82B99A', '#3D8964', colores.primario],
} as const;

// Fuentes (SIL Open Font License), cargadas en app/_layout.tsx. El cuerpo usa una copia derivada de
// Atkinson Hyperlegible con el cero sin diagonal (mobile/assets/fuentes, ADR-0020): la original
// dibuja «Ø» y no tiene una variante para quitarla.
export const fuentes = {
  titulo: 'Nunito_800ExtraBold',
  tituloSemi: 'Nunito_700Bold',
  cuerpo: 'AtkinsonTaxodino_400Regular',
  cuerpoNegrita: 'AtkinsonTaxodino_700Bold',
  cuerpoCursiva: 'AtkinsonTaxodino_400Regular_Italic',
} as const;

// Escala tipográfica en puntos al 100 %; crece con el tamaño de letra del sistema.
export const texto = {
  titulo1: { fontFamily: fuentes.titulo, fontSize: 30, lineHeight: 36 },
  titulo2: { fontFamily: fuentes.titulo, fontSize: 24, lineHeight: 30 },
  titulo3: { fontFamily: fuentes.tituloSemi, fontSize: 20, lineHeight: 26 },
  cuerpo: { fontFamily: fuentes.cuerpo, fontSize: 16, lineHeight: 24 },
  cuerpoNegrita: { fontFamily: fuentes.cuerpoNegrita, fontSize: 16, lineHeight: 24 },
  cientifico: { fontFamily: fuentes.cuerpoCursiva, fontSize: 16, lineHeight: 24 },
  pequeno: { fontFamily: fuentes.cuerpo, fontSize: 14, lineHeight: 20 },
  nota: { fontFamily: fuentes.cuerpo, fontSize: 12, lineHeight: 16 },
  boton: { fontFamily: fuentes.tituloSemi, fontSize: 16, lineHeight: 22 },
} as const;

export type VarianteTexto = keyof typeof texto;

// Espaciados en múltiplos de 4.
export const espacio = { xs: 4, s: 8, m: 12, l: 16, xl: 24, xxl: 32, xxxl: 48 } as const;

export const radio = { campo: 8, boton: 12, tarjeta: 16, pastilla: 999 } as const;

// Zona táctil mínima: 48×48 (por encima de los 44×44 exigidos).
export const TAMANO_TACTIL = 48;
