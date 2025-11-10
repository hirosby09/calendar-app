import sys
import json
import os
from datetime import datetime, timedelta
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                             QWidget, QPushButton, QLabel, QLineEdit, QCalendarWidget,
                             QListWidget, QDialog, QTimeEdit, QComboBox, QListWidgetItem,
                             QCheckBox, QMessageBox, QGroupBox)
from PyQt5.QtCore import QDate, QTime, QTimer, Qt
import threading
import time

class AddTaskDialog(QDialog):
    def __init__(self, parent=None, task_data=None):
        super().__init__(parent)
        self.is_editing = task_data is not None
        self.setWindowTitle("Edit Task" if self.is_editing else "Add New Task")
        self.setModal(True)
        self.setFixedSize(400, 350)
        self.initUI(task_data)
    
    def initUI(self, task_data):
        layout = QVBoxLayout()
        
        # Task name
        layout.addWidget(QLabel("Task Name:"))
        self.task_name = QLineEdit()
        self.task_name.setPlaceholderText("Enter task description...")
        if task_data:
            self.task_name.setText(task_data["name"])
        layout.addWidget(self.task_name)
        
        # Time
        layout.addWidget(QLabel("Time:"))
        self.time_edit = QTimeEdit()
        if task_data:
            time_obj = QTime.fromString(task_data["time"], "HH:mm")
            self.time_edit.setTime(time_obj)
        else:
            self.time_edit.setTime(QTime.currentTime())
        layout.addWidget(self.time_edit)
        
        # Tag
        layout.addWidget(QLabel("Tag:"))
        self.tag_combo = QComboBox()
        self.tag_combo.addItems(["Work", "Personal", "Health", "Shopping", "Urgent", "Other"])
        self.tag_combo.setEditable(True)
        if task_data:
            self.tag_combo.setCurrentText(task_data["tag"])
        layout.addWidget(self.tag_combo)
        
        # Reminder group
        reminder_group = QGroupBox("Reminder Settings")
        reminder_layout = QVBoxLayout()
        
        self.reminder_checkbox = QCheckBox("Enable desktop reminder")
        self.reminder_checkbox.setChecked(True)
        if task_data:
            self.reminder_checkbox.setChecked(task_data.get("reminder", True))
        reminder_layout.addWidget(self.reminder_checkbox)
        
        self.reminder_time_combo = QComboBox()
        self.reminder_time_combo.addItems(["5 minutes before", "10 minutes before", "15 minutes before", "30 minutes before", "1 hour before"])
        if task_data:
            reminder_time = task_data.get("reminder_time", "5 minutes before")
            self.reminder_time_combo.setCurrentText(reminder_time)
        reminder_layout.addWidget(self.reminder_time_combo)
        
        reminder_group.setLayout(reminder_layout)
        layout.addWidget(reminder_group)
        
        # Weekly repeat
        self.weekly_checkbox = QCheckBox("Repeat weekly")
        if task_data:
            self.weekly_checkbox.setChecked(task_data.get("weekly", False))
        layout.addWidget(self.weekly_checkbox)
        
        # Buttons
        button_layout = QHBoxLayout()
        self.cancel_button = QPushButton("Cancel")
        self.add_button = QPushButton("Update Task" if self.is_editing else "Add Task")
        self.add_button.setDefault(True)
        
        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.add_button)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # Connect signals
        self.cancel_button.clicked.connect(self.reject)
        self.add_button.clicked.connect(self.accept)

class App(QMainWindow):
    def __init__(self):
        super().__init__()
        # Get the absolute path to the data file in the same directory as the executable
        if getattr(sys, 'frozen', False):
            # Running as compiled executable
            base_path = os.path.dirname(sys.executable)
        else:
            # Running as script
            base_path = os.path.dirname(os.path.abspath(__file__))
        
        self.data_file = os.path.join(base_path, "tasks.json")
        self.tasks = self.load_tasks()
        self.current_filter = None
        self.reminder_timers = []
        self.task_data_map = {}
        self.initUI()
        self.start_reminder_checker()
        
    def load_tasks(self):
        """Load tasks from JSON file and remove old tasks"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r') as f:
                    tasks = json.load(f)
                
                # Remove tasks from previous days
                today = datetime.now().date()
                filtered_tasks = {}
                for date_str, date_tasks in tasks.items():
                    task_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                    if task_date >= today:
                        filtered_tasks[date_str] = date_tasks
                
                # Save filtered tasks back to file
                with open(self.data_file, 'w') as f:
                    json.dump(filtered_tasks, f, indent=2)
                
                return filtered_tasks
            except:
                return {}
        return {}
    
    def save_tasks(self):
        """Save tasks to JSON file"""
        with open(self.data_file, 'w') as f:
            json.dump(self.tasks, f, indent=2)
    
    def initUI(self):
        # Set window properties
        self.setWindowTitle('TaskSync')
        self.setGeometry(100, 100, 900, 430)
        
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
        
        # Right side - Task management
        right_widget = QWidget()
        right_layout = QVBoxLayout()
        right_widget.setLayout(right_layout)
        
        # Selected date display
        self.date_label = QLabel('Select a date from the calendar!')
        self.date_label.setStyleSheet("font-size: 14px; font-weight: bold; padding: 10px;")
        right_layout.addWidget(self.date_label)
        
        # Add task button
        self.add_task_button = QPushButton('Add New Task')
        self.add_task_button.setStyleSheet("padding: 8px; font-size: 12px;")
        right_layout.addWidget(self.add_task_button)
        
        # Edit/Remove buttons
        button_layout = QHBoxLayout()
        self.edit_button = QPushButton('Edit Selected Task')
        self.remove_button = QPushButton('Remove Selected Task')
        self.edit_button.setEnabled(False)
        self.remove_button.setEnabled(False)
        
        button_layout.addWidget(self.edit_button)
        button_layout.addWidget(self.remove_button)
        right_layout.addLayout(button_layout)
        
        # Task list
        right_layout.addWidget(QLabel("Tasks for selected day:"))
        self.task_list = QListWidget()
        self.task_list.itemSelectionChanged.connect(self.on_task_selection_changed)
        right_layout.addWidget(self.task_list)
        
        # Filter area
        filter_layout = QVBoxLayout()
        filter_layout.addWidget(QLabel("Filter by tag (shows all days):"))
        
        self.filter_combo = QComboBox()
        self.filter_combo.addItem("All Tags")
        self.filter_combo.addItems(["Work", "Personal", "Health", "Shopping", "Urgent", "Other"])
        self.filter_combo.currentTextChanged.connect(self.filter_tasks_by_tag)
        filter_layout.addWidget(self.filter_combo)
        
        right_layout.addLayout(filter_layout)
        
        # Add stretch to push everything up
        right_layout.addStretch()
        
        # Add left and right sections to main layout
        main_layout.addWidget(left_widget, 1)
        main_layout.addWidget(right_widget, 1)
        
        # Connect signals
        self.calendar.selectionChanged.connect(self.on_date_selected)
        self.add_task_button.clicked.connect(self.show_add_task_dialog)
        self.edit_button.clicked.connect(self.edit_selected_task)
        self.remove_button.clicked.connect(self.remove_selected_task)
        
        # Set initial date
        self.on_date_selected()
    
    def on_task_selection_changed(self):
        """Enable edit/remove buttons when a task is selected"""
        has_selection = len(self.task_list.selectedItems()) > 0
        self.edit_button.setEnabled(has_selection)
        self.remove_button.setEnabled(has_selection)
    
    def show_add_task_dialog(self, task_data=None):
        # If task_data is provided, we're editing. Otherwise, we're adding new.
        dialog = AddTaskDialog(self, task_data)
        if dialog.exec_() == QDialog.Accepted:
            if task_data is not None:  # Editing existing task
                self.update_task(
                    task_data,
                    dialog.task_name.text(),
                    dialog.time_edit.time().toString("HH:mm"),
                    dialog.tag_combo.currentText(),
                    dialog.weekly_checkbox.isChecked(),
                    dialog.reminder_checkbox.isChecked(),
                    dialog.reminder_time_combo.currentText()
                )
            else:  # Adding new task
                self.add_task(
                    dialog.task_name.text(),
                    dialog.time_edit.time().toString("HH:mm"),
                    dialog.tag_combo.currentText(),
                    dialog.weekly_checkbox.isChecked(),
                    dialog.reminder_checkbox.isChecked(),
                    dialog.reminder_time_combo.currentText()
                )
    
    def add_task(self, name, time_str, tag, weekly=False, reminder=True, reminder_time="5 minutes before"):
        if not name.strip():
            QMessageBox.warning(self, "Error", "Please enter a task name!")
            return
        
        selected_date = self.calendar.selectedDate()
        date_str = selected_date.toString("yyyy-MM-dd")
        
        task_data = {
            "name": name,
            "time": time_str,
            "tag": tag,
            "weekly": weekly,
            "reminder": reminder,
            "reminder_time": reminder_time
        }
        
        # Add task for selected date
        if date_str not in self.tasks:
            self.tasks[date_str] = []
        
        self.tasks[date_str].append(task_data)
        
        # If weekly, add for next 52 weeks
        if weekly:
            current_date = selected_date
            for week in range(1, 53):
                next_date = current_date.addDays(7 * week)
                next_date_str = next_date.toString("yyyy-MM-dd")
                if next_date_str not in self.tasks:
                    self.tasks[next_date_str] = []
                self.tasks[next_date_str].append(task_data.copy())
        
        # Sort tasks by time
        self.tasks[date_str].sort(key=lambda x: x["time"])
        
        self.save_tasks()
        self.update_task_list()
        self.schedule_reminder(date_str, task_data)
    
    def update_task(self, old_task_data, name, time_str, tag, weekly=False, reminder=True, reminder_time="5 minutes before"):
        """Update an existing task"""
        # Find and update the task in all dates
        updated = False
        for date_str, tasks in self.tasks.items():
            for i, task in enumerate(tasks):
                if (task["name"] == old_task_data["name"] and 
                    task["time"] == old_task_data["time"] and 
                    task["tag"] == old_task_data["tag"]):
                    
                    self.tasks[date_str][i] = {
                        "name": name,
                        "time": time_str,
                        "tag": tag,
                        "weekly": weekly,
                        "reminder": reminder,
                        "reminder_time": reminder_time
                    }
                    updated = True
        
        if updated:
            self.save_tasks()
            self.update_task_list()
    
    def edit_selected_task(self):
        selected_items = self.task_list.selectedItems()
        if not selected_items:
            return
        
        selected_item = selected_items[0]
        item_text = selected_item.text()
        
        # Get the task data from our mapping using text as key
        if item_text in self.task_data_map:
            task_data = self.task_data_map[item_text]
            self.show_add_task_dialog(task_data)  # This will now properly pass task_data
        else:
            QMessageBox.warning(self, "Error", "Could not find task data. Please try again.")

    def remove_selected_task(self):
        selected_items = self.task_list.selectedItems()
        if not selected_items:
            return
        
        selected_item = selected_items[0]
        item_text = selected_item.text()
        
        # Get the task data from our mapping using text as key
        if item_text in self.task_data_map:
            task_data = self.task_data_map[item_text]
            
            reply = QMessageBox.question(self, 'Confirm Removal', 
                                    f'Are you sure you want to remove "{task_data["name"]}"?',
                                    QMessageBox.Yes | QMessageBox.No)
            
            if reply == QMessageBox.Yes:
                self.remove_task(task_data)
        else:
            QMessageBox.warning(self, "Error", "Could not find task data. Please try again.")
    
    def remove_task(self, task_data):
        """Remove a task from all dates"""
        removed = False
        
        # Create a copy of tasks dictionary to avoid modification during iteration
        dates_to_check = list(self.tasks.keys())
        
        for date_str in dates_to_check:
            if date_str in self.tasks:
                # Remove tasks that match the criteria
                original_count = len(self.tasks[date_str])
                self.tasks[date_str] = [task for task in self.tasks[date_str] 
                                      if not (task["name"] == task_data["name"] and 
                                              task["time"] == task_data["time"] and 
                                              task["tag"] == task_data["tag"])]
                
                if len(self.tasks[date_str]) != original_count:
                    removed = True
                
                # Remove date if no tasks left
                if not self.tasks[date_str]:
                    del self.tasks[date_str]
        
        if removed:
            self.save_tasks()
            self.update_task_list()
            QMessageBox.information(self, "Success", "Task removed successfully!")
    
    def on_date_selected(self):
        selected_date = self.calendar.selectedDate()
        date_string = selected_date.toString("yyyy-MM-dd")
        day_name = selected_date.toString("dddd")
        
        self.date_label.setText(f"Selected: {date_string} ({day_name})")
        
        # Reset filter when date changes
        self.filter_combo.setCurrentIndex(0)
        self.current_filter = None
        
        self.update_task_list()
    
    def filter_tasks_by_tag(self, tag):
        if tag == "All Tags":
            self.current_filter = None
            self.update_task_list()
        else:
            self.current_filter = tag
            self.update_task_list()
    
    def update_task_list(self):
        self.task_list.clear()
        self.task_data_map.clear()  # Clear the mapping
        
        if self.current_filter:
            # Show all tasks with the selected tag, sorted by date and time
            all_filtered_tasks = []
            for date_str, tasks in sorted(self.tasks.items()):
                for task in tasks:
                    if task["tag"] == self.current_filter:
                        task_with_date = task.copy()
                        task_with_date["date"] = date_str
                        all_filtered_tasks.append(task_with_date)
            
            # Sort by date and time
            all_filtered_tasks.sort(key=lambda x: (x["date"], x["time"]))
            
            for task in all_filtered_tasks:
                reminder_icon = " 🔔" if task.get("reminder", True) else ""
                item_text = f"{task['date']} {task['time']} - {task['name']} [{task['tag']}]{reminder_icon}"
                item = QListWidgetItem(item_text)
                self.task_list.addItem(item)
                # Store mapping from item text to task data
                self.task_data_map[item_text] = task
        else:
            # Show tasks for selected date only
            selected_date = self.calendar.selectedDate()
            date_str = selected_date.toString("yyyy-MM-dd")
            
            if date_str in self.tasks:
                for task in self.tasks[date_str]:
                    reminder_icon = " 🔔" if task.get("reminder", True) else ""
                    item_text = f"{task['time']} - {task['name']} [{task['tag']}]{reminder_icon}"
                    item = QListWidgetItem(item_text)
                    self.task_list.addItem(item)
                    # Store mapping from item text to task data
                    task_with_date = task.copy()
                    task_with_date["date"] = date_str
                    self.task_data_map[item_text] = task_with_date
    
    def schedule_reminder(self, date_str, task_data):
        """Schedule a reminder for a task"""
        if not task_data.get("reminder", True):
            return
        
        # Calculate reminder time
        task_datetime = datetime.strptime(f"{date_str} {task_data['time']}", "%Y-%m-%d %H:%M")
        reminder_time_str = task_data.get("reminder_time", "5 minutes before")
        
        minutes_before = int(reminder_time_str.split(" ")[0])
        reminder_datetime = task_datetime - timedelta(minutes=minutes_before)
        
        # Only schedule if reminder is in the future
        if reminder_datetime > datetime.now():
            timer = threading.Timer(
                (reminder_datetime - datetime.now()).total_seconds(),
                self.show_reminder,
                [task_data["name"], task_data["time"], date_str]
            )
            timer.daemon = True
            timer.start()
            self.reminder_timers.append(timer)
    
    def show_reminder(self, task_name, task_time, task_date):
        """Show desktop reminder"""
        # This runs in a separate thread, so we use QTimer to show message in main thread
        QTimer.singleShot(0, lambda: self._show_reminder_gui(task_name, task_time, task_date))
    
    def _show_reminder_gui(self, task_name, task_time, task_date):
        """Show reminder message box (called in main thread)"""
        QMessageBox.information(
            self, 
            "Task Reminder", 
            f"Reminder: {task_name}\nTime: {task_time}\nDate: {task_date}",
            QMessageBox.Ok
        )
    
    def start_reminder_checker(self):
        """Start checking for reminders for all future tasks"""
        today = datetime.now().date()
        for date_str, tasks in self.tasks.items():
            task_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            if task_date >= today:
                for task in tasks:
                    self.schedule_reminder(date_str, task)

def main():
    app = QApplication(sys.argv)
    window = App()
    window.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
