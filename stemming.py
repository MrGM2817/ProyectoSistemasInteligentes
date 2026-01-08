import json
import os
from nltk.stem import SnowballStemmer

# --- INICIALIZAR STEMMER ---
# Crea y devuelve un objeto SnowballStemmer para español
def inicializar_stemmer():
	try:
		stemmer = SnowballStemmer("spanish")  # inicializa el stemmer en español
	except Exception as e:
		print("Error inicializando stemmer:", e)
		stemmer = None
	return stemmer


# --- APLICAR STEMMING A UNA LISTA DE TOKENS ---
# Recibe una lista de tokens y devuelve una lista de stems
def aplicar_stemming(tokens, stemmer):
	stems = []  # lista donde se guardan los stems
	indice = 0

	while indice < len(tokens):
		token = tokens[indice]
		indice = indice + 1

		# seguridad: ignorar tokens vacíos
		if token.strip() != "":
			stems.append(stemmer.stem(token))  # aplicar stemming

	return stems


# --- PROCESAR TODAS LAS NOTICIAS ---
# Lee el JSON tokenizado y crea un NUEVO JSON solo con stems
def procesar_noticias(ruta_entrada, ruta_salida):
	# comprueb que existe el archivo de entrada
	if not os.path.exists(ruta_entrada):
		print("No existe el archivo:", ruta_entrada)
		return None

	# carga noticias tokenizadas
	with open(ruta_entrada, "r", encoding="utf-8") as f:
		noticias = json.load(f)

	# inicializa stemmer
	stemmer = inicializar_stemmer()
	if stemmer is None:
		return None

	# lista nueva SOLO para resultados de stemming
	noticias_stem = []

	indice = 0
	while indice < len(noticias):
		noticia = noticias[indice]
		indice = indice + 1

		# crea un nuevo diccionario solo con lo necesario
		noticia_stem = {
			"id": noticia.get("id"),
			"stems_titulo": aplicar_stemming(
				noticia.get("tokens_titulo", []),
				stemmer
			),
			"stems_cuerpo": aplicar_stemming(
				noticia.get("tokens_cuerpo", []),
				stemmer
			)
		}

		# añadir a la lista final
		noticias_stem.append(noticia_stem)

	# guardar SOLO el resultado del stemming
	with open(ruta_salida, "w", encoding="utf-8") as f:
		json.dump(noticias_stem, f, ensure_ascii=False, indent=2)

	print("Archivo con stemming guardado en:", ruta_salida)
	print("Total de noticias procesadas:", len(noticias_stem))


# --- EJECUCIÓN ---
# Define rutas de entrada y salida y lanza el proceso
def stem_token_files():
	categorias = ['deportes', 'tecnologia', 'economia']
	for cat in categorias:
		ruta_entrada = f"data/noticias_{cat}_tokenizadas.json"
		ruta_salida = f"data/noticias_{cat}_stem.json"
		procesar_noticias(ruta_entrada, ruta_salida)
	print('Stemming completado')