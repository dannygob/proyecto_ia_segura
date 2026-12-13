# Backlog inicial - Sesion 1

## Funciones de negocio

1. Importar y validar CSV.
2. Configurar exploracion y preparacion.
3. Entrenar y comparar experimentos.
4. Registrar modelos y mostrar metricas/residuos.
5. Predecir individualmente y por lotes.

## Historias de usuario

### US-01 - Importar datos

**Como** analista,
**quiero** importar un CSV sinteticamente valido,
**para** crear un dataset con propietario y procedencia.

- Dado un archivo valido y una identidad autenticada, cuando lo importe, entonces se crea un dataset propio y se muestra su resumen.
- Dado un archivo vacio, codificacion invalida, columna duplicada o objetivo inexistente, cuando lo importe, entonces se rechaza con un error comprensible.
- Dado un archivo ajeno, cuando consulte o elimine, entonces recibe 403/404 segun la politica definida sin revelar existencia.

### US-02 - Preparar y entrenar

**Como** analista,
**quiero** elegir objetivo y predictores,
**para** iniciar un entrenamiento reproducible.

- Dado un CSV propio, cuando seleccione una configuracion permitida, entonces se crea un trabajo con UUID y estado pendiente.
- Dado un propietario distinto al enviado por el navegador, cuando inicie el trabajo, entonces el servidor conserva la identidad validada.
- Dado un limite excedido, cuando configure el trabajo, entonces se rechaza sin ejecutar ni reservar recursos innecesarios.

### US-03 - Comparar experimentos

**Como** analista,
**quiero** comparar los once regresores,
**para** seleccionar un modelo con evidencia.

- Dado un conjunto de experimentos propios y completados, cuando compare, entonces puede ver MAE, MSE, RMSE, R2 y residuos.
- Dado un experimento ajeno, cuando consulte, entonces no se devuelve el recurso.
- Dado un objetivo constante o una particion invalida, cuando evalua, entonces obtiene un error verificable y accionable.

### US-04 - Registrar y predecir

**Como** analista,
**quiero** registrar y usar un modelo propio,
**para** realizar predicciones con unidades conocidas.

- Dado un modelo registrado propio, cuando solicite una prediccion individual, entonces recibe valor, unidades y version.
- Dado un lote valido, cuando solicite prediccion por lotes, entonces recibe una respuesta con numero de filas y procedencia.
- Dado un modelo ajeno o entrada fuera del contrato, cuando prediga, entonces se rechaza.

### US-05 - Acceso administrativo

**Como** administrador,
**quiero** gestionar permisos,
**para** mantener roles sin leer automaticamente datasets privados.

- Dado un administrador, cuando consulte permisos, entonces puede cambiar roles mediante operacion autorizada.
- Dado un lector, cuando intente cambiar permisos o entrenar, entonces recibe denegacion.
- Dado un analista, cuando consulte otro usuario, entonces solo accede a recursos propios o compartidos.

## Matriz de roles

| Operacion | Lector | Analista | Administrador |
|---|---|---|---|
| Consultar recurso propio | Si | Si | Segun permiso explicito |
| Importar CSV | No | Si | No por defecto |
| Entrenar/comparar | No | Si | No por defecto |
| Predecir | Si sobre recursos propios | Si sobre recursos propios | Segun permiso explicito |
| Gestionar roles | No | No | Si |

## Criterios obligatorios de Sesion 1

- El backlog contiene las cinco funciones y los tres roles.
- El diagrama distingue navegador, proxy, API/BFF, identidad, datos y almacenamiento.
- Cada historia incluye actor, accion, beneficio y resultado observable.
- El propietario deriva de identidad validada en servidor.
- Los limites de confianza y amenazas principales estan documentados.
- La decision arquitectonica inicial queda registrada en ADR-001.

