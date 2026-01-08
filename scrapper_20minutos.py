from pathlib import Path
from pip._vendor import requests
from bs4 import BeautifulSoup
import time
import os

# --- DEFINICIÓN DE CATEGORÍAS Y URLS BASE ---
CATEGORIAS = [
    {
        "url": "https://www.20minutos.es/deportes/",
        "categoria": "deportes",
        "fuente": "20minutos"
    },
    {
        "url": "https://www.20minutos.es/tecnologia/",
        "categoria": "tecnologia",
        "fuente": "20minutos"
    },
    {
        "url": "https://www.20minutos.es/lainformacion/",
        "categoria": "lainformacion"  # economía
    }
]

def normalizar_titulo(titulo):

    titulo = titulo.strip()
    if "|" in titulo:
        titulo = titulo.split("|")[0].strip()
    return titulo

# --- OBTIENE EL SIGUIENTE NÚMERO DISPONIBLE EN UNA CARPETA ---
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

# --- FUNCIÓN PARA OBTENER NOTICIAS DESDE UNA PÁGINA ---
def obtener_noticias(url_base, categoria):
    noticias = []
    headers = {"User-Agent": "Mozilla/5.0"}
    respuesta = requests.get(url_base, headers=headers)

    if respuesta.status_code != 200:
        print("Error al acceder a la página")
        return noticias

    soup = BeautifulSoup(respuesta.text, "html.parser")

    enlaces = soup.select("main a[href*='/" + categoria + "/']")
    urls_vistas = set()
    indice = 0

    while indice < len(enlaces):
        enlace = enlaces[indice]
        indice = indice + 1

        url = enlace["href"]
        if not url.startswith("http"):
            url = "https://www.20minutos.es" + url

        if url not in urls_vistas:
            urls_vistas.add(url)
            noticia = obtener_texto_noticia(url, categoria)
            if noticia is not None:
                noticias.append(noticia)
            time.sleep(1)

    print("Categoria:", categoria, "- Enlaces encontrados:", len(enlaces))
    return noticias

# --- FUNCIÓN PARA OBTENER TEXTO COMPLETO DE UNA NOTICIA ---
def obtener_texto_noticia(url, categoria):
    headers = {"User-Agent": "Mozilla/5.0"}
    respuesta = requests.get(url, headers=headers)

    if respuesta.status_code != 200:
        return None

    soup = BeautifulSoup(respuesta.text, "html.parser")
    parrafos = soup.find_all("p", class_="c-paragraph")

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

    return {
        "titulo": titulo,
        "texto": texto,
        "categoria": categoria,
        "url": url
    }

def check_duplicados_20minutos(titulo, categoria, carpeta_base):
    if categoria == "lainformacion":
        categoria = "economia"

    ruta_cat = os.path.join(carpeta_base, categoria)
    if not os.path.exists(ruta_cat):
        return False  # Si no hay carpeta, no hay duplicados

    archivos = [f for f in os.listdir(ruta_cat) if f.endswith(".txt") and "noticia" in f]
    i = 0
    duplicado = False

    titulo_norm = normalizar_titulo(titulo)

    while i < len(archivos) and not duplicado:
        ruta_archivo = os.path.join(ruta_cat, archivos[i])
        try:
            with open(ruta_archivo, "r", encoding="utf-8") as f:
                primera_linea = f.readline().strip()
                primera_linea_norm = normalizar_titulo(primera_linea)
                duplicado = primera_linea_norm == titulo_norm
        except Exception:
            print(f"No se pudo leer el archivo {ruta_archivo}, se ignora")
        i += 1

    return duplicado

# --- GUARDA NOTICIAS EN TXT SIN SOBRESCRIBIR ---
def guardar_textos(noticias, carpeta_base):
    if not os.path.exists(carpeta_base):
        os.makedirs(carpeta_base)

    contadores = {}

    # crear carpetas por categoría
    for cat in CATEGORIAS:
        if cat["categoria"] == "lainformacion":
            cat_real = "economia"
        else:
            cat_real = cat["categoria"]

        ruta_cat = os.path.join(carpeta_base, cat_real)
        os.makedirs(ruta_cat, exist_ok=True)

        # contar archivos existentes
        existentes = [
            f for f in os.listdir(ruta_cat)
            if f.startswith("20minutos_noticia") and f.endswith(".txt")
        ]
        contadores[cat_real] = len(existentes) + 1

    # guardar noticias
    for noticia in noticias:
        guardar = True  # booleano que controla si se guarda la noticia

        if noticia is None or noticia["texto"].strip() == "":
            guardar = False

        if noticia["categoria"] == "lainformacion":
            cat_real = "economia"
        else:
            cat_real = noticia["categoria"]

        # verificar duplicado
        if guardar and check_duplicados_20minutos(noticia["titulo"], cat_real, carpeta_base):
            guardar = False
            print(f"Noticia duplicada, se omite: {noticia['titulo']}")

        # guardar solo si guardar == True
        if guardar:
            num = contadores[cat_real]
            nombre = f"20minutos_noticia{num}.txt"
            ruta = os.path.join(carpeta_base, cat_real, nombre)

            with open(ruta, "w", encoding="utf-8") as f:
                f.write(noticia["titulo"] + "\n\n")
                f.write(noticia["texto"])

            contadores[cat_real] += 1

def check_rutas():
	ruta = Path("noticias")
	ruta.mkdir(parents=True, exist_ok=True)
	ruta = Path('noticias/20minutos')
	ruta.mkdir(parents=True, exist_ok=True)
	for cat in CATEGORIAS:
		categoria = cat['categoria']
		if categoria == 'lainformacion':
			categoria = 'economia'
		ruta = Path(f'noticias/20minutos/{categoria}')
		ruta.mkdir(parents=True, exist_ok=True)

def scrapper_20minutos():
	check_rutas()
	RAIZ_PROYECTO = os.path.dirname(os.path.abspath(__file__))

	carpeta_data = os.path.join(RAIZ_PROYECTO, "noticias", "20minutos")

	todas_las_noticias = []

	for categ in CATEGORIAS:
		noticias = obtener_noticias(categ["url"], categ["categoria"])
		todas_las_noticias.extend(noticias)

	guardar_textos(todas_las_noticias, carpeta_data)
