import json
import os
from nltk.stem import SnowballStemmer

def inicializar_stemmer():
	try:
		stemmer = SnowballStemmer("spanish")
	except Exception as e:
		print("Error inicializando stemmer:", e)
		stemmer = None
	return stemmer

# Recibe una lista de tokens y devuelve una lista de stems
def aplicar_stemming(tokens, stemmer):
	stems = []
	indice = 0

	while indice < len(tokens):
		token = tokens[indice]
		indice = indice + 1

		# seguridad: ignorar tokens vacíos
		if token.strip() != "":
			stems.append(stemmer.stem(token))  # aplicar stemming

	return stems

# Lee el JSON tokenizado y crea un NUEVO JSON solo con stems
def procesar_noticias(ruta_entrada, ruta_salida):
	if not os.path.exists(ruta_entrada):
		print("No existe el archivo:", ruta_entrada)
		return None

	# carga noticias tokenizadas
	with open(ruta_entrada, "r", encoding="utf-8") as f:
		noticias = json.load(f)

	stemmer = inicializar_stemmer()
	if stemmer is None:
		return None

	noticias_stem = []
	indice = 0
	while indice < len(noticias):
		noticia = noticias[indice]
		indice = indice + 1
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
		noticias_stem.append(noticia_stem)

	with open(ruta_salida, "w", encoding="utf-8") as f:
		json.dump(noticias_stem, f, ensure_ascii=False, indent=2)

	print("Archivo con stemming guardado en:", ruta_salida)
	print("Total de noticias procesadas:", len(noticias_stem))

def stem_token_files(callback):
	categorias = ['deportes', 'tecnologia', 'economia']
	for cat in categorias:
		ruta_entrada = f"data/noticias_{cat}_tokenizadas.json"
		ruta_salida = f"data/noticias_{cat}_stem.json"
		procesar_noticias(ruta_entrada, ruta_salida)
	print('Stemming completado')