"""
Módulo de base de datos para Metafiance
Maneja todas las operaciones de base de datos SQLite
"""
import sqlite3
import hashlib
from datetime import datetime
from typing import Optional, List, Tuple, Dict


class Database:
    """Clase para manejar todas las operaciones de base de datos"""
    
    def __init__(self, db_name: str = "metafiance.db"):
        """Inicializa la conexión a la base de datos"""
        self.db_name = db_name
        self.init_database()
    
    def get_connection(self):
        """Obtiene una conexión a la base de datos"""
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        """Inicializa las tablas de la base de datos"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Tabla de usuarios
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre_padre TEXT NOT NULL,
                nombre_estudiante TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                curso TEXT NOT NULL,
                promocion TEXT NOT NULL,
                es_admin INTEGER DEFAULT 0,
                fecha_registro TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Tabla de metas
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS metas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                curso TEXT NOT NULL,
                fecha_limite TEXT NOT NULL,
                costo_estimado REAL NOT NULL,
                fecha_creacion TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Tabla de metas por usuario
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuario_metas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                meta_id INTEGER NOT NULL,
                FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
                FOREIGN KEY (meta_id) REFERENCES metas(id),
                UNIQUE(usuario_id, meta_id)
            )
        """)
        
        # Tabla de movimientos (ahorros y salidas)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS movimientos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                meta_id INTEGER NOT NULL,
                tipo TEXT NOT NULL CHECK(tipo IN ('ahorro', 'salida')),
                monto REAL NOT NULL,
                descripcion TEXT,
                fecha TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
                FOREIGN KEY (meta_id) REFERENCES metas(id)
            )
        """)
        
        # Crear usuario administrador por defecto si no existe
        cursor.execute("SELECT COUNT(*) FROM usuarios WHERE es_admin = 1")
        if cursor.fetchone()[0] == 0:
            admin_password = self.hash_password("admin123")
            cursor.execute("""
                INSERT INTO usuarios (nombre_padre, nombre_estudiante, email, password, curso, promocion, es_admin)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, ("Administrador", "Admin", "admin@metafiance.com", admin_password, "Admin", "2024", 1))
        
        conn.commit()
        conn.close()
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hashea una contraseña usando SHA256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def registrar_usuario(self, nombre_padre: str, nombre_estudiante: str, 
                         email: str, password: str, curso: str, promocion: str) -> bool:
        """Registra un nuevo usuario"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            hashed_password = self.hash_password(password)
            cursor.execute("""
                INSERT INTO usuarios (nombre_padre, nombre_estudiante, email, password, curso, promocion)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (nombre_padre, nombre_estudiante, email, hashed_password, curso, promocion))
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            return False
    
    def autenticar_usuario(self, email: str, password: str) -> Optional[Dict]:
        """Autentica un usuario y retorna sus datos"""
        conn = self.get_connection()
        cursor = conn.cursor()
        hashed_password = self.hash_password(password)
        cursor.execute("""
            SELECT id, nombre_padre, nombre_estudiante, email, curso, promocion, es_admin
            FROM usuarios WHERE email = ? AND password = ?
        """, (email, hashed_password))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'id': row[0],
                'nombre_padre': row[1],
                'nombre_estudiante': row[2],
                'email': row[3],
                'curso': row[4],
                'promocion': row[5],
                'es_admin': bool(row[6])
            }
        return None
    
    def obtener_usuario(self, usuario_id: int) -> Optional[Dict]:
        """Obtiene los datos de un usuario por su ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, nombre_padre, nombre_estudiante, email, curso, promocion, es_admin
            FROM usuarios WHERE id = ?
        """, (usuario_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'id': row[0],
                'nombre_padre': row[1],
                'nombre_estudiante': row[2],
                'email': row[3],
                'curso': row[4],
                'promocion': row[5],
                'es_admin': bool(row[6])
            }
        return None
    
    def crear_meta(self, nombre: str, curso: str, fecha_limite: str, costo_estimado: float) -> int:
        """Crea una nueva meta y retorna su ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO metas (nombre, curso, fecha_limite, costo_estimado)
            VALUES (?, ?, ?, ?)
        """, (nombre, curso, fecha_limite, costo_estimado))
        meta_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return meta_id
    
    def obtener_metas(self) -> List[Dict]:
        """Obtiene todas las metas"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, nombre, curso, fecha_limite, costo_estimado, fecha_creacion
            FROM metas ORDER BY fecha_creacion DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        
        return [{
            'id': row[0],
            'nombre': row[1],
            'curso': row[2],
            'fecha_limite': row[3],
            'costo_estimado': row[4],
            'fecha_creacion': row[5]
        } for row in rows]
    
    def obtener_meta(self, meta_id: int) -> Optional[Dict]:
        """Obtiene una meta por su ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, nombre, curso, fecha_limite, costo_estimado, fecha_creacion
            FROM metas WHERE id = ?
        """, (meta_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'id': row[0],
                'nombre': row[1],
                'curso': row[2],
                'fecha_limite': row[3],
                'costo_estimado': row[4],
                'fecha_creacion': row[5]
            }
        return None
    
    def actualizar_meta(self, meta_id: int, nombre: str, curso: str, 
                       fecha_limite: str, costo_estimado: float) -> bool:
        """Actualiza una meta existente"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE metas 
                SET nombre = ?, curso = ?, fecha_limite = ?, costo_estimado = ?
                WHERE id = ?
            """, (nombre, curso, fecha_limite, costo_estimado, meta_id))
            conn.commit()
            conn.close()
            return True
        except:
            return False
    
    def eliminar_meta(self, meta_id: int) -> bool:
        """Elimina una meta"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM metas WHERE id = ?", (meta_id,))
            conn.commit()
            conn.close()
            return True
        except:
            return False
    
    def asignar_meta_usuario(self, usuario_id: int, meta_id: int) -> bool:
        """Asigna una meta a un usuario"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR IGNORE INTO usuario_metas (usuario_id, meta_id)
                VALUES (?, ?)
            """, (usuario_id, meta_id))
            conn.commit()
            conn.close()
            return True
        except:
            return False
    
    def obtener_metas_usuario(self, usuario_id: int) -> List[Dict]:
        """Obtiene las metas asignadas a un usuario"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT m.id, m.nombre, m.curso, m.fecha_limite, m.costo_estimado, m.fecha_creacion
            FROM metas m
            INNER JOIN usuario_metas um ON m.id = um.meta_id
            WHERE um.usuario_id = ?
            ORDER BY m.fecha_creacion DESC
        """, (usuario_id,))
        rows = cursor.fetchall()
        conn.close()
        
        return [{
            'id': row[0],
            'nombre': row[1],
            'curso': row[2],
            'fecha_limite': row[3],
            'costo_estimado': row[4],
            'fecha_creacion': row[5]
        } for row in rows]
    
    def registrar_movimiento(self, usuario_id: int, meta_id: int, 
                            tipo: str, monto: float, descripcion: str = "") -> bool:
        """Registra un movimiento (ahorro o salida)"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO movimientos (usuario_id, meta_id, tipo, monto, descripcion)
                VALUES (?, ?, ?, ?, ?)
            """, (usuario_id, meta_id, tipo, monto, descripcion))
            conn.commit()
            conn.close()
            return True
        except:
            return False
    
    def obtener_movimientos_meta(self, usuario_id: int, meta_id: int) -> List[Dict]:
        """Obtiene todos los movimientos de una meta para un usuario"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, tipo, monto, descripcion, fecha
            FROM movimientos
            WHERE usuario_id = ? AND meta_id = ?
            ORDER BY fecha DESC
        """, (usuario_id, meta_id))
        rows = cursor.fetchall()
        conn.close()
        
        return [{
            'id': row[0],
            'tipo': row[1],
            'monto': row[2],
            'descripcion': row[3],
            'fecha': row[4]
        } for row in rows]
    
    def calcular_balance_meta(self, usuario_id: int, meta_id: int) -> Dict:
        """Calcula el balance (ahorrado y salidas) de una meta"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Calcular ahorros
        cursor.execute("""
            SELECT COALESCE(SUM(monto), 0) FROM movimientos
            WHERE usuario_id = ? AND meta_id = ? AND tipo = 'ahorro'
        """, (usuario_id, meta_id))
        ahorrado = cursor.fetchone()[0] or 0
        
        # Calcular salidas
        cursor.execute("""
            SELECT COALESCE(SUM(monto), 0) FROM movimientos
            WHERE usuario_id = ? AND meta_id = ? AND tipo = 'salida'
        """, (usuario_id, meta_id))
        salidas = cursor.fetchone()[0] or 0
        
        # Obtener costo estimado
        cursor.execute("SELECT costo_estimado FROM metas WHERE id = ?", (meta_id,))
        row = cursor.fetchone()
        costo_estimado = row[0] if row else 0
        
        conn.close()
        
        balance = ahorrado - salidas
        faltante = max(0, costo_estimado - balance)
        
        return {
            'ahorrado': ahorrado,
            'salidas': salidas,
            'balance': balance,
            'costo_estimado': costo_estimado,
            'faltante': faltante
        }

