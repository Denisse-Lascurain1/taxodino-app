// Una función por ruta de la API. Las pantallas las usan a través de los hooks de hooks/.
import { peticion } from './cliente';
import type {
  Creditos,
  DietaCatalogo,
  DinosaurioDetalle,
  DinosaurioResumen,
  EstadoServidor,
  GrupoCatalogo,
  GrupoFavorito,
  Gustos,
  Pagina,
  PaisCatalogo,
  PeriodoCatalogo,
  Recomendaciones,
  ResultadoBusqueda,
  Tokens,
  Usuario,
} from './tipos';

export interface FiltrosCatalogo {
  grupo?: string;
  periodo?: string;
  dieta?: string;
  pais?: string;
  continente?: string;
  orden?: 'nombre' | 'antiguedad';
}

export interface FiltrosFavoritos {
  orden?: 'reciente' | 'nombre';
  grupo?: string;
}

export const api = {
  // Salud (para detectar el servidor dormido): tiempo límite corto a propósito.
  salud: (tiempoLimiteMs = 4000) => peticion<EstadoServidor>('/health', { tiempoLimiteMs }),

  // Autenticación
  registro: (datos: { nombre: string; username: string; email: string; password: string }) =>
    peticion<Usuario>('/auth/registro', { metodo: 'POST', cuerpo: datos }),
  login: (identificador: string, password: string) =>
    peticion<Tokens>('/auth/login', { metodo: 'POST', cuerpo: { identificador, password } }),
  cerrarSesion: (refresh_token: string, todas = false) =>
    peticion<void>('/auth/cerrar-sesion', { metodo: 'POST', cuerpo: { refresh_token, todas } }),
  reenviarVerificacion: () =>
    peticion<{ detalle: string }>('/auth/reenviar-verificacion', {
      metodo: 'POST',
      autenticacion: 'requerida',
    }),
  recuperar: (email: string) =>
    peticion<{ detalle: string }>('/auth/recuperar', { metodo: 'POST', cuerpo: { email } }),
  restablecer: (email: string, codigo: string, password_nueva: string) =>
    peticion<void>('/auth/restablecer', {
      metodo: 'POST',
      cuerpo: { email, codigo, password_nueva },
    }),

  // Catálogo
  dinosaurios: (pagina: number, filtros: FiltrosCatalogo = {}, porPagina = 20) =>
    peticion<Pagina<DinosaurioResumen>>('/dinosaurios', {
      consulta: { pagina, por_pagina: porPagina, ...filtros },
    }),
  buscar: (q: string) => peticion<ResultadoBusqueda[]>('/dinosaurios/buscar', { consulta: { q } }),
  dinosaurio: (id: number) =>
    peticion<DinosaurioDetalle>(`/dinosaurios/${id}`, { autenticacion: 'opcional' }),
  grupos: () => peticion<GrupoCatalogo[]>('/catalogos/grupos'),
  periodos: () => peticion<PeriodoCatalogo[]>('/catalogos/periodos'),
  dietas: () => peticion<DietaCatalogo[]>('/catalogos/dietas'),
  paises: () => peticion<PaisCatalogo[]>('/catalogos/paises'),
  creditos: () => peticion<Creditos>('/creditos'),

  // Recomendaciones «Según tus gustos» (ADR-0015)
  segunMisGustos: (limite = 10) =>
    peticion<Recomendaciones>('/recomendaciones/segun-gustos', {
      consulta: { limite },
      autenticacion: 'requerida',
    }),
  segunGustosInvitado: (gustos: Partial<Gustos>, limite = 10) =>
    peticion<Recomendaciones>('/recomendaciones/segun-gustos', {
      metodo: 'POST',
      cuerpo: gustos,
      consulta: { limite },
    }),

  // Perfil y gustos
  perfil: () => peticion<Usuario>('/perfil', { autenticacion: 'requerida' }),
  editarPerfil: (cambios: { nombre?: string; username?: string }) =>
    peticion<Usuario>('/perfil', { metodo: 'PATCH', cuerpo: cambios, autenticacion: 'requerida' }),
  cambiarContrasena: (actual: string, nueva: string) =>
    peticion<Tokens>('/perfil/contrasena', {
      metodo: 'POST',
      cuerpo: { actual, nueva },
      autenticacion: 'requerida',
    }),
  /** Borra la cuenta y todo lo que depende de ella (204). 403 si la contraseña no es correcta. */
  borrarCuenta: (password: string) =>
    peticion<void>('/perfil', { metodo: 'DELETE', cuerpo: { password }, autenticacion: 'requerida' }),
  gustos: () => peticion<Gustos>('/perfil/gustos', { autenticacion: 'requerida' }),
  guardarGustos: (gustos: Gustos) =>
    peticion<Gustos>('/perfil/gustos', { metodo: 'PUT', cuerpo: gustos, autenticacion: 'requerida' }),

  // Señales
  favoritos: (pagina: number, porPagina = 20, filtros: FiltrosFavoritos = {}) =>
    peticion<Pagina<DinosaurioResumen>>('/favoritos', {
      consulta: { pagina, por_pagina: porPagina, ...filtros },
      autenticacion: 'requerida',
    }),
  gruposFavoritos: () =>
    peticion<GrupoFavorito[]>('/favoritos/grupos', { autenticacion: 'requerida' }),
  senal: (
    tipo: 'favorito' | 'me-gusta' | 'no-me-interesa',
    dinosaurioId: number,
    marcar: boolean,
  ) =>
    peticion<void>(
      tipo === 'favorito' ? `/favoritos/${dinosaurioId}` : `/dinosaurios/${dinosaurioId}/${tipo}`,
      { metodo: marcar ? 'PUT' : 'DELETE', autenticacion: 'requerida' },
    ),
  interaccion: (dinosaurio_id: number, tipo: 'vista' | 'busqueda', duracion_seg?: number) =>
    peticion<void>('/interacciones', {
      metodo: 'POST',
      cuerpo: { dinosaurio_id, tipo, duracion_seg },
      autenticacion: 'requerida',
    }),
};
