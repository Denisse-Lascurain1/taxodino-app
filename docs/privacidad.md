# Privacidad

!!! note "Aviso en la app"
    Desde la v0.4.0 el aviso de privacidad integral está en la app (Perfil → «Aviso de privacidad»; el
    texto vive en `mobile/lib/privacidad.ts`). Falta el correo del equipo para los derechos ARCO. Este
    documento resume los compromisos que guían el diseño.

Taxodino se diseña para cumplir con la Ley Federal de Protección de Datos Personales en Posesión de los
Particulares (LFPDPPP, México).

## Datos que se tratarán

- **De cuenta:** nombre, nombre de usuario, correo electrónico y contraseña (guardada solo como hash bcrypt).
- **De uso:** gustos del cuestionario e interacciones con los dinosaurios (vistas, búsquedas, me gusta,
  favoritos, no me interesa), para generar recomendaciones.

## Compromisos

- Los datos se usan solo para el funcionamiento de la app y sus recomendaciones; no se venden ni se ceden.
- La persona puede editar sus gustos y **borrar su cuenta desde la app**, lo que elimina sus datos.
- Nunca se guardan datos personales en el repositorio de código.
- Las métricas del modelo que se publiquen no permiten identificar a nadie.
- Los derechos ARCO (acceso, rectificación, cancelación y oposición) se podrán ejercer por el medio que
  indique el aviso definitivo.
