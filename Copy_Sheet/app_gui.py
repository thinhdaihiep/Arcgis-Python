import os
import sys
import json
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText

# Bật High-DPI Awareness trên Windows để giao diện sắc nét
try:
    from ctypes import windll
    windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

from core_copier import run_copy_process


# Xác định thư mục lưu config.json:
# Nếu chạy bằng file .exe đã đóng gói, lưu ngay cạnh file .exe
# Nếu chạy qua script python, lưu cùng thư mục file script
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_FILE = os.path.join(APP_DIR, "config.json")


class CopyMapApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("📁 Sao Chép Bản Đồ Theo Excel")
        self.geometry("780x640")
        self.minsize(680, 520)

        # Trạng thái tiến trình
        self.worker_thread = None
        self.stop_event = threading.Event()
        self.is_running = False

        self.setup_ui()
        self.load_config()

    def setup_ui(self):
        # Thiết lập style ttk
        style = ttk.Style(self)
        style.theme_use("clam")
        
        # Cấu hình font chuẩn
        default_font = ("Segoe UI", 10)
        self.option_add("*Font", default_font)

        # Khung chính
        main_frame = ttk.Frame(self, padding=12)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 1. Khung cấu hình đường dẫn (Ưu tiên Icon thay cho nhãn)
        input_frame = ttk.LabelFrame(main_frame, text=" ⚙️ Thiết lập ", padding=10)
        input_frame.pack(fill=tk.X, pady=(0, 10))

        # Thư mục nguồn: 📁
        ttk.Label(input_frame, text="📁 Nguồn:").grid(row=0, column=0, sticky=tk.W, padx=4, pady=4)
        self.source_var = tk.StringVar()
        self.entry_source = ttk.Entry(input_frame, textvariable=self.source_var)
        self.entry_source.grid(row=0, column=1, sticky=tk.EW, padx=4, pady=4)
        ttk.Button(input_frame, text="📂", width=4, command=self.browse_source).grid(row=0, column=2, padx=4, pady=4)

        # Thư mục đích: 📂
        ttk.Label(input_frame, text="📂 Đích:").grid(row=1, column=0, sticky=tk.W, padx=4, pady=4)
        self.dest_var = tk.StringVar()
        self.entry_dest = ttk.Entry(input_frame, textvariable=self.dest_var)
        self.entry_dest.grid(row=1, column=1, sticky=tk.EW, padx=4, pady=4)
        ttk.Button(input_frame, text="📂", width=4, command=self.browse_dest).grid(row=1, column=2, padx=4, pady=4)

        # File Excel: 📊
        ttk.Label(input_frame, text="📊 Excel:").grid(row=2, column=0, sticky=tk.W, padx=4, pady=4)
        self.excel_var = tk.StringVar()
        self.entry_excel = ttk.Entry(input_frame, textvariable=self.excel_var)
        self.entry_excel.grid(row=2, column=1, sticky=tk.EW, padx=4, pady=4)
        ttk.Button(input_frame, text="📂", width=4, command=self.browse_excel).grid(row=2, column=2, padx=4, pady=4)

        # Đuôi tệp: 🏷️
        ttk.Label(input_frame, text="🏷️ Đuôi tệp:").grid(row=3, column=0, sticky=tk.W, padx=4, pady=4)
        self.ext_var = tk.StringVar(value=".pdf;.tif;.jpg")
        self.entry_ext = ttk.Entry(input_frame, textvariable=self.ext_var)
        self.entry_ext.grid(row=3, column=1, sticky=tk.EW, padx=4, pady=4)
        ttk.Label(input_frame, text="(Trống = tất cả)", foreground="#666").grid(row=3, column=2, sticky=tk.W, padx=4, pady=4)

        # Tùy chọn chép đè
        self.force_var = tk.BooleanVar(value=False)
        self.chk_force = ttk.Checkbutton(
            input_frame, 
            text="🔄 Chép đè tất cả (bỏ qua so sánh ngày/dung lượng)", 
            variable=self.force_var
        )
        self.chk_force.grid(row=4, column=1, sticky=tk.W, padx=4, pady=(6, 2))

        input_frame.columnconfigure(1, weight=1)

        # 2. Khung điều khiển (Nút bấm)
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(0, 8))

        self.btn_start = tk.Button(
            btn_frame, 
            text="▶ Bắt đầu", 
            bg="#2E7D32", 
            fg="white", 
            activebackground="#1B5E20",
            activeforeground="white",
            relief=tk.FLAT, 
            padx=16, 
            pady=6,
            command=self.start_copy
        )
        self.btn_start.pack(side=tk.LEFT, padx=(0, 8))

        self.btn_stop = tk.Button(
            btn_frame, 
            text="⏹ Dừng", 
            bg="#C62828", 
            fg="white", 
            activebackground="#B71C1C",
            activeforeground="white",
            relief=tk.FLAT, 
            padx=16, 
            pady=6,
            state=tk.DISABLED,
            command=self.stop_copy
        )
        self.btn_stop.pack(side=tk.LEFT, padx=(0, 8))

        self.btn_clear = ttk.Button(btn_frame, text="🧹 Xóa log", command=self.clear_log)
        self.btn_clear.pack(side=tk.RIGHT)

        # 3. Tiến độ
        progress_frame = ttk.Frame(main_frame)
        progress_frame.pack(fill=tk.X, pady=(0, 8))

        self.progress_bar = ttk.Progressbar(progress_frame, orient=tk.HORIZONTAL, mode="determinate")
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))

        self.lbl_progress = ttk.Label(progress_frame, text="0 / 0 (0%)", width=14, anchor=tk.E)
        self.lbl_progress.pack(side=tk.RIGHT)

        # 4. Khung Log chi tiết
        log_frame = ttk.LabelFrame(main_frame, text=" 📝 Nhật ký ", padding=4)
        log_frame.pack(fill=tk.BOTH, expand=True)

        self.txt_log = ScrolledText(log_frame, wrap=tk.WORD, font=("Consolas", 9), bg="#1E1E1E", fg="#D4D4D4")
        self.txt_log.pack(fill=tk.BOTH, expand=True)

        # Màu sắc log
        self.txt_log.tag_config("INFO", foreground="#CCCCCC")
        self.txt_log.tag_config("SUCCESS", foreground="#4CAF50")
        self.txt_log.tag_config("WARN", foreground="#FFB74D")
        self.txt_log.tag_config("ERROR", foreground="#E57373")

    def browse_source(self):
        folder = filedialog.askdirectory(title="Chọn thư mục nguồn", initialdir=self.source_var.get())
        if folder:
            self.source_var.set(folder)

    def browse_dest(self):
        folder = filedialog.askdirectory(title="Chọn thư mục đích", initialdir=self.dest_var.get())
        if folder:
            self.dest_var.set(folder)

    def browse_excel(self):
        file = filedialog.askopenfilename(
            title="Chọn file Excel",
            initialdir=os.path.dirname(self.excel_var.get()) if self.excel_var.get() else None,
            filetypes=[("Excel Files", "*.xlsx *.xlsm *.xls"), ("All Files", "*.*")]
        )
        if file:
            self.excel_var.set(file)

    def append_log(self, message, level="INFO"):
        self.txt_log.insert(tk.END, f"{message}\n", level)
        self.txt_log.see(tk.END)

    def clear_log(self):
        self.txt_log.delete("1.0", tk.END)

    def update_progress(self, current, total):
        pct = int((current / total) * 100) if total > 0 else 0
        self.progress_bar["maximum"] = total
        self.progress_bar["value"] = current
        self.lbl_progress.config(text=f"{current} / {total} ({pct}%)")

    def start_copy(self):
        src = self.source_var.get().strip()
        dest = self.dest_var.get().strip()
        excel = self.excel_var.get().strip()
        exts = self.ext_var.get().strip()
        force = self.force_var.get()

        if not src or not os.path.isdir(src):
            messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn thư mục nguồn hợp lệ!")
            return
        if not dest:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn thư mục đích!")
            return
        if not excel or not os.path.isfile(excel):
            messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn file Excel hợp lệ!")
            return

        self.save_config()
        self.stop_event.clear()
        self.is_running = True

        self.btn_start.config(state=tk.DISABLED, bg="#757575")
        self.btn_stop.config(state=tk.NORMAL)
        self.progress_bar["value"] = 0
        self.lbl_progress.config(text="0 / 0 (0%)")

        self.worker_thread = threading.Thread(
            target=self.worker_task,
            args=(excel, src, dest, exts, force),
            daemon=True
        )
        self.worker_thread.start()

    def worker_task(self, excel, src, dest, exts, force):
        self.append_log("--- BẮT ĐẦU TIẾN TRÌNH SAO CHÉP ---", "INFO")
        try:
            summary = run_copy_process(
                excel_path=excel,
                source_root=src,
                dest_root=dest,
                file_extensions=exts,
                force_overwrite=force,
                log_callback=lambda msg, lvl: self.after(0, self.append_log, msg, lvl),
                progress_callback=lambda cur, tot: self.after(0, self.update_progress, cur, tot),
                stop_event=self.stop_event
            )
            if summary.get("stopped"):
                self.after(0, lambda: messagebox.showinfo("Thông báo", "Tiến trình đã được dừng theo yêu cầu!"))
            else:
                self.after(0, lambda: messagebox.showinfo(
                    "Hoàn thành",
                    f"Đã xử lý: {summary['processed']}/{summary['total']} mã\n"
                    f"- Thành công: {summary['success']}\n"
                    f"- Không thấy: {summary['not_found']}\n"
                    f"- Lỗi: {summary['error']}"
                ))
        except Exception as ex:
            self.after(0, self.append_log, f"LỖI HỆ THỐNG: {ex}", "ERROR")
            self.after(0, lambda: messagebox.showerror("Lỗi", str(ex)))
        finally:
            self.after(0, self.finish_copy)

    def stop_copy(self):
        if self.is_running:
            self.stop_event.set()
            self.append_log("Đang yêu cầu dừng tiến trình...", "WARN")
            self.btn_stop.config(state=tk.DISABLED)

    def finish_copy(self):
        self.is_running = False
        self.btn_start.config(state=tk.NORMAL, bg="#2E7D32")
        self.btn_stop.config(state=tk.DISABLED)
        self.append_log("--- KẾT THÚC TIẾN TRÌNH ---", "INFO")

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                    self.source_var.set(cfg.get("source_root", ""))
                    self.dest_var.set(cfg.get("dest_root", ""))
                    self.excel_var.set(cfg.get("excel_path", ""))
                    self.ext_var.set(cfg.get("extensions", ".pdf;.tif;.jpg"))
                    self.force_var.set(cfg.get("force_overwrite", False))
            except Exception:
                pass

    def save_config(self):
        cfg = {
            "source_root": self.source_var.get().strip(),
            "dest_root": self.dest_var.get().strip(),
            "excel_path": self.excel_var.get().strip(),
            "extensions": self.ext_var.get().strip(),
            "force_overwrite": self.force_var.get()
        }
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(cfg, f, ensure_ascii=False, indent=2)
        except Exception:
            pass


if __name__ == "__main__":
    app = CopyMapApp()
    app.mainloop()
