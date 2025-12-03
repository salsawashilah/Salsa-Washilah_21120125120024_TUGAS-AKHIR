import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from collections import deque
from datetime import datetime
import csv
import os

def apply_styles(root):
   
    gradient = tk.Canvas(root, width=900, height=600, highlightthickness=0)
    gradient.place(x=0, y=0, relwidth=1, relheight=1)

    color1 = "#C8F1FF"   
    color2 = "#A3DBFF"   
    color3 = "#7FC6FF"   

    def hex_to_rgb(hexc):
        h = hexc.lstrip("#")
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

    def rgb_to_hex(rgb):
        return "#{:02x}{:02x}{:02x}".format(*rgb)

    top = hex_to_rgb(color1)
    mid = hex_to_rgb(color2)
    bot = hex_to_rgb(color3)

    height = 600
    for i in range(height):
        t = i / max(height - 1, 1)
        if t < 0.5:
            tt = t / 0.5
            rgb = tuple(int(top[j] + (mid[j] - top[j]) * tt) for j in range(3))
        else:
            tt = (t - 0.5) / 0.5
            rgb = tuple(int(mid[j] + (bot[j] - mid[j]) * tt) for j in range(3))
        gradient.create_line(0, i, 900, i, fill=rgb_to_hex(rgb))

    
    try:
        gradient.lower("all")
    except Exception:
        try:
            gradient.tag_lower("all")
        except Exception:
            pass

    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass

    style.configure("White.TFrame", background="#E8F7FF", relief="flat")
    style.configure("Title.TLabel", background="#E8F7FF", foreground="#0050A8", font=("Segoe UI", 14, "bold"))
    style.configure("Normal.TLabel", background="#E8F7FF", foreground="#033B66", font=("Segoe UI", 10))

    style.configure("Green.TButton",
                    foreground="white",
                    background="#4AA8FF",
                    font=("Segoe UI", 10, "bold"),
                    padding=6,
                    borderwidth=0)
    style.map("Green.TButton", background=[("active", "#72C8FF"), ("pressed", "#3A92E0")])

    style.configure("Status.TLabel", background="#5AB1F5", foreground="white", font=("Segoe UI", 9, "bold"))

    root._bg_canvas = gradient


class Patient:
    _id_counter = 1

    def __init__(self, name: str, age: int, complaint: str, is_emergency: bool=False):
        self.id = Patient._id_counter
        Patient._id_counter += 1
        self.name = name
        self.age = age
        self.complaint = complaint
        self.is_emergency = is_emergency
        self.arrival_time = datetime.now()

    def display(self) -> str:
        em = " (EMERGENCY)" if self.is_emergency else ""
        return f"{self.id}. {self.name}, {self.age}y{em} - {self.complaint}"


class QueueManager:
    def __init__(self):
        self.queue = deque()
        self.history = []
        self.stack_undos = []

    def add_patient(self, patient: Patient):
        if patient.is_emergency:
            self.queue.appendleft(patient)
        else:
            self.queue.append(patient)

    def call_next(self):
        if not self.queue:
            return None
        return self.queue[0]

    def pop_next(self):
        if not self.queue:
            return None
        patient = self.queue.popleft()
        self.history.append((patient, datetime.now()))
        # limit history to last 10
        if len(self.history) > 10:
            self.history = self.history[-10:]
        self.stack_undos.append(("finish", patient))
        return patient

    def requeue_patient(self, patient: Patient, to_front=False):
        if to_front:
            self.queue.appendleft(patient)
        else:
            self.queue.append(patient)
        self.stack_undos.append(("requeue", patient))

    def undo_last(self):
        if not self.stack_undos:
            return None
        action, patient = self.stack_undos.pop()
        if action == "finish":
            for i in range(len(self.history)-1, -1, -1):
                if self.history[i][0].id == patient.id:
                    self.history.pop(i)
                    break
            self.queue.appendleft(patient)
            return ("undone_finish", patient)

        elif action == "requeue":
            for i, p in enumerate(self.queue):
                if p.id == patient.id:
                    tmp = list(self.queue)
                    tmp.pop(i)
                    self.queue = deque(tmp)
                    return ("undone_requeue", patient)
            return None
        return None

    def get_queue_list(self):
        return list(self.queue)

    def export_history_csv(self, filepath):
        last10 = self.history[-10:]
        try:
            parent = os.path.dirname(filepath)
            if parent and not os.path.exists(parent):
                os.makedirs(parent, exist_ok=True)

            with open(filepath, mode='w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["id", "name", "age", "complaint", "is_emergency", "arrival_time", "served_time"])
                for patient, served_time in last10:
                    writer.writerow([
                        patient.id, patient.name, patient.age, patient.complaint,
                        int(patient.is_emergency),
                        patient.arrival_time.strftime("%Y-%m-%d %H:%M:%S"),
                        served_time.strftime("%Y-%m-%d %H:%M:%S")
                    ])
            return True
        except Exception as e:
            return str(e)


class MediQFlowApp:
    def __init__(self, root):
        apply_styles(root)

        self.root = root
        root.title("MediQFlow — Manajemen Antrian Klinik")
        root.geometry("900x560")
        root.resizable(False, False)

        self.qm = QueueManager()
        self.frame_left = ttk.Frame(root, padding=10, style="White.TFrame")
        self.frame_left.pack(side=tk.LEFT, fill=tk.Y)

        self.frame_right = ttk.Frame(root, padding=10, style="White.TFrame")
        self.frame_right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        ttk.Label(self.frame_left, text="Registrasi Pasien", style="Title.TLabel").pack(pady=6)

        ttk.Label(self.frame_left, text="Nama:", style="Normal.TLabel").pack(anchor=tk.W)
        self.entry_name = ttk.Entry(self.frame_left, width=30)
        self.entry_name.pack()

        ttk.Label(self.frame_left, text="Umur:", style="Normal.TLabel").pack(anchor=tk.W, pady=(8,0))
        self.entry_age = ttk.Entry(self.frame_left, width=10)
        self.entry_age.pack()

        ttk.Label(self.frame_left, text="Keluhan:", style="Normal.TLabel").pack(anchor=tk.W, pady=(8,0))
        self.entry_complaint = ttk.Entry(self.frame_left, width=30)
        self.entry_complaint.pack()

        self.is_emergency_var = tk.IntVar()
        self.chk_emergency = ttk.Checkbutton(self.frame_left, text="Emergency", variable=self.is_emergency_var)
        self.chk_emergency.pack(pady=6)

        self.btn_add = ttk.Button(self.frame_left, text="Add Patient", style="Green.TButton", command=self.gui_add_patient)
        self.btn_add.pack(pady=6, fill=tk.X)

        self.btn_add_emergency = ttk.Button(self.frame_left, text="Add Emergency (Quick)", style="Green.TButton", command=self.gui_add_emergency_quick)
        self.btn_add_emergency.pack(pady=2, fill=tk.X)

        ttk.Separator(self.frame_left, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=8)

        self.btn_call_next = ttk.Button(self.frame_left, text="Call Next", style="Green.TButton", command=self.gui_call_next)
        self.btn_call_next.pack(pady=4, fill=tk.X)

        self.btn_finish = ttk.Button(self.frame_left, text="Finish (Serve & Remove)", style="Green.TButton", command=self.gui_finish)
        self.btn_finish.pack(pady=4, fill=tk.X)

        self.btn_undo = ttk.Button(self.frame_left, text="Undo Last Action", style="Green.TButton", command=self.gui_undo)
        self.btn_undo.pack(pady=4, fill=tk.X)

        self.btn_requeue = ttk.Button(self.frame_left, text="Requeue Current to End", style="Green.TButton", command=self.gui_requeue_current)
        self.btn_requeue.pack(pady=4, fill=tk.X)

        ttk.Separator(self.frame_left, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=8)

        self.btn_export = ttk.Button(self.frame_left, text="Export History to CSV", style="Green.TButton", command=self.gui_export_csv)
        self.btn_export.pack(pady=6, fill=tk.X)

        self.btn_clear = ttk.Button(self.frame_left, text="Clear Form", style="Green.TButton", command=self.clear_form)
        self.btn_clear.pack(pady=4, fill=tk.X)

        ttk.Label(self.frame_right, text="Antrian Saat Ini", style="Title.TLabel").pack(anchor=tk.W)

        self.lb_queue = tk.Listbox(self.frame_right, height=18, width=60, bg="#F2FAFF", fg="#003355")
        self.lb_queue.pack(pady=6, padx=4)

        self.current_label = ttk.Label(self.frame_right, text="Sekarang melayani: -", style="Normal.TLabel")
        self.current_label.pack(anchor=tk.W, pady=(6,0))

        ttk.Label(self.frame_right, text="Riwayat (Terakhir dilayani 10):", style="Normal.TLabel").pack(anchor=tk.W, pady=(10,0))
        self.lb_history = tk.Listbox(self.frame_right, height=6, width=60, bg="#FFF7E6", fg="#553300")
        self.lb_history.pack(pady=4, padx=4)

        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        self.status_bar = ttk.Label(
        self.frame_right,
        textvariable=self.status_var,
        style="Status.TLabel",
        relief=tk.SUNKEN,
        anchor=tk.W
)
        self.status_bar.pack(fill=tk.X, pady=(10, 0))

        self.refresh_display()

    def clear_form(self):
        self.entry_name.delete(0, tk.END)
        self.entry_age.delete(0, tk.END)
        self.entry_complaint.delete(0, tk.END)
        self.is_emergency_var.set(0)

    def validate_form(self, name, age_str, complaint):
        if not name.strip():
            return False, "Nama tidak boleh kosong."
        if not age_str.strip():
            return False, "Umur tidak boleh kosong."
        try:
            age = int(age_str)
            if age <= 0:
                return False, "Umur harus positif."
        except ValueError:
            return False, "Umur harus angka."
        if not complaint.strip():
            return False, "Keluhan tidak boleh kosong."
        return True, ""

    def refresh_display(self):
        self.lb_queue.delete(0, tk.END)
        for p in self.qm.get_queue_list():
            em = " [EMERGENCY]" if p.is_emergency else ""
            self.lb_queue.insert(tk.END, f"{p.id}. {p.name} ({p.age}y){em} - {p.complaint}")

        current = self.qm.call_next()
        if current:
            em = " (EMERGENCY)" if current.is_emergency else ""
            self.current_label.configure(text=f"Sekarang melayani: {current.id}. {current.name}{em}")
        else:
            self.current_label.configure(text="Sekarang melayani: -")

        self.lb_history.delete(0, tk.END)
        last_hist = self.qm.history[-10:]
        for patient, served_time in reversed(last_hist):
            ts = served_time.strftime("%H:%M:%S")
            self.lb_history.insert(tk.END, f"{patient.id}. {patient.name} - served at {ts}")

    def gui_add_patient(self):
        name = self.entry_name.get()
        age_str = self.entry_age.get()
        complaint = self.entry_complaint.get()
        is_emergency = bool(self.is_emergency_var.get())

        valid, msg = self.validate_form(name, age_str, complaint)
        if not valid:
            messagebox.showwarning("Invalid Input", msg)
            return
        age = int(age_str)
        p = Patient(name=name.strip(), age=age, complaint=complaint.strip(), is_emergency=is_emergency)
        self.qm.add_patient(p)
        self.status_var.set(f"Added patient {p.id}: {p.name}{' (EMERGENCY)' if is_emergency else ''}")
        self.clear_form()
        self.refresh_display()

    def gui_add_emergency_quick(self):
        name = "Emergency Patient " + datetime.now().strftime("%H%M%S")
        p = Patient(name=name, age=0, complaint="Emergency (quick)", is_emergency=True)
        self.qm.add_patient(p)
        self.status_var.set(f"Added emergency patient {p.id}")
        self.refresh_display()

    def gui_call_next(self):
        current = self.qm.call_next()
        if not current:
            messagebox.showinfo("Info", "Tidak ada pasien dalam antrian.")
            return
        info = f"Next: {current.display()}\nArrived: {current.arrival_time.strftime('%Y-%m-%d %H:%M:%S')}"
        messagebox.showinfo("Call Next", info)
        self.status_var.set(f"Called patient {current.id}: {current.name}")

    def gui_finish(self):
        patient = self.qm.pop_next()
        if not patient:
            messagebox.showinfo("Info", "Tidak ada pasien untuk diselesaikan.")
            return
        messagebox.showinfo("Served", f"Patient served:\n{patient.display()}")
        self.status_var.set(f"Served patient {patient.id}: {patient.name}")
        self.refresh_display()

    def gui_requeue_current(self):
        current = self.qm.call_next()
        if not current:
            messagebox.showinfo("Info", "Tidak ada pasien untuk requeue.")
            return
        patient = self.qm.queue.popleft()
        self.qm.requeue_patient(patient, to_front=False)
        self.status_var.set(f"Requeued patient {patient.id} to end")
        self.refresh_display()

    def gui_undo(self):
        res = self.qm.undo_last()
        if not res:
            messagebox.showinfo("Undo", "Tidak ada aksi untuk di-undo.")
            return
        action, patient = res
        if action == "undone_finish":
            messagebox.showinfo("Undo", f"Undo: finish of {patient.name} undone; kembali ke antrian depan.")
            self.status_var.set(f"Undone finish for {patient.id}: {patient.name}")
        elif action == "undone_requeue":
            messagebox.showinfo("Undo", f"Undo: requeue {patient.name} removed from antrian.")
            self.status_var.set(f"Undone requeue for {patient.id}: {patient.name}")
        else:
            self.status_var.set("Undo done.")
        self.refresh_display()

    def gui_export_csv(self):
        if not self.qm.history:
            messagebox.showinfo("Export", "Tidak ada histori untuk diexport.")
            return
        filepath = filedialog.asksaveasfilename(defaultextension=".csv",
                                                filetypes=[("CSV files", "*.csv")],
                                                title="Save history as...",
                                                initialfile="MediQFlow_History.csv")
        if not filepath:
            return
        result = self.qm.export_history_csv(filepath)
        if result is True:
            messagebox.showinfo("Export", f"History exported to:\n{filepath}")
            self.status_var.set(f"Exported history to {filepath}")
        else:
            messagebox.showerror("Export Error", f"Gagal export:\n{result}")
            self.status_var.set("Export failed.")

def main():
    root = tk.Tk()
    app = MediQFlowApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
