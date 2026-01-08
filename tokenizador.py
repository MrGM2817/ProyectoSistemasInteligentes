from pathlib import Path
import re
import os
import nltk  #para procesar texto en lenguaje natural
from nltk.tokenize import TreebankWordTokenizer  # tokenize: divide un texto en palabras o "tokens"
from nltk.corpus import stopwords  # corpus: colecciones de datos, aquí se usa para obtener palabras vacías (stopwords)
import json
import glob


def descargar_recursos_nltk():
    recursos = ['punkt', 'stopwords', 'punkt_tab']
    for recurso in recursos:
        try:
            nltk.download(recurso, quiet=True)
        except:
            print(f"Error descargando recurso NLTK: {recurso}")


def inicializar_tokenizador():
    descargar_recursos_nltk()
    
    tokenizador = TreebankWordTokenizer()
    
    try:
        stop_words = set(stopwords.words('spanish'))
    except Exception as e:
        print(f"Error cargando stop words: {e}")
        stop_words = set()
    
    patron_numero = re.compile(r'\d+[.,]?\d*')
    
    return tokenizador, stop_words, patron_numero


def normalizar_numeros(texto, patron_numero):
    def reemplazar_numero(match):
        numero = match.group(0)
        if '.' in numero and ',' in numero:
            numero = numero.replace('.', '')
            numero = numero.replace(',', '.')
        elif ',' in numero:
            numero = numero.replace(',', '.')
        return numero
    
    return patron_numero.sub(reemplazar_numero, texto)


def tokenizar(texto, tokenizador):
    if not texto or texto.strip() == "":
        return []
    
    tokens = tokenizador.tokenize(texto)
    return tokens


def a_minusculas(tokens):
    tokens_minusculas = []
    for token in tokens:
        tokens_minusculas.append(token.lower())
    return tokens_minusculas


def limpiar_puntuacion(tokens, mantener_numeros=True):
    tokens_limpios = []
    # Eliminar signos de puntuación y números al final de cada token
    for token in tokens:
        # Elimina guiones internos, procesa cada subtoken
        subtokens = token.split('-')
        for subtoken in subtokens:
            # Elimina puntuación y números al final
            limpio = re.sub(r'[\W\d]+$', '', subtoken, flags=re.UNICODE)
            # Elimina puntuación y números al inicio
            limpio = re.sub(r'^[\W\d]+', '', limpio, flags=re.UNICODE)
            if limpio:
                tokens_limpios.append(limpio)
    return tokens_limpios


def eliminar_stop_words(tokens, stop_words):
    if not stop_words:
        return tokens
    
    tokens_filtrados = []
    for token in tokens:
        if token not in stop_words:
            tokens_filtrados.append(token)
    
    return tokens_filtrados


def procesar_texto(texto, tokenizador, stop_words, patron_numero):
    texto_normalizado = normalizar_numeros(texto, patron_numero)
    tokens = tokenizar(texto_normalizado, tokenizador)
    tokens = a_minusculas(tokens)
    tokens = limpiar_puntuacion(tokens)
    tokens = eliminar_stop_words(tokens, stop_words)
    tokens = eliminar_palabras_cortas(tokens)
    return tokens
def eliminar_palabras_cortas(tokens):
    return [token for token in tokens if len(token) >= 2]


def leer_noticia_txt(ruta_archivo):
    if not os.path.exists(ruta_archivo):
        print(f"Error: No existe el archivo {ruta_archivo}")
        return None
    
    with open(ruta_archivo, 'r', encoding='utf-8') as archivo:
        contenido = archivo.read()
    
    partes = contenido.split('\n\n', 1)
    
    if len(partes) == 2:
        titulo = partes[0].strip()
        texto = partes[1].strip()
    else:
        titulo = ""
        texto = contenido.strip()
    
    return {
        'titulo': titulo,
        'texto': texto
    }


def procesar_noticia(ruta_archivo, tokenizador, stop_words, patron_numero, id_noticia=None):
    noticia = leer_noticia_txt(ruta_archivo)
    
    if noticia is None:
        return None
    
    if id_noticia is None:
        nombre_archivo = os.path.basename(ruta_archivo)
        id_noticia = nombre_archivo.replace('.txt', '')
    
    tokens_titulo = procesar_texto(noticia['titulo'], tokenizador, stop_words, patron_numero)
    tokens_cuerpo = procesar_texto(noticia['texto'], tokenizador, stop_words, patron_numero)
    
    resultado = {
        'id': id_noticia,
        'titulo': noticia['titulo'],
        'cuerpo': noticia['texto'],
        'tokens_titulo': tokens_titulo,
        'tokens_cuerpo': tokens_cuerpo,
        'num_tokens_titulo': len(tokens_titulo),
        'num_unicos_titulo': len(set(tokens_titulo)),
        'num_tokens_cuerpo': len(tokens_cuerpo),
        'num_unicos_cuerpo': len(set(tokens_cuerpo))
    }
    
    return resultado


def procesar_carpeta(ruta_carpeta, tokenizador, stop_words, patron_numero, patron='noticia_*.txt'):
    # Detectar el prefijo del periódico automáticamente
    archivos_en_carpeta = os.listdir(ruta_carpeta)
    prefijos = set()
    for nombre in archivos_en_carpeta:
        if nombre.endswith('.txt') and '_noticia' in nombre:
            prefijo = nombre.split('_noticia')[0]
            prefijos.add(prefijo)
    if not prefijos:
        print(f"Error: No se encontraron archivos con patron *_noticia*.txt en {ruta_carpeta}")
        return []
    # Usar el primer prefijo encontrado
    fuente_detectada = sorted(prefijos)[0]
    patron_archivo = f"{fuente_detectada}_noticia*.txt"
    ruta_patron = os.path.join(ruta_carpeta, patron_archivo)
    archivos = glob.glob(ruta_patron)
    if not archivos:
        print(f"Error: No se encontraron archivos con patron {patron_archivo} en {ruta_carpeta}")
        return []
    # Ordenar archivos por el número de noticia extraído del nombre
    def extraer_numero(archivo):
        nombre = os.path.basename(archivo)
        partes = nombre.split('_noticia')
        if len(partes) > 1:
            num = partes[1].replace('.txt', '')
            try:
                return int(num)
            except:
                return 0
        return 0
    archivos_ordenados = sorted(archivos, key=extraer_numero)
    noticias_procesadas = []
    for archivo in archivos_ordenados:
        resultado = procesar_noticia(archivo, tokenizador, stop_words, patron_numero)
        if resultado:
            noticias_procesadas.append(resultado)
    print(f"Procesadas {len(noticias_procesadas)} noticias correctamente")
    return noticias_procesadas


def guardar_tokens_json(noticias_procesadas, ruta_salida):
    # Ordenar la lista de noticias por el número extraído del campo 'id'
    def extraer_num_id(n):
        match = re.search(r'noticia_(\d+)', n['id'])
        if match:
            return int(match.group(1))
        return 0
    noticias_procesadas.sort(key=extraer_num_id)
    with open(ruta_salida, 'w', encoding='utf-8') as archivo:
        json.dump(noticias_procesadas, archivo, ensure_ascii=False, indent=2)
    print(f"Archivo JSON guardado: {ruta_salida}")

def tokenizar_noticias():
    tokenizador, stop_words, patron_numero = inicializar_tokenizador()
    base_dir = "noticias"
    periodicos = ["20minutos", "elpais", "larazon"]
    categorias = ["deportes", "economia", "tecnologia"]
    salida_base = "data"
    os.makedirs(salida_base, exist_ok=True)

    # Acumulador por categoría para no sobrescribir el JSON
    noticias_por_categoria = {}
    for categoria in categorias:
        noticias_por_categoria[categoria] = []

    for periodico in periodicos:
        for categoria in categorias:
            carpeta = os.path.join(base_dir, periodico, categoria)

            if os.path.exists(carpeta):
                noticias = procesar_carpeta(carpeta, tokenizador, stop_words, patron_numero)
                if noticias:
                    noticias_por_categoria[categoria].extend(noticias)
            else:
                print(f"No existe la carpeta: {carpeta}")

    # Guardar 1 JSON por categoría (con noticias de todos los periódicos)
    for categoria in categorias:
        noticias_categoria = noticias_por_categoria[categoria]
        if noticias_categoria:
            ruta_json = os.path.join(salida_base, f"noticias_{categoria}_tokenizadas.json")
            guardar_tokens_json(noticias_categoria, ruta_json)