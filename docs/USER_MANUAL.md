# Manual de usuario

1. Abrir `https://127.0.0.1:18443/ui/`.
2. Iniciar sesión con Keycloak, contraseña y TOTP.
3. Elegir español, inglés, árabe o japonés; en las preferencias de visualización se puede cambiar entre tema claro, oscuro o del sistema, y entre paletas estándar o aptas para daltonismo.
4. En «Funcionamiento», elegir una familia en las pestañas del catálogo y revisar el resumen, la fórmula y los parámetros del modelo.
5. Importar un CSV desde «Datos y EDA» y revisar el resumen y el UUID del dataset.
6. En «Entrenamiento», elegir el dataset y el algoritmo; las ampliaciones incluyen modelos polinómicos, transformación logarítmica del objetivo y splines.
7. Consultar el estado del trabajo hasta completar.
8. Seleccionar un modelo propio y predecir individualmente o por lote.
9. Revisar las métricas en «Comparativa»; las métricas de los modelos ampliados se calculan sobre validación cruzada, sin consultar el test final reservado.

## Conversión de unidades y divisas

- La pestaña «Conversiones» ofrece longitud, superficie, volumen, masa, temperatura, velocidad, fuerza, presión, energía, potencia y tiempo, con selección de sistema métrico o imperial.
- Las cotizaciones de divisas se consultan automáticamente a ExchangeRate-API. La fecha de actualización y la fuente se muestran junto al resultado; las respuestas se mantienen en caché durante una hora. Si no hay conexión, se puede introducir una tasa manual indicando cuántas unidades de destino equivalen a una unidad de origen.
- Al importar, abre la configuración opcional y elige explícitamente las columnas y conversiones que correspondan. Las columnas no seleccionadas no cambian. Para importes monetarios, selecciona también la divisa objetivo; una tasa manual puede configurarse por columna.
- El CSV original se conserva y el entrenamiento utiliza una copia normalizada. Las conversiones aplicadas y las unidades de destino quedan registradas con el dataset y el modelo. Introduce predicciones en las unidades declaradas para ese modelo; revisa la etiqueta de cada variable antes de enviar.

No introducir datos personales ni compartir contraseñas, tokens o secretos TOTP.
