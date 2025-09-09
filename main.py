import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import requests
import json
import threading
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import (
    TimeoutException, 
    NoSuchElementException, 
    WebDriverException,
    NoSuchWindowException,
    ElementNotInteractableException
)
import os
import subprocess
import platform
from pathlib import Path

class AutomationApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Enhanced Browser Automation Tool v2.0")
        self.root.geometry("900x700")
        
        # API Configuration
        self.api_base_url = "http://localhost:5000/api"
        
        # Variables
        self.scenarios = []
        self.selected_scenario = None
        self.upload_folder = tk.StringVar()
        self.download_path = tk.StringVar()
        self.show_browser = tk.BooleanVar(value=True)
        self.driver = None
        
        # Enhanced tab management
        self.tab_handles = {}  # Map tab variable names to window handles
        self.current_tab = None
        
        # Variable storage for data extraction
        self.variables = {}
        
        # Execution state
        self.execution_stopped = False
        
        self.setup_ui()
        self.load_scenarios()
    
    def setup_ui(self):
        """Thiết lập giao diện người dùng với các cải tiến"""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Title with version info
        title_label = ttk.Label(main_frame, text="Enhanced Browser Automation Tool v2.0", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # API Settings Frame
        api_frame = ttk.LabelFrame(main_frame, text="API Settings", padding="10")
        api_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        api_frame.columnconfigure(1, weight=1)
        
        ttk.Label(api_frame, text="Flask API URL:").grid(row=0, column=0, sticky=tk.W)
        self.api_url_entry = ttk.Entry(api_frame, width=50)
        self.api_url_entry.insert(0, "http://localhost:5000/api")
        self.api_url_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 5))
        
        refresh_btn = ttk.Button(api_frame, text="Refresh Scenarios", 
                                command=self.load_scenarios)
        refresh_btn.grid(row=0, column=2, padx=(5, 0))
        
        # Scenarios Frame
        scenarios_frame = ttk.LabelFrame(main_frame, text="Available Scenarios", padding="10")
        scenarios_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        scenarios_frame.columnconfigure(0, weight=1)
        scenarios_frame.rowconfigure(1, weight=1)
        
        # Scenarios listbox with scrollbar
        listbox_frame = ttk.Frame(scenarios_frame)
        listbox_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        listbox_frame.columnconfigure(0, weight=1)
        listbox_frame.rowconfigure(0, weight=1)
        
        self.scenarios_listbox = tk.Listbox(listbox_frame, height=8)
        self.scenarios_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.scenarios_listbox.bind('<<ListboxSelect>>', self.on_scenario_select)
        
        scrollbar = ttk.Scrollbar(listbox_frame, orient="vertical")
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.scenarios_listbox.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.scenarios_listbox.yview)
        
        # Enhanced Configuration Frame
        config_frame = ttk.LabelFrame(main_frame, text="Configuration", padding="10")
        config_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        config_frame.columnconfigure(1, weight=1)
        
        # Browser visibility
        ttk.Label(config_frame, text="Browser Visibility:").grid(row=0, column=0, sticky=tk.W)
        browser_frame = ttk.Frame(config_frame)
        browser_frame.grid(row=0, column=1, sticky=tk.W, padx=(10, 0))
        
        ttk.Radiobutton(browser_frame, text="Show Browser", variable=self.show_browser, 
                       value=True).pack(side=tk.LEFT)
        ttk.Radiobutton(browser_frame, text="Hide Browser (Headless)", 
                       variable=self.show_browser, value=False).pack(side=tk.LEFT, padx=(20, 0))
        
        # Upload folder configuration
        self.upload_label = ttk.Label(config_frame, text="Upload Folder:")
        self.upload_entry = ttk.Entry(config_frame, textvariable=self.upload_folder, state="disabled")
        self.upload_btn = ttk.Button(config_frame, text="Browse", 
                                    command=self.browse_upload_folder, state="disabled")
        
        # Download path configuration
        self.download_label = ttk.Label(config_frame, text="Download Path:")
        self.download_entry = ttk.Entry(config_frame, textvariable=self.download_path, state="disabled")
        self.download_btn = ttk.Button(config_frame, text="Browse", 
                                      command=self.browse_download_path, state="disabled")
        
        # Enhanced Control Frame - Single Task Creation Button
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=4, column=0, columnspan=3, pady=(0, 10))
        
        # Single "Tạo task" button
        self.create_task_btn = ttk.Button(control_frame, text="🚀 Tạo task", 
                                         command=self.create_task, state="disabled",
                                         style="Accent.TButton")
        self.create_task_btn.pack(expand=True)
        
        # Status and Log Frame
        log_frame = ttk.LabelFrame(main_frame, text="Status & Logs", padding="10")
        log_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(1, weight=1)
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready to create task...")
        status_label = ttk.Label(log_frame, textvariable=self.status_var, 
                                font=("Arial", 10, "bold"))
        status_label.grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        # Enhanced log text area
        self.log_text = scrolledtext.ScrolledText(log_frame, height=12, state="disabled")
        self.log_text.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights for main frame
        main_frame.rowconfigure(2, weight=1)
        main_frame.rowconfigure(5, weight=1)
    
    def log_message(self, message, level="INFO"):
        """Ghi log với level khác nhau"""
        timestamp = time.strftime('%H:%M:%S')
        level_prefix = {
            "INFO": "ℹ️",
            "SUCCESS": "✅", 
            "WARNING": "⚠️",
            "ERROR": "❌",
            "DEBUG": "🐛"
        }.get(level, "ℹ️")
        
        self.log_text.config(state="normal")
        self.log_text.insert(tk.END, f"[{timestamp}] {level_prefix} {message}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state="disabled")
        self.root.update_idletasks()
    
    def update_status(self, status):
        """Cập nhật trạng thái"""
        self.status_var.set(status)
        self.root.update_idletasks()
    
    def load_scenarios(self):
        """Tải danh sách kịch bản từ Flask API"""
        try:
            self.update_status("Loading scenarios...")
            api_url = self.api_url_entry.get().strip()
            if not api_url:
                api_url = "http://localhost:5000/api"
            
            response = requests.get(f"{api_url}/scenarios", timeout=10)
            
            if response.status_code == 200:
                self.scenarios = response.json()
                self.populate_scenarios_list()
                self.log_message(f"Loaded {len(self.scenarios)} scenarios successfully", "SUCCESS")
                self.update_status("Ready")
            else:
                raise Exception(f"Server returned status code: {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            error_msg = f"Failed to connect to Flask API: {str(e)}"
            self.log_message(error_msg, "ERROR")
            self.update_status("Connection failed")
            messagebox.showerror("Connection Error", error_msg)
        except Exception as e:
            error_msg = f"Error loading scenarios: {str(e)}"
            self.log_message(error_msg, "ERROR")
            self.update_status("Error")
            messagebox.showerror("Error", error_msg)
    
    def populate_scenarios_list(self):
        """Điền danh sách kịch bản vào listbox"""
        self.scenarios_listbox.delete(0, tk.END)
        for scenario in self.scenarios:
            status = "🟢" if scenario.get('is_public', False) else "🔴"
            workflow_type = self.get_workflow_type_indicator(scenario.get('steps', ''))
            self.scenarios_listbox.insert(tk.END, f"{status} {workflow_type} {scenario['name']}")
    
    def get_workflow_type_indicator(self, steps_data):
        """Xác định loại workflow và trả về indicator"""
        try:
            if isinstance(steps_data, str):
                data = json.loads(steps_data)
            else:
                data = steps_data
                
            if isinstance(data, dict) and data.get('workflow_type') == 'visual':
                return "🎨"  # Visual workflow
            else:
                return "📋"  # Linear workflow
        except:
            return "📋"  # Default to linear
    
    def on_scenario_select(self, event):
        """Xử lý khi chọn kịch bản"""
        selection = self.scenarios_listbox.curselection()
        if not selection:
            return
        
        index = selection[0]
        self.selected_scenario = self.scenarios[index]
        
        self.log_message(f"Selected scenario: {self.selected_scenario['name']}", "INFO")
        
        # Parse workflow data
        steps_data = self.selected_scenario.get('steps', [])
        if isinstance(steps_data, str):
            try:
                steps_data = json.loads(steps_data)
            except json.JSONDecodeError:
                self.log_message("Invalid JSON in scenario steps", "ERROR")
                return
        
        # Extract parameters and steps based on workflow type
        if isinstance(steps_data, dict) and steps_data.get('workflow_type') == 'visual':
            # Load parameters if available
            if 'parameters' in steps_data:
                self.load_parameters(steps_data['parameters'])
            steps = self.convert_visual_to_linear(steps_data)
        else:
            steps = steps_data if isinstance(steps_data, list) else []
        
        # Check requirements
        needs_upload = any(step.get('type') in ['upload'] for step in steps)
        needs_download = any(step.get('type') in ['download'] for step in steps)
        
        # Show/hide upload configuration
        if needs_upload:
            self.upload_label.grid(row=1, column=0, sticky=tk.W, pady=(10, 0))
            self.upload_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(10, 5), pady=(10, 0))
            self.upload_btn.grid(row=1, column=2, padx=(5, 0), pady=(10, 0))
            self.upload_entry.config(state="normal")
            self.upload_btn.config(state="normal")
        else:
            self.upload_label.grid_remove()
            self.upload_entry.grid_remove()
            self.upload_btn.grid_remove()
            self.upload_entry.config(state="disabled")
            self.upload_btn.config(state="disabled")
        
        # Show/hide download configuration
        if needs_download:
            row = 2 if needs_upload else 1
            self.download_label.grid(row=row, column=0, sticky=tk.W, pady=(10, 0))
            self.download_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), padx=(10, 5), pady=(10, 0))
            self.download_btn.grid(row=row, column=2, padx=(5, 0), pady=(10, 0))
            self.download_entry.config(state="normal")
            self.download_btn.config(state="normal")
        else:
            self.download_label.grid_remove()
            self.download_entry.grid_remove()
            self.download_btn.grid_remove()
            self.download_entry.config(state="disabled")
            self.download_btn.config(state="disabled")
        
        # Enable task creation button
        self.create_task_btn.config(state="normal")
    
    def convert_visual_to_linear(self, visual_data):
        """Chuyển đổi visual workflow thành linear steps để thực thi"""
        if not visual_data.get('nodes') or not visual_data.get('connections'):
            return []
        
        # Build execution order from visual workflow
        nodes_dict = {node['id']: node for node in visual_data['nodes']}
        connections = visual_data['connections']
        
        # Find start node
        start_node_id = visual_data.get('startNode')
        if not start_node_id:
            # Fallback: find node marked as start
            for node in visual_data['nodes']:
                if node.get('isStart') or node.get('type') == 'start':
                    start_node_id = node['id']
                    break
        
        if not start_node_id:
            self.log_message("No start node found in visual workflow", "ERROR")
            return []
        
        # Traverse workflow to build execution sequence
        execution_order = []
        visited = set()
        
        def traverse(node_id, path=[]):
            if node_id in visited or node_id in path:  # Prevent infinite loops
                return
            
            visited.add(node_id)
            current_path = path + [node_id]
            
            node = nodes_dict.get(node_id)
            if not node or node.get('type') == 'start':
                # Continue to next nodes
                pass
            else:
                # Convert node to step
                step = self.convert_node_to_step(node)
                if step:
                    execution_order.append(step)
            
            # Find next nodes (success connections have priority)
            next_nodes = []
            for conn in connections:
                if conn['source'] == node_id:
                    if conn['type'] == 'success':
                        next_nodes.insert(0, conn['target'])  # Prioritize success paths
                    else:
                        next_nodes.append(conn['target'])
            
            # Continue traversal
            for next_node_id in next_nodes:
                traverse(next_node_id, current_path)
        
        traverse(start_node_id)
        return execution_order
    
    def convert_node_to_step(self, node):
        """Chuyển đổi node thành step format"""
        node_type = node.get('type')
        node_data = node.get('data', {})
        
        if not node_type or node_type == 'start':
            return None
        
        # Convert based on node type
        step = {
            'type': node_type,
            **node_data
        }
        
        return step
    
    def browse_upload_folder(self):
        """Chọn thư mục upload"""
        folder = filedialog.askdirectory(title="Select Upload Folder")
        if folder:
            self.upload_folder.set(folder)
            self.log_message(f"Upload folder set to: {folder}")
    
    def browse_download_path(self):
        """Chọn đường dẫn download"""
        folder = filedialog.askdirectory(title="Select Download Path")
        if folder:
            self.download_path.set(folder)
            self.log_message(f"Download path set to: {folder}")
    
    def create_task(self):
        """Hiển thị dialog tạo task với parameter configuration"""
        if not self.selected_scenario:
            messagebox.showwarning("No Selection", "Please select a scenario first")
            return
        
        # Parse workflow để lấy parameters từ Start node
        steps_data = self.selected_scenario.get('steps', [])
        if isinstance(steps_data, str):
            try:
                steps_data = json.loads(steps_data)
            except json.JSONDecodeError:
                messagebox.showerror("Invalid Data", "Selected scenario contains invalid JSON data")
                return
        
        parameters = []
        
        # Tìm Start node và lấy parameters
        if isinstance(steps_data, dict) and steps_data.get('workflow_type') == 'visual':
            # Visual workflow
            if 'nodes' in steps_data:
                for node in steps_data['nodes']:
                    if node.get('type') == 'start' and 'data' in node and 'parameters' in node['data']:
                        parameters = node['data']['parameters']
                        break
        
        if not parameters:
            # Nếu không có parameters, chạy trực tiếp automation
            self.log_message("No parameters found, running automation directly...")
            self.run_automation_direct()
            return
        
        # Tạo dialog cấu hình task
        self.show_task_configuration_dialog(parameters)
    
    def show_task_configuration_dialog(self, parameters):
        """Hiển thị dialog cấu hình task với dynamic form"""
        task_window = tk.Toplevel(self.root)
        task_window.title(f"Task Configuration - {self.selected_scenario['name']}")
        task_window.geometry("600x500")
        task_window.transient(self.root)
        task_window.grab_set()
        
        # Main frame
        main_frame = ttk.Frame(task_window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text=f"Configure Task: {self.selected_scenario['name']}", 
                               font=("Arial", 14, "bold"))
        title_label.pack(pady=(0, 20))
        
        # Scrollable frame for parameters
        canvas = tk.Canvas(main_frame)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Thread count configuration
        thread_frame = ttk.LabelFrame(scrollable_frame, text="Execution Settings", padding="10")
        thread_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(thread_frame, text="Number of Threads:").pack(anchor=tk.W)
        thread_var = tk.IntVar(value=1)
        thread_spinbox = ttk.Spinbox(thread_frame, from_=1, to=10, textvariable=thread_var, width=10)
        thread_spinbox.pack(anchor=tk.W, pady=(5, 0))
        
        # Parameters configuration
        param_vars = {}
        
        if parameters:
            params_frame = ttk.LabelFrame(scrollable_frame, text="Workflow Parameters", padding="10")
            params_frame.pack(fill=tk.X, pady=(0, 15))
            
            for i, param in enumerate(parameters):
                param_name = param.get('name', f'param_{i}')
                param_type = param.get('type', 'string')
                default_value = param.get('defaultValue', '')
                
                # Parameter label
                param_label = ttk.Label(params_frame, text=f"{param_name} ({param_type}):")
                param_label.pack(anchor=tk.W, pady=(5, 0))
                
                # Parameter input based on type
                if param_type == 'file_path':
                    frame = ttk.Frame(params_frame)
                    frame.pack(fill=tk.X, pady=(5, 10))
                    
                    var = tk.StringVar(value=default_value)
                    entry = ttk.Entry(frame, textvariable=var)
                    entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
                    
                    browse_btn = ttk.Button(frame, text="Browse", 
                                          command=lambda v=var: self.browse_file_for_param(v))
                    browse_btn.pack(side=tk.RIGHT, padx=(5, 0))
                    
                    param_vars[param_name] = var
                    
                elif param_type == 'number':
                    var = tk.DoubleVar(value=float(default_value) if default_value else 0)
                    spinbox = ttk.Spinbox(params_frame, from_=0, to=999999, textvariable=var)
                    spinbox.pack(fill=tk.X, pady=(5, 10))
                    param_vars[param_name] = var
                    
                else:  # string
                    var = tk.StringVar(value=default_value)
                    entry = ttk.Entry(params_frame, textvariable=var)
                    entry.pack(fill=tk.X, pady=(5, 10))
                    param_vars[param_name] = var
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Buttons frame
        buttons_frame = ttk.Frame(main_frame)
        buttons_frame.pack(fill=tk.X, pady=(20, 0))
        
        # Cancel button
        cancel_btn = ttk.Button(buttons_frame, text="Cancel", 
                               command=task_window.destroy)
        cancel_btn.pack(side=tk.RIGHT, padx=(10, 0))
        
        # Execute button
        execute_btn = ttk.Button(buttons_frame, text="Execute Task", 
                                command=lambda: self.execute_task_with_config(
                                    task_window, thread_var.get(), param_vars),
                                style="Accent.TButton")
        execute_btn.pack(side=tk.RIGHT)
        
    def browse_file_for_param(self, var):
        """Browse file for parameter"""
        filename = filedialog.askopenfilename(
            title="Select File",
            filetypes=[
                ("Text files", "*.txt"),
                ("All files", "*.*")
            ]
        )
        if filename:
            var.set(filename)
    
    def execute_task_with_config(self, dialog_window, thread_count, param_vars):
        """Execute task with user configuration"""
        # Collect parameter values
        parameter_values = {}
        for param_name, var in param_vars.items():
            parameter_values[param_name] = var.get()
        
        # Store configuration
        self.task_config = {
            'thread_count': thread_count,
            'parameters': parameter_values
        }
        
        # Close dialog
        dialog_window.destroy()
        
        # Log configuration
        self.log_message(f"Task Configuration:", "INFO")
        self.log_message(f"  Threads: {thread_count}", "INFO")
        for param_name, value in parameter_values.items():
            self.log_message(f"  {param_name}: {value}", "INFO")
        
        # Execute automation with configuration
        self.run_automation_with_config()
    
    def run_automation_with_config(self):
        """Run automation with task configuration"""
        # Set variables from parameters
        if hasattr(self, 'task_config') and self.task_config:
            for param_name, value in self.task_config['parameters'].items():
                self.variables[param_name] = value
        
        # For now, run single thread (multi-threading can be added later)
        self.run_automation_direct()
    
    def run_automation_direct(self):
        """Run automation directly without dialog (renamed from run_automation)"""
        if not self.selected_scenario:
            messagebox.showwarning("No Selection", "Please select a scenario first")
            return
        
        # Enhanced validation
        steps_data = self.selected_scenario.get('steps', [])
        if isinstance(steps_data, str):
            try:
                steps_data = json.loads(steps_data)
            except json.JSONDecodeError:
                messagebox.showerror("Invalid Data", "Selected scenario contains invalid JSON data")
                return
        
        # Convert and validate steps
        if isinstance(steps_data, dict) and steps_data.get('workflow_type') == 'visual':
            steps = self.convert_visual_to_linear(steps_data)
        else:
            steps = steps_data if isinstance(steps_data, list) else []
        
        if not steps:
            messagebox.showwarning("Empty Workflow", "No executable steps found in the selected workflow")
            return
        
        # Check configuration requirements
        needs_upload = any(step.get('type') == 'upload' for step in steps)
        needs_download = any(step.get('type') == 'download' for step in steps)
        
        if needs_upload and not self.upload_folder.get():
            messagebox.showwarning("Configuration Error", "Please select an upload folder")
            return
        
        if needs_download and not self.download_path.get():
            messagebox.showwarning("Configuration Error", "Please select a download path")
            return
        
        # Clear logs
        self.log_text.config(state="normal")
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state="disabled")
        
        # Reset execution state
        self.execution_stopped = False
        
        # Update UI state (disable task creation during execution)
        self.create_task_btn.config(state="disabled")
        
        # Start automation in separate thread
        self.log_message(f"Starting automation: {self.selected_scenario['name']}", "INFO")
        self.log_message(f"Total steps to execute: {len(steps)}", "INFO")
        
        automation_thread = threading.Thread(target=self.run_automation_thread)
        automation_thread.daemon = True
        automation_thread.start()

    def setup_webdriver(self):
        """Thiết lập WebDriver với cải tiến"""
        try:
            chrome_options = Options()
            
            if not self.show_browser.get():
                chrome_options.add_argument("--headless")
                self.log_message("Running in headless mode")
            else:
                self.log_message("Running with visible browser")
            
            # Download preferences
            if self.download_path.get():
                prefs = {
                    "download.default_directory": self.download_path.get(),
                    "download.prompt_for_download": False,
                    "download.directory_upgrade": True,
                    "safebrowsing.enabled": True
                }
                chrome_options.add_experimental_option("prefs", prefs)
            
            # Additional options for stability
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--disable-web-security")
            chrome_options.add_argument("--allow-running-insecure-content")
            
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.implicitly_wait(10)
            
            # Initialize tab management
            self.tab_handles = {"main_tab": self.driver.current_window_handle}
            self.current_tab = "main_tab"
            
            # Initialize variables
            self.variables = {}
            self.execution_stopped = False
            
            self.log_message("WebDriver initialized successfully", "SUCCESS")
            return True
            
        except Exception as e:
            error_msg = f"Failed to initialize WebDriver: {str(e)}"
            self.log_message(error_msg, "ERROR")
            messagebox.showerror("WebDriver Error", error_msg)
            return False
    
    def execute_step(self, step):
        """Thực hiện một bước trong kịch bản - Enhanced với các step mới"""
        if self.execution_stopped:
            return False
            
        step_type = step.get('type')
        self.log_message(f"Executing step: {step_type}")
        
        try:
            # BASIC ACTIONS
            if step_type == 'open_browser':
                return self.execute_open_browser(step)
            elif step_type == 'wait':
                return self.execute_wait(step)
            elif step_type == 'wait_element':
                return self.execute_wait_element(step)
            
            # NAVIGATION NODES (NEW)
            elif step_type == 'new_tab':
                return self.execute_new_tab(step)
            elif step_type == 'activate_tab':
                return self.execute_activate_tab(step)
            elif step_type == 'open_url':
                return self.execute_open_url(step)
            elif step_type == 'close_tab':
                return self.execute_close_tab(step)
            elif step_type == 'go_back':
                return self.execute_go_back(step)
            elif step_type == 'reload_page':
                return self.execute_reload_page(step)
            
            # USER INTERACTIONS (ENHANCED)
            elif step_type == 'click':
                return self.execute_click(step)
            elif step_type == 'type_text':
                return self.execute_type_text(step)
            elif step_type == 'scroll':
                return self.execute_scroll(step)
            
            # KEYBOARD NODES (NEW)
            elif step_type == 'press_key':
                return self.execute_press_key(step)
            
            # DATA NODES (NEW)
            elif step_type == 'element_exists':
                return self.execute_element_exists(step)
            elif step_type == 'get_text':
                return self.execute_get_text(step)
            elif step_type == 'set_variable':
                return self.execute_set_variable(step)
            
            # FILE OPERATIONS (ENHANCED)
            elif step_type == 'upload':
                return self.execute_upload(step)
            elif step_type == 'download':
                return self.execute_download(step)
            elif step_type == 'screenshot':
                return self.execute_screenshot(step)
            elif step_type == 'read_file_text':
                return self.execute_read_file_text(step)
            elif step_type == 'file_action':
                return self.execute_file_action(step)
            
            # BROWSER OPERATIONS (NEW)
            elif step_type == 'cookie_management':
                return self.execute_cookie_management(step)
            
            # CONTROL FLOW
            elif step_type == 'javascript':
                return self.execute_javascript(step)
            elif step_type == 'condition':
                return self.execute_condition(step)
            elif step_type == 'loop':
                return self.execute_loop(step)
            
            else:
                self.log_message(f"Unknown step type: {step_type}", "WARNING")
                return True
                
        except TimeoutException:
            error_msg = f"Timeout in step: {step_type}"
            self.log_message(error_msg, "ERROR")
            raise Exception(error_msg)
        except NoSuchElementException:
            error_msg = f"Element not found in step: {step_type}"
            self.log_message(error_msg, "ERROR")
            raise Exception(error_msg)
        except Exception as e:
            error_msg = f"Error in step {step_type}: {str(e)}"
            self.log_message(error_msg, "ERROR")
            raise Exception(error_msg)

    # BASIC ACTIONS IMPLEMENTATION
    def execute_open_browser(self, step):
        """Mở trang web trong browser"""
        url = step.get('url', 'about:blank')
        url = self.resolve_variables(url)
        self.driver.get(url)
        self.log_message(f"Opened URL: {url}", "SUCCESS")
        return True

    def execute_wait(self, step):
        """Chờ thời gian cố định"""
        duration = step.get('duration', 1)
        self.log_message(f"Waiting for {duration} seconds...")
        time.sleep(duration)
        return True

    def execute_wait_element(self, step):
        """Chờ element xuất hiện"""
        xpath = step.get('xpath')
        xpath = self.resolve_variables(xpath)
        timeout = step.get('timeout', 10)
        if xpath:
            self.log_message(f"Waiting for element: {xpath}")
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.XPATH, xpath))
            )
            self.log_message("Element found", "SUCCESS")
        else:
            self.log_message("No xpath provided for wait_element", "WARNING")
        return True

    # NAVIGATION NODES IMPLEMENTATION (NEW)
    def execute_new_tab(self, step):
        """Mở tab mới"""
        url = step.get('url', '')
        url = self.resolve_variables(url)
        tab_variable = step.get('tab_variable', f'tab_{len(self.tab_handles)}')
        tab_variable = self.resolve_variables(tab_variable)
        
        # Open new tab
        self.driver.execute_script("window.open('');")
        
        # Switch to new tab
        new_handle = None
        for handle in self.driver.window_handles:
            if handle not in self.tab_handles.values():
                new_handle = handle
                break
        
        if new_handle:
            self.tab_handles[tab_variable] = new_handle
            self.driver.switch_to.window(new_handle)
            self.current_tab = tab_variable
            
            if url:
                self.driver.get(url)
                self.log_message(f"Opened new tab '{tab_variable}' with URL: {url}", "SUCCESS")
            else:
                self.log_message(f"Opened new blank tab '{tab_variable}'", "SUCCESS")
        else:
            raise Exception("Failed to create new tab")
        
        return True

    def execute_activate_tab(self, step):
        """Chuyển đổi tab"""
        tab_variable = step.get('tab_variable', 'main_tab')
        
        if tab_variable in self.tab_handles:
            handle = self.tab_handles[tab_variable]
            try:
                self.driver.switch_to.window(handle)
                self.current_tab = tab_variable
                self.log_message(f"Switched to tab: {tab_variable}", "SUCCESS")
            except NoSuchWindowException:
                self.log_message(f"Tab '{tab_variable}' no longer exists", "ERROR")
                # Remove from tab handles
                del self.tab_handles[tab_variable]
                raise Exception(f"Tab '{tab_variable}' not found")
        else:
            raise Exception(f"Tab variable '{tab_variable}' not found")
        
        return True

    def execute_open_url(self, step):
        """Điều hướng đến URL trong tab hiện tại"""
        url = step.get('url', 'about:blank')
        url = self.resolve_variables(url)
        self.driver.get(url)
        self.log_message(f"Navigated to URL: {url}", "SUCCESS")
        return True

    def execute_close_tab(self, step):
        """Đóng tab"""
        close_current = step.get('close_current', True)
        tab_variable = step.get('tab_variable', '')
        
        if close_current:
            # Close current tab
            if len(self.tab_handles) > 1:
                current_handle = self.driver.current_window_handle
                self.driver.close()
                
                # Remove from tab handles
                for var, handle in list(self.tab_handles.items()):
                    if handle == current_handle:
                        del self.tab_handles[var]
                        break
                
                # Switch to remaining tab
                remaining_handle = list(self.tab_handles.values())[0]
                self.driver.switch_to.window(remaining_handle)
                self.current_tab = list(self.tab_handles.keys())[0]
                
                self.log_message("Closed current tab", "SUCCESS")
            else:
                self.log_message("Cannot close the last remaining tab", "WARNING")
        else:
            # Close specific tab
            if tab_variable in self.tab_handles:
                handle = self.tab_handles[tab_variable]
                current_handle = self.driver.current_window_handle
                
                self.driver.switch_to.window(handle)
                self.driver.close()
                del self.tab_handles[tab_variable]
                
                # Switch back if we're not closing current tab
                if handle != current_handle and current_handle in self.tab_handles.values():
                    self.driver.switch_to.window(current_handle)
                else:
                    # Switch to any remaining tab
                    if self.tab_handles:
                        remaining_handle = list(self.tab_handles.values())[0]
                        self.driver.switch_to.window(remaining_handle)
                        self.current_tab = list(self.tab_handles.keys())[0]
                
                self.log_message(f"Closed tab: {tab_variable}", "SUCCESS")
            else:
                raise Exception(f"Tab variable '{tab_variable}' not found")
        
        return True

    def execute_go_back(self, step):
        """Quay lại trang trước"""
        steps = step.get('steps', 1)
        for _ in range(steps):
            self.driver.back()
            time.sleep(0.5)  # Small delay between back steps
        self.log_message(f"Went back {steps} step(s)", "SUCCESS")
        return True

    def execute_reload_page(self, step):
        """Tải lại trang"""
        force_reload = step.get('force_reload', False)
        if force_reload:
            # Force reload with Ctrl+F5
            ActionChains(self.driver).key_down(Keys.CONTROL).key_down(Keys.F5).key_up(Keys.F5).key_up(Keys.CONTROL).perform()
        else:
            self.driver.refresh()
        self.log_message("Page reloaded", "SUCCESS")
        return True

    # USER INTERACTIONS IMPLEMENTATION (ENHANCED)
    def execute_click(self, step):
        """Click element với các tùy chọn nâng cao"""
        xpath = step.get('xpath')
        xpath = self.resolve_variables(xpath)
        click_type = step.get('click_type', 'single')
        wait_timeout = step.get('wait_timeout', 10)
        
        if xpath:
            self.log_message(f"Clicking element: {xpath} ({click_type})")
            element = WebDriverWait(self.driver, wait_timeout).until(
                EC.element_to_be_clickable((By.XPATH, xpath))
            )
            
            actions = ActionChains(self.driver)
            if click_type == 'double':
                actions.double_click(element).perform()
            elif click_type == 'right':
                actions.context_click(element).perform()
            else:  # single click
                element.click()
            
            self.log_message(f"{click_type.title()} click successful", "SUCCESS")
        else:
            self.log_message("No xpath provided for click", "WARNING")
        
        return True

    def execute_type_text(self, step):
        """Type text với các tùy chọn nâng cao"""
        xpath = step.get('xpath')
        xpath = self.resolve_variables(xpath)
        text = step.get('text', '')
        text = self.resolve_variables(text)
        clear_first = step.get('clear_first', True)
        typing_speed = step.get('typing_speed', 'normal')
        
        if xpath:
            self.log_message(f"Typing into element: {xpath}")
            element = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, xpath))
            )
            
            if clear_first:
                element.clear()
            
            # Simulate typing speed
            if typing_speed == 'slow':
                for char in text:
                    element.send_keys(char)
                    time.sleep(0.1)  # Human-like typing
            elif typing_speed == 'fast':
                element.send_keys(text)
            else:  # normal
                for char in text:
                    element.send_keys(char)
                    time.sleep(0.02)  # Slightly delayed typing
            
            self.log_message("Text input successful", "SUCCESS")
        else:
            self.log_message("No xpath provided for type_text", "WARNING")
        
        return True

    def execute_scroll(self, step):
        """Scroll trang hoặc element với các tùy chọn nâng cao"""
        direction = step.get('direction', 'down')
        pixels = step.get('pixels', 500)
        target_element = step.get('target_element', '')
        smooth = step.get('smooth', True)
        
        scroll_script = ""
        
        if target_element:
            # Scroll specific element
            try:
                element = self.driver.find_element(By.XPATH, target_element)
                if direction == 'up':
                    scroll_script = f"arguments[0].scrollTop -= {pixels};"
                elif direction == 'down':
                    scroll_script = f"arguments[0].scrollTop += {pixels};"
                elif direction == 'left':
                    scroll_script = f"arguments[0].scrollLeft -= {pixels};"
                elif direction == 'right':
                    scroll_script = f"arguments[0].scrollLeft += {pixels};"
                elif direction == 'top':
                    scroll_script = "arguments[0].scrollTop = 0;"
                elif direction == 'bottom':
                    scroll_script = "arguments[0].scrollTop = arguments[0].scrollHeight;"
                
                self.driver.execute_script(scroll_script, element)
                self.log_message(f"Scrolled element {direction}", "SUCCESS")
            except NoSuchElementException:
                self.log_message(f"Target element not found: {target_element}", "WARNING")
                return False
        else:
            # Scroll page
            if direction == 'up':
                scroll_script = f"window.scrollBy(0, -{pixels});"
            elif direction == 'down':
                scroll_script = f"window.scrollBy(0, {pixels});"
            elif direction == 'left':
                scroll_script = f"window.scrollBy(-{pixels}, 0);"
            elif direction == 'right':
                scroll_script = f"window.scrollBy({pixels}, 0);"
            elif direction == 'top':
                scroll_script = "window.scrollTo(0, 0);"
            elif direction == 'bottom':
                scroll_script = "window.scrollTo(0, document.body.scrollHeight);"
            
            if smooth:
                scroll_script = scroll_script.replace('scrollBy', 'scrollBy').replace('scrollTo', 'scrollTo')
                # Add smooth behavior for modern browsers
                if 'scrollBy' in scroll_script or 'scrollTo' in scroll_script:
                    scroll_script = scroll_script.replace(');', ', {behavior: "smooth"});')
            
            self.driver.execute_script(scroll_script)
            self.log_message(f"Scrolled page {direction}", "SUCCESS")
        
        return True

    # KEYBOARD NODES IMPLEMENTATION (NEW)
    def execute_press_key(self, step):
        """Nhấn phím hoặc tổ hợp phím"""
        key_combination = step.get('key_combination', 'Enter')
        modifier_keys = step.get('modifier_keys', '')
        hold_duration = step.get('hold_duration', 0.1)
        
        self.log_message(f"Pressing key combination: {key_combination}")
        
        # Map key names to Selenium Keys
        key_map = {
            'Enter': Keys.ENTER,
            'Escape': Keys.ESCAPE,
            'Space': Keys.SPACE,
            'Tab': Keys.TAB,
            'Backspace': Keys.BACKSPACE,
            'Delete': Keys.DELETE,
            'Home': Keys.HOME,
            'End': Keys.END,
            'PageUp': Keys.PAGE_UP,
            'PageDown': Keys.PAGE_DOWN,
            'ArrowUp': Keys.ARROW_UP,
            'ArrowDown': Keys.ARROW_DOWN,
            'ArrowLeft': Keys.ARROW_LEFT,
            'ArrowRight': Keys.ARROW_RIGHT,
            'F1': Keys.F1, 'F2': Keys.F2, 'F3': Keys.F3, 'F4': Keys.F4,
            'F5': Keys.F5, 'F6': Keys.F6, 'F7': Keys.F7, 'F8': Keys.F8,
            'F9': Keys.F9, 'F10': Keys.F10, 'F11': Keys.F11, 'F12': Keys.F12,
        }
        
        actions = ActionChains(self.driver)
        
        # Handle modifier keys
        modifiers = []
        if modifier_keys:
            if 'ctrl' in modifier_keys.lower():
                modifiers.append(Keys.CONTROL)
            if 'alt' in modifier_keys.lower():
                modifiers.append(Keys.ALT)
            if 'shift' in modifier_keys.lower():
                modifiers.append(Keys.SHIFT)
        
        # Press modifier keys
        for modifier in modifiers:
            actions.key_down(modifier)
        
        # Press main key
        main_key = key_map.get(key_combination, key_combination)
        actions.send_keys(main_key)
        
        # Release modifier keys
        for modifier in reversed(modifiers):
            actions.key_up(modifier)
        
        actions.perform()
        
        # Hold duration
        if hold_duration > 0.1:
            time.sleep(hold_duration - 0.1)
        
        self.log_message(f"Key press successful: {key_combination}", "SUCCESS")
        return True

    # DATA NODES IMPLEMENTATION (NEW)
    def execute_element_exists(self, step):
        """Kiểm tra sự tồn tại của element"""
        xpath = step.get('xpath')
        xpath = self.resolve_variables(xpath)
        save_result = step.get('save_result', True)
        result_variable = step.get('result_variable', 'element_exists')
        result_variable = self.resolve_variables(result_variable)
        
        if xpath:
            try:
                self.driver.find_element(By.XPATH, xpath)
                result = True
                self.log_message(f"Element exists: {xpath}", "SUCCESS")
            except NoSuchElementException:
                result = False
                self.log_message(f"Element does not exist: {xpath}", "INFO")
            
            if save_result:
                self.variables[result_variable] = result
                self.log_message(f"Saved result to variable '{result_variable}': {result}", "DEBUG")
        else:
            self.log_message("No xpath provided for element_exists", "WARNING")
            result = False
        
        return True

    def execute_get_text(self, step):
        """Trích xuất text từ element"""
        xpath = step.get('xpath')
        xpath = self.resolve_variables(xpath)
        attribute = step.get('attribute', 'text')
        save_variable = step.get('save_variable', 'extracted_text')
        save_variable = self.resolve_variables(save_variable)
        
        if xpath:
            self.log_message(f"Getting {attribute} from element: {xpath}")
            element = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.XPATH, xpath))
            )
            
            if attribute == 'text':
                extracted_value = element.text
            else:
                extracted_value = element.get_attribute(attribute)
            
            self.variables[save_variable] = extracted_value
            self.log_message(f"Extracted {attribute}: '{extracted_value}' -> saved to '{save_variable}'", "SUCCESS")
        else:
            self.log_message("No xpath provided for get_text", "WARNING")
        
        return True

    def execute_set_variable(self, step):
        """Set value cho variable"""
        variable_name = step.get('variable_name', '')
        variable_value = step.get('variable_value', '')
        value_type = step.get('value_type', 'string')
        
        if variable_name:
            # Resolve variables in value
            resolved_value = self.resolve_variables(variable_value)
            
            # Convert based on type
            try:
                if value_type == 'number':
                    final_value = float(resolved_value) if '.' in resolved_value else int(resolved_value)
                elif value_type == 'boolean':
                    final_value = resolved_value.lower() in ['true', '1', 'yes', 'on']
                elif value_type == 'json':
                    final_value = json.loads(resolved_value)
                else:  # string
                    final_value = resolved_value
                
                self.variables[variable_name] = final_value
                self.log_message(f"Variable '{variable_name}' = {final_value} ({value_type})", "SUCCESS")
                
            except (ValueError, json.JSONDecodeError) as e:
                # Fallback to string if conversion fails
                self.variables[variable_name] = resolved_value
                self.log_message(f"Variable '{variable_name}' = {resolved_value} (fallback to string due to: {str(e)})", "WARNING")
        else:
            self.log_message("No variable name provided for set_variable", "WARNING")
        
        return True

    # FILE OPERATIONS IMPLEMENTATION (ENHANCED)
    def execute_upload(self, step):
        """Upload file với tùy chọn nâng cao"""
        xpath = step.get('xpath')
        xpath = self.resolve_variables(xpath)
        file_path = step.get('file_path', '')
        file_path = self.resolve_variables(file_path)
        wait_after = step.get('wait_after', 2)
        
        if xpath and file_path:
            # Resolve file path
            if not os.path.isabs(file_path) and self.upload_folder.get():
                file_path = os.path.join(self.upload_folder.get(), file_path)
            
            if os.path.exists(file_path):
                self.log_message(f"Uploading file: {file_path}")
                element = self.driver.find_element(By.XPATH, xpath)
                element.send_keys(file_path)
                
                if wait_after > 0:
                    time.sleep(wait_after)
                
                self.log_message("File upload successful", "SUCCESS")
            else:
                raise Exception(f"File not found: {file_path}")
        else:
            self.log_message("Missing xpath or file_path for upload", "WARNING")
        
        return True

    def execute_download(self, step):
        """Download file với timeout và verification"""
        xpath = step.get('xpath')
        save_path = step.get('save_path', '')
        wait_timeout = step.get('wait_timeout', 30)
        
        if xpath:
            self.log_message(f"Clicking download element: {xpath}")
            element = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, xpath))
            )
            
            # Get initial file list if save_path is provided
            initial_files = set()
            download_dir = save_path or self.download_path.get()
            if download_dir and os.path.exists(download_dir):
                initial_files = set(os.listdir(download_dir))
            
            element.click()
            self.log_message("Download initiated", "SUCCESS")
            
            # Wait for download completion
            if download_dir:
                start_time = time.time()
                while time.time() - start_time < wait_timeout:
                    current_files = set(os.listdir(download_dir))
                    new_files = current_files - initial_files
                    
                    # Check for completed downloads (no .crdownload or .tmp files)
                    completed_files = [f for f in new_files if not f.endswith(('.crdownload', '.tmp', '.partial'))]
                    
                    if completed_files:
                        self.log_message(f"Download completed: {completed_files[0]}", "SUCCESS")
                        break
                    
                    time.sleep(1)
                else:
                    self.log_message("Download timeout - file may still be downloading", "WARNING")
            else:
                # Just wait the specified timeout
                time.sleep(min(wait_timeout, 10))
        else:
            self.log_message("No xpath provided for download", "WARNING")
        
        return True

    def execute_screenshot(self, step):
        """Chụp màn hình với tùy chọn nâng cao"""
        save_path = step.get('save_path', '')
        full_page = step.get('full_page', False)
        element_xpath = step.get('element_xpath', '')
        
        if not save_path:
            save_path = f"screenshot_{int(time.time())}.png"
        
        # Ensure directory exists
        save_dir = os.path.dirname(save_path)
        if save_dir and not os.path.exists(save_dir):
            os.makedirs(save_dir)
        
        try:
            if element_xpath:
                # Screenshot specific element
                element = self.driver.find_element(By.XPATH, element_xpath)
                element.screenshot(save_path)
                self.log_message(f"Element screenshot saved: {save_path}", "SUCCESS")
            elif full_page:
                # Full page screenshot
                self.driver.save_screenshot(save_path)
                self.log_message(f"Full page screenshot saved: {save_path}", "SUCCESS")
            else:
                # Viewport screenshot
                self.driver.save_screenshot(save_path)
                self.log_message(f"Viewport screenshot saved: {save_path}", "SUCCESS")
        except Exception as e:
            raise Exception(f"Screenshot failed: {str(e)}")
        
        return True

    def execute_read_file_text(self, step):
        """Đọc nội dung file text với split delimiter và variable mapping"""
        file_path = step.get('file_path', '')
        file_path = self.resolve_variables(file_path)
        mode = step.get('mode', 'single_line')  # single_line or full_file
        random_line = step.get('random', False)
        remove_after_read = step.get('remove_after_read', False)
        delimiter = step.get('delimiter', '\\n')
        variable_mappings = step.get('variable_mappings', [])
        
        if not file_path:
            self.log_message("No file path provided for read_file_text", "WARNING")
            return True
        
        try:
            if not os.path.exists(file_path):
                raise Exception(f"File not found: {file_path}")
            
            self.log_message(f"Reading file: {file_path}")
            
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            if not lines:
                self.log_message("File is empty", "WARNING")
                return True
            
            content = ""
            line_to_remove = None
            
            if mode == 'single_line':
                if random_line:
                    import random
                    selected_line = random.choice(lines)
                    line_to_remove = selected_line
                else:
                    selected_line = lines[0]  # First line
                    line_to_remove = selected_line
                
                content = selected_line.strip()
                self.log_message(f"Read line: {content}")
                
            else:  # full_file
                content = ''.join(lines).strip()
                self.log_message(f"Read full file ({len(lines)} lines)")
            
            # Split content by delimiter if specified
            if delimiter and delimiter != '\\n' and variable_mappings:
                # Replace \\n with actual newline
                actual_delimiter = delimiter.replace('\\n', '\n')
                parts = content.split(actual_delimiter)
                
                self.log_message(f"Split into {len(parts)} parts using delimiter '{delimiter}'")
                
                # Map parts to variables
                for mapping in variable_mappings:
                    part_index = int(mapping.get('line_part', 0))
                    variable_name = mapping.get('variable_name', '')
                    
                    if variable_name and part_index < len(parts):
                        part_value = parts[part_index].strip()
                        self.variables[variable_name] = part_value
                        self.log_message(f"Mapped part {part_index} → {variable_name}: '{part_value}'", "SUCCESS")
            else:
                # Save entire content to first variable mapping if available
                if variable_mappings and len(variable_mappings) > 0:
                    variable_name = variable_mappings[0].get('variable_name', 'file_content')
                    self.variables[variable_name] = content
                    self.log_message(f"Saved content to variable '{variable_name}'", "SUCCESS")
            
            # Remove line from file if requested (only for single_line mode)
            if remove_after_read and mode == 'single_line' and line_to_remove:
                try:
                    remaining_lines = [line for line in lines if line != line_to_remove]
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.writelines(remaining_lines)
                    self.log_message(f"Removed line from file", "SUCCESS")
                except Exception as e:
                    self.log_message(f"Failed to remove line: {str(e)}", "WARNING")
            
            return True
            
        except Exception as e:
            error_msg = f"Error reading file: {str(e)}"
            self.log_message(error_msg, "ERROR")
            raise Exception(error_msg)

    def execute_file_action(self, step):
        """Thực hiện các thao tác file: write hoặc delete"""
        action = step.get('action', 'write')  # write or delete
        file_path = step.get('file_path', '')
        file_path = self.resolve_variables(file_path)
        source_variable = step.get('source_variable', '')
        file_format = step.get('file_format', 'txt')  # txt, csv, json
        write_mode = step.get('write_mode', 'append')  # overwrite or append
        append_mode = step.get('append_mode', 'new_line')  # new_line or same_line
        
        if not file_path:
            self.log_message("No file path provided for file_action", "WARNING")
            return True
        
        try:
            if action == 'delete':
                if os.path.exists(file_path):
                    os.remove(file_path)
                    self.log_message(f"File deleted: {file_path}", "SUCCESS")
                else:
                    self.log_message(f"File not found (already deleted?): {file_path}", "WARNING")
                return True
            
            elif action == 'write':
                if not source_variable:
                    self.log_message("No source variable provided for write action", "WARNING")
                    return True
                
                # Get data from variable
                if source_variable not in self.variables:
                    raise Exception(f"Source variable '{source_variable}' not found")
                
                data = self.variables[source_variable]
                self.log_message(f"Writing data from variable '{source_variable}' to file: {file_path}")
                
                # Ensure directory exists
                os.makedirs(os.path.dirname(file_path), exist_ok=True)
                
                # Format data based on file format
                if file_format == 'json':
                    if not isinstance(data, (dict, list)):
                        # Try to parse as JSON if it's a string
                        try:
                            data = json.loads(str(data))
                        except json.JSONDecodeError:
                            # Wrap in JSON structure
                            data = {"value": str(data)}
                    
                    formatted_data = json.dumps(data, indent=2, ensure_ascii=False)
                    
                elif file_format == 'csv':
                    # Simple CSV format
                    if isinstance(data, (list, tuple)):
                        formatted_data = ','.join(str(item) for item in data)
                    else:
                        formatted_data = str(data)
                
                else:  # txt format
                    formatted_data = str(data)
                
                # Write to file
                if write_mode == 'overwrite' or not os.path.exists(file_path):
                    mode = 'w'
                    formatted_data_final = formatted_data
                else:  # append mode
                    mode = 'a'
                    if append_mode == 'new_line':
                        formatted_data_final = '\n' + formatted_data
                    else:  # same_line
                        formatted_data_final = formatted_data
                
                with open(file_path, mode, encoding='utf-8') as f:
                    f.write(formatted_data_final)
                
                self.log_message(f"Data written successfully ({write_mode} mode)", "SUCCESS")
                return True
            
            else:
                self.log_message(f"Unknown file action: {action}", "WARNING")
                return True
                
        except Exception as e:
            error_msg = f"Error in file action: {str(e)}"
            self.log_message(error_msg, "ERROR")
            raise Exception(error_msg)

    # BROWSER OPERATIONS IMPLEMENTATION (NEW)
    def execute_cookie_management(self, step):
        """Thực hiện quản lý cookie - Import, Export, Clear với J2Team format support"""
        operation = step.get('operation', 'import')  # import, export, clear
        cookie_variable = step.get('cookie_variable', 'cookies_data')
        export_variable = step.get('export_variable', 'exported_cookies') 
        domain_filter = step.get('domain_filter', '')
        j2team_format = step.get('j2team_format', True)
        include_httponly = step.get('include_httponly', False)
        include_secure = step.get('include_secure', True)
        
        try:
            if operation == 'clear':
                # Clear all cookies
                self.log_message("Clearing all browser cookies...")
                self.driver.delete_all_cookies()
                self.log_message("All cookies cleared successfully", "SUCCESS")
                return True
                
            elif operation == 'export':
                # Export cookies from browser
                self.log_message("Exporting cookies from browser...")
                
                # Get all cookies from current domain or all domains
                all_cookies = self.driver.get_cookies()
                
                # Apply domain filter if specified
                if domain_filter:
                    filtered_cookies = []
                    for cookie in all_cookies:
                        if domain_filter.lower() in cookie.get('domain', '').lower():
                            filtered_cookies.append(cookie)
                    cookies_to_export = filtered_cookies
                    self.log_message(f"Applied domain filter '{domain_filter}': {len(cookies_to_export)} cookies found")
                else:
                    cookies_to_export = all_cookies
                    
                # Format cookies based on j2team_format setting
                if j2team_format:
                    # J2Team Cookie Extension format
                    j2team_cookies = []
                    current_domain = None
                    
                    try:
                        current_domain = self.driver.execute_script("return window.location.hostname")
                    except:
                        current_domain = "unknown.domain"
                    
                    for cookie in cookies_to_export:
                        # Skip HttpOnly cookies if not included
                        if cookie.get('httpOnly') and not include_httponly:
                            continue
                            
                        # Skip Secure cookies if not included  
                        if cookie.get('secure') and not include_secure:
                            continue
                            
                        # J2Team format: name=value; domain=.example.com; path=/; expires=...; 
                        cookie_string = f"{cookie['name']}={cookie['value']}"
                        
                        # Add domain
                        domain = cookie.get('domain', current_domain)
                        if not domain.startswith('.'):
                            domain = '.' + domain
                        cookie_string += f"; domain={domain}"
                        
                        # Add path
                        path = cookie.get('path', '/')
                        cookie_string += f"; path={path}"
                        
                        # Add expires if available
                        if 'expiry' in cookie:
                            import datetime
                            expires_date = datetime.datetime.fromtimestamp(cookie['expiry'])
                            expires_str = expires_date.strftime("%a, %d %b %Y %H:%M:%S GMT")
                            cookie_string += f"; expires={expires_str}"
                        
                        # Add flags
                        if cookie.get('httpOnly'):
                            cookie_string += "; HttpOnly"
                        if cookie.get('secure'):
                            cookie_string += "; Secure"
                        if cookie.get('sameSite'):
                            cookie_string += f"; SameSite={cookie.get('sameSite')}"
                            
                        j2team_cookies.append(cookie_string)
                    
                    # Join all cookies with newlines (J2Team format)
                    export_data = '\n'.join(j2team_cookies)
                    self.log_message(f"Exported {len(j2team_cookies)} cookies in J2Team format", "SUCCESS")
                else:
                    # Standard JSON format
                    export_data = cookies_to_export
                    self.log_message(f"Exported {len(cookies_to_export)} cookies in JSON format", "SUCCESS")
                
                # Store in variable
                self.variables[export_variable] = export_data
                self.log_message(f"Cookies saved to variable '{export_variable}'", "SUCCESS")
                return True
                
            elif operation == 'import':
                # Import cookies to browser
                cookie_data = self.variables.get(cookie_variable)
                if not cookie_data:
                    self.log_message(f"No cookie data found in variable '{cookie_variable}'", "WARNING")
                    return True
                
                self.log_message(f"Importing cookies from variable '{cookie_variable}'...")
                
                if j2team_format and isinstance(cookie_data, str):
                    # Parse J2Team format
                    imported_count = 0
                    cookie_lines = cookie_data.strip().split('\n')
                    
                    for line in cookie_lines:
                        line = line.strip()
                        if not line or line.startswith('#'):  # Skip empty lines and comments
                            continue
                            
                        try:
                            # Parse J2Team cookie line: name=value; domain=.example.com; path=/; ...
                            cookie_dict = {}
                            parts = line.split(';')
                            
                            # First part is name=value
                            if '=' in parts[0]:
                                name, value = parts[0].split('=', 1)
                                cookie_dict['name'] = name.strip()
                                cookie_dict['value'] = value.strip()
                            else:
                                continue  # Skip invalid cookie
                            
                            # Parse additional attributes
                            for part in parts[1:]:
                                part = part.strip()
                                if '=' in part:
                                    attr_name, attr_value = part.split('=', 1)
                                    attr_name = attr_name.strip().lower()
                                    attr_value = attr_value.strip()
                                    
                                    if attr_name == 'domain':
                                        cookie_dict['domain'] = attr_value.lstrip('.')  # Remove leading dot for Selenium
                                    elif attr_name == 'path':
                                        cookie_dict['path'] = attr_value
                                    elif attr_name == 'expires':
                                        # Parse expires date to timestamp
                                        try:
                                            import datetime
                                            dt = datetime.datetime.strptime(attr_value, "%a, %d %b %Y %H:%M:%S GMT")
                                            cookie_dict['expiry'] = int(dt.timestamp())
                                        except:
                                            pass  # Skip if can't parse date
                                elif part.lower() in ['httponly', 'secure']:
                                    cookie_dict[part.lower()] = True
                                elif part.lower().startswith('samesite='):
                                    cookie_dict['sameSite'] = part.split('=')[1].strip()
                            
                            # Set default values if not specified
                            if 'domain' not in cookie_dict:
                                try:
                                    cookie_dict['domain'] = self.driver.execute_script("return window.location.hostname")
                                except:
                                    continue  # Skip if can't get current domain
                                    
                            if 'path' not in cookie_dict:
                                cookie_dict['path'] = '/'
                            
                            # Add cookie to browser
                            self.driver.add_cookie(cookie_dict)
                            imported_count += 1
                            
                        except Exception as e:
                            self.log_message(f"Failed to import cookie line: {line[:50]}... Error: {str(e)}", "WARNING")
                            continue
                    
                    self.log_message(f"Successfully imported {imported_count} cookies from J2Team format", "SUCCESS")
                    
                elif isinstance(cookie_data, list):
                    # Standard JSON format (list of cookie dictionaries)
                    imported_count = 0
                    for cookie in cookie_data:
                        try:
                            # Ensure required fields exist
                            if 'name' not in cookie or 'value' not in cookie:
                                continue
                                
                            # Clean up cookie dict for Selenium
                            clean_cookie = {
                                'name': cookie['name'],
                                'value': cookie['value']
                            }
                            
                            # Optional fields
                            if 'domain' in cookie:
                                clean_cookie['domain'] = cookie['domain'].lstrip('.')
                            if 'path' in cookie:
                                clean_cookie['path'] = cookie['path']
                            if 'expiry' in cookie:
                                clean_cookie['expiry'] = cookie['expiry']
                            if 'httpOnly' in cookie:
                                clean_cookie['httpOnly'] = cookie['httpOnly']
                            if 'secure' in cookie:
                                clean_cookie['secure'] = cookie['secure']
                            if 'sameSite' in cookie:
                                clean_cookie['sameSite'] = cookie['sameSite']
                            
                            self.driver.add_cookie(clean_cookie)
                            imported_count += 1
                            
                        except Exception as e:
                            self.log_message(f"Failed to import cookie: {cookie.get('name', 'unknown')}. Error: {str(e)}", "WARNING")
                            continue
                    
                    self.log_message(f"Successfully imported {imported_count} cookies from JSON format", "SUCCESS")
                    
                else:
                    self.log_message(f"Invalid cookie data format in variable '{cookie_variable}'. Expected string (J2Team) or list (JSON)", "ERROR")
                    return False
                
                # Refresh page to apply cookies (optional)
                try:
                    self.driver.refresh()
                    self.log_message("Page refreshed to apply imported cookies", "INFO")
                except:
                    pass  # Continue if refresh fails
                    
                return True
            
            else:
                self.log_message(f"Unknown cookie operation: {operation}", "WARNING")
                return True
                
        except Exception as e:
            error_msg = f"Error in cookie management: {str(e)}"
            self.log_message(error_msg, "ERROR")
            raise Exception(error_msg)

    # CONTROL FLOW IMPLEMENTATION
    def execute_javascript(self, step):
        """Thực thi JavaScript với return value support"""
        script = step.get('script', '')
        script = self.resolve_variables(script)
        return_variable = step.get('return_variable', '')
        
        if script:
            self.log_message("Executing JavaScript...")
            try:
                # Inject variables object into JavaScript context
                variables_js = json.dumps(self.variables)
                script_with_vars = f"var variables = {variables_js};\n{script}"
                
                result = self.driver.execute_script(script_with_vars)
                
                if return_variable and result is not None:
                    self.variables[return_variable] = result
                    self.log_message(f"JavaScript result saved to '{return_variable}': {result}", "SUCCESS")
                else:
                    self.log_message(f"JavaScript executed successfully. Result: {result}", "SUCCESS")
            except Exception as e:
                raise Exception(f"JavaScript execution failed: {str(e)}")
        else:
            self.log_message("No script provided for javascript step", "WARNING")
        
        return True

    def execute_condition(self, step):
        """Thực hiện conditional logic (simplified for linear execution)"""
        condition_type = step.get('condition_type', 'element_exists')
        xpath = step.get('xpath', '')
        expected_value = step.get('expected_value', '')
        variable_name = step.get('variable_name', '')
        
        result = False
        
        if condition_type == 'element_exists':
            if xpath:
                try:
                    self.driver.find_element(By.XPATH, xpath)
                    result = True
                except NoSuchElementException:
                    result = False
        
        elif condition_type == 'element_visible':
            if xpath:
                try:
                    element = self.driver.find_element(By.XPATH, xpath)
                    result = element.is_displayed()
                except NoSuchElementException:
                    result = False
        
        elif condition_type == 'text_contains':
            if xpath:
                try:
                    element = self.driver.find_element(By.XPATH, xpath)
                    text = element.text
                    result = expected_value.lower() in text.lower()
                except NoSuchElementException:
                    result = False
        
        elif condition_type == 'url_contains':
            current_url = self.driver.current_url
            result = expected_value.lower() in current_url.lower()
        
        elif condition_type == 'variable_equals':
            if variable_name in self.variables:
                result = str(self.variables[variable_name]) == str(expected_value)
        
        elif condition_type == 'variable_contains':
            if variable_name in self.variables:
                var_value = str(self.variables[variable_name])
                result = expected_value.lower() in var_value.lower()
        
        self.log_message(f"Condition '{condition_type}' evaluated to: {result}", "INFO")
        return result

    def execute_loop(self, step):
        """Simplified loop execution for linear workflow"""
        loop_type = step.get('loop_type', 'count')
        count = step.get('count', 5)
        max_iterations = step.get('max_iterations', 100)
        
        # For linear execution, we just log the loop info
        # Actual loop logic would require workflow restructuring
        self.log_message(f"Loop step noted: {loop_type} (this is placeholder for visual workflow)", "INFO")
        return True

    def show_variables(self):
        """Hiển thị các biến đã được lưu trữ"""
        if not self.variables:
            messagebox.showinfo("Variables", "No variables stored yet.")
            return
        
        var_text = "Stored Variables:\n\n"
        for key, value in self.variables.items():
            var_text += f"{key}: {str(value)[:100]}{'...' if len(str(value)) > 100 else ''}\n"
        
        # Create a new window to display variables
        var_window = tk.Toplevel(self.root)
        var_window.title("Variable Inspector")
        var_window.geometry("600x400")
        
        text_widget = scrolledtext.ScrolledText(var_window, wrap=tk.WORD)
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        text_widget.insert(tk.END, var_text)
        text_widget.config(state=tk.DISABLED)

    def load_parameters(self, parameters):
        """Load và setup parameters from workflow"""
        try:
            self.workflow_parameters = parameters
            
            # Set default values for parameters
            for param in parameters:
                param_name = param.get('name', '')
                default_value = param.get('defaultValue', '')
                param_type = param.get('type', 'Input (string)')
                
                if param_name and default_value:
                    # Convert based on type
                    if param_type == 'Input (number)':
                        try:
                            self.variables[param_name] = float(default_value)
                        except ValueError:
                            self.variables[param_name] = 0
                    elif param_type == 'Checkbox':
                        self.variables[param_name] = default_value.lower() in ['true', '1', 'yes', 'on']
                    elif param_type == 'Input (JSON)':
                        try:
                            self.variables[param_name] = json.loads(default_value)
                        except json.JSONDecodeError:
                            self.variables[param_name] = default_value
                    else:
                        self.variables[param_name] = default_value
            
            # Add constant variables
            self.variables['PROFILE_ID'] = 'default_profile'
            self.variables['PROFILE_NAME'] = 'Default Profile'
            
            self.log_message(f"Loaded {len(parameters)} parameters with default values", "SUCCESS")
            
        except Exception as e:
            self.log_message(f"Error loading parameters: {str(e)}", "ERROR")

    def resolve_variables(self, text):
        """Resolve variables in text using ${variable} syntax"""
        if not isinstance(text, str):
            return text
        
        import re
        
        # Find all variable references
        pattern = r'\$\{([^}]+)\}'
        matches = re.findall(pattern, text)
        
        resolved_text = text
        for var_name in matches:
            if var_name in self.variables:
                var_value = str(self.variables[var_name])
                resolved_text = resolved_text.replace(f'${{{var_name}}}', var_value)
                self.log_message(f"Resolved variable ${{{var_name}}} = {var_value}", "DEBUG")
            else:
                self.log_message(f"Variable ${{{var_name}}} not found", "WARNING")
        
        return resolved_text

    def run_automation_thread(self):
        """Chạy automation trong thread riêng với enhanced error handling"""
        try:
            self.update_status("Setting up browser...")
            if not self.setup_webdriver():
                return
            
            # Parse and prepare steps
            steps_data = self.selected_scenario.get('steps', [])
            if isinstance(steps_data, str):
                try:
                    steps_data = json.loads(steps_data)
                except json.JSONDecodeError:
                    raise Exception("Invalid JSON in scenario steps")
            
            # Convert visual workflow to linear if needed
            if isinstance(steps_data, dict) and steps_data.get('workflow_type') == 'visual':
                steps = self.convert_visual_to_linear(steps_data)
                self.log_message("Converted visual workflow to execution steps", "INFO")
            else:
                steps = steps_data if isinstance(steps_data, list) else []
            
            if not steps:
                raise Exception("No executable steps found in workflow")
            
            total_steps = len(steps)
            self.update_status(f"Running automation... (0/{total_steps})")
            
            successful_steps = 0
            for i, step in enumerate(steps, 1):
                if self.execution_stopped:
                    self.log_message("Automation stopped by user", "WARNING")
                    break
                
                try:
                    success = self.execute_step(step)
                    if success:
                        successful_steps += 1
                    self.update_status(f"Running automation... ({i}/{total_steps})")
                    
                    # Small delay between steps for stability
                    time.sleep(0.5)
                    
                except Exception as step_error:
                    self.log_message(f"Step {i} failed: {str(step_error)}", "ERROR")
                    # Continue with next step instead of stopping entire workflow
                    continue
            
            if not self.execution_stopped:
                self.log_message(f"Automation completed! {successful_steps}/{total_steps} steps successful", "SUCCESS")
                self.update_status(f"Automation completed ({successful_steps}/{total_steps})")
            
        except Exception as e:
            error_msg = f"Automation failed: {str(e)}"
            self.log_message(error_msg, "ERROR")
            self.update_status("Automation failed")
            messagebox.showerror("Automation Error", error_msg)
        finally:
            # Re-enable buttons
            self.root.after(0, self.automation_finished)
    
    def automation_finished(self):
        """Xử lý khi automation kết thúc"""
        self.create_task_btn.config(state="normal")
        
        if hasattr(self, 'driver') and self.driver:
            try:
                self.driver.quit()
                self.log_message("Browser closed", "INFO")
            except:
                pass
            finally:
                self.driver = None
                self.tab_handles = {}
                self.variables = {}
    


def main():
    """Hàm main với enhanced error handling"""
    root = tk.Tk()
    
    # Configure style
    style = ttk.Style()
    style.theme_use('clam')
    
    # Configure custom styles
    style.configure("Accent.TButton", foreground="white", background="#007ACC")
    style.map("Accent.TButton", 
              background=[('active', '#005A9E'), ('pressed', '#004578')])
    
    app = AutomationApp(root)
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        print("Application interrupted by user")
    except Exception as e:
        print(f"Application error: {str(e)}")
        messagebox.showerror("Application Error", f"An unexpected error occurred: {str(e)}")
    finally:
        # Cleanup
        if hasattr(app, 'driver') and app.driver:
            try:
                app.driver.quit()
            except:
                pass

if __name__ == "__main__":
    main()
