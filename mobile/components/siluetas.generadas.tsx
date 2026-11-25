// ARCHIVO GENERADO por data/scripts/generar_siluetas.py: no lo edites a mano.
// Siluetas originales de Taxodino (MIT), una por grupo y una genérica.
import type { ReactElement } from 'react';
import { Circle, Ellipse, Path, Polygon, Rect } from 'react-native-svg';

export const VIEWBOX_SILUETA = '0 0 230 140';

export const SILUETAS: Record<string, { titulo: string; formas: () => ReactElement }> = {
  teropodo: {
    titulo: "Silueta de terópodo",
    formas: () => (
      <>
      <Polygon points="88,60 6,74 88,84"/>
      <Ellipse cx="118" cy="70" rx="40" ry="22"/>
      <Path d="M146,58 L176,32 L214,34 L220,47 L202,51 L198,57 L180,59 L160,80 Z"/>
      <Polygon points="150,78 166,88 161,92 146,83"/>
      <Polygon points="96.0,80.0 114.0,82.0 109.0,106.0 114.0,127.0 122.0,130.0 100.0,130.0 99.0,106.0"/>
      <Polygon points="112.0,80.0 130.0,82.0 125.0,106.0 130.0,127.0 138.0,130.0 116.0,130.0 115.0,106.0"/>
      </>
    ),
  },
  ave: {
    titulo: "Silueta de ave primitiva",
    formas: () => (
      <>
      <Polygon points="100,70 36,92 40,100 104,82"/>
      <Polygon points="98,74 44,104 50,108 104,84"/>
      <Ellipse cx="122" cy="72" rx="28" ry="16"/>
      <Path d="M140,64 Q150,40 160,44 L170,48 L182,50 L170,55 L160,58 Q154,66 148,76 Z"/>
      <Path d="M112,64 Q90,24 60,12 Q104,22 140,58 Z"/>
      <Polygon points="118,84 116,128 124,130 124,84"/>
      <Polygon points="130,84 132,128 140,130 136,84"/>
      </>
    ),
  },
  sauropodomorfo: {
    titulo: "Silueta de saurópodo",
    formas: () => (
      <>
      <Polygon points="66,70 4,104 8,108 70,92"/>
      <Ellipse cx="110" cy="78" rx="52" ry="28"/>
      <Polygon points="138,64 198,14 212,22 160,86"/>
      <Ellipse cx="210" cy="16" rx="14" ry="7"/>
      <Rect x="74" y="94" width="14" height="36" rx="4"/>
      <Rect x="92" y="94" width="14" height="36" rx="4"/>
      <Rect x="126" y="94" width="14" height="36" rx="4"/>
      <Rect x="144" y="94" width="14" height="36" rx="4"/>
      </>
    ),
  },
  ornitopodo: {
    titulo: "Silueta de ornitópodo",
    formas: () => (
      <>
      <Polygon points="84,60 8,54 86,82"/>
      <Ellipse cx="116" cy="70" rx="42" ry="24"/>
      <Path d="M146,58 L166,38 L196,40 L214,50 L210,58 L192,56 L174,62 L158,80 Z"/>
      <Polygon points="138,82 148,122 156,122 146,80"/>
      <Polygon points="96.0,80.0 114.0,82.0 109.0,106.0 114.0,127.0 122.0,130.0 100.0,130.0 99.0,106.0"/>
      <Polygon points="112.0,80.0 130.0,82.0 125.0,106.0 130.0,127.0 138.0,130.0 116.0,130.0 115.0,106.0"/>
      </>
    ),
  },
  ceratopsio: {
    titulo: "Silueta de ceratopsio",
    formas: () => (
      <>
      <Polygon points="62,76 14,92 62,96"/>
      <Ellipse cx="104" cy="84" rx="48" ry="28"/>
      <Ellipse cx="160" cy="62" rx="20" ry="30"/>
      <Polygon points="148,66 200,72 212,86 182,98 152,94"/>
      <Polygon points="172,68 194,38 182,70"/>
      <Polygon points="160,62 180,34 168,64"/>
      <Polygon points="200,74 214,60 208,80"/>
      <Rect x="76" y="98" width="14" height="32" rx="4"/>
      <Rect x="94" y="98" width="14" height="32" rx="4"/>
      <Rect x="124" y="98" width="14" height="32" rx="4"/>
      </>
    ),
  },
  paquicefalosaurio: {
    titulo: "Silueta de paquicefalosaurio",
    formas: () => (
      <>
      <Polygon points="88,62 10,70 88,84"/>
      <Ellipse cx="118" cy="72" rx="38" ry="22"/>
      <Polygon points="144,62 168,48 178,56 156,82"/>
      <Circle cx="186" cy="44" r="16"/>
      <Polygon points="194,48 214,54 198,60"/>
      <Polygon points="148,80 162,90 158,94 144,84"/>
      <Polygon points="96.0,80.0 114.0,82.0 109.0,106.0 114.0,127.0 122.0,130.0 100.0,130.0 99.0,106.0"/>
      <Polygon points="112.0,80.0 130.0,82.0 125.0,106.0 130.0,127.0 138.0,130.0 116.0,130.0 115.0,106.0"/>
      </>
    ),
  },
  estegosaurio: {
    titulo: "Silueta de estegosaurio",
    formas: () => (
      <>
      <Polygon points="62,80 12,68 14,76 62,96"/>
      <Polygon points="20,72 8,52 28,70"/>
      <Polygon points="30,75 24,54 38,73"/>
      <Ellipse cx="110" cy="86" rx="50" ry="26"/>
      <Polygon points="156,86 194,94 196,104 158,102"/>
      <Polygon points="72,72 82,46 94,66"/>
      <Polygon points="90,64 104,32 118,60"/>
      <Polygon points="112,60 128,30 140,62"/>
      <Polygon points="134,66 148,42 156,74"/>
      <Rect x="80" y="100" width="14" height="30" rx="4"/>
      <Rect x="96" y="100" width="14" height="30" rx="4"/>
      <Rect x="130" y="100" width="14" height="30" rx="4"/>
      </>
    ),
  },
  anquilosaurio: {
    titulo: "Silueta de anquilosaurio",
    formas: () => (
      <>
      <Polygon points="60,90 20,94 20,100 60,104"/>
      <Ellipse cx="18" cy="97" rx="13" ry="10"/>
      <Ellipse cx="114" cy="94" rx="58" ry="22"/>
      <Polygon points="166,88 198,92 202,106 170,108"/>
      <Polygon points="64,86 58,74 74,82"/>
      <Polygon points="90,76 88,62 102,74"/>
      <Polygon points="120,74 122,60 132,74"/>
      <Polygon points="150,80 158,68 162,84"/>
      <Rect x="76" y="108" width="14" height="22" rx="4"/>
      <Rect x="140" y="108" width="14" height="22" rx="4"/>
      </>
    ),
  },
  ornitisquio_basal: {
    titulo: "Silueta de ornitisquio pequeño",
    formas: () => (
      <>
      <Polygon points="96,70 10,76 96,86"/>
      <Ellipse cx="122" cy="78" rx="30" ry="16"/>
      <Polygon points="142,70 162,52 170,58 150,86"/>
      <Ellipse cx="174" cy="52" rx="14" ry="8"/>
      <Polygon points="146,86 156,94 152,97 142,90"/>
      <Polygon points="104.0,90.0 118.4,91.6 114.4,110.8 118.4,127.0 124.8,130.0 107.2,130.0 106.4,110.8"/>
      <Polygon points="118.0,90.0 132.4,91.6 128.4,110.8 132.4,127.0 138.8,130.0 121.2,130.0 120.4,110.8"/>
      </>
    ),
  },
  generica: {
    titulo: "Silueta genérica de dinosaurio",
    formas: () => (
      <>
      <Polygon points="70,74 10,90 72,92"/>
      <Ellipse cx="112" cy="80" rx="46" ry="26"/>
      <Polygon points="142,68 174,40 186,48 158,86"/>
      <Ellipse cx="186" cy="42" rx="16" ry="9"/>
      <Rect x="84" y="94" width="14" height="36" rx="4"/>
      <Rect x="128" y="94" width="14" height="36" rx="4"/>
      </>
    ),
  },
};
