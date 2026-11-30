# Reporte final de Enlaza

Reporte de 25 páginas (carta) para entregar a los profesores: resume el proyecto y cada materia. Es un documento independiente.

## Generarlo

```bash
bash scripts/build_reporte.sh
```

No toca la aplicación ni la base de datos. Usa las cifras ya generadas (`docs/biblia/out/numeros.json`; si faltan:
`bash scripts/build_biblia.sh --numeros`, que sí necesita la base) y las capturas que ya existen. Corre en la imagen de Docker
`vela-biblia`, sin red.

| Salida (Git la ignora) | Qué es |
|---|---|
| `docs/reporte/out/reporte_enlaza.pdf` | versión sin nombres, con líneas en blanco en la portada |
| `docs/privado/reporte/reporte_enlaza.pdf` | versión con los nombres de `docs/biblia/equipo.yaml` (local) |
| `docs/reporte/out/paginas/` | una imagen por página, para revisarlas |
| `docs/reporte/out/verificacion_*.md`, `numeros_usados.csv` | revisiones y cifras usadas con su fuente |

## Reglas

- El texto está en `reporte.md`. **Ninguna cifra a mano:** `{{ clave }}`; una clave desconocida detiene la compilación y
  `build.py` rechaza dígitos escritos a mano (salvo años, fechas, artículos de ley y similares).
- Valores que no están en las cifras generadas: `datos.yaml`, cada uno con su fuente (o «supuesto»). También las referencias
  de herramientas que faltan en la lista general.
- `# Título {#id}` abre una sección en página nueva; `![Pie](ruta){.ancho|.media|.chica|.celular|.grande}` es una figura
  numerada con su fuente; `{{ grafica sirag }}` dibuja la gráfica de la simulación desde las claves.
- La compilación falla si el PDF no tiene exactamente 25 páginas, si menciona documentos internos de estudio, si falta una
  cifra, si algo sale del margen o si un archivo de Git trae los nombres del equipo.
