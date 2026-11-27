import tkinter as tk
from tkinter import ttk, messagebox
import psutil


def get_processes():
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
        try:
            info = proc.info
            mem_mb = info['memory_info'].rss / (1024 * 1024)
            processes.append((
                info['pid'],
                info['name'] or 'N/A',
                round(info['cpu_percent'] or 0.0, 1),
                round(mem_mb, 1)
            ))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    processes.sort(key=lambda x: (x[2], x[3]), reverse=True)
    return processes


def get_system_info():
    mem = psutil.virtual_memory()
    return {
        'cpu_total': psutil.cpu_percent(interval=None),
        'mem_total_gb': round(mem.total / (1024 ** 3), 2),
        'mem_used_gb': round(mem.used / (1024 ** 3), 2),
        'mem_percent': mem.percent,
        'proc_count': len(psutil.pids()),
    }


class TaskManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Python Task Manager")
        self.root.geometry("820x560")
        self.root.minsize(700, 450)

        self.info_frame = tk.Frame(root, padx=8, pady=6)
        self.info_frame.pack(fill='x')

        self.lbl_cpu = tk.Label(self.info_frame, text="CPU: --%",
                                font=('Segoe UI', 10, 'bold'), fg='#1a5fb4')
        self.lbl_cpu.pack(side='left', padx=(0, 18))

        self.lbl_mem = tk.Label(self.info_frame, text="Память: -- / -- ГБ (--%)",
                                font=('Segoe UI', 10, 'bold'), fg='#1a5fb4')
        self.lbl_mem.pack(side='left', padx=(0, 18))

        self.lbl_proc = tk.Label(self.info_frame, text="Процессов: --",
                                 font=('Segoe UI', 10, 'bold'), fg='#1a5fb4')
        self.lbl_proc.pack(side='left')

        self.btn_frame = tk.Frame(root, padx=8, pady=4)
        self.btn_frame.pack(fill='x')

        self.btn_kill = tk.Button(self.btn_frame, text="Завершить процесс",
                                  command=self.kill_selected, bg='#e01b24', fg='white',
                                  activebackground='#a51d2d', relief='flat', padx=10)
        self.btn_kill.pack(side='left')

        self.btn_refresh = tk.Button(self.btn_frame, text="Обновить сейчас",
                                     command=self.update_table, relief='flat', padx=10)
        self.btn_refresh.pack(side='left', padx=(8, 0))

        self.pause = tk.BooleanVar(value=False)
        self.btn_pause = tk.Checkbutton(self.btn_frame, text="Пауза (автообновление)",
                                        variable=self.pause, command=self.toggle_pause)
        self.btn_pause.pack(side='right')

        table_frame = tk.Frame(root)
        table_frame.pack(fill='both', expand=True, padx=8, pady=(0, 8))

        columns = ('pid', 'name', 'cpu', 'memory')
        self.tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=20)
        self.tree.heading('pid', text='PID')
        self.tree.heading('name', text='Имя процесса')
        self.tree.heading('cpu', text='CPU %')
        self.tree.heading('memory', text='Память, МБ')

        self.tree.column('pid', width=70, anchor='center')
        self.tree.column('name', width=420, anchor='w')
        self.tree.column('cpu', width=90, anchor='e')
        self.tree.column('memory', width=110, anchor='e')

        self.tree.tag_configure('high_cpu', background='#ffd7d7')
        self.tree.tag_configure('high_mem', background='#fff2c2')

        vsb = ttk.Scrollbar(table_frame, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.pack(side='left', fill='both', expand=True)
        vsb.pack(side='right', fill='y')

        self.update_table()

    def update_table(self):
        if not self.pause.get():
            sysinfo = get_system_info()
            self.lbl_cpu.config(text=f"CPU: {sysinfo['cpu_total']}%")
            self.lbl_mem.config(text=f"Память: {sysinfo['mem_used_gb']} / "
                                     f"{sysinfo['mem_total_gb']} ГБ "
                                     f"({sysinfo['mem_percent']}%)")
            self.lbl_proc.config(text=f"Процессов: {sysinfo['proc_count']}")

            for item in self.tree.get_children():
                self.tree.delete(item)

            for pid, name, cpu, mem in get_processes():
                tag = ''
                if cpu > 20:
                    tag = 'high_cpu'
                elif mem > 300:
                    tag = 'high_mem'
                self.tree.insert('', 'end',
                                 values=(pid, name, cpu, mem),
                                 tags=(tag,) if tag else ())

        self.root.after(2000, self.update_table)

    def toggle_pause(self):
        if self.pause.get():
            self.btn_pause.config(text="Продолжить (автообновление)")
        else:
            self.btn_pause.config(text="Пауза (автообновление)")

    def kill_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Ничего не выбрано",
                                   "Выберите процесс в таблице для завершения.")
            return

        values = self.tree.item(selected[0], 'values')
        pid = int(values[0])
        name = values[1]

        if not messagebox.askyesno("Подтверждение",
                                   f"Завершить процесс «{name}» (PID {pid})?"):
            return

        try:
            proc = psutil.Process(pid)
            proc.terminate()
            proc.wait(timeout=2)
            messagebox.showinfo("Готово", f"Процесс {name} завершён.")
        except psutil.NoSuchProcess:
            messagebox.showerror("Ошибка", "Процесс уже завершён.")
        except psutil.AccessDenied:
            messagebox.showerror("Ошибка",
                                 "Отказано в доступе. Запустите приложение от имени администратора.")
        except psutil.TimeoutExpired:
            proc.kill()
            messagebox.showinfo("Готово", f"Процесс {name} принудительно завершён.")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

        self.update_table()


if __name__ == '__main__':
    root = tk.Tk()
    app = TaskManagerApp(root)
    root.mainloop()
