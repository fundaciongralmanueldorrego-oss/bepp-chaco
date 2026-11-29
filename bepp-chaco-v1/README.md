# BEPP — Banco de Experiencias de Políticas Públicas

Herramienta independiente. 12 fichas iniciales de intervenciones o síntesis de evaluaciones, no predicciones locales. El catálogo conserva costos originales, métodos, resultados y limitaciones. Las hipótesis de adaptación no son resultados evaluados.

## Instalación
1. Crear repositorio `bepp-chaco`, rama main. Descomprimir `bepp-chaco-v1.zip` y subir su contenido. La configuración siguiente admite también que se suba la carpeta exterior `bepp-chaco-v1`.
2. Cloudflare Pages: framework None, root directory vacío, build command `if [ -f public/index.html ]; then cp -R public dist; else cp -R bepp-chaco-v1/public dist; fi`, output directory `dist`. Sin variables. Este comando supone que no existe un directorio dist en el repositorio; no se incluye uno.
3. Verificar en GitHub la ruta `.github/workflows/bepp-sync.yml` en la raíz del repositorio. Si no está, crearla con el contenido de `ACTIVAR-AUTOMATIZACION.txt`. El workflow detecta las dos estructuras anteriores. Se ejecuta al crear/modificar el workflow y diariamente a las 10:47 de Argentina.
4. Revisar la primera ejecución y verificar que la página publique los datos. Si commits de GitHub Actions no disparan despliegue de Pages, configurar un deploy hook en Pages y guardar su URL como secreto `CF_DEPLOY_HOOK` del repositorio. Nunca publicar el hook.

## Integración
- `data/experiences.json`: schema_version 1, items de experiencias documentadas. Es la única fuente del motor de informes. Cada ficha incluye id, title, country, territory, period, topics, problem, intervention, method, results, cost, limitations, adaptation, source, url, evidence_status y reviewed_at. La exportación JSON incluye filtros, consulta y fichas seleccionadas.
- `data/candidates.json`: referencias nuevas; no son evaluaciones comprobadas y no se exportan como evidencia.
- `data/status.json`: estado de salud, última consulta, resultados por fuente y recuentos para SIC.
- `data/sources.json`: fuentes activas y pendientes.

## Actualización
Cuatro recolectores de referencias: J-PAL, Banco Mundial, BID vía Crossref y CIPPEC. No descargan documentos completos ni promueven automáticamente referencias. SIEMPRO y CEPAL quedan como fuentes de consulta manual; para cosecha de CEPAL consultar condiciones de la biblioteca. No hay servicios pagos, D1 ni Apps Script. La recolección es acotada y no exhaustiva. Se conserva lo anterior si falla una fuente. No se desactiva TLS. Revisar cada nueva experiencia y sus derechos de uso antes de añadirla a experiences.json; no ejecutar seed.py sobre un catálogo actualizado, porque restablece el catálogo inicial.

Pruebas locales: Python unitarias con respuestas simuladas; interfaz Chromium con búsquedas, filtros, exportación y viewport móvil. Ejecución real de conectores y despliegue aún pendientes.
