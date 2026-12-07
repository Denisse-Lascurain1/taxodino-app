// Configuración común de Jest: módulos nativos que no existen fuera del teléfono.
// Simulacros oficiales de cada librería (cada prueba puede reemplazarlos con jest.mock).
// Las fábricas de jest.mock no pueden usar `import`: el `require` es obligatorio aquí.
/* eslint-disable @typescript-eslint/no-require-imports */
jest.mock('@react-native-async-storage/async-storage', () =>
  require('@react-native-async-storage/async-storage/jest/async-storage-mock'),
);
jest.mock('@react-native-community/netinfo', () =>
  require('@react-native-community/netinfo/jest/netinfo-mock.js'),
);
