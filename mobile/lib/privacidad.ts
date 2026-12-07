// Aviso de privacidad integral de Taxodino: texto dado por el equipo, tal cual. Va dentro de la app para
// leerse sin cuenta y sin conexión. Para cambiarlo se edita aquí y se actualiza ULTIMA_ACTUALIZACION.

/** Correo del equipo para ejercer los derechos ARCO. Pendiente: mientras sea null, la pantalla muestra
 * «Correo por confirmar». Nunca se pone un correo de ejemplo. */
export const CORREO_EQUIPO: string | null = null;

export const ULTIMA_ACTUALIZACION = '6 de diciembre de 2026';

export const TITULO_AVISO = 'Aviso de privacidad integral de Taxodino';

/** Un párrafo, una lista, o un párrafo con el correo del equipo en el lugar de `{correo}`. */
export type BloqueAviso = { parrafo: string } | { lista: string[] } | { conCorreo: string };

export interface SeccionAviso {
  titulo: string;
  bloques: BloqueAviso[];
}

export const SECCIONES_AVISO: SeccionAviso[] = [
  {
    titulo: 'Responsable',
    bloques: [
      {
        parrafo:
          'El equipo desarrollador de Taxodino, integrado por estudiantes del Instituto Tecnológico de Iztapalapa (Av. Telecomunicaciones s/n, Col. Chinampac de Juárez, Alcaldía Iztapalapa, C.P. 09208, Ciudad de México), emite este aviso conforme a la Ley Federal de Protección de Datos Personales en Posesión de los Particulares.',
      },
    ],
  },
  {
    titulo: 'Datos que recabamos si creas una cuenta',
    bloques: [
      {
        lista: [
          'Identificación y contacto: nombre, nombre de usuario y correo electrónico.',
          'Autenticación: tu contraseña, guardada solo como un resumen cifrado (nunca en texto legible), y si confirmaste tu correo.',
          'Gustos y uso: tus respuestas de la dino encuesta, tus favoritos, tus «Me gusta» y «No me interesa», las fichas que abres y lo que buscas.',
        ],
      },
      { parrafo: 'No recabamos datos de pago, ubicación, fotos ni contactos.' },
    ],
  },
  {
    titulo: 'Datos que se quedan en tu teléfono',
    bloques: [
      {
        parrafo:
          'Si usas Taxodino sin cuenta, tus respuestas de la dino encuesta se guardan solo en tu teléfono. Si después creas una cuenta o inicias sesión, se envían a tu cuenta. Tus búsquedas recientes (hasta 8) se guardan solo en tu teléfono y nunca se envían; puedes borrarlas en Buscar → «Borrar historial».',
      },
    ],
  },
  {
    titulo: 'Para qué los usamos',
    bloques: [
      {
        parrafo:
          'Crear y proteger tu cuenta, confirmar tu correo y ayudarte a recuperar tu contraseña; guardar tus favoritos y tus gustos; recomendarte dinosaurios; y medir qué tan buenas son las recomendaciones con datos agregados, sin publicar nada que te identifique.',
      },
    ],
  },
  {
    titulo: 'Cómo los protegemos',
    bloques: [
      {
        parrafo:
          'Contraseñas cifradas, sesiones que se renuevan y se pueden cerrar en todos tus teléfonos, conexión cifrada y la regla de que cada persona solo puede ver sus propios datos. Los datos se guardan en Neon (base de datos) y la aplicación se aloja en Render. No vendemos ni compartimos tus datos; solo enviamos tu correo a Brevo para mandarte los mensajes de confirmación y recuperación.',
      },
    ],
  },
  {
    titulo: 'Tus derechos (ARCO)',
    bloques: [
      {
        parrafo:
          'Puedes ver y corregir tu nombre, tu usuario y tu dino encuesta en Perfil, y borrar tu cuenta en Perfil → «Borrar cuenta», lo que elimina todos tus datos.',
      },
      {
        conCorreo:
          'También puedes escribirnos a {correo} con tu nombre de usuario y el derecho que quieres ejercer.',
      },
    ],
  },
  {
    titulo: 'Cambios',
    bloques: [
      { parrafo: 'Si cambiamos este aviso, lo verás en esta pantalla con su fecha de actualización.' },
    ],
  },
];
