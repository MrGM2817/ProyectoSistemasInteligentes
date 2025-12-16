import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import os


# Función para obtener noticias de una página web
def obtener_noticias(url_base, categoria):
    noticias = []

    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    respuesta = requests.get(url_base, headers=headers)

    if respuesta.status_code != 200:
        print("Error al acceder a la página")
        return noticias

    soup = BeautifulSoup(respuesta.text, "html.parser")

    #esto pa ajustar a la web específica
    enlaces = soup.select("main a[href*='/deportes/']")
    urls_vistas = set()
    indice = 0

    while indice < len(enlaces):
        enlace = enlaces[indice]
        indice = indice + 1
        url = enlace["href"]

        # Convertir URLs relativas a absolutas
        if not url.startswith("http"):
            url = "https://www.20minutos.es" + url

        # Validar que sea un enlace completo de deportes y no repetido
        es_valido = True
        if "/deportes/" not in url:
            es_valido = False
        if url in urls_vistas:
            es_valido = False

        if es_valido:
            urls_vistas.add(url)
            noticia = obtener_texto_noticia(url, categoria)
            if noticia is not None:
                noticias.append(noticia)
            time.sleep(1)


    return noticias

# Función para obtener el texto completo de una noticia
def obtener_texto_noticia(url, categoria):
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    respuesta = requests.get(url, headers=headers)

    if respuesta.status_code != 200:
        return None

    soup = BeautifulSoup(respuesta.text, "html.parser")

    # selector, se ajusta según la web
    parrafos = soup.find_all("p", class_="c-paragraph")  # ejem para 20minutos deportes

    texto = ""
    indice = 0

    # recorre los párrafos y se contruye el texto completo
    while indice < len(parrafos):
        texto = texto + parrafos[indice].get_text() + " "
        indice = indice + 1

    texto = texto.strip()
    
    # if len(texto) < 300:
    #     return None

    titulo = ""
    if soup.title:
        titulo = soup.title.get_text()

    return {
        "titulo": titulo,
        "texto": texto,
        "categoria": categoria,
        "url": url
    }

# Función para guardar las noticias en archivos de texto
def guardar_textos(noticias, carpeta):
    if not os.path.exists(carpeta):
        os.makedirs(carpeta)

    indice = 0
    contador_archivo = 1
    
    # recorre las noticias y las guarda en archivos de texto
    while indice < len(noticias):
        noticia = noticias[indice]
        indice = indice + 1

        # solo guarda si el texto no está vacío
        if noticia is not None and noticia["texto"].strip() != "":
            nombre_archivo = "noticia_" + str(contador_archivo) + ".txt"
            ruta_txt = os.path.join(carpeta, nombre_archivo)
            archivo = open(ruta_txt, "w", encoding="utf-8")
            archivo.write(noticia["titulo"] + "\n\n")
            archivo.write(noticia["texto"])
            archivo.close()
            contador_archivo = contador_archivo + 1
            
# Función para guardar las noticias en un archivo CSV
def guardar_csv(noticias, ruta, fuente):
    carpeta = os.path.dirname(ruta)

    # crea carpeta si no existe
    if not os.path.exists(carpeta):
        os.makedirs(carpeta)

    datos = []
    indice = 0
    # recorre las noticias y prepara los datos para el CSV
    while indice < len(noticias):
        noticia = noticias[indice]
        indice = indice + 1
        # solo agrega noticias válidas
        if noticia is not None and noticia["texto"].strip() != "":
            datos.append({"fuente": fuente, "url": noticia["url"], "categoria": noticia["categoria"]})

    df = pd.DataFrame(datos)
    df.to_csv(ruta, index=False, encoding="utf-8")
    print("CSV guardado con EXito en: " + ruta)
    print("Total de Noticias Encontradas: " + str(len(df)) + " noticias") # Solo las valdias osea sin repteidas etc


# Función principal
def main():
    
    RAIZ_PROYECTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) # ruta raíz del proyecto
    
    url = "https://www.20minutos.es/deportes"  # ejemplo
    categoria = "deportes"
    fuente = "20minutos"

    noticias = obtener_noticias(url, categoria)
    carpeta_data = os.path.join(RAIZ_PROYECTO, "data")
    guardar_textos(noticias, carpeta_data)
    
    # 
    ruta_csv = os.path.join(carpeta_data, "noticias_deportes.csv")
    guardar_csv(noticias, ruta_csv, fuente)


main()