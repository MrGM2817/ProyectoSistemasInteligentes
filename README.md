## **ARQUITECTURA DEL PROYECTO**
```text
ProyectoSistemasInteligentes/
│
├── scraping/
│   ├── scraper.py                                       # Script para extraer noticias (20minutos-deportes-economia-tecnologia)
├── preprocesamiento/
│   │   ├── tokenizador.py
│   │   └── stemming.py
├── data/                                                # Carpeta con archivos TXT de cada noticia 
│   └── noticias_deportes_economia_tecnologia.csv        # CSV con enlaces extraídos

```