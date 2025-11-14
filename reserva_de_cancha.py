import sqlite3
from datetime import datetime, timedelta
from typing import List, Tuple, Optional

class GestionReservasCanchas:
    def __init__(self, db_name: str = "reservas_canchas.db"):
        """Inicializa la conexión a la base de datos"""
        self.db_name = db_name
        self.conn = None
        self.cursor = None
        self.conectar()
        self.crear_tablas()
    
    def conectar(self):
        """Establece conexión con la base de datos"""
        try:
            self.conn = sqlite3.connect(self.db_name)
            self.cursor = self.conn.cursor()
            print(f"✓ Conexión exitosa a {self.db_name}")
        except sqlite3.Error as e:
            print(f"✗ Error al conectar: {e}")
    
    def crear_tablas(self):
        """Crea las tablas necesarias si no existen"""
        try:
            # Tabla de canchas
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS canchas (
                    id_cancha INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL,
                    tipo TEXT NOT NULL,
                    precio_hora REAL NOT NULL,
                    techada BOOLEAN DEFAULT 0,
                    activa BOOLEAN DEFAULT 1
                )
            ''')
            
            # Tabla de clientes
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS clientes (
                    id_cliente INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL,
                    apellido TEXT NOT NULL,
                    telefono TEXT NOT NULL,
                    email TEXT,
                    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Tabla de reservas
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS reservas (
                    id_reserva INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_cancha INTEGER NOT NULL,
                    id_cliente INTEGER NOT NULL,
                    fecha DATE NOT NULL,
                    hora_inicio TIME NOT NULL,
                    hora_fin TIME NOT NULL,
                    precio_total REAL NOT NULL,
                    estado TEXT DEFAULT 'Confirmada',
                    observaciones TEXT,
                    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (id_cancha) REFERENCES canchas(id_cancha),
                    FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente)
                )
            ''')
            
            self.conn.commit()
            print("✓ Tablas creadas/verificadas correctamente")
        except sqlite3.Error as e:
            print(f"✗ Error al crear tablas: {e}")
    
    # ============ GESTIÓN DE CANCHAS ============
    
    def agregar_cancha(self, nombre: str, tipo: str, precio_hora: float, techada: bool = False) -> int:
        """Agrega una nueva cancha"""
        try:
            self.cursor.execute('''
                INSERT INTO canchas (nombre, tipo, precio_hora, techada)
                VALUES (?, ?, ?, ?)
            ''', (nombre, tipo, precio_hora, techada))
            self.conn.commit()
            print(f"✓ Cancha '{nombre}' agregada exitosamente")
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"✗ Error al agregar cancha: {e}")
            return -1
    
    def listar_canchas(self, solo_activas: bool = True) -> List[Tuple]:
        """Lista todas las canchas"""
        try:
            if solo_activas:
                self.cursor.execute('SELECT * FROM canchas WHERE activa = 1')
            else:
                self.cursor.execute('SELECT * FROM canchas')
            return self.cursor.fetchall()
        except sqlite3.Error as e:
            print(f"✗ Error al listar canchas: {e}")
            return []
    
    # ============ GESTIÓN DE CLIENTES ============
    
    def agregar_cliente(self, nombre: str, apellido: str, telefono: str, email: str = None) -> int:
        """Agrega un nuevo cliente"""
        try:
            self.cursor.execute('''
                INSERT INTO clientes (nombre, apellido, telefono, email)
                VALUES (?, ?, ?, ?)
            ''', (nombre, apellido, telefono, email))
            self.conn.commit()
            print(f"✓ Cliente '{nombre} {apellido}' agregado exitosamente")
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"✗ Error al agregar cliente: {e}")
            return -1
    
    def buscar_cliente(self, telefono: str) -> Optional[Tuple]:
        """Busca un cliente por teléfono"""
        try:
            self.cursor.execute('SELECT * FROM clientes WHERE telefono = ?', (telefono,))
            return self.cursor.fetchone()
        except sqlite3.Error as e:
            print(f"✗ Error al buscar cliente: {e}")
            return None
    
    # ============ GESTIÓN DE RESERVAS ============
    
    def verificar_disponibilidad(self, id_cancha: int, fecha: str, hora_inicio: str, hora_fin: str) -> bool:
        """Verifica si una cancha está disponible en el horario solicitado"""
        try:
            self.cursor.execute('''
                SELECT COUNT(*) FROM reservas 
                WHERE id_cancha = ? 
                AND fecha = ? 
                AND estado != 'Cancelada'
                AND (
                    (hora_inicio < ? AND hora_fin > ?) OR
                    (hora_inicio < ? AND hora_fin > ?) OR
                    (hora_inicio >= ? AND hora_fin <= ?)
                )
            ''', (id_cancha, fecha, hora_fin, hora_inicio, hora_fin, hora_fin, hora_inicio, hora_fin))
            count = self.cursor.fetchone()[0]
            return count == 0
        except sqlite3.Error as e:
            print(f"✗ Error al verificar disponibilidad: {e}")
            return False
    
    def crear_reserva(self, id_cancha: int, id_cliente: int, fecha: str, 
                      hora_inicio: str, hora_fin: str, observaciones: str = None) -> int:
        """Crea una nueva reserva"""
        try:
            # Verificar disponibilidad
            if not self.verificar_disponibilidad(id_cancha, fecha, hora_inicio, hora_fin):
                print("✗ La cancha no está disponible en ese horario")
                return -1
            
            # Calcular precio total
            self.cursor.execute('SELECT precio_hora FROM canchas WHERE id_cancha = ?', (id_cancha,))
            precio_hora = self.cursor.fetchone()[0]
            
            # Calcular horas
            inicio = datetime.strptime(hora_inicio, '%H:%M')
            fin = datetime.strptime(hora_fin, '%H:%M')
            horas = (fin - inicio).seconds / 3600
            precio_total = precio_hora * horas
            
            # Insertar reserva
            self.cursor.execute('''
                INSERT INTO reservas (id_cancha, id_cliente, fecha, hora_inicio, hora_fin, precio_total, observaciones)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (id_cancha, id_cliente, fecha, hora_inicio, hora_fin, precio_total, observaciones))
            
            self.conn.commit()
            print(f"✓ Reserva creada exitosamente. Total: ${precio_total:.2f}")
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"✗ Error al crear reserva: {e}")
            return -1
    
    def listar_reservas_fecha(self, fecha: str) -> List[Tuple]:
        """Lista todas las reservas de una fecha específica"""
        try:
            self.cursor.execute('''
                SELECT r.id_reserva, c.nombre as cancha, cl.nombre, cl.apellido, 
                       r.hora_inicio, r.hora_fin, r.precio_total, r.estado
                FROM reservas r
                JOIN canchas c ON r.id_cancha = c.id_cancha
                JOIN clientes cl ON r.id_cliente = cl.id_cliente
                WHERE r.fecha = ?
                ORDER BY r.hora_inicio
            ''', (fecha,))
            return self.cursor.fetchall()
        except sqlite3.Error as e:
            print(f"✗ Error al listar reservas: {e}")
            return []
    
    def cancelar_reserva(self, id_reserva: int) -> bool:
        """Cancela una reserva"""
        try:
            self.cursor.execute('''
                UPDATE reservas SET estado = 'Cancelada' WHERE id_reserva = ?
            ''', (id_reserva,))
            self.conn.commit()
            print(f"✓ Reserva #{id_reserva} cancelada exitosamente")
            return True
        except sqlite3.Error as e:
            print(f"✗ Error al cancelar reserva: {e}")
            return False
    
    def obtener_horarios_disponibles(self, id_cancha: int, fecha: str) -> List[str]:
        """Obtiene los horarios disponibles de una cancha en una fecha"""
        try:
            self.cursor.execute('''
                SELECT hora_inicio, hora_fin FROM reservas 
                WHERE id_cancha = ? AND fecha = ? AND estado != 'Cancelada'
                ORDER BY hora_inicio
            ''', (id_cancha, fecha))
            
            reservas = self.cursor.fetchall()
            horarios_ocupados = [(r[0], r[1]) for r in reservas]
            
            # Generar horarios disponibles (ejemplo: de 8:00 a 23:00)
            disponibles = []
            hora_actual = datetime.strptime("08:00", "%H:%M")
            hora_fin_dia = datetime.strptime("23:00", "%H:%M")
            
            while hora_actual < hora_fin_dia:
                hora_str = hora_actual.strftime("%H:%M")
                hora_siguiente = (hora_actual + timedelta(hours=1)).strftime("%H:%M")
                
                ocupado = False
                for inicio, fin in horarios_ocupados:
                    if hora_str >= inicio and hora_str < fin:
                        ocupado = True
                        break
                
                if not ocupado:
                    disponibles.append(f"{hora_str} - {hora_siguiente}")
                
                hora_actual += timedelta(hours=1)
            
            return disponibles
        except sqlite3.Error as e:
            print(f"✗ Error al obtener horarios: {e}")
            return []
    
    def cerrar_conexion(self):
        """Cierra la conexión a la base de datos"""
        if self.conn:
            self.conn.close()
            print("✓ Conexión cerrada")


# ============ EJEMPLO DE USO ============
if __name__ == "__main__":
    # Crear instancia del sistema
    sistema = GestionReservasCanchas()
    
    print("\n=== AGREGANDO CANCHAS ===")
    sistema.agregar_cancha("Cancha 5", "Fútbol 5", 8000, techada=True)
    sistema.agregar_cancha("Cancha 7", "Fútbol 7", 12000, techada=False)
    sistema.agregar_cancha("Cancha 11", "Fútbol 11", 20000, techada=False)
    
    print("\n=== LISTANDO CANCHAS ===")
    canchas = sistema.listar_canchas()
    for cancha in canchas:
        print(f"ID: {cancha[0]} | {cancha[1]} - {cancha[2]} | ${cancha[3]}/hora | Techada: {'Sí' if cancha[4] else 'No'}")
    
    print("\n=== AGREGANDO CLIENTES ===")
    id_cliente1 = sistema.agregar_cliente("Juan", "Pérez", "3815123456", "juan@email.com")
    id_cliente2 = sistema.agregar_cliente("María", "González", "3815654321", "maria@email.com")
    
    print("\n=== CREANDO RESERVAS ===")
    fecha_hoy = datetime.now().strftime("%Y-%m-%d")
    sistema.crear_reserva(1, id_cliente1, fecha_hoy, "18:00", "19:00", "Cumpleaños")
    sistema.crear_reserva(1, id_cliente2, fecha_hoy, "20:00", "21:00")
    sistema.crear_reserva(2, id_cliente1, fecha_hoy, "19:00", "21:00")
    
    print("\n=== RESERVAS DEL DÍA ===")
    reservas = sistema.listar_reservas_fecha(fecha_hoy)
    for reserva in reservas:
        print(f"#{reserva[0]} | {reserva[1]} | {reserva[2]} {reserva[3]} | {reserva[4]}-{reserva[5]} | ${reserva[6]:.2f} | {reserva[7]}")
    
    print("\n=== HORARIOS DISPONIBLES CANCHA 1 ===")
    disponibles = sistema.obtener_horarios_disponibles(1, fecha_hoy)
    print(f"Horarios disponibles: {len(disponibles)}")
    for horario in disponibles[:5]:  # Mostrar solo los primeros 5
        print(f"  - {horario}")
    
    # Cerrar conexión
    sistema.cerrar_conexion()