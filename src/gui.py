"""Графический интерфейс симулятора цифровых систем передачи информации."""
import csv
from datetime import datetime
import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox,
    QSpinBox, QDoubleSpinBox, QPushButton, QLabel, QGroupBox, QMessageBox,
    QProgressBar, QFileDialog, QTabWidget, QTableWidget, QTableWidgetItem,
    QApplication, QHeaderView
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from .simulation import simulate_point, simulate_ber_curve, simulate_all_curves, zero_error_upper_bound
from .modulation import SUPPORTED, bits_per_symbol


class PlotCanvas(FigureCanvasQTAgg):
    def __init__(self):
        self.figure = Figure(figsize=(9, 5), tight_layout=True)
        super().__init__(self.figure)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Моделирование цифровых систем передачи информации — версия 3.2")
        self.resize(1360, 940)
        self.setMinimumSize(1080, 720)
        self.last_rows = None
        self.last_kind = None
        self.last_params = None
        self.last_plot_title = ""

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)
        title = QLabel("Программный комплекс моделирования цифровых систем передачи информации")
        title.setWordWrap(True)
        title.setObjectName("pageTitle")
        title.setStyleSheet("font-size: 20px; font-weight: 650; padding: 2px 0 6px 0;")
        root.addWidget(title)

        controls = QGroupBox("Параметры моделирования")
        controls.setObjectName("parameterPanel")
        form = QFormLayout(controls)
        form.setContentsMargins(18, 22, 18, 18)
        form.setHorizontalSpacing(22)
        form.setVerticalSpacing(11)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.modulation = QComboBox()
        self.modulation.setToolTip("Выберите используемый метод цифровой модуляции.")
        self.modulation.addItems(list(SUPPORTED))
        self.ebn0 = QDoubleSpinBox()
        self.ebn0.setToolTip("Отношение энергии бита к спектральной плотности мощности шума для одиночного измерения.")
        self.ebn0.setRange(-5, 30); self.ebn0.setDecimals(2); self.ebn0.setValue(10); self.ebn0.setSuffix(" дБ")
        self.nbits = QSpinBox()
        self.nbits.setToolTip("Число генерируемых и передаваемых информационных битов.")
        self.nbits.setRange(12_000, 5_000_000); self.nbits.setSingleStep(12_000); self.nbits.setValue(120_000)
        self.start_db = QDoubleSpinBox()
        self.start_db.setRange(-5, 25); self.start_db.setDecimals(2); self.start_db.setValue(-4); self.start_db.setSuffix(" дБ")
        self.stop_db = QDoubleSpinBox()
        self.stop_db.setRange(-4, 30); self.stop_db.setDecimals(2); self.stop_db.setValue(18); self.stop_db.setSuffix(" дБ")
        self.step_db = QDoubleSpinBox()
        self.step_db.setRange(0.5, 5); self.step_db.setDecimals(2); self.step_db.setValue(2); self.step_db.setSuffix(" дБ")
        self.seed = QSpinBox()
        self.seed.setToolTip("Начальное состояние генератора случайных чисел. Одинаковое значение обеспечивает воспроизводимость эксперимента.")
        self.seed.setRange(0, 2_147_483_647); self.seed.setValue(12345)
        form.addRow("Вид модуляции:", self.modulation)
        form.addRow("Eb/N0 для одного измерения:", self.ebn0)
        form.addRow("Количество битов:", self.nbits)
        form.addRow("Начальное Eb/N0 для графика:", self.start_db)
        form.addRow("Конечное Eb/N0 для графика:", self.stop_db)
        form.addRow("Шаг Eb/N0:", self.step_db)
        form.addRow("Начальное значение Seed:", self.seed)
        root.addWidget(controls)

        buttons = QHBoxLayout()
        buttons.setSpacing(9)
        self.single_button = QPushButton("Выполнить измерение")
        self.curve_button = QPushButton("BER выбранной модуляции")
        self.compare_button = QPushButton("Сравнить все модуляции")
        self.export_button = QPushButton("Экспорт CSV")
        self.save_plot_button = QPushButton("Сохранить график PNG")
        for index, button in enumerate((self.single_button, self.curve_button, self.compare_button,
                       self.export_button, self.save_plot_button)):
            button.setMinimumHeight(38)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            if index == 0:
                button.setObjectName("primaryButton")
            elif index == 2:
                button.setObjectName("accentButton")
            buttons.addWidget(button)
        root.addLayout(buttons)

        self.status = QLabel("Готово к моделированию.")
        self.status.setObjectName("statusLabel")
        self.status.setWordWrap(True)
        root.addWidget(self.status)
        self.progress = QProgressBar()
        self.progress.setTextVisible(True)
        self.progress.setFormat("Выполнение: %p%")
        self.progress.setVisible(False)
        root.addWidget(self.progress)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setMovable(False)
        self.canvas = PlotCanvas()
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([
            "Модуляция", "Eb/N0, дБ", "Ошибки", "Биты", "BER (эксп.)",
            "BER (теория)", "Верхняя граница 95%"
        ])
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSortingEnabled(False)
        self.table.setWordWrap(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setMinimumHeight(38)
        self.table.verticalHeader().setDefaultSectionSize(32)
        self.table.verticalHeader().setVisible(False)
        self.tabs.addTab(self.canvas, "График")
        self.tabs.addTab(self.table, "Таблица результатов")
        root.addWidget(self.tabs, 1)

        self.single_button.clicked.connect(self.run_single)
        self.curve_button.clicked.connect(self.run_curve)
        self.compare_button.clicked.connect(self.run_compare)
        self.export_button.clicked.connect(self.export_csv)
        self.save_plot_button.clicked.connect(self.save_plot)

    def _values(self):
        start, stop, step = self.start_db.value(), self.stop_db.value(), self.step_db.value()
        if stop <= start:
            raise ValueError("Конечное Eb/N0 должно быть больше начального.")
        values = np.round(np.arange(start, stop + step * 1e-8, step), 6)
        if len(values) < 2:
            raise ValueError("Для построения графика требуется не менее двух точек Eb/N0.")
        if len(values) > 200:
            raise ValueError("Слишком много точек графика. Увеличьте шаг Eb/N0 или уменьшите диапазон.")
        return values

    def _validate_bits(self, modulations):
        requested = self.nbits.value()
        for modulation in modulations:
            k = bits_per_symbol(modulation)
            if requested % k:
                raise ValueError(
                    f"Для {modulation} количество битов должно быть кратно {k}. "
                    f"Текущее значение: {requested}."
                )

    def _parameters(self):
        return {
            "requested_bits": self.nbits.value(),
            "seed": self.seed.value(),
            "start_ebn0_db": self.start_db.value(),
            "stop_ebn0_db": self.stop_db.value(),
            "step_ebn0_db": self.step_db.value(),
            "single_ebn0_db": self.ebn0.value(),
        }

    def _set_busy(self, busy, total=0):
        for button in (self.single_button, self.curve_button, self.compare_button,
                       self.export_button, self.save_plot_button):
            button.setEnabled(not busy)
        self.progress.setVisible(busy)
        if busy:
            self.progress.setRange(0, max(1, total)); self.progress.setValue(0)

    def _progress(self, done, total):
        self.progress.setRange(0, total)
        self.progress.setValue(done)
        QApplication.processEvents()

    def _fill_table(self, data):
        flat = []
        for modulation, rows in data.items():
            for ebn0, ber, errors, n_bits, theory in rows:
                upper = zero_error_upper_bound(n_bits) if errors == 0 else None
                flat.append((modulation, ebn0, errors, n_bits, ber, theory, upper))
        self.table.setRowCount(len(flat))
        for row_index, values in enumerate(flat):
            for col_index, value in enumerate(values):
                if value is None:
                    display = "—"
                elif col_index in (4, 5, 6):
                    display = f"{value:.6g}" if value != 0 else "0"
                elif isinstance(value, float):
                    display = f"{value:.2f}"
                else:
                    display = str(value)
                item = QTableWidgetItem(display)
                if col_index in (1, 2, 3, 4, 5, 6):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row_index, col_index, item)

    def run_single(self):
        try:
            mod = self.modulation.currentText()
            self._validate_bits([mod])
            result = simulate_point(mod, self.ebn0.value(), self.nbits.value(), seed=self.seed.value())
            ber_text = f'{result["ber"]:.6g}' if result["errors"] else "0 (ошибок не обнаружено)"
            self.status.setText(f'Результат: {mod}; Eb/N0 = {self.ebn0.value():.2f} дБ; '
                                f'ошибок: {result["errors"]} из {result["n_bits"]}; BER = {ber_text}. '
                                f'Seed = {self.seed.value()}.')
            self.canvas.figure.clear()
            ax = self.canvas.figure.add_subplot(111)
            rx = result["rx_symbols"]; tx = result["tx_symbols"]
            ax.scatter(rx.real[:5000], rx.imag[:5000], s=7, alpha=.35, label="Принятые символы")
            ax.scatter(tx.real[:min(100, len(tx))], tx.imag[:min(100, len(tx))],
                       s=24, marker="x", label="Переданные символы")
            ax.set_title(f"Сигнальное созвездие: {mod}")
            ax.set_xlabel("Синфазная составляющая I")
            ax.set_ylabel("Квадратурная составляющая Q")
            ax.grid(True, alpha=.24, linestyle="--", linewidth=.7); ax.axis("equal"); ax.legend(frameon=True, fancybox=True, framealpha=.92)
            self.canvas.draw()
            self.last_rows = None
            self.table.setRowCount(0)
            self.last_plot_title = f"Сигнальное созвездие: {mod}"
            self.last_params = self._parameters() | {"modulation": mod, "operation": "single", "seed": self.seed.value()}
            self.tabs.setCurrentIndex(0)
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка моделирования", str(exc))

    def run_curve(self):
        try:
            values = self._values(); mod = self.modulation.currentText()
            self._validate_bits([mod])
            self._set_busy(True, len(values)); self.status.setText("Выполняется расчёт BER...")
            rows = simulate_ber_curve(mod, values, self.nbits.value(), seed=self.seed.value(),
                                      progress_callback=self._progress)
            self.last_rows = {mod: rows}; self.last_kind = "selected"
            self.last_params = self._parameters() | {"modulation": mod, "operation": "selected_curve"}
            self.last_plot_title = f"Экспериментальная и теоретическая BER: {mod}"
            self._draw_curves(self.last_rows, self.last_plot_title)
            self._fill_table(self.last_rows)
            self.status.setText("Расчёт завершён. При отсутствии ошибок указана точная односторонняя верхняя 95%-ная доверительная граница BER.")
            self.tabs.setCurrentIndex(0)
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка моделирования", str(exc))
        finally:
            self._set_busy(False)

    def run_compare(self):
        try:
            values = self._values(); self._validate_bits(SUPPORTED)
            total = len(SUPPORTED) * len(values)
            self._set_busy(True, total); self.status.setText("Выполняется сравнение четырёх видов модуляции...")
            self.last_rows = simulate_all_curves(values, self.nbits.value(), seed=self.seed.value(),
                                                 progress_callback=self._progress)
            self.last_kind = "all"
            self.last_params = self._parameters() | {"modulation": "Все поддерживаемые", "operation": "comparison"}
            self.last_plot_title = "Сравнение BER для различных видов модуляции"
            self._draw_curves(self.last_rows, self.last_plot_title)
            self._fill_table(self.last_rows)
            self.status.setText("Сравнение завершено. Сплошные линии — моделирование; пунктирные — теоретические оценки. Для нулевого числа ошибок используется точная односторонняя верхняя 95%-ная доверительная граница.")
            self.tabs.setCurrentIndex(0)
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка моделирования", str(exc))
        finally:
            self._set_busy(False)

    def _draw_curves(self, data, title):
        self.canvas.figure.clear()
        ax = self.canvas.figure.add_subplot(111)
        for mod, rows in data.items():
            x = [r[0] for r in rows]
            measured = [r[1] if r[1] > 0 else zero_error_upper_bound(r[3]) for r in rows]
            theory = [r[4] for r in rows]
            ax.semilogy(x, measured, "o-", label=f"{mod}: моделирование")
            ax.semilogy(x, theory, "--", label=f"{mod}: теория")
        ax.set_title(title); ax.set_xlabel("Eb/N0, дБ"); ax.set_ylabel("BER")
        ax.grid(True, which="both", alpha=.24, linestyle="--", linewidth=.7); ax.legend(fontsize=8, frameon=True, fancybox=True, framealpha=.94)
        self.canvas.draw()

    def save_plot(self):
        if not self.last_plot_title:
            QMessageBox.information(self, "Сохранение графика", "Сначала выполните моделирование и постройте график.")
            return
        default_name = "signal_constellation.png" if self.last_rows is None else "ber_plot.png"
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить график", default_name, "PNG (*.png)")
        if not path:
            return
        if not path.lower().endswith(".png"):
            path += ".png"
        try:
            self.canvas.figure.savefig(path, dpi=300, bbox_inches="tight")
            self.status.setText(f"График сохранён: {path}")
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка сохранения", str(exc))

    def export_csv(self):
        if not self.last_rows:
            QMessageBox.information(self, "Экспорт", "Сначала постройте график BER.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить результаты", "ber_results.csv", "CSV (*.csv)")
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file, delimiter=";")
                writer.writerow(["# Параметры эксперимента"])
                writer.writerow(["Дата и время", datetime.now().astimezone().isoformat(timespec="seconds")])
                for key, value in (self.last_params or {}).items():
                    writer.writerow([key, value])
                writer.writerow([])
                writer.writerow(["Модуляция", "Eb/N0, дБ", "Число ошибок", "Число битов",
                                 "Экспериментальная BER", "Теоретическая BER",
                                 "Верхняя граница 95% при нуле ошибок"])
                for mod, rows in self.last_rows.items():
                    for ebn0, ber, errors, n_bits, theory in rows:
                        writer.writerow([mod, ebn0, errors, n_bits, ber, theory,
                                         zero_error_upper_bound(n_bits) if errors == 0 else ""])
            self.status.setText(f"Результаты и параметры эксперимента сохранены: {path}")
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка экспорта", str(exc))
