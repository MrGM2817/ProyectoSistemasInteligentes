import sys
import similitud
import scrapper_elpais
import scrapper_larazon
import scrapper_20minutos
import stemming
import tokenizador
from PyQt6.QtWidgets import (
	QApplication, QMainWindow, QWidget,
	QVBoxLayout, QHBoxLayout,
	QPushButton, QLabel, QComboBox,
	QLineEdit, QListWidget, QListWidgetItem,
	QDialog, QProgressBar, QTextEdit, QMessageBox
)
from PyQt6.QtCore import QThread, QObject, pyqtSignal

class DownloadWorker(QObject):
	progress = pyqtSignal(int, str) # porcentaje, texto
	log = pyqtSignal(str) # mensajes de log
	finished = pyqtSignal()
	error = pyqtSignal(str)

	def __init__(self):
		super().__init__()
		self._running = True

	def stop(self):
		self._running = False

	def run(self):
		steps = [
			("Descargando noticias de El País...", scrapper_elpais.scrapper_elpais),
			("Descargando noticias de 20 Minutos...", scrapper_20minutos.scrapper_20minutos),
			("Descargando noticias de La Razón...", scrapper_larazon.scrapper_larazon),
			("Tokenizando Texto...", tokenizador.tokenizar_noticias),
			("Realizando stemming...", stemming.stem_token_files)
		]

		value = 0
		for text, func in steps:
			if not self._running:
				self.log.emit("Descarga cancelada por el usuario.\n")
				return
			self.log.emit(f"Iniciando: {text}\n")
			try:
				func()
				value += 20
				self.progress.emit(value, text)
				self.log.emit(f"Tarea completada!\n")
			except Exception as e:
				self.error.emit(f"Error en {text}: {e}")
				self.log.emit(f"Tarea fallida: {e}\n")
				return

		self.finished.emit()
		self.log.emit("Todas las tareas completadas.\n")

class DownloadDialog(QDialog):
	download_finished = pyqtSignal()

	def __init__(self, parent=None):
		super().__init__(parent)
		self.setWindowTitle("Descarga de Noticias")
		self.setModal(True)
		self.setFixedSize(500, 300)

		layout = QVBoxLayout()
		self.label = QLabel("Iniciando descarga...")
		self.progress = QProgressBar()
		self.progress.setRange(0, 100)
		self.progress.setValue(0)
		self.log_output = QTextEdit()
		self.log_output.setReadOnly(True)

		self.finish_btn = QPushButton("Aceptar")
		self.finish_btn.hide()
		self.finish_btn.clicked.connect(self.accept)

		layout.addWidget(self.label)
		layout.addWidget(self.progress)
		layout.addWidget(self.log_output)
		layout.addWidget(self.finish_btn)
		self.setLayout(layout)

	def start_download(self):
		self.thread = QThread()
		self.worker = DownloadWorker()
		self.worker.moveToThread(self.thread)

		# Conectar señales
		self.thread.started.connect(self.worker.run)
		self.worker.progress.connect(self.update_progress)
		self.worker.log.connect(self.append_log)
		self.worker.finished.connect(self.finish_download)
		self.worker.error.connect(self.handle_error)

		self.worker.finished.connect(self.thread.quit)
		self.worker.finished.connect(self.worker.deleteLater)
		self.thread.finished.connect(self.thread.deleteLater)

		self.thread.start()
		self.show()

	def update_progress(self, value, text):
		self.progress.setValue(value)
		self.label.setText(text)

	def append_log(self, text):
		self.log_output.insertPlainText(text)
		self.log_output.verticalScrollBar().setValue(
			self.log_output.verticalScrollBar().maximum()
		)

	def finish_download(self):
		self.label.setText("¡Descarga finalizada!")
		self.progress.hide()
		self.finish_btn.show()
		self.download_finished.emit()
		if self.thread.isRunning():
			self.thread.quit()
			self.thread.wait()

	def handle_error(self, msg):
		QMessageBox.critical(self, "Error en descarga", msg)
		self.finish_btn.show()
		self.download_finished.emit()

	def closeEvent(self, event):
		if hasattr(self, "thread") and self.thread.isRunning():
			reply = QMessageBox.question(
				self,
				"Cancelar descarga",
				"Al cerrar el modal la descarga será cancelada, ¿Deseas continuar?",
				QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
			)

			if reply == QMessageBox.StandardButton.Yes:
				self.worker.stop()
				self.thread.quit()
				self.thread.wait()
				event.accept()
			else:
				event.ignore()
		else:
			event.accept()

class NewsViewer(QDialog):
	def __init__(self, file_path, parent=None):
		super().__init__(parent)

		self.setWindowTitle("Noticia")
		self.setFixedSize(600, 500)

		layout = QVBoxLayout()

		self.title_label = QLabel()
		self.title_label.setWordWrap(True)
		self.title_label.setStyleSheet("font-size: 18px; font-weight: bold;")

		self.text_area = QTextEdit()
		self.text_area.setReadOnly(True)

		layout.addWidget(self.title_label)
		layout.addWidget(self.text_area)

		self.setLayout(layout)

		self.load_file(file_path)

	def load_file(self, file_path):
		try:
			with open(file_path, "r", encoding="utf-8") as f:
				lines = f.readlines()

			if not lines:
				return

			title = lines[0].strip()
			body = "".join(lines[1:])

			self.title_label.setText(title)
			self.text_area.setHtml(body.replace("\n", "<br>"))

		except Exception as e:
			self.title_label.setText("Error al cargar el archivo")
			self.text_area.setPlainText(str(e))

class MainWindow(QMainWindow):
	def __init__(self):
		super().__init__()
		self.setWindowTitle("Comparador de Noticias")
		self.setFixedSize(500, 500)

		central = QWidget()
		self.setCentralWidget(central)
		main_layout = QVBoxLayout()

		# Categoría
		category_layout = QHBoxLayout()
		category_label = QLabel("Categoría:")
		self.category_combo = QComboBox()
		self.category_combo.addItems(["Deportes", "Tecnología", "Economía"])
		category_layout.addWidget(category_label)
		category_layout.addWidget(self.category_combo)
		main_layout.addLayout(category_layout)

		# Botón descarga
		self.download_btn = QPushButton("Recolectar noticias de hoy")
		self.download_btn.clicked.connect(self.download_news)
		main_layout.addWidget(self.download_btn)

		# Query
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

		# Botón buscar
		self.search_btn = QPushButton("Buscar")
		self.search_btn.clicked.connect(self.search)
		main_layout.addWidget(self.search_btn)

		# Resultados
		results_label = QLabel("Resultados")
		self.results_list = QListWidget()
		self.results_list.itemClicked.connect(self.open_result)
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

	def open_result(self, item):
		text = item.text()
		if ' - ' not in text:
			return
		try:
			name, rest = text.split(" - ")
			idx = rest.split("Noticia ")[1].split(" ")[0]
			if name == "El País":
				noticia_id = 'elpais'
			elif name == 'La Razón':
				noticia_id = 'larazon'
			elif name == '20 Minutos':
				noticia_id = '20minutos'
			else:
				raise ValueError('Periodico desconocido')
			file_path = f"noticias/{noticia_id}/{self.category_combo.currentText().lower().replace('í', 'i')}/{noticia_id}_noticia{idx}.txt"
			viewer = NewsViewer(file_path, self)
			viewer.exec()
		except Exception as e:
			self.show_error(f"No se pudo abrir la noticia.\nError: {e}")

	def download_news(self):
		dialog = DownloadDialog(self)
		dialog.download_finished.connect(self.reload_results)
		dialog.start_download()

	def reload_results(self):
		self.results_list.clear()
		if isinstance(self.results, str):
			self.results_list.addItem(QListWidgetItem(self.results))
			return
		for medio, idx, score in self.results:
			self.results_list.addItem(QListWidgetItem(f"{medio} - Noticia {idx} (Similitud: {round(score * 100, 1)}%)"))
		self.results = []

	def show_error(self, message):
		QMessageBox.critical(self, "Error", message)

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
		else:
			self.results = similitud.search_by_query(query_text, categoria.lower().replace('í', 'i'))
		self.reload_results()

if __name__ == "__main__":
	app = QApplication(sys.argv)
	window = MainWindow()
	window.show()
	sys.exit(app.exec())
