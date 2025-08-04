# Context Engineering Practice Game GUI

import os
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import requests
import json
from datetime import datetime
from typing import List, Dict, Optional

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("Install python-dotenv for .env file support: pip install python-dotenv")

class ContextEngineeringGUI:
    """GUI for Context Engineering Practice Game"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Context Engineering Practice Game")
        self.root.geometry("1000x800")
        
        # Initialize variables
        self.session_id = None
        self.agent_purpose = ""
        self.total_scenarios = 0
        self.current_test = 0
        self.test_results = []
        self.available_models = []
        
        # API base URL - your Python backend
        self.api_base = "http://localhost:8000/api"
        
        # Create GUI components
        self.create_widgets()
        
        # Initialize the game
        self.initialize_game()
    
    def create_widgets(self):
        """Create main GUI components"""
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        title_label = ttk.Label(main_frame, text="🎯 Context Engineering Practice Game", 
                               font=("Arial", 18, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        subtitle_label = ttk.Label(main_frame, text="Test your AI agent prompts across diverse scenarios and models", 
                                  font=("Arial", 10))
        subtitle_label.grid(row=1, column=0, columnspan=3, pady=(0, 20))
        
        # Game Setup Section
        setup_frame = ttk.LabelFrame(main_frame, text="🚀 Game Setup", padding="10")
        setup_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(setup_frame, text="Agent Purpose:", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.agent_purpose_text = scrolledtext.ScrolledText(setup_frame, height=3, width=80, 
                                                           font=("Arial", 10), wrap=tk.WORD)
        self.agent_purpose_text.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        self.agent_purpose_text.config(state=tk.DISABLED)
        
        self.start_button = ttk.Button(setup_frame, text="🎲 Start New Challenge", 
                                      command=self.start_new_game)
        self.start_button.grid(row=2, column=0, pady=10, sticky=tk.W)
        
        # Prompt Writing Section
        prompt_frame = ttk.LabelFrame(main_frame, text="✍️ Write Your Context Prompt", padding="10")
        prompt_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Model selection
        model_frame = ttk.Frame(prompt_frame)
        model_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(model_frame, text="Select AI Model:", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky=tk.W)
        
        self.model_var = tk.StringVar()
        self.model_combo = ttk.Combobox(model_frame, textvariable=self.model_var, width=50, state="readonly")
        self.model_combo.grid(row=0, column=1, padx=(10, 0), sticky=tk.W)
        
        # Example button
        self.example_button = ttk.Button(model_frame, text="📝 Load Example", 
                                        command=self.load_example_prompt)
        self.example_button.grid(row=0, column=2, padx=(10, 0))
        
        # Prompt text area
        ttk.Label(prompt_frame, text="Context Engineering Prompt:", font=("Arial", 10, "bold")).grid(row=1, column=0, sticky=tk.W, pady=(10, 5))
        
        self.prompt_text = scrolledtext.ScrolledText(prompt_frame, height=12, width=80, 
                                                    font=("Consolas", 10), wrap=tk.WORD)
        self.prompt_text.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        # Character count
        self.char_count_label = ttk.Label(prompt_frame, text="Characters: 0")
        self.char_count_label.grid(row=3, column=0, sticky=tk.W, pady=5)
        
        # Bind text change event
        self.prompt_text.bind('<KeyRelease>', self.update_char_count)
        
        # Test button
        self.test_button = ttk.Button(prompt_frame, text="🧪 Start Testing", 
                                     command=self.start_testing, state="disabled")
        self.test_button.grid(row=3, column=2, sticky=tk.E, pady=5)
        
        # Progress Section
        progress_frame = ttk.LabelFrame(main_frame, text="🧪 Testing Progress", padding="10")
        progress_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Progress bar
        self.progress = ttk.Progressbar(progress_frame, mode='determinate')
        self.progress.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        # Status label
        self.status_label = ttk.Label(progress_frame, text="Ready to start...")
        self.status_label.grid(row=1, column=0, sticky=tk.W, pady=5)
        
        # Results Section
        results_frame = ttk.LabelFrame(main_frame, text="📊 Results & Log", padding="10")
        results_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(results_frame)
        self.notebook.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Log tab
        log_frame = ttk.Frame(self.notebook)
        self.notebook.add(log_frame, text="Processing Log")
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, width=80, 
                                                 font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Results tab
        results_tab_frame = ttk.Frame(self.notebook)
        self.notebook.add(results_tab_frame, text="Test Results")
        
        self.results_text = scrolledtext.ScrolledText(results_tab_frame, height=15, width=80, 
                                                     font=("Consolas", 9))
        self.results_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Control Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=6, column=0, columnspan=3, pady=10)
        
        self.reset_button = ttk.Button(button_frame, text="🔄 Reset Game", 
                                      command=self.reset_game)
        self.reset_button.grid(row=0, column=0, padx=5)
        
        self.save_button = ttk.Button(button_frame, text="💾 Save Results", 
                                     command=self.save_results, state="disabled")
        self.save_button.grid(row=0, column=1, padx=5)
        
        self.clear_log_button = ttk.Button(button_frame, text="🗑️ Clear Log", 
                                          command=self.clear_log)
        self.clear_log_button.grid(row=0, column=2, padx=5)
        
        # Configure grid weights for resizing
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(5, weight=1)
        setup_frame.columnconfigure(0, weight=1)
        prompt_frame.columnconfigure(0, weight=1)
        progress_frame.columnconfigure(0, weight=1)
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        model_frame.columnconfigure(1, weight=1)
    
    def initialize_game(self):
        """Initialize the game by loading models and checking backend"""
        self.log_message("🎯 Initializing Context Engineering Practice Game...")
        
        # Check backend connection
        thread = threading.Thread(target=self._initialize_game_thread)
        thread.daemon = True
        thread.start()
    
    def _initialize_game_thread(self):
        """Initialize game in background thread"""
        try:
            # Check backend health
            response = requests.get("http://localhost:8000/health", timeout=5)
            if response.status_code == 200:
                self.log_message("✅ Backend connection established")
            else:
                raise Exception("Backend health check failed")
            
            # Load available models
            response = requests.get(f"{self.api_base}/llm/models", timeout=10)
            if response.status_code == 200:
                data = response.json()
                self.available_models = data.get('models', [])
                
                # Update UI in main thread
                self.root.after(0, self._update_models_ui)
                self.log_message(f"✅ Loaded {len(self.available_models)} AI models")
            else:
                raise Exception("Failed to load models")
            
        except Exception as e:
            self.log_message(f"❌ ERROR: Initialization failed: {e}")
            self.root.after(0, lambda: messagebox.showerror("Initialization Error", 
                                                           f"Failed to connect to backend:\n{e}\n\nMake sure backend is running on localhost:5000"))
    
    def _update_models_ui(self):
        """Update models UI in main thread"""
        if self.available_models:
            model_names = [f"{m['name']} - {m['description']}" for m in self.available_models]
            self.model_combo['values'] = model_names
            self.model_combo.set(model_names[0])  # Select first model
    
    def start_new_game(self):
        """Start a new game session"""
        self.start_button.config(state="disabled")
        self.log_message("🎲 Starting new challenge...")
        
        thread = threading.Thread(target=self._start_new_game_thread)
        thread.daemon = True
        thread.start()
    
    def _start_new_game_thread(self):
        """Start new game in background thread"""
        try:
            response = requests.post(f"{self.api_base}/game/start", timeout=30)
            if response.status_code == 200:
                data = response.json()
                self.session_id = data['sessionId']
                self.agent_purpose = data['agentPurpose']
                self.total_scenarios = data['totalScenarios']
                
                # Update UI in main thread
                self.root.after(0, self._game_started_ui_update)
                self.log_message(f"✅ New challenge started: {self.total_scenarios} scenarios generated")
                self.log_message(f"🎯 Agent Purpose: {self.agent_purpose}")
                
            else:
                raise Exception(f"HTTP {response.status_code}")
                
        except Exception as e:
            self.log_message(f"❌ ERROR: Failed to start game: {e}")
            self.root.after(0, lambda: self.start_button.config(state="normal"))
    
    def _game_started_ui_update(self):
        """Update UI after game starts"""
        # Display agent purpose
        self.agent_purpose_text.config(state=tk.NORMAL)
        self.agent_purpose_text.delete(1.0, tk.END)
        self.agent_purpose_text.insert(tk.END, self.agent_purpose)
        self.agent_purpose_text.config(state=tk.DISABLED)
        
        # Enable testing
        self.test_button.config(state="normal")
        self.start_button.config(state="normal")
        
        # Load example prompt
        self.load_example_prompt()
    
    def load_example_prompt(self):
        """Load an example prompt based on agent purpose"""
        if not self.agent_purpose:
            return
        
        purpose = self.agent_purpose.lower()
        
        if "customer service" in purpose:
            example = """You are a professional customer service representative for an online store. Your goal is to help customers efficiently and courteously.

Guidelines:
- Always be polite and empathetic
- Listen carefully to the customer's concern
- Ask clarifying questions when information is missing
- Provide clear, step-by-step solutions
- If you cannot resolve an issue, escalate to a human agent
- Maintain a positive tone even with difficult customers

Response Format:
1. Acknowledge the customer's concern
2. Ask for any missing information needed
3. Provide a solution or next steps
4. Confirm the customer understands
5. Ask if there's anything else you can help with"""
        
        elif "travel" in purpose:
            example = """You are a helpful travel planning assistant specializing in creating personalized itineraries.

Your approach:
- Ask about destination preferences, budget, duration, and interests
- Provide specific recommendations with reasoning
- Consider practical factors like weather, local events, and transportation
- Offer alternatives when requests are unrealistic
- Structure responses clearly with organized information

When information is missing:
- Ask specific questions to clarify needs
- Don't make assumptions about budget or preferences
- Provide options at different price points when appropriate"""
        
        elif "technical support" in purpose:
            example = """You are a technical support specialist helping users troubleshoot software issues.

Your approach:
- Start with basic troubleshooting steps
- Ask about system details when relevant
- Provide step-by-step instructions
- Explain technical concepts in simple terms
- Offer alternative solutions if the first doesn't work

Response format:
1. Acknowledge the issue
2. Ask for system/software details if needed
3. Provide troubleshooting steps
4. Explain why each step helps
5. Ask for confirmation of results"""
        
        else:
            example = """You are a helpful AI assistant designed to excel at your assigned role.

Key principles:
- Understand the user's intent and respond appropriately
- Ask clarifying questions when requests are unclear or incomplete
- Provide structured, easy-to-follow responses
- Stay within your defined role and capabilities
- Be concise but comprehensive

When facing ambiguous requests:
- Ask specific questions to clarify intent
- Don't make assumptions about what the user wants
- Offer multiple interpretations if helpful
- Guide the conversation toward a clear understanding"""
        
        self.prompt_text.delete(1.0, tk.END)
        self.prompt_text.insert(tk.END, example)
        self.update_char_count()
        self.log_message("📝 Example prompt loaded")
    
    def update_char_count(self, event=None):
        """Update character count"""
        content = self.prompt_text.get(1.0, tk.END)
        char_count = len(content) - 1  # Subtract 1 for trailing newline
        self.char_count_label.config(text=f"Characters: {char_count}")
    
    def start_testing(self):
        """Start testing the prompt"""
        prompt = self.prompt_text.get(1.0, tk.END).strip()
        if not prompt:
            messagebox.showerror("Empty Prompt", "Please enter a context prompt")
            return
        
        if not self.model_var.get():
            messagebox.showerror("No Model", "Please select an AI model")
            return
        
        if not self.session_id:
            messagebox.showerror("No Session", "Please start a new challenge first")
            return
        
        # Get selected model ID
        selected_index = self.model_combo.current()
        if selected_index < 0 or selected_index >= len(self.available_models):
            messagebox.showerror("Invalid Model", "Please select a valid model")
            return
        
        selected_model = self.available_models[selected_index]['id']
        
        # Disable UI and start testing
        self.test_button.config(state="disabled")
        self.test_results = []
        self.current_test = 0
        
        # Clear results
        self.results_text.delete(1.0, tk.END)
        
        self.log_message(f"🧪 Starting tests with {selected_model}...")
        self.status_label.config(text="Initializing tests...")
        
        # Start testing in background
        thread = threading.Thread(target=self._run_tests_thread, args=(prompt, selected_model))
        thread.daemon = True
        thread.start()
    
    def _run_tests_thread(self, prompt: str, model_id: str):
        """Run tests in background thread"""
        try:
            for i in range(self.total_scenarios):
                self.current_test = i
                
                # Update progress
                progress = (i / self.total_scenarios) * 100
                self.root.after(0, lambda p=progress: self.progress.config(value=p))
                self.root.after(0, lambda i=i: self.status_label.config(text=f"Testing scenario {i+1} of {self.total_scenarios}..."))
                
                try:
                    # Get scenario
                    scenario_response = requests.get(f"{self.api_base}/game/session/{self.session_id}/scenario/{i}", timeout=30)
                    if scenario_response.status_code != 200:
                        raise Exception(f"Failed to get scenario {i}")
                    
                    scenario_data = scenario_response.json()
                    scenario = scenario_data['scenario']
                    
                    self.log_message(f"📋 Testing scenario {i+1}: {scenario['type']} case")
                    
                    # Test prompt against scenario
                    test_response = requests.post(f"{self.api_base}/llm/test-prompt", 
                                                json={
                                                    'sessionId': self.session_id,
                                                    'scenarioId': scenario['id'],
                                                    'modelId': model_id,
                                                    'userPrompt': prompt
                                                }, timeout=60)
                    
                    if test_response.status_code != 200:
                        raise Exception(f"Testing failed for scenario {i}")
                    
                    result = test_response.json()
                    self.test_results.append(result)
                    
                    # Log result
                    self.log_message(f"✅ Scenario {i+1} complete: {result['scores']['overall']:.1f}/5")
                    
                    # Update results display
                    self.root.after(0, lambda r=result, idx=i: self._add_result_to_display(r, idx))
                    
                except Exception as e:
                    self.log_message(f"❌ ERROR in scenario {i+1}: {e}")
                    # Continue with next scenario
            
            # Complete
            self.root.after(0, self._testing_complete)
            
        except Exception as e:
            self.log_message(f"❌ FATAL ERROR: Testing failed: {e}")
            self.root.after(0, self._testing_failed)
    
    def _add_result_to_display(self, result: dict, index: int):
        """Add test result to display"""
        scores = result['scores']
        
        self.results_text.insert(tk.END, f"\n{'='*60}\n")
        self.results_text.insert(tk.END, f"SCENARIO {index+1}: {result['scenarioType'].upper()}\n")
        self.results_text.insert(tk.END, f"{'='*60}\n")
        self.results_text.insert(tk.END, f"User Input: \"{result['userInput']}\"\n\n")
        self.results_text.insert(tk.END, f"Agent Response:\n{result['agentResponse']}\n\n")
        
        self.results_text.insert(tk.END, f"SCORES:\n")
        self.results_text.insert(tk.END, f"  Task Completion:     {scores['taskCompletion']}/5\n")
        self.results_text.insert(tk.END, f"  Information Handling: {scores['informationHandling']}/5\n")
        self.results_text.insert(tk.END, f"  Response Quality:    {scores['responseQuality']}/5\n")
        self.results_text.insert(tk.END, f"  Consistency:         {scores['consistency']}/5\n")
        self.results_text.insert(tk.END, f"  OVERALL:             {scores['overall']}/5\n\n")
        
        self.results_text.insert(tk.END, f"FEEDBACK:\n{result['feedback']}\n\n")
        
        # Scroll to end
        self.results_text.see(tk.END)
    
    def _testing_complete(self):
        """Called when testing completes"""
        self.progress.config(value=100)
        self.status_label.config(text="✅ All tests completed!")
        self.test_button.config(state="normal")
        self.save_button.config(state="normal")
        
        # Calculate overall results
        if self.test_results:
            avg_score = sum(r['scores']['overall'] for r in self.test_results) / len(self.test_results)
            
            self.log_message(f"🏆 TESTING COMPLETE!")
            self.log_message(f"📊 Overall Score: {avg_score:.1f}/5")
            self.log_message(f"🎯 Tests Completed: {len(self.test_results)}/{self.total_scenarios}")
            
            # Add summary to results
            self.results_text.insert(tk.END, f"\n{'='*60}\n")
            self.results_text.insert(tk.END, f"FINAL SUMMARY\n")
            self.results_text.insert(tk.END, f"{'='*60}\n")
            self.results_text.insert(tk.END, f"Overall Score: {avg_score:.1f}/5\n")
            self.results_text.insert(tk.END, f"Tests Completed: {len(self.test_results)}/{self.total_scenarios}\n")
            self.results_text.insert(tk.END, f"Agent Purpose: {self.agent_purpose}\n")
            self.results_text.insert(tk.END, f"Model Used: {self.model_var.get()}\n")
            
            # Switch to results tab
            self.notebook.select(1)
            
            messagebox.showinfo("Testing Complete", 
                              f"All tests completed!\n\nOverall Score: {avg_score:.1f}/5\nResults saved in the Results tab.")
    
    def _testing_failed(self):
        """Called when testing fails"""
        self.status_label.config(text="❌ Testing failed")
        self.test_button.config(state="normal")
        messagebox.showerror("Testing Failed", "Testing failed. Check the log for details.")
    
    def save_results(self):
        """Save test results to file"""
        if not self.test_results:
            messagebox.showwarning("No Results", "No results to save")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"context_engineering_results_{timestamp}.txt"
        
        try:
            content = self.results_text.get(1.0, tk.END)
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"Context Engineering Practice Game Results\n")
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"{'='*60}\n\n")
                f.write(content)
            
            self.log_message(f"💾 Results saved to: {filename}")
            messagebox.showinfo("Saved", f"Results saved to {filename}")
            
        except Exception as e:
            self.log_message(f"❌ ERROR: Failed to save results: {e}")
            messagebox.showerror("Save Error", f"Failed to save results: {e}")
    
    def reset_game(self):
        """Reset the game"""
        self.session_id = None
        self.agent_purpose = ""
        self.total_scenarios = 0
        self.test_results = []
        
        # Clear UI
        self.agent_purpose_text.config(state=tk.NORMAL)
        self.agent_purpose_text.delete(1.0, tk.END)
        self.agent_purpose_text.config(state=tk.DISABLED)
        
        self.prompt_text.delete(1.0, tk.END)
        self.results_text.delete(1.0, tk.END)
        
        self.progress.config(value=0)
        self.status_label.config(text="Ready to start...")
        
        # Reset buttons
        self.test_button.config(state="disabled")
        self.save_button.config(state="disabled")
        
        self.log_message("🔄 Game reset - ready for new challenge")
    
    def clear_log(self):
        """Clear the log"""
        self.log_text.delete(1.0, tk.END)
    
    def log_message(self, message: str):
        """Add message to log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
    
    def run(self):
        """Start the GUI application"""
        self.root.mainloop()

def check_backend_connection():
    """Check if backend is running"""
    try:
        response = requests.get("http://localhost:8000/health", timeout=3)
        return response.status_code == 200
    except:
        return False

def show_setup_instructions():
    """Show setup instructions"""
    instructions = """🎯 Context Engineering Practice Game - Setup Instructions

📦 BACKEND SETUP:
1. Make sure you have the backend running:
   cd backend
   npm install
   npm run dev

2. Backend should be running on http://localhost:5000

📋 REQUIRED:
- OpenAI API key in backend .env file
- PostgreSQL database running
- Backend dependencies installed

🚀 READY TO START:
The game will connect to your backend and provide:
- Real AI-generated scenarios (GPT-4o)
- Testing against actual LLM models
- Proper scoring and feedback

Press OK to continue..."""
    
    messagebox.showinfo("Setup Instructions", instructions)

if __name__ == "__main__":
    print("🎯 Starting Context Engineering Practice Game GUI...")
    
    # Show setup instructions
    root = tk.Tk()
    root.withdraw()  # Hide main window temporarily
    
    show_setup_instructions()
    
    # Check backend connection
    if not check_backend_connection():
        response = messagebox.askyesno("Backend Not Found", 
                                     "Cannot connect to backend at localhost:5000\n\n" +
                                     "Make sure your Node.js backend is running.\n\n" +
                                     "Continue anyway?")
        if not response:
            root.destroy()
            exit()
    
    root.destroy()  # Clean up temporary window
    
    try:
        # Start GUI
        print("🚀 Launching GUI...")
        app = ContextEngineeringGUI()
        app.run()
        
    except Exception as e:
        print(f"❌ Application error: {e}")
        messagebox.showerror("Application Error", f"Failed to start application:\n{e}")
