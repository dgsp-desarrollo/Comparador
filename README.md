# 12. Alcance Inicial (MVP)

La primera versión del sistema debe enfocarse exclusivamente en resolver el problema principal de comparación de personal entre dos archivos Excel.

## Funcionalidades Incluidas

### Carga de Archivos

* Subir archivo Excel del Sistema Viejo.
* Subir archivo Excel del Sistema Nuevo.

### Selección de Columnas

* Permitir seleccionar la columna que contiene los nombres en cada archivo.
* No asumir nombres de columnas fijos.

### Normalización de Datos

Antes de comparar los nombres, el sistema deberá:

* Convertir texto a mayúsculas.
* Eliminar tildes.
* Eliminar caracteres especiales.
* Eliminar espacios duplicados.
* Eliminar puntuación innecesaria.
* Estandarizar formatos de nombres.

### Comparación Inteligente

Implementar búsqueda utilizando:

* Coincidencia exacta.
* Coincidencia aproximada mediante RapidFuzz.

### Clasificación

Los resultados deben clasificarse en:

* Coincidencia Exacta.
* Coincidencia Probable.
* Revisión Manual.
* No Encontrado.

### Visualización

Mostrar una tabla con:

* Nombre Sistema Viejo.
* Mejor Coincidencia Sistema Nuevo.
* Porcentaje de Similitud.
* Estado.

### Exportación

Permitir exportar resultados en:

* Excel (.xlsx)
* CSV

---

# 13. Funcionalidades Fuera del Alcance Inicial

Las siguientes características no deben desarrollarse en la primera versión:

* Autenticación de usuarios.
* Base de datos.
* Historial de comparaciones.
* Comparación de múltiples archivos simultáneamente.
* Integración con sistemas externos.
* Inteligencia Artificial avanzada.
* Procesamiento distribuido.
* Gestión de roles y permisos.
* Comparación por DPI o código de empleado.

Estas funcionalidades podrán evaluarse para versiones futuras.

---

# 14. Plan de Implementación

## Fase 1 - Base del Proyecto

Objetivo:

Construir la estructura inicial de la aplicación.

Tareas:

* Crear proyecto Frontend.
* Crear proyecto Backend.
* Configurar entorno de desarrollo.
* Configurar manejo de archivos.

Entregable:

Aplicación ejecutándose localmente.

---

## Fase 2 - Procesamiento de Excel

Objetivo:

Leer correctamente ambos archivos.

Tareas:

* Implementar carga de archivos.
* Leer hojas de Excel.
* Detectar columnas.
* Validar formato.

Entregable:

Visualización previa de datos cargados.

---

## Fase 3 - Normalización

Objetivo:

Estandarizar nombres antes de comparar.

Tareas:

* Remover tildes.
* Remover símbolos.
* Limpiar espacios.
* Convertir a mayúsculas.

Entregable:

Conjunto de datos normalizado.

---

## Fase 4 - Motor de Comparación

Objetivo:

Implementar lógica principal.

Tareas:

* Coincidencia exacta.
* Coincidencia aproximada.
* Selección de mejor resultado.
* Clasificación automática.

Entregable:

Motor funcional de comparación.

---

## Fase 5 - Interfaz de Resultados

Objetivo:

Presentar información al usuario.

Tareas:

* Tabla de resultados.
* Filtros.
* Búsqueda.
* Indicadores visuales.

Entregable:

Resultados interpretables y fáciles de revisar.

---

## Fase 6 - Exportación

Objetivo:

Generar archivos descargables.

Tareas:

* Exportar Excel.
* Exportar CSV.

Entregable:

Reporte descargable.

---

# 15. Stack Tecnológico Recomendado

## Frontend

* React
* Vite
* TypeScript
* Tailwind CSS

## Backend

* FastAPI
* Python 3.12+

## Librerías de Procesamiento

* pandas
* openpyxl
* rapidfuzz
* unidecode

## Formato de Comunicación

* REST API
* JSON

---

# 16. Consideraciones para OpenCode

Durante la implementación:

* Priorizar simplicidad sobre complejidad.
* Mantener arquitectura modular.
* Evitar sobreingeniería.
* Documentar funciones importantes.
* Separar claramente lógica de comparación y lógica de interfaz.
* Utilizar TypeScript en el frontend.
* Crear servicios reutilizables para lectura y comparación de archivos.
* Preparar el proyecto para futuras ampliaciones sin implementarlas inicialmente.

El objetivo principal es entregar una herramienta funcional, rápida y precisa para identificar discrepancias de personal entre el Sistema Viejo y el Sistema Nuevo.
