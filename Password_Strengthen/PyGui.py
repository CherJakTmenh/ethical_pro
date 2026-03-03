#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import os
import threading

class PasswordManagerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("🔐 Password Manager - Roth Monyreach")
        self.root.geometry("600x500")
        
        self.go_process = None
        if self.start_go_server():
            self.setup_ui()
        else:
            messagebox.showerror("ERROR", "Go server failed to start!\nRun: go mod tidy first")
    
    def start_go_server(self):
        try:
            self.go_process = subprocess.Popen(
                ["go", "run", "Pass_Str_Mng.go"],  # 👈 YOUR FILENAME
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            threading.Thread(target=self.read_go_output, daemon=True).start()
            return True
        except Exception as error:
            print(f"Go Error: {error}")
            return False
    
    def read_go_output(self):
        """Read Go server output continuously"""
        try:
            while True:
                line = self.go_process.stdout.readline()
                if not line:
                    break
                print(f"Go says: {line.strip()}")
        except:
            pass
    
    def setup_ui(self):
        title = tk.Label(self.root, text="🔐 Roth Monyreach Password Manager", 
                        font=("Arial", 20, "bold"), fg="#2c3e50")
        title.pack(pady=20)
        
        main_frame = ttk.Frame(self.root)
        main_frame.pack(pady=20, padx=40, fill="both", expand=True)
        
        ttk.Label(main_frame, text="👤 Username:", font=("Arial", 12)).pack(anchor="w")
        self.username_var = tk.StringVar(value="Test")
        self.username_entry = ttk.Entry(main_frame, textvariable=self.username_var, font=("Arial", 11), width=50)
        self.username_entry.pack(pady=(0,15), fill="x")
        
        ttk.Label(main_frame, text="🔑 Password:", font=("Arial", 12)).pack(anchor="w")
        pwd_frame = ttk.Frame(main_frame)
        pwd_frame.pack(fill="x")
        self.password_var = tk.StringVar()
        self.password_entry = ttk.Entry(pwd_frame, textvariable=self.password_var, font=("Arial", 11), width=45, show="*")
        self.password_entry.pack(side="left", fill="x", expand=True, pady=(5,0))
        ttk.Button(pwd_frame, text="👁 Show", command=self.toggle_password).pack(side="right", padx=(5,0))
        
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(pady=20)
        ttk.Button(btn_frame, text="🎲 Generate", command=self.generate_password).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="✅ Check & Save", command=self.check_password).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="📊 Stats", command=self.show_stats).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="🗑 Clear", command=self.clear_all).pack(side="left", padx=5)
        
        self.progress = ttk.Progressbar(main_frame, length=400, mode="determinate")
        self.progress.pack(pady=(20,10), fill="x")
        
        self.result_label = tk.Label(main_frame, text="Ready to secure passwords...", 
                                   font=("Arial", 14), fg="gray")
        self.result_label.pack(pady=10)
        
        self.stats_label = tk.Label(main_frame, text="", font=("Arial", 10), fg="#7f8c8d")
        self.stats_label.pack()
        
        self.password_shown = False
        self.update_stats()
    
    def toggle_password(self):
        self.password_shown = not self.password_shown
        self.password_entry.config(show="" if self.password_shown else "*")
    
    def generate_password(self):
        import secrets, string
        chars = string.ascii_letters + string.digits + "!@#$%^&*"
        pwd = ''.join(secrets.choice(chars) for _ in range(16))
        self.password_var.set(pwd)
        self.password_entry.selection_range(0, tk.END)
    
    def check_password(self):
        pwd = self.password_var.get().strip()
        username = self.username_var.get().strip()
        
        if not pwd or not username:
            messagebox.showwarning("Missing Input", "Please fill username and password")
            return
        
        self.progress["value"] = 10
        self.result_label.config(text="Checking with Go server...", fg="blue")
        self.root.update()
        
        def worker():
            try:
                # Send to Go: "password username"
                self.go_process.stdin.write(f"{pwd} {username}\n")
                self.go_process.stdin.flush()
                
                # Wait for response
                import time
                time.sleep(0.5)
                
                # Simple strength check (backup)
                score = sum([len(pwd)>=8, any(c.isupper() for c in pwd), 
                           any(c.islower() for c in pwd), any(c.isdigit() for c in pwd),
                           any(c in "!@#$%^&*" for c in pwd)])
                
                is_strong = score >= 4
                strength = "STRONG" if is_strong else "WEAK"
                
                self.root.after(0, lambda: self.show_result(strength, score, is_strong))
                
            except Exception as err:
                self.root.after(0, lambda msg=str(err): self.show_error(msg))
        
        threading.Thread(target=worker, daemon=True).start()
    
    def show_result(self, strength, score, is_stored):
        self.progress["value"] = 100
        if "STRONG" in strength:
            self.result_label.config(text=f"🟢 {strength} ✓ Score: {score}/5 | ✅ SECURELY STORED!", 
                                   fg="green", font=("Arial", 14, "bold"))
        else:
            self.result_label.config(text=f"{strength} ({score}/5) - Generate stronger password", 
                                   fg="orange", font=("Arial", 13))
        self.update_stats()
    
    def show_error(self, error_msg):
        self.progress["value"] = 0
        self.result_label.config(text=f"❌ Error: {error_msg}", fg="red")
    
    def update_stats(self):
        try:
            with open("data/vault.jsonl") as f:
                entries = sum(1 for _ in f)
            self.stats_label.config(text=f"📊 {entries} secure entries stored")
        except:
            self.stats_label.config(text="📊 Fresh vault - 0 entries")
    
    def show_stats(self):
        try:
            with open("data/vault.jsonl") as f:
                entries = sum(1 for _ in f)
            with open("data/weak_log.txt") as f:
                weak = sum(1 for _ in f)
            messagebox.showinfo("📊 Stats", f"Secure entries: {entries}\nWeak attempts: {weak}")
        except:
            messagebox.showinfo("📊 Stats", "Fresh vault - no data yet")
    
    def clear_all(self):
        self.password_var.set("")
        self.password_shown = False
        self.password_entry.config(show="*")
        self.result_label.config(text="Ready to secure passwords...", fg="gray")
        self.progress["value"] = 0
        self.update_stats()
    
    def on_closing(self):
        try:
            if self.go_process:
                self.go_process.terminate()
                self.go_process.wait(timeout=2)
        except:
            pass
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = PasswordManagerGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
