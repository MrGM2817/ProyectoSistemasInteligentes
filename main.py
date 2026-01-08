import sys
import similitud
import scrapper_elpais
import scrapper_larazon
import scrapper_20minutos
import stemming
import tokenizador
import time
from PyQt6.QtWidgets import (
	QApplication, QMainWindow, QWidget,
	QVBoxLayout, QHBoxLayout,
	QPushButton, QLabel, QComboBox,
	QLineEdit, QListWidget, QListWidgetItem,
	QDialog, QProgressBar
)
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QMessageBox
from PyQt6.QtWidgets import QTextEdit

class EmittingStream:
	def __init__(self, callback):
		self.callback = callback

	def write(self, text):
		self.callback(text)

	def flush(self):
		pass

	def end_stream(restore_fd):
		sys.stdout = restore_fd

class DownloadDialog(QDialog):
	def __init__(self, parent=None):
		super().__init__(parent)

		self.setWindowTitle("Recolectando noticias...")
		self.setModal(True)
		self.setFixedSize(500, 240)

		layout = QVBoxLayout()

		self.label = QLabel("Iniciando descarga...")
		self.progress = QProgressBar()
		self.progress.setRange(0, 100)

		self.log_output = QTextEdit()
		self.log_output.setReadOnly(True)
		
		layout.addWidget(self.label)
		layout.addWidget(self.log_output)
		layout.addWidget(self.progress)

		self.setLayout(layout)

		self.original_stdout = sys.stdout
		sys.stdout = EmittingStream(self.append_log)
		self.value = 0

	def run_download(self):
		steps = [
			("Descargando noticias de El País...", scrapper_elpais.scrapper_elpais),
			("Descargando noticias de 20 Minutos...", scrapper_20minutos.scrapper_20minutos),
			("Descargando noticias de La Razón...", scrapper_larazon.scrapper_larazon),
			("Tokenizando Texto...", tokenizador.tokenizar_noticias),
			("Realizando stemming...", stemming.stem_token_files)
		]

		for text, func in steps:
			self.label.setText(text)
			QApplication.processEvents()
			func()
			self.value += 20
			self.progress.setValue(self.value)
		self.label.setText("Terminado!")
		time.sleep(1)
		EmittingStream.end_stream(self.original_stdout)
		self.accept()

	def start(self):
		self.show()
		QTimer.singleShot(100, self.run_download)
		self.exec()

	def append_log(self, text):
		self.log_output.insertPlainText(text)

class MainWindow(QMainWindow):
	def __init__(self):
		super().__init__()

		self.setWindowTitle("Comparador de Noticias")
		self.setFixedSize(500, 500)

		central = QWidget()
		self.setCentralWidget(central)

		main_layout = QVBoxLayout()

		# ---------------- Categoría ----------------
		category_layout = QHBoxLayout()
		category_label = QLabel("Categoría:")
		self.category_combo = QComboBox()
		self.category_combo.addItems(["Deportes", "Tecnología", "Economía"])

		category_layout.addWidget(category_label)
		category_layout.addWidget(self.category_combo)
		main_layout.addLayout(category_layout)

		# ---------------- Botón descarga ----------------
		self.download_btn = QPushButton("Recolectar noticias de hoy")
		self.download_btn.clicked.connect(self.download_news)
		main_layout.addWidget(self.download_btn)

		# ---------------- Query ----------------
		query_layout = QHBoxLayout()

		self.query_label = QLabel("ID:")
		self.query_input = QLineEdit()
		self.query_input.setPlaceholderText("Introduce el número de la noticia")

		self.query_type = QComboBox()
		self.query_type.addItems([
			"Noticia de El País",
			"Noticia de La Razón",
			"Noticia de 20 Minutos",
			"Texto"
		])
		self.query_type.currentIndexChanged.connect(self.on_query_type_changed)

		query_layout.addWidget(self.query_label)
		query_layout.addWidget(self.query_input)
		query_layout.addWidget(self.query_type)

		main_layout.addLayout(query_layout)

		self.search_btn = QPushButton("Buscar")
		self.search_btn.clicked.connect(self.search)
		main_layout.addWidget(self.search_btn)

		# ---------------- Resultados ----------------
		results_label = QLabel("Resultados")
		self.results_list = QListWidget()

		main_layout.addWidget(results_label)
		main_layout.addWidget(self.results_list)

		central.setLayout(main_layout)
		self.results = []

	def on_query_type_changed(self):
		self.query_input.clear()
		text = self.query_type.currentText()

		if text != "Texto":
			self.query_label.setText("ID:")
			self.query_input.setPlaceholderText("Introduce el número de la noticia")
		else:
			self.query_label.setText("Query:")
			self.query_input.setPlaceholderText("Introduce una búsqueda en texto")

	def download_news(self):
		dialog = DownloadDialog(self)
		dialog.start()
		self.reload_results()

	def reload_results(self):
		self.results_list.clear()
		if type(self.results) == str:
			item = QListWidgetItem(self.results)
			self.results_list.addItem(item)
			return
		
		for medio, idx, score in self.results:
			text = f"{medio} - Noticia {idx} (Similitud: {score})"
			item = QListWidgetItem(text)
			self.results_list.addItem(item)
		self.results = []

	def show_error(self, message):
		msg = QMessageBox(self)
		msg.setIcon(QMessageBox.Icon.Critical)
		msg.setWindowTitle("Error")
		msg.setText(message)
		msg.exec()

	def search(self):
		query_text = self.query_input.text().strip()
		query_mode = self.query_type.currentText()
		categoria = self.category_combo.currentText()

		if not query_text:
			self.show_error("La query no puede estar vacía.")
			return

		if "Noticia" in query_mode:
			if not query_text.isdigit():
				self.show_error("En 'Noticia de referencia' solo se permiten números.")
				return
			name_periodico = query_mode[11:]
			if name_periodico == "El País":
				noticia_id = 'elpais'
			elif name_periodico == 'La Razón':
				noticia_id = 'larazon'
			elif name_periodico == '20 Minutos':
				noticia_id = '20minutos'
			noticia_id += f'_noticia{query_text}'
			self.results = similitud.search_by_doc_reference(noticia_id, categoria.lower().replace('í', 'i'))
			print(f"Buscar por noticia ID: {noticia_id}")
		else:
			self.results = similitud.search_by_query(query_text, categoria.lower().replace('í', 'i'))
			print(f"Buscar por texto: {query_text}")

		self.reload_results()

app = QApplication(sys.argv)
window = MainWindow()
window.show()
sys.exit(app.exec())
