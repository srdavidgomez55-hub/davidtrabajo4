import re
import logging
import os
import traceback
from abc import ABC, abstractmethod
from datetime import datetime

# ==================================================
# 1. LOGGING CONFIGURATION
# ==================================================
os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/sistema.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("SistemaGestion")

# ==================================================
# 2. CUSTOM EXCEPTIONS
# ==================================================
class SistemaGestionError(Exception):
    """Excepción base del sistema."""
    pass

class ClienteInvalidoError(SistemaGestionError):
    """Error relacionado con datos inválidos del cliente."""
    pass

class ServicioNoDisponibleError(SistemaGestionError):
    """Error cuando un servicio no está disponible."""
    pass

class ReservaInvalidaError(SistemaGestionError):
    """Error cuando una reserva no cumple las reglas de negocio."""
    pass

class DatosFaltantesError(SistemaGestionError):
    """Error cuando faltan parámetros obligatorios."""
    pass

# ==================================================
# 3. ABSTRACT CLASS PERSONA
# ==================================================
class Persona(ABC):
    def __init__(self, nombre, identificacion):
        self._nombre = nombre
        self._identificacion = identificacion

    @abstractmethod
    def obtener_info(self):
        pass

    def get_nombre(self):
        return self._nombre

    def set_nombre(self, nombre):
        if not nombre or len(nombre.strip()) < 3:
            raise ValueError("El nombre debe tener al menos 3 caracteres")
        self._nombre = nombre

    def get_identificacion(self):
        return self._identificacion

# ==================================================
# 4. CLIENTE CLASS WITH ENCAPSULATION
# ==================================================
class Cliente(Persona):
    def __init__(self, nombre, identificacion, email, telefono):
        super().__init__(nombre, identificacion)
        self.__email = None
        self.__telefono = None
        self.set_email(email)
        self.set_telefono(telefono)
        logger.info(f"Cliente creado: {nombre} - {identificacion}")

    def set_email(self, email):
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            raise ClienteInvalidoError(f"Email inválido: {email}")
        self.__email = email

    def set_telefono(self, telefono):
        if not telefono.isdigit() or len(telefono) < 7:
            raise ClienteInvalidoError(f"Teléfono inválido: {telefono}")
        self.__telefono = telefono

    def get_email(self):
        return self.__email

    def get_telefono(self):
        return self.__telefono

    def obtener_info(self):
        return f"Cliente: {self._nombre}, ID: {self._identificacion}, Email: {self.__email}, Tel: {self.__telefono}"

# ==================================================
# 5. ABSTRACT CLASS SERVICIO
# ==================================================
class Servicio(ABC):
    def __init__(self, codigo, nombre, precio_base):
        self.codigo = codigo
        self.nombre = nombre
        self.precio_base = precio_base

    @abstractmethod
    def calcular_costo(self, duracion, **kwargs):
        pass

    @abstractmethod
    def describir(self):
        pass

    def validar_parametros(self, duracion, **kwargs):
        if duracion <= 0:
            raise ValueError("La duración debe ser mayor a cero")
        return True

# ==================================================
# 6. CONCRETE SERVICES (HERENCIA Y POLIMORFISMO)
# ==================================================
class ReservaSala(Servicio):
    def calcular_costo(self, duracion, **kwargs):
        self.validar_parametros(duracion)
        costo = self.precio_base * duracion
        # Sobrecarga de método: con impuesto opcional
        if kwargs.get("con_impuesto", False):
            costo *= 1.19
        return round(costo, 2)

    def describir(self):
        return f"Reserva de sala - {self.nombre} (Código: {self.codigo})"

class AlquilerEquipo(Servicio):
    def calcular_costo(self, duracion, **kwargs):
        self.validar_parametros(duracion)
        costo = self.precio_base * duracion
        if kwargs.get("descuento", 0) > 0:
            costo *= (1 - kwargs["descuento"] / 100)
        return round(costo, 2)

    def describir(self):
        return f"Alquiler de equipo - {self.nombre} (Código: {self.codigo})"

class Asesoria(Servicio):
    def calcular_costo(self, duracion, **kwargs):
        self.validar_parametros(duracion)
        extra = 50 if kwargs.get("premium", False) else 0
        return round(self.precio_base * duracion + extra, 2)

    def describir(self):
        return f"Asesoría especializada - {self.nombre} (Código: {self.codigo})"

# ==================================================
# 7. RESERVA CLASS WITH EXCEPTION HANDLING
# ==================================================
class Reserva:
    def __init__(self, cliente, servicio, duracion, fecha=None):
        self.cliente = cliente
        self.servicio = servicio
        self.duracion = duracion
        self.fecha = fecha or datetime.now()
        self.estado = "PENDIENTE"
        self.confirmar()

    def confirmar(self):
        try:
            if self.duracion <= 0:
                raise ReservaInvalidaError("La duración debe ser positiva")
            if not self.cliente or not self.servicio:
                raise ReservaInvalidaError("Cliente o servicio inválido")
            self.estado = "CONFIRMADA"
            logger.info(f"Reserva confirmada: {self}")
        except ReservaInvalidaError as e:
            logger.error(f"Error al confirmar reserva: {e}")
            raise
        except Exception as e:
            logger.exception("Error inesperado en confirmación de reserva")
            raise ReservaInvalidaError(f"Error inesperado: {e}")

    def cancelar(self):
        if self.estado == "CANCELADA":
            raise ReservaInvalidaError("La reserva ya está cancelada")
        self.estado = "CANCELADA"
        logger.info(f"Reserva cancelada: {self}")

    def procesar(self):
        try:
            if self.estado != "CONFIRMADA":
                raise ReservaInvalidaError("Solo se pueden procesar reservas confirmadas")
            costo = self.servicio.calcular_costo(self.duracion)
            self.estado = "PROCESADA"
            logger.info(f"Reserva procesada con costo: {costo}")
            return costo
        except Exception as e:
            logger.error(f"Fallo en procesamiento: {e}")
            raise

    def __str__(self):
        return f"Reserva [{self.estado}] - Cliente: {self.cliente.get_nombre()} - Servicio: {self.servicio.nombre} - Duración: {self.duracion}h"

# ==================================================
# 8. MAIN SIMULATION (10+ OPERACIONES VÁLIDAS E INVÁLIDAS)
# ==================================================
def ejecutar_simulacion():
    print("=== SISTEMA INTEGRAL DE GESTIÓN - SOFTWARE FJ ===\n")
    logger.info("INICIO DE SIMULACIÓN DEL SISTEMA")

    # Creación de clientes válidos
    try:
        cliente1 = Cliente("Ana Lopez", "12345", "ana@mail.com", "3001234567")
        cliente2 = Cliente("Juan Perez", "67890", "juan@mail.com", "3109876543")
        logger.info("Clientes válidos creados correctamente")
    except ClienteInvalidoError as e:
        logger.error(f"Error creando cliente válido: {e}")

    # Intento de creación de cliente inválido (debe fallar controladamente)
    try:
        cliente_invalido = Cliente("", "999", "correo", "123")
    except ClienteInvalidoError as e:
        logger.error(f"Cliente inválido (controlado): {e}")

    # Creación de servicios
    sala = ReservaSala("S001", "Sala VIP", 100)
    equipo = AlquilerEquipo("E002", "Laptop Gamer", 50)
    asesoria = Asesoria("A003", "Asesoría Cloud", 80)

    # Lista de operaciones (válidas e inválidas) - más de 10
    operaciones = [
        ("Válida: Reserva sala sin impuesto", lambda: Reserva(cliente1, sala, 3)),
        ("Válida: Cálculo sala con impuesto", lambda: sala.calcular_costo(2, con_impuesto=True)),
        ("Válida: Alquiler equipo con descuento", lambda: equipo.calcular_costo(5, descuento=10)),
        ("Válida: Asesoría premium", lambda: asesoria.calcular_costo(2, premium=True)),
        ("Válida: Cancelar reserva", lambda: (lambda r: (r.cancelar(), "Cancelación exitosa"))(Reserva(cliente2, equipo, 1))),
        ("Inválida: Cliente nulo en reserva", lambda: Reserva(None, sala, 2)),
        ("Inválida: Duración negativa", lambda: Reserva(cliente1, sala, -1)),
        ("Inválida: Servicio no disponible simulado", lambda: (_ for _ in ()).throw(ServicioNoDisponibleError("Servicio simulado no disponible"))),
        ("Inválida: Cancelar reserva ya cancelada", lambda: (lambda r: (r.cancelar(), r.cancelar()))(Reserva(cliente2, asesoria, 1))),
        ("Inválida: Duración cero en cálculo", lambda: sala.calcular_costo(0)),
        ("Inválida: Cliente con email mal formado", lambda: Cliente("X", "1", "emailinvalido", "123456789")),
        ("Inválida: Teléfono con letras", lambda: Cliente("Pedro", "2", "pedro@mail.com", "abc123")),
        ("Inválida: Reserva sin servicio", lambda: Reserva(cliente1, None, 2)),
        ("Válida: Procesar reserva correcta", lambda: (lambda r: (r.procesar(), r))(Reserva(cliente1, asesoria, 1))),
    ]

    for idx, (desc, accion) in enumerate(operaciones, 1):
        print(f"\n--- Operación {idx}: {desc} ---")
        try:
            resultado = accion()
            if isinstance(resultado, Reserva):
                print(f"✅ Éxito: {resultado}")
                # Solo procesar si está confirmada
                if resultado.estado == "CONFIRMADA":
                    costo = resultado.procesar()
                    print(f"   Costo procesado: ${costo}")
            elif isinstance(resultado, (int, float)):
                print(f"💰 Costo calculado: ${resultado}")
            else:
                print(f"✅ Completado: {resultado}")
        except ServicioNoDisponibleError as e:
            print(f"⚠️ Servicio no disponible: {e}")
            logger.warning(f"Operación {idx} fallida (ServicioNoDisponible): {e}")
        except (ClienteInvalidoError, ReservaInvalidaError, DatosFaltantesError, ValueError) as e:
            print(f"❌ Error controlado: {type(e).__name__} - {e}")
            logger.error(f"Error en operación {idx}: {e}")
        except Exception as e:
            print(f"💥 Error inesperado: {e}")
            logger.critical(f"CRITICAL en operación {idx}: {traceback.format_exc()}")
        finally:
            print(f"   (Sistema estable, continuando...)")

    print("\n=== FIN DE SIMULACIÓN ===")
    print("Revisa el archivo logs/sistema.log para ver todos los eventos y errores.")
    logger.info("SIMULACIÓN FINALIZADA")

if __name__ == "__main__":
    ejecutar_simulacion()