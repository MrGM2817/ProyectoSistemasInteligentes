import json
import os
import nltk
from nltk.stem import SnowballStemmer

# --- INICIALIZAR STEMMER ---
# Crea y devuelve un objeto SnowballStemmer para español
def inicializar_stemmer():
    try:
        stemmer = SnowballStemmer("spanish") # inicializa el stemmer en español
    except Exception as e:
        print("Error inicializando stemmer:", e)
        stemmer = None
    return stemmer


# --- APLICAR STEMMING A UNA LISTA DE TOKENS ---
# Recibe una lista de tokens y aplica stemming a cada uno
def aplicar_stemming(tokens, stemmer):
    stems = [] # lista donde se guardarán los stems
    indice = 0

    while indice < len(tokens):
        token = tokens[indice]
        indice = indice + 1

        # solo procesar tokens no vacíos
        if token.strip() != "":
            stems.append(stemmer.stem(token)) # aplica stemming y añade a la lista

    return stems


# --- PROCESAR TODAS LAS NOTICIAS ---
# Lee el JSON de entrada, aplica stemming a título y cuerpo de cada noticia y guarda en salida
def procesar_noticias(ruta_entrada, ruta_salida):
    if not os.path.exists(ruta_entrada):
        print("No existe el archivo:", ruta_entrada)
        return None

    # carga noticias tokenizadas desde archivo JSON
    with open(ruta_entrada, "r", encoding="utf-8") as f:
        noticias = json.load(f)

    # inicializar stemmer
    stemmer = inicializar_stemmer()
    if stemmer is None:
        return None

    # recorrer cada noticia y aplicar stemming a título y cuerpo
    indice = 0
    while indice < len(noticias):
        noticia = noticias[indice]
        indice = indice + 1

        noticia["stems_titulo"] = aplicar_stemming(
            noticia.get("tokens_titulo", []), # lista de tokens del título
            stemmer
        )

        noticia["stems_cuerpo"] = aplicar_stemming(
            noticia.get("tokens_cuerpo", []), # lista de tokens del cuerpo
            stemmer
        )

    # guardar las noticias procesadas en un nuevo archivo JSON
    with open(ruta_salida, "w", encoding="utf-8") as f:
        json.dump(noticias, f, ensure_ascii=False, indent=2)

    print("Archivo con stemming guardado en:", ruta_salida)
    print("Total de noticias procesadas:", len(noticias))


# --- EJECUCIÓN ---
# Define rutas de entrada y salida y ejecuta el procesamiento
def main():
    ruta_entrada = "data/noticias_tokenizadas.json"
    ruta_salida = "data/noticias_stem.json"
    procesar_noticias(ruta_entrada, ruta_salida)


main()
