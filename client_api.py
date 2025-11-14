#!/usr/bin/env python3
import socket
import xmlrpc.client
from typing import Any, List, Optional, Dict

# Imports flexibles
try:
    from config import RPC_ENDPOINT, RPC_TIMEOUT
    from models import Vector3, GCodeProgram
except ImportError:
    from .config import RPC_ENDPOINT, RPC_TIMEOUT
    from .models import Vector3, GCodeProgram


class RobotRpcClient:
    """
    Envoltura del ServerProxy XML-RPC con helpers y compatibilidad de nombres.
    """

    def __init__(self, endpoint: str = RPC_ENDPOINT, timeout: int = RPC_TIMEOUT) -> None:
        # Agregar timeout al transporte
        class TimeoutTransport(xmlrpc.client.Transport):
            def __init__(self, timeout: int):
                super().__init__()
                self.timeout = timeout

            def make_connection(self, host):
                conn = super().make_connection(host)
                conn.timeout = self.timeout
                return conn

        transport = TimeoutTransport(timeout)
        self.proxy = xmlrpc.client.ServerProxy(endpoint, transport=transport, allow_none=True)
        self.session_id: Optional[str] = None
        self.username: Optional[str] = None
        self.password: Optional[str] = None
        self.role: Optional[int] = None

    # ------------- Gestión de sesión y auth -------------
    def login(self, username: str, password: str) -> bool:
        """
        Autentica usando user.login y almacena el token.
        El servidor devuelve: {token: string, role: int}
        """
        try:
            # Usar user.login en lugar de robot.authenticate
            result = self.proxy.user.login(username, password)
            
            if isinstance(result, dict):
                token = result.get("token", "")
                
                if token:
                    # Guardar el token para usarlo en las llamadas RPC
                    self.session_id = token
                    self.username = username
                    self.password = password
                    self.role = result.get("role", 1)  # 0=ADMIN, 1=OPERATOR
                    return True
                else:
                    print(f"[ERROR] Autenticación fallida: No se recibió token")
                    return False
            else:
                print(f"[ERROR] Respuesta inesperada del servidor: {result}")
                return False
                
        except xmlrpc.client.Fault as e:
            print(f"[ERROR] Fault autenticación: {e}")
            return False
        except (socket.timeout, ConnectionRefusedError) as e:
            print(f"[ERROR] Conexión: {e}")
            return False
        except Exception as e:
            print(f"[ERROR] Error inesperado: {type(e).__name__}: {e}")
            return False

    def logout(self) -> None:
        """Cierra la sesión y limpia el token"""
        if self.session_id:
            try:
                # Intentar cerrar sesión en el servidor
                self.proxy.user.logout(self.session_id)
            except:
                pass  # Ignorar errores de logout
        self.session_id = None
        self.username = None
        self.password = None
        self.role = None

    def _token(self) -> str:
        """Retorna el token de sesión para las llamadas RPC"""
        if not self.session_id:
            raise RuntimeError("No hay sesión activa. Inicie sesión primero.")
        return self.session_id

    # ------------- Comandos principales (no opcionales) -------------
    def connect_robot(self) -> Dict[str, Any]:
        token = self._token()
        return self.proxy.robot.connect(token)

    def disconnect_robot(self) -> Dict[str, Any]:
        token = self._token()
        return self.proxy.robot.disconnect(token)

    def enable_remote(self) -> Dict[str, Any]:
        # Este método no parece existir en el servidor actual
        token = self._token()
        return {"success": False, "message": "Método enableRemote no disponible"}

    def disable_remote(self) -> Dict[str, Any]:
        token = self._token()
        return {"success": False, "message": "Método disableRemote no disponible"}

    def activate_motors(self) -> Dict[str, Any]:
        token = self._token()
        return self.proxy.robot.enableMotors(token)

    def deactivate_motors(self) -> Dict[str, Any]:
        token = self._token()
        return self.proxy.robot.disableMotors(token)

    def list_commands(self) -> List[Any]:
        # El servidor no tiene listCommands, usar listTasks en su lugar
        token = self._token()
        return self.proxy.robot.listTasks(token)

    def report_operator(self) -> Dict[str, Any]:
        # Usar getReport del servidor
        token = self._token()
        return self.proxy.robot.getReport(token)

    def report_admin(self) -> Dict[str, Any]:
        token = self._token()
        return self.proxy.robot.getAdminReport(token, "", "")

    def set_mode(self, mode: str, coord: str) -> Dict[str, Any]:
        # coord: "ABSOLUTE"|"RELATIVE"
        token = self._token()
        is_absolute = (coord.upper() == "ABSOLUTE")
        return self.proxy.robot.setCoordinateMode(token, is_absolute)

    def home(self) -> Dict[str, Any]:
        # El servidor no parece tener método home
        token = self._token()
        return {"success": False, "message": "Método home no disponible"}

    def move(self, target: Vector3, speed: Optional[float] = None) -> Dict[str, Any]:
        token = self._token()
        if speed is None:
            return self.proxy.robot.moveDefaultSpeed(token, target.x, target.y, target.z)
        else:
            return self.proxy.robot.move(token, target.x, target.y, target.z, float(speed))

    def set_end_effector(self, active: bool) -> Dict[str, Any]:
        token = self._token()
        return self.proxy.robot.setEffector(token, bool(active))

    # ------------- Aprendizaje manual a G-Code -------------
    def learning_start(self, name: str) -> Dict[str, Any]:
        token = self._token()
        return {"success": False, "message": "Método learning no disponible en este servidor"}

    def learning_add_step(self, target: Vector3, speed: float) -> Dict[str, Any]:
        token = self._token()
        return {"success": False, "message": "Método learning no disponible en este servidor"}

    def learning_save(self) -> Dict[str, Any]:
        token = self._token()
        return {"success": False, "message": "Método learning no disponible en este servidor"}

    # ------------- Programas (subida y ejecución) -------------
    def upload_program(self, path: str, owner_user_id: str = "") -> Dict[str, Any]:
        token = self._token()
        # Usar addTask en lugar de uploadProgram
        program = GCodeProgram.load_from_file(path, owner_user_id=owner_user_id)
        return self.proxy.robot.addTask(token, program.id, program.name, program.gcode)

    def run_program(self, program_id: str) -> Dict[str, Any]:
        token = self._token()
        return self.proxy.robot.executeTask(token, program_id)

    def list_programs(self) -> List[Any]:
        token = self._token()
        return self.proxy.robot.listTasks(token)