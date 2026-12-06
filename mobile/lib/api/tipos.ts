// Tipos de la API, tomados de esquema.ts (generado desde el OpenAPI con `npm run tipos-api`).
import type { components } from './esquema';

type E = components['schemas'];

export type DinosaurioResumen = E['DinosaurioResumen'];
export type DinosaurioDetalle = E['DinosaurioDetalle'];
export type ResultadoBusqueda = E['ResultadoBusqueda'];
export type Recomendaciones = E['Recomendaciones'];
export type Recomendacion = E['Recomendacion'];
export type MiEstado = E['MiEstado'];
export type Pagina<T> = { elementos: T[]; total: number; pagina: number; por_pagina: number };
export type GrupoCatalogo = E['GrupoSalida'];
export type GrupoFavorito = E['GrupoFavorito'];
export type PeriodoCatalogo = E['PeriodoSalida'];
export type DietaCatalogo = E['DietaSalida'];
export type PaisCatalogo = E['PaisSalida'];
export type Creditos = E['Creditos'];
export type Tokens = E['TokensSalida'];
export type Usuario = E['UsuarioSalida'];
export type Gustos = E['GustosSalida'];
export type EstadoServidor = E['EstadoServidor'];
