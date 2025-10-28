import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                             QWidget, QPushButton, QLabel, QLineEdit, QCalendarWidget,
                             QListWidget)
from PyQt5.QtCore import QDate
import json

data = {}

class SimpleApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.initUI()
        
    def initUI(self):
        # Set window properties
        self.setWindowTitle('Calendar App')
        self.setGeometry(100, 100, 600, 400)  # x, y, width, height
        
        # Create central widget and main horizontal layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Left side - Calendar
        left_widget = QWidget()
        left_layout = QVBoxLayout()
        left_widget.setLayout(left_layout)
        
        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        left_layout.addWidget(self.calendar)
        
        # Right side - Text display and input
        right_widget = QWidget()
        right_layout = QVBoxLayout()
        right_widget.setLayout(right_layout)
        
        self.label = QLabel('Select a date from the calendar!')
        self.label.setStyleSheet("font-size: 14px; padding: 10px;")
        
        self.date_display = QLineEdit()
        self.date_display.setPlaceholderText('Selected date will appear here...')
        self.date_display.setReadOnly(True)
        
        self.text_input = QLineEdit()
        self.text_input.setPlaceholderText('Enter a task')
        
        self.button = QPushButton('Update Text')

        self.task_list = QListWidget()
        
        right_layout.addWidget(self.label)
        right_layout.addWidget(self.date_display)
        right_layout.addWidget(self.text_input)
        right_layout.addWidget(self.button)
        right_layout.addWidget(self.task_list)
        right_layout.addStretch()  # Push widgets to the top
        
        # Add left and right sections to main layout
        main_layout.addWidget(left_widget)
        main_layout.addWidget(right_widget)
        
        # Connect signals
        self.calendar.selectionChanged.connect(self.on_date_selected)
        self.button.clicked.connect(self.on_button_click)
        
        # Set initial date
        self.on_date_selected()
    
    def load_tasks(self, date):
        global data
        self.task_list.clear()
        try:
            with open('task_data.json', 'r') as file:
                data = json.load(file)
                if date in data:
                    for task in data[date]:
                        self.task_list.addItem(task)
        except:
            with open('task_data.json', 'w') as file:
                json.dump({}, file)

    def on_date_selected(self):
        selected_date = self.calendar.selectedDate()
        date_string = selected_date.toString("yyyy-MM-dd")
        day_name = selected_date.toString("dddd")
        
        self.date_display.setText(f"{date_string} ({day_name})")
        self.label.setText(f"Selected: {date_string}")

        self.load_tasks(date_string)
    
    def on_button_click(self):
        text = self.text_input.text()
        selected_date = self.calendar.selectedDate().toString("yyyy-MM-dd")
        global data
        if text:
            self.label.setText(f"{selected_date}: {text}")

            if selected_date not in data:
                data[selected_date] = {}
            data[selected_date][text] = "a"

        else:
            self.label.setText(f"Selected date: {selected_date}")

        with open('task_data.json', 'w') as file:
            json.dump(data, file)

        self.load_tasks(selected_date)

def main():
    app = QApplication(sys.argv)
    window = SimpleApp()
    window.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()