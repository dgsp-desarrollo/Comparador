# AGENTS.md — Comparador

**Estado**: Greenfield — spec-only, sin implementación. El README.md es la fuente de especificación. El repositorio no tiene aún package.json, requirements.txt, ni ningún archivo de configuración de build/test/lint.

## Stack definido en README

| Capa | Stack |
|------|-------|
| Frontend | React + Vite + TypeScript + Tailwind CSS |
| Backend | FastAPI + Python 3.12+ |
| Procesamiento | pandas, openpyxl, rapidfuzz, unidecode |
| Comunicación | REST API + JSON |

Nada de esto está instalado aún. La primera tarea de implementación debe incluir scaffolding.

## Arquitectura clave del README

- **Separación estricta** entre lógica de comparación y lógica de interfaz.
- Servicios reutilizables para lectura y comparación de archivos.
- Normalización pipeline: mayúsculas → quitar tildes (unidecode) → quitar caracteres especiales → quitar espacios duplicados → quitar puntuación.
- Clasificación en 4 estados: `Coincidencia Exacta`, `Coincidencia Probable`, `Revisión Manual`, `No Encontrado`.
- Exportación a Excel (.xlsx) y CSV.

## Lo que NO está en el alcance MVP

Autenticación, base de datos, historial, multi-archivo, integración externa, IA avanzada, procesamiento distribuido, roles/permisos, comparación por DPI o código de empleado.

## Plan de implementación (fases)

1. Base del proyecto — scaffold frontend + backend
2. Procesamiento de Excel — carga, lectura de hojas, detección de columnas
3. Normalización — limpiar nombres antes de comparar
4. Motor de comparación — exacta + aproximada (RapidFuzz)
5. Interfaz de resultados — tabla, filtros, búsqueda, indicadores
6. Exportación — Excel y CSV

## Herramientas de desarrollo

No hay herramientas configuradas. Al implementar, establecer:

- Frontend: `npm create vite@latest` con template React + TypeScript
- Backend: `uv venv` o `pip install -r requirements.txt` con FastAPI
- Linting/formato a definir (no especificado en README)
- No hay tests aún — definir estrategia al iniciar cada fase

## Convenciones de idioma

- README y nombres de funcionalidades en español
- Código fuente, identificadores, comentarios, mensajes de commit en inglés
- UI puede estar en español (público objetivo hispanohablante)

## OpenCode / `.atl/`

El directorio `.atl/` contiene el skill registry de OpenCode. Usar `skill-registry.md` para cargar skills relevantes (ej: `sdd-*` para el flujo de diseño/implementación).

## Comandos de desarrollo

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload          # desde backend/
# O desde la raíz:
uvicorn backend.main:app --reload

# Frontend
cd frontend
npm install
npm run dev                        # http://localhost:5174
npm run build                      # build de producción

# Verificación
curl http://localhost:8001/health  # debe devolver {"status":"ok"}
```
