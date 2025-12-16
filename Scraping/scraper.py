import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import os

# --- CONFIGURACIAONN: solo cambiar estas variables ---
URL_BASE = "https://www.20minutos.es/deportes"
CATEGORIA = "deportes"
FUENTE = "20minutos"

# Función para obtener noticias de una página web
def obtener_noticias(url_base, categoria):
    noticias = []
    headers = {"User-Agent": "Mozilla/5.0"}
    respuesta = requests.get(url_base, headers=headers)
    
    # revisa si la página respondió correctamente
    if respuesta.status_code != 200:
        print("Error al acceder a la página")
        return noticias

    soup = BeautifulSoup(respuesta.text, "html.parser") # parsea el HTML con BeautifulSoup
    
    enlaces = soup.select("main a[href*='/" + categoria + "/']") # selecciona enlaces que contengan la categoria en la URL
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

    return noticias # devuelve la lista de noticias obtenidas (no duplicadas ni vacias)

# Función para obtener el texto completo de una noticia a partir de su URL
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

# Función para guardar las noticias en archivos de texto
def guardar_textos(noticias, carpeta):
    if not os.path.exists(carpeta):
        os.makedirs(carpeta)
        
    indice = 0
    contador_archivo = 1
    
    # recorre todas las noticias y las guarda en archivos de texto
    while indice < len(noticias):
        noticia = noticias[indice]
        indice = indice + 1
        
        # guarda solo noticias no vacías
        if noticia is not None and noticia["texto"].strip() != "":
            nombre_archivo = "noticia_" + str(contador_archivo) + ".txt"
            ruta_txt = os.path.join(carpeta, nombre_archivo)
            archivo = open(ruta_txt, "w", encoding="utf-8")
            archivo.write(noticia["titulo"] + "\n\n")
            archivo.write(noticia["texto"])
            archivo.close()
            contador_archivo = contador_archivo + 1

# Función para guardar las noticias en un CSV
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

# Ejecución
def main():
    RAIZ_PROYECTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    noticias = obtener_noticias(URL_BASE, CATEGORIA)
    carpeta_data = os.path.join(RAIZ_PROYECTO, "data")
    guardar_textos(noticias, carpeta_data)
    ruta_csv = os.path.join(carpeta_data, "noticias.csv")
    guardar_csv(noticias, ruta_csv, FUENTE)

main()