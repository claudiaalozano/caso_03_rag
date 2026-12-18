# Un JSON por documento

La salida predeterminada de Wikipedia y PDF contiene un JSON por artículo o archivo,
con una lista sections dentro. Las relaciones parent_section_id, section_path y
section_level describen la jerarquía cuando se ha podido recuperar. Los PDF incluyen
las páginas y sus intervalos de texto. La estructura no disponible no se inventa.

Los inventarios, estados y resúmenes son archivos de control separados. No son
documentos adicionales del corpus. Los archivos antiguos de sections no se borran.
Solo se vuelven a generar si se solicita --secciones-separadas.

Desde la raíz del proyecto y con el entorno activo:

```powershell
python -u -m src.ingestion.wikipedia_structured --descargar --solo-articulos --workers 2
python -u -m src.preprocessing.pdf_structure
python -u -m src.preprocessing.extract_fuentes_catalogo --grupo web_federalreservehistory
```

Wikipedia reanuda las descargas pendientes y guarda los JSON en
data/processed/structured/wikipedia/documents. --actualizar solo debe usarse cuando
se quiera consultar de nuevo las revisiones vigentes. La extracción filtra referencias,
notas y elementos de navegación. Conserva la jerarquía de las secciones retenidas.

Los PDF se guardan en data/processed/structured/pdf/documents. Los ensayos HTML del
catálogo se guardan en data/experiments/fuentes_catalogo/json/web_federalreservehistory.
Las series estadísticas continúan en su circuito tabular.

Se ha ejecutado una prueba local con Bretton Woods system y un PDF de tres páginas.
El artículo conserva 50 secciones. El PDF conserva íntegramente el texto de las tres
páginas y marca su jerarquía como no disponible. Ninguno creó JSON de secciones.
Los scripts y resultados de esa prueba puntual se retiraron durante la limpieza
del repositorio; no forman parte del pipeline actual.
