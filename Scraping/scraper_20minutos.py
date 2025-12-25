import requests
from bs4 import BeautifulSoup
import pandas as pd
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
        "categoria": "lainformacion",   # es economia pero la pagina usa lainformacion en la URL
        "fuente": "20minutos"
    }
]


# --- FUNCIÓN PARA OBTENER NOTICIAS DESDE UNA PÁGINA ---
def obtener_noticias(url_base, categoria):
    noticias = []
    headers = {"User-Agent": "Mozilla/5.0"} # Evita bloqueos del sitio 
    respuesta = requests.get(url_base, headers=headers)
    
    # revisa si la página respondió correctamente
    if respuesta.status_code != 200:
        print("Error al acceder a la página")
        return noticias

    # parsea HTML con BeautifulSoup
    soup = BeautifulSoup(respuesta.text, "html.parser") 
    
    # selecciona enlaces que contengan la categoría en la URL
    enlaces = soup.select("main a[href*='/" + categoria + "/']") 
    urls_vistas = set() # pa evitar URLs duplicadas
    indice = 0

    # recorre todos los enlaces encontrados
    while indice < len(enlaces):
        enlace = enlaces[indice]
        indice = indice + 1
        url = enlace["href"]
        
        # convierte URLs relativas a absolutas
        if not url.startswith("http"):
            url = "https://www.20minutos.es" + url

        es_valido = True
        
        # evita URLs repetidas
        if url in urls_vistas:
            es_valido = False
            
        if es_valido:
            urls_vistas.add(url)
            noticia = obtener_texto_noticia(url, categoria) # obtiene el texto completo de la noticia
            if noticia is not None:
                noticias.append(noticia)
            time.sleep(1) # espera 1 segundo entre solicitudes para no sobrecargar el servidorxd
            
    print("Categoria:", categoria, "- Enlaces encontrados:", len(enlaces))

    return noticias # devuelve la lista de noticias obtenidas (no duplicadas ni vacias)

# --- FUNCIÓN PARA OBTENER EL TEXTO COMPLETO DE UNA NOTICIA ---
def obtener_texto_noticia(url, categoria):
    headers = {"User-Agent": "Mozilla/5.0"}
    respuesta = requests.get(url, headers=headers)
    
    if respuesta.status_code != 200:
        return None

    soup = BeautifulSoup(respuesta.text, "html.parser")

    # selecciona los párrafos de la noticia (ESTO PUDE CAMBIAR SEGUN LA ESTRUCTURA DE LA PAGINA)
    parrafos = soup.find_all("p", class_="c-paragraph")

    texto = ""
    indice = 0
    
    # concatena el texto de todos los párrafos
    while indice < len(parrafos):
        texto = texto + parrafos[indice].get_text() + " "
        indice = indice + 1
        
    texto = texto.strip() # elimina espacios al inicio y al final
    
    # si el texto está vacío, se descarta la noticia
    if texto == "":
        return None

    # obtiene el título de la noticia
    titulo = ""
    if soup.title:
        titulo = soup.title.get_text()

    return {"titulo": titulo, "texto": texto, "categoria": categoria, "url": url} # devuelve un diccionario con la noticia completa

# --- FUNCIÓN PARA GUARDAR NOTICIAS EN ARCHIVOS DE TEXTO ---
def guardar_textos(noticias, carpeta):
    # crea la carpeta si no existe
    if not os.path.exists(carpeta):
        os.makedirs(carpeta)
        
    indice = 0
    contador_archivo = 1
    
    # recorre todas las noticias y las guarda en archivos de texto
    while indice < len(noticias):
        noticia = noticias[indice]
        indice = indice + 1
        
        # guarda solo noticias válidas
        if noticia is not None and noticia["texto"].strip() != "":
            nombre_archivo = noticia["categoria"] + "_noticia_" + str(contador_archivo) + ".txt"
            ruta_txt = os.path.join(carpeta, nombre_archivo)
            archivo = open(ruta_txt, "w", encoding="utf-8")
            archivo.write(noticia["titulo"] + "\n\n")
            archivo.write(noticia["texto"])
            archivo.close()
            contador_archivo = contador_archivo + 1

# --- FUNCIÓN PARA GUARDAR NOTICIAS EN CSV ---
def guardar_csv(noticias, ruta, fuente):
    if not os.path.exists(os.path.dirname(ruta)):
        os.makedirs(os.path.dirname(ruta))
        
    datos = []
    indice = 0
    
    # recorre todas las noticias y prepara los datos para el CSV
    while indice < len(noticias):
        noticia = noticias[indice]
        indice = indice + 1
        if noticia is not None and noticia["texto"].strip() != "":
            datos.append({"fuente": fuente, "url": noticia["url"], "categoria": noticia["categoria"]})

    # crea un DataFrame de pandas y lo guarda como CSV
    df = pd.DataFrame(datos)
    df.to_csv(ruta, index=False, encoding="utf-8")
    print("CSV guardado en:", ruta)
    print("Total de noticias válidas:", len(df))

# --- EJECUCIÓN DEL SCRAPER ---
def main():
    # carpeta principal para guardar los datos
    RAIZ_PROYECTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    carpeta_data = os.path.join(RAIZ_PROYECTO, "data")

    todas_las_noticias = []

    # recorre cada categoría definida
    for categ in CATEGORIAS:
        noticias = obtener_noticias(categ["url"], categ["categoria"])
        todas_las_noticias.extend(noticias)

    guardar_textos(todas_las_noticias, carpeta_data) # guarda todas las noticias en TXT
    ruta_csv = os.path.join(carpeta_data, "noticias.csv")  # guarda todas las noticias en CSV
    guardar_csv(todas_las_noticias, ruta_csv, "20minutos")


main()