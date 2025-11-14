#!/usr/bin/env python3
"""
Tkinter GUI client for robot RPC.
Provides a login screen and role-based panels with buttons mapping to the CLI commands.
"""
import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

import sys
import os

# Ensure repository root is on sys.path so we can import client_api when
# executing this file directly (python3 gui_client/main.py)
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)
from client_api import RobotRpcClient


class RobotGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Robot Client GUI")
        self.geometry("800x600")
        self.client = RobotRpcClient()
        self.user = None
        self.password = None
        self.role = None
        self.learning = False
        self.learning_commands = []
        self.create_login()

    def create_login(self):
        for w in self.winfo_children():
            w.destroy()
        frm = ttk.Frame(self, padding=20)
        frm.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frm, text="Usuario:").grid(row=0, column=0, sticky=tk.W)
        self.user_entry = ttk.Entry(frm)
        self.user_entry.grid(row=0, column=1)

        ttk.Label(frm, text="Clave:").grid(row=1, column=0, sticky=tk.W)
        self.pass_entry = ttk.Entry(frm, show="*")
        self.pass_entry.grid(row=1, column=1)

        # prefill from env
        env_user = os.environ.get("ROBOT_USER")
        env_pass = os.environ.get("ROBOT_PASS")
        if env_user:
            self.user_entry.insert(0, env_user)
        if env_pass:
            self.pass_entry.insert(0, env_pass)

        login_btn = ttk.Button(frm, text="Login", command=self.do_login)
        login_btn.grid(row=2, column=0, columnspan=2, pady=10)

    def do_login(self):
        user = self.user_entry.get().strip()
        pwd = self.pass_entry.get().strip()
        try:
            if self.client.login(user, pwd):
                self.user = user
                self.password = pwd
                self.role = self.client.role
                messagebox.showinfo("Login", f"Bienvenido {user}")
                self.create_main_panel()
            else:
                messagebox.showerror("Login", "Usuario o clave incorrectos")
        except Exception as e:
            messagebox.showerror("Error", f"Error de conexión: {e}")

    def create_main_panel(self):
        for w in self.winfo_children():
            w.destroy()
        top = ttk.Frame(self, padding=10)
        top.pack(side=tk.TOP, fill=tk.X)
        ttk.Label(top, text=f"Usuario: {self.user} | Rol: {'ADMIN' if self.role==0 else 'OPERATOR'}").pack(side=tk.LEFT)
        logout_btn = ttk.Button(top, text="Logout", command=self.logout)
        logout_btn.pack(side=tk.RIGHT)

        body = ttk.Frame(self, padding=10)
        body.pack(fill=tk.BOTH, expand=True)

        controls = ttk.LabelFrame(body, text="Controles")
        controls.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        ttk.Button(controls, text="Conectar", command=self.rpc_connect).pack(fill=tk.X, pady=2)
        ttk.Button(controls, text="Desconectar", command=self.rpc_disconnect).pack(fill=tk.X, pady=2)
        ttk.Button(controls, text="Motores ON", command=self.rpc_motors_on).pack(fill=tk.X, pady=2)
        ttk.Button(controls, text="Motores OFF", command=self.rpc_motors_off).pack(fill=tk.X, pady=2)
        ttk.Button(controls, text="Efector ON", command=self.rpc_effector_on).pack(fill=tk.X, pady=2)
        ttk.Button(controls, text="Efector OFF", command=self.rpc_effector_off).pack(fill=tk.X, pady=2)
        ttk.Button(controls, text="Modo Absoluto", command=lambda: self.rpc_set_coord(True)).pack(fill=tk.X, pady=2)
        ttk.Button(controls, text="Modo Relativo", command=lambda: self.rpc_set_coord(False)).pack(fill=tk.X, pady=2)

        taskbox = ttk.LabelFrame(body, text="Tareas")
        taskbox.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        ttk.Button(taskbox, text="Listar Tareas", command=self.rpc_list_tasks).pack(fill=tk.X, pady=2)
        ttk.Button(taskbox, text="Ejecutar Tarea", command=self.ui_execute_task).pack(fill=tk.X, pady=2)
        ttk.Button(taskbox, text="Aprender Inicio", command=self.ui_learning_start).pack(fill=tk.X, pady=2)
        ttk.Button(taskbox, text="Aprender Fin", command=self.ui_learning_end).pack(fill=tk.X, pady=2)

        movebox = ttk.LabelFrame(self, text="Mover")
        movebox.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=5)
        ttk.Label(movebox, text="X").pack(side=tk.LEFT)
        self.x_entry = ttk.Entry(movebox, width=8)
        self.x_entry.pack(side=tk.LEFT, padx=2)
        ttk.Label(movebox, text="Y").pack(side=tk.LEFT)
        self.y_entry = ttk.Entry(movebox, width=8)
        self.y_entry.pack(side=tk.LEFT, padx=2)
        ttk.Label(movebox, text="Z").pack(side=tk.LEFT)
        self.z_entry = ttk.Entry(movebox, width=8)
        self.z_entry.pack(side=tk.LEFT, padx=2)
        ttk.Label(movebox, text="Vel").pack(side=tk.LEFT)
        self.v_entry = ttk.Entry(movebox, width=8)
        self.v_entry.pack(side=tk.LEFT, padx=2)
        ttk.Button(movebox, text="Mover", command=self.ui_move).pack(side=tk.LEFT, padx=6)

        # log area
        self.log = tk.Text(self, height=10)
        self.log.pack(side=tk.BOTTOM, fill=tk.X)

    def logout(self):
        self.user = None
        self.password = None
        self.role = None
        self.create_login()

    def append_log(self, msg: str):
        self.log.insert(tk.END, msg + "\n")
        self.log.see(tk.END)

    # RPC wrappers (run in threads to avoid blocking UI)
    def rpc_connect(self):
        threading.Thread(target=self._rpc_call, args=("connect",)).start()

    def rpc_disconnect(self):
        threading.Thread(target=self._rpc_call, args=("disconnect",)).start()

    def rpc_motors_on(self):
        threading.Thread(target=self._rpc_call, args=("enableMotors",)).start()

    def rpc_motors_off(self):
        threading.Thread(target=self._rpc_call, args=("disableMotors",)).start()

    def rpc_effector_on(self):
        threading.Thread(target=self._rpc_call, args=("setEffector", True)).start()

    def rpc_effector_off(self):
        threading.Thread(target=self._rpc_call, args=("setEffector", False)).start()

    def rpc_set_coord(self, absolute: bool):
        threading.Thread(target=self._rpc_call, args=("setCoordinateMode", absolute)).start()

    def rpc_list_tasks(self):
        threading.Thread(target=self._rpc_call, args=("listTasks",)).start()

    def ui_execute_task(self):
        tid = simpledialog.askstring("Ejecutar Tarea", "ID de tarea:")
        if not tid:
            return
        threading.Thread(target=self._rpc_call, args=("executeTask", tid)).start()

    def ui_learning_start(self):
        if self.learning:
            messagebox.showinfo("Aprendizaje", "Ya en modo aprendizaje")
            return
        tid = simpledialog.askstring("Aprender Inicio", "ID de la tarea:")
        name = simpledialog.askstring("Aprender Inicio", "Nombre de la tarea:")
        if not tid or not name:
            return
        self.learning = True
        self.learning_commands = []
        self.learning_id = tid
        self.learning_name = name
        self.append_log(f"[APRENDIZAJE] Inicio {tid} - {name}")

    def ui_learning_end(self):
        if not self.learning:
            messagebox.showinfo("Aprendizaje", "No hay aprendizaje en curso")
            return
        try:
            self.client.proxy.robot.addTask(self.client._token(), self.learning_id, self.learning_name, self.learning_commands)
            self.append_log(f"[APRENDIZAJE] Tarea guardada: {self.learning_id} ({len(self.learning_commands)} comandos)")
        except Exception as e:
            self.append_log(f"[APRENDIZAJE] Error al guardar: {e}")
        finally:
            self.learning = False
            self.learning_commands = []

    def ui_move(self):
        try:
            x = float(self.x_entry.get())
            y = float(self.y_entry.get())
            z = float(self.z_entry.get())
        except ValueError:
            messagebox.showerror("Mover", "Coordenadas inválidas")
            return
        vel = None
        try:
            vel = float(self.v_entry.get()) if self.v_entry.get().strip() else None
        except ValueError:
            messagebox.showerror("Mover", "Velocidad inválida")
            return
        if vel is None:
            threading.Thread(target=self._rpc_call, args=("moveDefaultSpeed", x, y, z)).start()
        else:
            threading.Thread(target=self._rpc_call, args=("move", x, y, z, vel)).start()
        if self.learning:
            # record a simple G1
            self.learning_commands.append(f"G1 X{x} Y{y} Z{z} E{vel if vel else 0}")

    def _rpc_call(self, method, *args):
        try:
            # map method name to proxy call
            fn = getattr(self.client.proxy.robot, method)
            # always pass token as first arg
            res = fn(self.client._token(), *args)
            # Friendly message mapping
            if method == 'enableMotors':
                self.append_log('Los Motores fueron Activados')
            elif method == 'disableMotors':
                self.append_log('Los Motores fueron Desactivados')
            elif method == 'setEffector':
                state = args[0] if args else None
                if state:
                    self.append_log('El Efector fue Activado')
                else:
                    self.append_log('El Efector fue Desactivado')
            elif method in ('move', 'moveDefaultSpeed'):
                self.append_log('Movimiento enviado al robot')
            elif method == 'addTask':
                self.append_log('La tarea fue guardada en el robot')
            elif method == 'executeTask':
                self.append_log('La tarea fue ejecutada')
            elif method == 'connect':
                self.append_log('Conectado al robot')
            elif method == 'disconnect':
                self.append_log('Desconectado del robot')
            else:
                self.append_log(f"[{method}] -> {res}")
        except Exception as e:
            self.append_log(f"Error RPC {method}: {e}")


def main():
    app = RobotGUI()
    app.mainloop()


if __name__ == '__main__':
    main()
