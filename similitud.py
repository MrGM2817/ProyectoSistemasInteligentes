from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from nltk.stem import SnowballStemmer
import json
import re

def exists_noticias(categoria):
	return Path('data').exists() and Path('data').is_dir() and Path(f'data/noticias_{categoria}_stem.json').exists() and Path(f'data/noticias_{categoria}_stem.json').is_file()

def inicializar_stemmer():
	try:
		stemmer = SnowballStemmer("spanish")
	except Exception as e:
		print("Error inicializando stemmer:", e)
		stemmer = None
	return stemmer

def aplicar_stemming(tokens, stemmer):
	stems = []
	indice = 0

	while indice < len(tokens):
		token = tokens[indice]
		indice = indice + 1

		if token.strip() != "":
			stems.append(stemmer.stem(token))

	return stems

def search_by_query(q_search: str, categoria):
	if not exists_noticias(categoria):
		return 'No hay noticias descargadas aún'
	with open(f'data/noticias_{categoria}_stem.json', 'r', encoding='utf-8') as file:
		noticias = json.load(file)

	corpus = []
	names = []
	for noticia in noticias:
		names.append(noticia['id'])
		corpus.append(" ".join(noticia['stems_titulo']) + " " + " ".join(noticia['stems_cuerpo']))

	vectorizer = TfidfVectorizer(
		min_df=2,
		max_df=0.85,
		norm="l2"
	)

	docs = vectorizer.fit_transform(corpus)

	stemmer = inicializar_stemmer()
	if stemmer != None:
		query = aplicar_stemming(q_search.split(), stemmer)
		query = " ".join(query)

		query_vec = vectorizer.transform([query])
		scores = cosine_similarity(query_vec, docs)[0]
		i = 0
		score_tuples = []
		for score in scores:
			if 'elpais' in names[i]:
				name = 'El País'
			elif '20minutos' in names[i]:
				name = '20 Minutos'
			elif 'larazon' in names[i]:
				name = 'La Razón'
			scr_round = round(score, 3)
			if scr_round > 0:
				score_tuples.append(tuple([name, re.search(r'_noticia(\d+)', names[i]).group(1), scr_round]))
			i += 1
		if len(score_tuples) == 0:
			return 'No hay coincidencias con tu búsqueda'
		sorted_scores = sorted(score_tuples, key=lambda item: item[2], reverse=True)
		return sorted_scores
	else:
		return None

def search_by_doc_reference(doc_id, categoria):
	if not exists_noticias(categoria):
		return 'No hay noticias descargadas aún'
	with open(f'data/noticias_{categoria}_stem.json', 'r', encoding='utf-8') as file:
		noticias = json.load(file)

	corpus = []
	names = []
	doc_idx = -1
	i = 0
	for noticia in noticias:
		names.append(noticia['id'])
		if doc_id == noticia['id']:
			doc_idx = i
		corpus.append(" ".join(noticia['stems_titulo']) + " " + " ".join(noticia['stems_cuerpo']))
		i += 1
	
	if doc_idx == -1:
		return 'Documento no encontrado'

	vectorizer = TfidfVectorizer(
		min_df=2,
		max_df=0.85,
		norm="l2"
	)

	docs = vectorizer.fit_transform(corpus)
	scores = cosine_similarity(docs[doc_idx], docs)[0]
	i = 0
	score_tuples = []
	for score in scores:
		if 'elpais' in names[i]:
			name = 'El País'
		elif '20minutos' in names[i]:
			name = '20 Minutos'
		elif 'larazon' in names[i]:
			name = 'La Razón'
		scr_round = round(score, 3)
		if scr_round > 0:
			score_tuples.append(tuple([name, re.search(r'_noticia(\d+)', names[i]).group(1), scr_round]))
		i += 1
	if len(score_tuples) == 0:
		return 'No hay coincidencias con tu búsqueda'
	sorted_scores = sorted(score_tuples, key=lambda item: item[2], reverse=True)
	return sorted_scores
