from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class Cliente:
    id: int
    nombre: str
    email: str
    ciudad: str
    edad: int

    def __str__(self) -> str:
        return (
            f"ID: {self.id} | Nombre: {self.nombre} | "
            f"Email: {self.email} | Ciudad: {self.ciudad} | Edad: {self.edad}"
        )


@dataclass
class ResultadoCarga:
    clientes_validos: List[Cliente] = field(default_factory=list)
    registros_invalidos: List[str] = field(default_factory=list)
    total_lineas_leidas: int = 0

    def agregar_valido(self, cliente: Cliente) -> None:
        self.clientes_validos.append(cliente)

    def agregar_error(self, num_linea: int, motivo: str) -> None:
        self.registros_invalidos.append(f"Línea {num_linea}: {motivo}")


class CargadorClientesCsv:
    EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    CIUDADES_VALIDAS: Dict[str, str] = {
        "ambato": "Ambato",
        "cuenca": "Cuenca",
        "guayaquil": "Guayaquil",
        "loja": "Loja",
        "manta": "Manta",
        "portoviejo": "Portoviejo",
        "quito": "Quito",
        "riobamba": "Riobamba",
    }

    def cargar_desde_archivo(self, ruta_archivo: str) -> ResultadoCarga:
        resultado = ResultadoCarga()
        path = Path(ruta_archivo.strip().strip('"').strip("'"))

        if not path.exists() or not path.is_file():
            resultado.agregar_error(0, f"Archivo no encontrado: {path}")
            return resultado

        with path.open(mode="r", encoding="utf-8", newline="") as archivo:
            lector = csv.reader(archivo, delimiter=",")
            encabezado = next(lector, None)
            if encabezado is None:
                resultado.agregar_error(1, "El archivo CSV está vacío.")
                return resultado

            for num_linea, fila in enumerate(lector, start=2):
                resultado.total_lineas_leidas += 1
                cliente, motivo = self._parsear_y_validar_fila(fila)
                if cliente is not None:
                    resultado.agregar_valido(cliente)
                else:
                    resultado.agregar_error(num_linea, motivo or "Registro inválido")

        return resultado

    def _parsear_y_validar_fila(self, fila: List[str]) -> tuple[Optional[Cliente], Optional[str]]:
        if len(fila) not in (5, 6):
            return None, f"Cantidad de columnas inválida ({len(fila)}): {fila}"

        id_raw = fila[0].strip()
        nombre_raw = fila[1].strip()
        email_raw = fila[2].strip()
        ciudad_raw = fila[3].strip()
        edad_raw = fila[4].strip()
        extra_raw = fila[5].strip() if len(fila) == 6 else ""

        if not id_raw.isdigit():
            return None, f"ID inválido ('{id_raw}')"
        cliente_id = int(id_raw)
        if cliente_id <= 0:
            return None, f"ID debe ser positivo ({cliente_id})"

        if not nombre_raw:
            return None, "Nombre vacío"

        if not self._es_email_valido(email_raw):
            return None, f"Email inválido ('{email_raw}')"

        ciudad_normalizada = self._normalizar_ciudad(ciudad_raw)
        if ciudad_normalizada is None:
            return None, f"Ciudad inválida o vacía ('{ciudad_raw}')"

        if not edad_raw.lstrip("-").isdigit():
            return None, f"Edad no numérica ('{edad_raw}')"
        edad = int(edad_raw)
        if edad < 0 or edad > 120:
            return None, f"Edad fuera de rango ({edad})"

        if extra_raw:
            return None, f"Columna 'extra' contiene dato inválido ('{extra_raw}')"

        return (
            Cliente(
                id=cliente_id,
                nombre=nombre_raw,
                email=email_raw,
                ciudad=ciudad_normalizada,
                edad=edad,
            ),
            None,
        )

    def _es_email_valido(self, email: str) -> bool:
        return bool(email and self.EMAIL_REGEX.match(email))

    def _normalizar_ciudad(self, ciudad: str) -> Optional[str]:
        if not ciudad:
            return None
        clave = ciudad.strip().lower()
        return self.CIUDADES_VALIDAS.get(clave, ciudad.strip().title())


class ServicioClientes:
    def __init__(self) -> None:
        self._clientes: List[Cliente] = []

    def reemplazar_clientes(self, nuevos_clientes: List[Cliente]) -> None:
        self._clientes = list(nuevos_clientes)

    def obtener_total_clientes(self) -> int:
        return len(self._clientes)

    def buscar_por_id(self, cliente_id: int) -> Optional[Cliente]:
        for cliente in self._clientes:
            if cliente.id == cliente_id:
                return cliente
        return None

    def listar_por_ciudad(self, ciudad: str) -> List[Cliente]:
        objetivo = ciudad.strip().lower()
        return [c for c in self._clientes if c.ciudad.strip().lower() == objetivo]

    def listar_ordenados_por_edad(self) -> List[Cliente]:
        return sorted(self._clientes, key=lambda c: (c.edad, c.id))


class InterfazConsola:
    def __init__(
        self,
        cargador: Optional[CargadorClientesCsv] = None,
        servicio: Optional[ServicioClientes] = None,
    ) -> None:
        self.cargador = cargador or CargadorClientesCsv()
        self.servicio = servicio or ServicioClientes()

    def iniciar(self) -> None:
        print("=== Sistema de Gestión de Clientes (CSV) ===")
        while True:
            self._mostrar_menu()
            opcion = input("Seleccione una opción: ").strip()

            if opcion == "1":
                self._cargar_archivo_csv()
            elif opcion == "2":
                self._buscar_cliente_por_id()
            elif opcion == "3":
                self._listar_clientes_por_ciudad()
            elif opcion == "4":
                self._listar_clientes_por_edad()
            elif opcion == "5":
                print("Saliendo del sistema...")
                break
            else:
                print("Opción no válida. Intente nuevamente.\n")

    def _mostrar_menu(self) -> None:
        print(f"\nClientes cargados en memoria: {self.servicio.obtener_total_clientes()}")
        print("1. Cargar archivo CSV")
        print("2. Buscar cliente por ID")
        print("3. Listar clientes por ciudad")
        print("4. Listar clientes ordenados por edad (menor a mayor)")
        print("5. Salir")

    def _cargar_archivo_csv(self) -> None:
        ruta = input("Ingrese la ruta del archivo CSV (ej. clientes.csv): ").strip()
        resultado = self.cargador.cargar_desde_archivo(ruta)
        self.servicio.reemplazar_clientes(resultado.clientes_validos)

        print(f"\nTotal de filas de datos leídas: {resultado.total_lineas_leidas}")
        print(f"Registros válidos cargados: {len(resultado.clientes_validos)}")
        print(f"Registros inválidos ignorados: {len(resultado.registros_invalidos)}")

        if resultado.registros_invalidos:
            ver_errores = input("¿Desea ver el reporte de registros inválidos? (s/n): ").strip().lower()
            if ver_errores == "s":
                for err in resultado.registros_invalidos:
                    print(f"  - {err}")

    def _buscar_cliente_por_id(self) -> None:
        id_texto = input("Ingrese el ID del cliente: ").strip()
        if not id_texto.isdigit():
            print("El ID debe ser un número entero positivo.")
            return
        cliente = self.servicio.buscar_por_id(int(id_texto))
        if cliente:
            print(f"\nCliente encontrado:\n  {cliente}")
        else:
            print(f"No se encontró ningún cliente con ID {id_texto}.")

    def _listar_clientes_por_ciudad(self) -> None:
        ciudad = input("Ingrese el nombre de la ciudad: ").strip()
        if not ciudad:
            print("Debe ingresar una ciudad.")
            return
        encontrados = self.servicio.listar_por_ciudad(ciudad)
        if not encontrados:
            print(f"No hay clientes registrados en la ciudad '{ciudad}'.")
            return
        print(f"\nClientes en '{ciudad}' ({len(encontrados)}):")
        for c in encontrados:
            print(f"  {c}")

    def _listar_clientes_por_edad(self) -> None:
        ordenados = self.servicio.listar_ordenados_por_edad()
        if not ordenados:
            print("No hay clientes cargados en memoria.")
            return
        print(f"\nClientes ordenados por edad ascendente ({len(ordenados)}):")
        for c in ordenados:
            print(f"  {c}")


if __name__ == "__main__":
    app = InterfazConsola()
    app.iniciar()