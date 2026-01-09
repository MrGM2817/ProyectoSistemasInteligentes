from bs4 import BeautifulSoup
from pip._vendor import requests #si no funciona usar import requests
from pathlib import Path
from time import sleep

baseUrl = 'https://elpais.com/'
categorias = ['deportes', 'economia', 'tecnologia']
params = {}
stop_func = lambda: False

def create_file(name):
	exists = False
	try:
		file = open(name, "x")
		file.close()
	except FileExistsError:
		exists = True
	return (exists)

def save_file(soup, name):
	create_file(name)
	file = open(name, "w", encoding="utf-8")
	file.write(soup.prettify())
	file.close()

def read_file(name):
	contenido = ""
	with open(name, "r", encoding="utf-8") as file:
		contenido = file.read()
	file.close()
	return (contenido)

def check_duplicados(titulo, cantidad, cat):
	i = 0
	duplicate = False
	while i < cantidad and not duplicate:
		with open(f'noticias/elpais/{cat}/elpais_noticia{i + 1}.txt', 'r', encoding='utf-8') as file:
			line = file.readline().replace('\n', '')
			duplicate = line == titulo
		i += 1
	return duplicate

def scrapNoticiaElPais(ans, cat):
	if stop_func():
		return
	soup = BeautifulSoup(ans.content, 'html.parser')
	savedFileName = f'html/el_pais_{cat}_actual.html'
	save_file(soup, savedFileName)
	contenido = read_file(savedFileName)
	soup = BeautifulSoup(contenido, 'html.parser')
	directorio = Path(f"noticias/elpais/{cat}")
	cantidad = sum(1 for item in directorio.iterdir() if item.is_file())
	name = f'noticias/elpais/{cat}/elpais_noticia{cantidad + 1}.txt'
	create_file(name)
	file = open(name, 'w', encoding='utf-8')
	try:
		header = soup.find("div", attrs={"class": "a_e_txt _df"})
		if not header:
			raise ValueError("Estructura HTML no encontrada")
		titulo = header.find('h1').get_text().strip()
		if check_duplicados(titulo, cantidad, cat):
			raise ValueError("Noticia ya guardada anteriormente")
		file.write(titulo + "\n\n")
		file.write(header.find('p').get_text().strip() + " ")
		articleContent = soup.find("div", attrs={"class": "a_c clearfix"})
		if not articleContent:
			raise ValueError("Estructura HTML no encontrada")
		paragraphs = articleContent.find_all("p")
		for p in paragraphs:
			words = p.get_text().strip().replace('\n', ' ').replace('\t', ' ').split(' ')
			i = 0
			while i < len(words):
				if len(words[i]) > 0:
					file.write(words[i].strip() + ' ')
				i += 1
		subtitles = articleContent.find_all('h3')
		i = 0
		while i < len(subtitles):
			file.write(subtitles[i].get_text().strip() + ' ')
			i += 1
		file.close()
	except Exception as e:
		file.close()
		print(f"Ha habido un error guardando esta noticia, se ignora esta noticia\nError -> {e}")
		deleteFile = Path(name)
		deleteFile.unlink(missing_ok=True)

def main(ans, cat):
	if stop_func():
		return
	linkList = []
	duplicatedLinks = 0
	totalLinks = 0
	soup = BeautifulSoup(ans.content, 'html.parser')
	name = f'html/el_pais_principal_{cat}.html'
	save_file(soup, name)
	content = read_file(name)
	soup = BeautifulSoup(content, 'html.parser')
	print(f'Pagina principal de {cat} descargada\nProcesando links encontrados...')
	mainContent = soup.find('main')
	mainArticles = mainContent.find_all('article')
	totalLinks += len(mainArticles)
	print(f'Main Links: {len(mainArticles)}')
	for article in mainArticles:
		link = article.find('h2')
		if not link:
			link = article.find('a')
		else:
			link = link.find('a')
		linkList.append(link['href'])
	footer = soup.find('footer')
	footerLinks = footer.find('div', attrs={'class': 'b-t_a _df'}).find('ol').find_all('li')
	totalLinks += len(footerLinks)
	print(f'Footer Links: {len(footerLinks)}')
	for listItem in footerLinks:
		link = listItem.find('a')
		checkUrl = link['href'].split('#')[0]
		if checkUrl in linkList:
			duplicatedLinks += 1
		else:
			linkList.append(link['href'])
	print(f'Links detectados: {totalLinks}\nLink Únicos encontrados: {len(linkList)}\nLinks duplicados: {duplicatedLinks}\nRecuperando noticias...')
	if stop_func():
		return
	i = 0
	while i < len(linkList) and not stop_func():
		link = linkList[i]
		print(f'Noticia actual: {link}')
		response = requests.get(link, params)
		if response.status_code not in range(200, 299):
			print(f"Error {response.status_code}")
		else:
			final_url = response.url.lower()
			if link != final_url:
				print(f'Redireccionado de {link} a {final_url}')
			if "tecnologia" in final_url:
				scrapNoticiaElPais(response, 'tecnologia')
			elif "economia" in final_url:
				scrapNoticiaElPais(response, 'economia')
			elif "deportes" in final_url:
				scrapNoticiaElPais(response, 'deportes')
			else:
				scrapNoticiaElPais(response, cat)
		sleep(0.5)
		i += 1
	print('Noticias del periódico elpais guardadas correctamente en ./noticias/elpais/')

def check_rutas():
	ruta = Path("html")
	ruta.mkdir(parents=True, exist_ok=True)
	ruta = Path("noticias")
	ruta.mkdir(parents=True, exist_ok=True)
	ruta = Path('noticias/elpais')
	ruta.mkdir(parents=True, exist_ok=True)
	for cat in categorias:
		ruta = Path(f'noticias/elpais/{cat}')
		ruta.mkdir(parents=True, exist_ok=True)

def scrapper_elpais(callback):
	global stop_func
	stop_func = callback
	if stop_func():
		return
	check_rutas()
	for cat in categorias:
		url = baseUrl + cat
		print(f'descargando pagina principal de {cat}...')
		ans = requests.get(url, params)
		if ans.status_code not in range(200, 299):
			print(f"Error {ans.status_code}")
		else:
			main(ans, cat)
