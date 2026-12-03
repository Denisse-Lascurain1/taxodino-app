// Datos de ejemplo para las pruebas de pantallas (forma de las respuestas de la API).
import type { DinosaurioDetalle, DinosaurioResumen } from '@/lib/api/tipos';

export const GRUPOS = [
  { valor: 'teropodo', nombre: 'Terópodo', silueta: 'teropodo', dinosaurios: 432 },
  { valor: 'ave', nombre: 'Ave primitiva', silueta: 'ave', dinosaurios: 121 },
  { valor: 'sauropodomorfo', nombre: 'Sauropodomorfo', silueta: 'sauropodomorfo', dinosaurios: 344 },
  { valor: 'ornitopodo', nombre: 'Ornitópodo', silueta: 'ornitopodo', dinosaurios: 171 },
  { valor: 'ceratopsio', nombre: 'Ceratopsio', silueta: 'ceratopsio', dinosaurios: 82 },
  { valor: 'estegosaurio', nombre: 'Estegosaurio', silueta: 'estegosaurio', dinosaurios: 22 },
];
export const DIETAS = [
  { nombre: 'Carnívoro', dinosaurios: 439 },
  { nombre: 'Herbívoro', dinosaurios: 707 },
];
export const PERIODOS = [
  { nombre: 'Jurásico Superior', inicio_ma: 161.5, fin_ma: 143.1, dinosaurios: 111 },
  { nombre: 'Cretácico Superior', inicio_ma: 100.5, fin_ma: 66, dinosaurios: 563 },
];
export const PAISES = [
  { iso: 'MX', nombre: 'México', continente: 'América del Norte', lat: 23, lng: -102, dinosaurios: 20, registros: 40 },
  { iso: 'MN', nombre: 'Mongolia', continente: 'Asia', lat: 46, lng: 105, dinosaurios: 90, registros: 300 },
  { iso: 'AQ', nombre: 'Antártida', continente: null, lat: -80, lng: 0, dinosaurios: 0, registros: 0 },
];

export function resumen(id: number, nombre: string, extra: Partial<DinosaurioResumen> = {}): DinosaurioResumen {
  return {
    id,
    nombre,
    grupo: 'teropodo',
    grupo_nombre: 'Terópodo',
    periodo_texto: 'Cretácico Superior',
    dieta_texto: 'Carnívoro (inferida por su grupo)',
    miniatura: null,
    imagen_ancho: null,
    imagen_alto: null,
    imagen_tipo: null,
    silueta: 'teropodo',
    ficha_completa: false,
    ...extra,
  };
}

export const TREX: DinosaurioDetalle = {
  ...resumen(7, 'Tyrannosaurus', {
    ficha_completa: true,
    miniatura: 'https://upload.wikimedia.org/t-960.jpg',
    imagen_ancho: 1200,
    imagen_alto: 1600,
    imagen_tipo: 'fosil',
  }),
  nombre_cientifico: 'Tyrannosaurus',
  especie_tipo: null,
  especies: ['Tyrannosaurus mcraeensis', 'Tyrannosaurus rex'],
  descripcion: 'Tyrannosaurus es un género de dinosaurios terópodos.',
  dieta_nota: null,
  fuente_descripcion: 'Wikipedia en español (CC BY-SA 4.0): https://es.wikipedia.org/wiki/Tyrannosaurus',
  medidas: { longitud_m: 12, peso_kg: 8000, altura_m: null },
  descubridor: 'Osborn',
  anio_descubrimiento: 1905,
  imagen: {
    url: 'https://upload.wikimedia.org/t.jpg',
    miniatura: 'https://upload.wikimedia.org/t-960.jpg',
    miniatura_grande: 'https://upload.wikimedia.org/t-1280.jpg',
    ancho: 1200,
    alto: 1600,
    tipo: 'fosil',
    autor: 'ScottRobertAnselmo',
    licencia: 'CC BY-SA 3.0',
    url_fuente: 'https://commons.wikimedia.org/wiki/File:T.jpg',
  },
  curiosidades: [{ texto: 'Tyrannosaurus fue nombrado por Osborn en 1905.', fuente: 'Paleobiology Database (CC BY 4.0): https://paleobiodb.org' }],
  paises: [{ iso: 'US', nombre: 'Estados Unidos', registros: 49 }],
  url_pbdb: 'https://paleobiodb.org/classic/basicTaxonInfo?taxon_no=38613',
  url_wikidata: 'https://www.wikidata.org/wiki/Q14332',
  mi_estado: null,
};
