from pathlib import Path
from pip._vendor import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import os

URL_BASE = "https://www.larazon.es"
CATEGORIA = ["tecnologia", "deportes", "economia"]
FUENTE = "larazon"

def obtener_siguiente_numero(carpeta):
    archivos = os.listdir(carpeta)
    numeros = []

    for nombre in archivos:
        if nombre.endswith(".txt") and "noticia" in nombre:
            partes = nombre.split("noticia")
            if len(partes) > 1:
                numero = partes[1].replace(".txt", "")
                if numero.isdigit():
                    numeros.append(int(numero))

    if numeros:
        return max(numeros) + 1
    else:
        return 1

def obtener_noticias(url_base, categoria):
    noticias = []
    url_base += f'/{categoria}'
    headers = {"User-Agent": "Mozilla/5.0"}
    respuesta = requests.get(url_base, headers=headers)
    
    if respuesta.status_code != 200:
        print("Error al acceder a la página")
        return noticias

    soup = BeautifulSoup(respuesta.text, "html.parser")
    enlaces = soup.select("main a[href*='/" + categoria + "/']")
    print(f"Categoria {categoria}, enlaces encontrados: {len(enlaces)}")
    urls_vistas = set()
    indice = 0

    while indice < len(enlaces):
        enlace = enlaces[indice]
        indice = indice + 1
        url = enlace["href"]
        
        if not url.startswith("http"):
            url = "https://www.larazon.es" + url

        es_valido = True
        
        if url in urls_vistas:
            es_valido = False
            
        if es_valido:
            urls_vistas.add(url)
            noticia = obtener_texto_noticia(url, categoria)
            if noticia is not None:
                noticias.append(noticia)
            time.sleep(1)

    return noticias

def obtener_texto_noticia(url, categoria):
    headers = {"User-Agent": "Mozilla/5.0"}
    respuesta = requests.get(url, headers=headers)
    
    if respuesta.status_code != 200:
        return None

    soup = BeautifulSoup(respuesta.text, "html.parser")

    parrafos = soup.select(".article-main__content p")
    print(f"Párrafos encontrados en {url}: {len(parrafos)}")
    texto = ""
    indice = 0
    
    while indice < len(parrafos):
        texto = texto + parrafos[indice].get_text() + " "
        indice = indice + 1
        
    texto = texto.strip()
    
    if texto == "":
        return None

    titulo = ""
    if soup.title:
        titulo = soup.title.get_text()

    return {"titulo": titulo, "texto": texto, "categoria": categoria, "url": url}

def guardar_textos(noticias, carpeta_base):
    if not os.path.exists(carpeta_base):
        os.makedirs(carpeta_base)

    contadores = {}

    # crear carpetas por categoría
    for cat in CATEGORIA:
        ruta_cat = os.path.join(carpeta_base, cat)
        os.makedirs(ruta_cat, exist_ok=True)

        # contar archivos existentes
        existentes = [
            f for f in os.listdir(ruta_cat)
            if f.startswith("larazon_noticia") and f.endswith(".txt")
        ]
        contadores[cat] = len(existentes) + 1

    # guardar noticias
    for noticia in noticias:
        if noticia is None or noticia["texto"].strip() == "":
            continue

        num = contadores[noticia["categoria"]]
        nombre = f"larazon_noticia{num}.txt"
        ruta = os.path.join(carpeta_base, noticia["categoria"], nombre)

        with open(ruta, "w", encoding="utf-8") as f:
            f.write(noticia["titulo"] + "\n\n")
            f.write(noticia["texto"])

        contadores[noticia["categoria"]] += 1

""" def guardar_csv(noticias, ruta, fuente):
    if not os.path.exists(os.path.dirname(ruta)):
        os.makedirs(os.path.dirname(ruta))
        
    datos = []
    indice = 0
    
    while indice < len(noticias):
        noticia = noticias[indice]
        indice = indice + 1
        if noticia is not None and noticia["texto"].strip() != "":
            datos.append({"fuente": fuente, "url": noticia["url"], "categoria": noticia["categoria"]})

    df = pd.DataFrame(datos)
    df.to_csv(ruta, index=False, encoding="utf-8")
    print("CSV guardado en:", ruta)
    print("Total de noticias válidas:", len(df)) """

def check_rutas():
	ruta = Path("noticias")
	ruta.mkdir(parents=True, exist_ok=True)
	ruta = Path('noticias/larazon')
	ruta.mkdir(parents=True, exist_ok=True)
	for cat in CATEGORIA:
		ruta = Path(f'noticias/larazon/{cat}')
		ruta.mkdir(parents=True, exist_ok=True)

def scrapper_larazon():
	check_rutas()
	RAIZ_PROYECTO = os.path.dirname(os.path.abspath(__file__))
	todas_las_noticias = []
	for categ in CATEGORIA:
		noticias = obtener_noticias(URL_BASE, categ)
		todas_las_noticias.extend(noticias)
	carpeta_data = os.path.join(RAIZ_PROYECTO, "noticias", 'larazon')
	guardar_textos(todas_las_noticias, carpeta_data)
	"""  ruta_csv = os.path.join(carpeta_data, f"noticias_{FUENTE}.csv")
	guardar_csv(noticias, ruta_csv, FUENTE) """
