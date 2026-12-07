# 📦 Vale de salida de almacén

App de Streamlit para llenar e imprimir vales de salida de almacén.

- **Logo:** sube el logo de tu empresa (PNG, JPG, SVG o WEBP). Si no subes uno, aparece un recuadro de ejemplo.
- **Uno o varios días:** el vale puede servir para un solo día o para un rango de fechas (con opción de contar solo días hábiles, hasta 31 días). Un vale de varios días incluye un **registro de salidas por día**: un renglón por fecha para anotar hora, artículos o cantidad y las firmas de almacén, de quien recibe y de vigilancia.
- Folio, solicitante, departamento, centro de costo, destino, vehículo, motivo de salida, con o sin retorno, tabla de materiales y firmas.
- Lo descargas como HTML listo para imprimir en tamaño carta o guardar como PDF desde el navegador.

### Cómo correrlo

```
pip install -r requirements.txt
streamlit run streamlit_app.py
```
