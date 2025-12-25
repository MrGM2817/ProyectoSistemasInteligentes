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
    
    if mantener_numeros:
        patron = re.compile(r'[a-záéíóúüñ0-9.]+')
    else:
        patron = re.compile(r'[a-záéíóúüñ]+')
    
    for token in tokens:
        if '-' in token:
            subtokens = token.split('-')
            for subtoken in subtokens:
                limpio = patron.findall(subtoken)
                if limpio:
                    tokens_limpios.append(limpio[0])
        else:
            limpio = patron.findall(token)
            if limpio:
                tokens_limpios.append(limpio[0])
    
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
    return tokens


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
        # nombre_archivo = os.path.basename(ruta_archivo)
        # numero = nombre_archivo.replace('noticia_', '').replace('.txt', '')
        # id_noticia = f"noticia_{numero.zfill(3)}"
        nombre_archivo = os.path.basename(ruta_archivo)
        partes = nombre_archivo.replace('.txt', '').split('_')
        numero = partes[-1]

        while len(numero) < 3:
            numero = "0" + numero

        id_noticia = "noticia_" + numero

    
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


# def procesar_carpeta(ruta_carpeta, tokenizador, stop_words, patron_numero, patron='noticia_*.txt'):
def procesar_carpeta(ruta_carpeta, tokenizador, stop_words, patron_numero, patron='*_noticia_*.txt'):
    ruta_patron = os.path.join(ruta_carpeta, patron)
    archivos = glob.glob(ruta_patron)
    
    if not archivos:
        print(f"Error: No se encontraron archivos con patron {patron} en {ruta_carpeta}")
        return []
    
    noticias_procesadas = []
    for archivo in sorted(archivos):
        resultado = procesar_noticia(archivo, tokenizador, stop_words, patron_numero)
        if resultado:
            noticias_procesadas.append(resultado)
    
    print(f"Procesadas {len(noticias_procesadas)} noticias correctamente")
    
    return noticias_procesadas


def guardar_tokens_json(noticias_procesadas, ruta_salida):
    # Ordenar la lista de noticias por el campo 'id' de forma sencilla
    noticias_procesadas.sort(key=lambda x: x['id'])
    with open(ruta_salida, 'w', encoding='utf-8') as archivo:
        json.dump(noticias_procesadas, archivo, ensure_ascii=False, indent=2)
    print(f"Archivo JSON guardado: {ruta_salida}")


def main():
    tokenizador, stop_words, patron_numero = inicializar_tokenizador()
    carpeta_data = "data"
    noticias = procesar_carpeta(carpeta_data, tokenizador, stop_words, patron_numero)
    if noticias:
        guardar_tokens_json(noticias, "data/noticias_tokenizadas.json")


if __name__ == "__main__":
    main()