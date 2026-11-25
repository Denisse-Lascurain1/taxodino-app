# Base de datos

PostgreSQL en Neon. La migración inicial (v0.2.0) crea **todo** el esquema, activa las extensiones
`vector` (pgvector) y `pg_trgm`, y crea un índice trigram sobre `dinosaurios.nombre` y
`dinosaurios.nombre_cientifico` para la búsqueda tolerante a errores.

## Diagrama entidad-relación

```mermaid
erDiagram
    periodos ||--o{ dinosaurios : "tiene"
    dietas ||--o{ dinosaurios : "tiene"
    dinosaurios ||--o{ registros_fosiles : "tiene"
    paises ||--o{ registros_fosiles : "ubica"
    dinosaurios ||--o{ curiosidades : "tiene"
    dinosaurios ||--o{ imagenes : "tiene"
    usuarios ||--o{ preferencias_usuario : "declara"
    usuarios ||--o{ refresh_tokens : "posee"
    usuarios ||--o{ favoritos : "marca"
    dinosaurios ||--o{ favoritos : "es marcado"
    usuarios ||--o{ interacciones : "genera"
    dinosaurios ||--o{ interacciones : "recibe"
    usuarios ||--o{ recomendaciones : "recibe"
    dinosaurios ||--o{ recomendaciones : "es recomendado"
    modelos ||--o{ recomendaciones : "produce"

    periodos {
        int id PK
        string nombre
        float inicio_ma
        float fin_ma
    }
    dietas {
        int id PK
        string nombre
    }
    paises {
        int id PK
        string nombre
        string iso
        string continente
        float lat
        float lng
    }
    dinosaurios {
        int id PK
        string nombre
        string nombre_cientifico UK
        string grupo "teropodo | ave | sauropodomorfo | ..."
        int periodo_id FK
        int dieta_id FK
        float longitud_m
        float peso_kg
        float altura_m
        text descripcion
        string fuente_descripcion
        string wikidata_id UK
        int pbdb_id UK
        string especie_tipo "solo si una fuente la da"
        string[] especies "especies válidas (PBDB)"
        text texto_busqueda "especies completas y abreviadas"
        string descubridor
        int anio_descubrimiento
        jsonb fuentes "atribución por campo"
        vector embedding "vector(64)"
    }
    registros_fosiles {
        int id PK
        int dinosaurio_id FK
        int pais_id FK
        float lat
        float lng
        string formacion
        float edad_ma
        int paleodb_id
    }
    curiosidades {
        int id PK
        int dinosaurio_id FK
        text texto
        string fuente
    }
    imagenes {
        int id PK
        int dinosaurio_id FK
        string url
        string miniatura
        string autor
        string licencia
        string url_fuente
        bool es_principal
    }
    usuarios {
        int id PK
        string nombre
        string username UK
        string email UK
        string password_hash
        string rol "usuario | admin"
        bool email_verificado
        bool es_sintetico
        datetime created_at
    }
    preferencias_usuario {
        int usuario_id PK, FK
        string tipo PK "dieta | periodo | grupo | region"
        string valor PK
    }
    refresh_tokens {
        int id PK
        int usuario_id FK
        string token_hash
        datetime expira
        bool revocado
    }
    favoritos {
        int usuario_id PK, FK
        int dinosaurio_id PK, FK
        datetime created_at
    }
    interacciones {
        int id PK
        int usuario_id FK
        int dinosaurio_id FK
        string tipo "vista | busqueda | me_gusta | favorito | no_me_interesa"
        int duracion_seg
        datetime created_at
    }
    modelos {
        string version PK
        datetime fecha_entrenamiento
        jsonb metricas
        bool activo
    }
    recomendaciones {
        int usuario_id FK
        int dinosaurio_id FK
        float score
        string explicacion
        string modelo_version FK
    }
```

## Migraciones

| Revisión | Contenido |
|---|---|
| `0001` | Extensiones `vector` y `pg_trgm`, las 14 tablas e índices trigram |
| `0002` | `preferencias_usuario.tipo` solo admite dieta, periodo, grupo y región ([ADR-0009](adr/0009-cuestionario-por-grupo-en-lugar-de-tamano.md)) |
| `0003` | Tabla `tokens_correo` y un estado (me gusta, favorito, no me interesa) por usuario, dinosaurio y tipo |
| `0004` | Extensión `unaccent`, función `normalizar_nombre` e índice trigram para la búsqueda ([ADR-0013](adr/0013-busqueda-difusa-normalizada.md)) |
| `0005` | `especie_tipo`, `especies` y `texto_busqueda` en `dinosaurios`, con su índice trigram |

## Grupos de tablas

- **Catálogos:** `periodos`, `dietas`, `paises`.
- **Dinosaurios:** `dinosaurios`, `registros_fosiles`, `curiosidades`, `imagenes`.
- **Usuarios:** `usuarios`, `preferencias_usuario`, `refresh_tokens`, `favoritos`.
- **Recomendaciones:** `interacciones`, `modelos`, `recomendaciones`.

## Respaldos

Neon guarda el historial para restaurar a un punto en el tiempo (el periodo depende del plan). Además, antes
de cada versión se recomienda un respaldo manual con `pg_dump` de la rama `main`, guardado **fuera** del
repositorio porque contiene datos personales. El procedimiento detallado se documenta en los manuales.
