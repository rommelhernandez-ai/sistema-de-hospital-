import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
import heapq
from collections import defaultdict
import json


class Paciente:
    def __init__(self, id, nombre, prioridad, departamento, edad=None, sintomas="", es_cita=False, fecha_cita=None):
        self.id = id
        self.nombre = nombre
        self.edad = edad
        self.prioridad = prioridad 
        self.departamento = departamento
        self.sintomas = sintomas
        self.hora_entrada = datetime.now()
        self.es_cita = es_cita
        self.fecha_cita = fecha_cita
        self.notificado = False
        self.hora_atencion = None
        self.tiempo_espera = None
    
    def __lt__(self, other):
        # Primero por prioridad, luego por hora de entrada
        if self.prioridad != other.prioridad:
            return self.prioridad < other.prioridad
        return self.hora_entrada < other.hora_entrada
    
    def to_dict(self):
        return {
            'id': self.id,
            'nombre': self.nombre,
            'edad': self.edad,
            'prioridad': self.prioridad,
            'departamento': self.departamento,
            'sintomas': self.sintomas,
            'hora_entrada': self.hora_entrada.isoformat(),
            'es_cita': self.es_cita,
            'fecha_cita': self.fecha_cita.isoformat() if self.fecha_cita else None,
            'tiempo_espera': self.tiempo_espera
        }

# ============= SISTEMA DE COLAS MEJORADO =============
class SistemaAtencion:
    def __init__(self):
        # Cola por departamento
        self.colas_departamento = defaultdict(list)
        self.pacientes_atendidos = []
        self.citas_reservadas = []
        self.contador_id = 1
        self.historial_completo = []
        
    def agregar_paciente(self, nombre, prioridad, departamento, edad=None, sintomas="", es_cita=False, fecha_cita=None):
        paciente = Paciente(self.contador_id, nombre, prioridad, departamento, edad, sintomas, es_cita, fecha_cita)
        
        if es_cita and fecha_cita:
            self.citas_reservadas.append(paciente)
        else:
            heapq.heappush(self.colas_departamento[departamento], paciente)
        
        self.contador_id += 1
        return paciente
    
    def atender_siguiente(self, departamento=None):
        """Atiende el siguiente paciente del departamento especificado o el de mayor prioridad general"""
        if departamento and self.colas_departamento[departamento]:
            paciente = heapq.heappop(self.colas_departamento[departamento])
        else:
            # Buscar el paciente de mayor prioridad en todos los departamentos
            paciente = None
            dep_elegido = None
            for dep, cola in self.colas_departamento.items():
                if cola and (paciente is None or cola[0] < paciente):
                    paciente = cola[0]
                    dep_elegido = dep
            
            if paciente:
                heapq.heappop(self.colas_departamento[dep_elegido])
        
        if paciente:
            paciente.hora_atencion = datetime.now()
            tiempo_espera = (paciente.hora_atencion - paciente.hora_entrada).seconds / 60
            paciente.tiempo_espera = tiempo_espera
            self.pacientes_atendidos.append(paciente)
            self.historial_completo.append(paciente.to_dict())
            return paciente, tiempo_espera
        
        return None, 0
    
    def ver_siguiente(self, departamento=None):
        """Ver el siguiente paciente a atender"""
        if departamento:
            return self.colas_departamento[departamento][0] if self.colas_departamento[departamento] else None
        
        # Ver el de mayor prioridad global
        siguiente = None
        for cola in self.colas_departamento.values():
            if cola and (siguiente is None or cola[0] < siguiente):
                siguiente = cola[0]
        return siguiente
    
    def cantidad_en_espera(self, departamento=None):
        if departamento:
            return len(self.colas_departamento[departamento])
        return sum(len(cola) for cola in self.colas_departamento.values())
    
    def tiempo_promedio(self, departamento=None):
        if not self.pacientes_atendidos:
            return 0
        
        pacientes_filtrados = self.pacientes_atendidos
        if departamento:
            pacientes_filtrados = [p for p in self.pacientes_atendidos if p.departamento == departamento]
        
        if not pacientes_filtrados:
            return 0
        
        total = sum(p.tiempo_espera for p in pacientes_filtrados)
        return total / len(pacientes_filtrados)
    
    def obtener_estadisticas(self):
        """Genera estadísticas detalladas del sistema"""
        stats = {
            'total_atendidos': len(self.pacientes_atendidos),
            'total_espera': self.cantidad_en_espera(),
            'tiempo_promedio': self.tiempo_promedio(),
            'por_departamento': {},
            'por_prioridad': defaultdict(int)
        }
        
        # Estadísticas por departamento
        for dep in set(p.departamento for p in self.pacientes_atendidos):
            pacientes_dep = [p for p in self.pacientes_atendidos if p.departamento == dep]
            stats['por_departamento'][dep] = {
                'atendidos': len(pacientes_dep),
                'tiempo_promedio': sum(p.tiempo_espera for p in pacientes_dep) / len(pacientes_dep) if pacientes_dep else 0,
                'en_espera': len(self.colas_departamento[dep])
            }
        
        # Estadísticas por prioridad
        prioridades_nombre = {1: 'Crítica', 2: 'Alta', 3: 'Media', 4: 'Normal'}
        for p in self.pacientes_atendidos:
            stats['por_prioridad'][prioridades_nombre[p.prioridad]] += 1
        
        return stats
    
    def verificar_citas(self):
        """Verifica y agrega citas que corresponden al día actual"""
        hoy = datetime.now().date()
        citas_hoy = []
        
        for cita in self.citas_reservadas[:]:
            if cita.fecha_cita and cita.fecha_cita.date() == hoy:
                heapq.heappush(self.colas_departamento[cita.departamento], cita)
                self.citas_reservadas.remove(cita)
                citas_hoy.append(cita)
        
        return citas_hoy
    
    def exportar_historial(self, filename='historial_medico.json'):
        """Exporta el historial completo a un archivo JSON"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.historial_completo, f, indent=4, ensure_ascii=False)
            return True
        except:
            return False

# ============= INTERFAZ MEJORADA =============
class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistema de Gestión de Atención Médica")
        self.root.geometry("1000x700")
        self.root.configure(bg='#f0f0f0')
        self.sistema = SistemaAtencion()
        
        # Variables
        self.departamento_actual = tk.StringVar(value="Todos")
        self.notificaciones_activas = []
        
        self.crear_interfaz()
        self.actualizar()
        self.verificar_notificaciones()
    
    def crear_interfaz(self):
        # ========== BARRA SUPERIOR ==========
        frame_titulo = tk.Frame(self.root, bg="#1976D2", height=60)
        frame_titulo.pack(fill=tk.X)
        frame_titulo.pack_propagate(False)
        
        titulo = tk.Label(frame_titulo, text=" SISTEMA DE GESTIÓN DE ATENCIÓN MÉDICA DE MERO IMSS", 
                         font=("Arial", 18, "bold"), bg="#1976D2", fg="white")
        titulo.pack(pady=15)
        
        # ========== FRAME PRINCIPAL CON PESTAÑAS ==========
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # PESTAÑA 1: REGISTRO Y ATENCIÓN
        self.tab_atencion = tk.Frame(self.notebook, bg='#f0f0f0')
        self.notebook.add(self.tab_atencion, text=" Registro y Atención")
        self.crear_tab_atencion()
        
        # PESTAÑA 2: ESTADÍSTICAS
        self.tab_estadisticas = tk.Frame(self.notebook, bg='#f0f0f0')
        self.notebook.add(self.tab_estadisticas, text=" Estadísticas")
        self.crear_tab_estadisticas()
        
        # PESTAÑA 3: CITAS RESERVADAS
        self.tab_citas = tk.Frame(self.notebook, bg='#f0f0f0')
        self.notebook.add(self.tab_citas, text=" Citas Reservadas")
        self.crear_tab_citas()
        
        # PESTAÑA 4: NOTIFICACIONES
        self.tab_notificaciones = tk.Frame(self.notebook, bg='#f0f0f0')
        self.notebook.add(self.tab_notificaciones, text=" Notificaciones")
        self.crear_tab_notificaciones()
    
    def crear_tab_atencion(self):
        # ========== FRAME REGISTRO ==========
        frame_registro = tk.LabelFrame(self.tab_atencion, text=" Registrar Nuevo Paciente", 
                                       font=("Arial", 11, "bold"), bg='#f0f0f0', padx=15, pady=15)
        frame_registro.pack(padx=10, pady=10, fill=tk.X)
        
        # Fila 1
        tk.Label(frame_registro, text="Nombre:", bg='#f0f0f0', font=("Arial", 10)).grid(row=0, column=0, sticky=tk.W, pady=5)
        self.entry_nombre = tk.Entry(frame_registro, width=25, font=("Arial", 10))
        self.entry_nombre.grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(frame_registro, text="Edad:", bg='#f0f0f0', font=("Arial", 10)).grid(row=0, column=2, sticky=tk.W, padx=(15,0), pady=5)
        self.entry_edad = tk.Entry(frame_registro, width=10, font=("Arial", 10))
        self.entry_edad.grid(row=0, column=3, padx=5, pady=5)
        
        tk.Label(frame_registro, text="Departamento:", bg='#f0f0f0', font=("Arial", 10)).grid(row=0, column=4, sticky=tk.W, padx=(15,0), pady=5)
        self.departamento_var = tk.StringVar(value="General")
        combo_dep = ttk.Combobox(frame_registro, textvariable=self.departamento_var, 
                                values=["Emergencias", "General", "Pediatría", "Cardiología", "Traumatología"], 
                                state="readonly", width=15, font=("Arial", 10))
        combo_dep.grid(row=0, column=5, padx=5, pady=5)
        
        # Fila 2
        tk.Label(frame_registro, text="Prioridad:", bg='#f0f0f0', font=("Arial", 10)).grid(row=1, column=0, sticky=tk.W, pady=5)
        self.prioridad_var = tk.StringVar(value="Normal")
        combo_pri = ttk.Combobox(frame_registro, textvariable=self.prioridad_var, 
                                values=["Crítica", "Alta", "Media", "Normal"], 
                                state="readonly", width=15, font=("Arial", 10))
        combo_pri.grid(row=1, column=1, padx=5, pady=5)
        
        tk.Label(frame_registro, text="Síntomas:", bg='#f0f0f0', font=("Arial", 10)).grid(row=1, column=2, sticky=tk.W, padx=(15,0), pady=5)
        self.entry_sintomas = tk.Entry(frame_registro, width=40, font=("Arial", 10))
        self.entry_sintomas.grid(row=1, column=3, columnspan=3, padx=5, pady=5, sticky=tk.W+tk.E)
        
        # Fila 3: Citas
        self.es_cita_var = tk.BooleanVar(value=False)
        check_cita = tk.Checkbutton(frame_registro, text="Es cita reservada", variable=self.es_cita_var, 
                                    bg='#f0f0f0', font=("Arial", 10), command=self.toggle_fecha_cita)
        check_cita.grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=5)
        
        tk.Label(frame_registro, text="Fecha cita:", bg='#f0f0f0', font=("Arial", 10)).grid(row=2, column=2, sticky=tk.W, padx=(15,0), pady=5)
        self.entry_fecha_cita = tk.Entry(frame_registro, width=20, font=("Arial", 10), state='disabled')
        self.entry_fecha_cita.grid(row=2, column=3, padx=5, pady=5, sticky=tk.W)
        tk.Label(frame_registro, text="(YYYY-MM-DD HH:MM)", bg='#f0f0f0', font=("Arial", 8), fg='gray').grid(row=2, column=4, sticky=tk.W, pady=5)
        
        # Botón registrar
        btn_registrar = tk.Button(frame_registro, text="✅ REGISTRAR PACIENTE", 
                                 command=self.registrar, bg="#4CAF50", fg="white",
                                 font=("Arial", 11, "bold"), padx=20, pady=8, cursor="hand2")
        btn_registrar.grid(row=3, column=0, columnspan=6, pady=15)
        
        # ========== FRAME INFORMACIÓN Y CONTROL ==========
        frame_control = tk.Frame(self.tab_atencion, bg='#f0f0f0')
        frame_control.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Panel izquierdo: Información
        frame_info = tk.LabelFrame(frame_control, text=" Información en Tiempo Real", 
                                  font=("Arial", 11, "bold"), bg='#f0f0f0', padx=15, pady=10)
        frame_info.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0,5))
        
        # Filtro por departamento
        frame_filtro = tk.Frame(frame_info, bg='#f0f0f0')
        frame_filtro.pack(fill=tk.X, pady=(0,10))
        
        tk.Label(frame_filtro, text="Departamento:", bg='#f0f0f0', font=("Arial", 10, "bold")).pack(side=tk.LEFT)
        combo_filtro = ttk.Combobox(frame_filtro, textvariable=self.departamento_actual, 
                                   values=["Todos", "Emergencias", "General", "Pediatría", "Cardiología", "Traumatología"], 
                                   state="readonly", width=15)
        combo_filtro.pack(side=tk.LEFT, padx=10)
        combo_filtro.bind('<<ComboboxSelected>>', lambda e: self.actualizar())
        
        # Estadísticas
        self.label_espera = tk.Label(frame_info, text="🕐 En espera: 0", 
                                     font=("Arial", 12), bg='#f0f0f0', anchor=tk.W)
        self.label_espera.pack(fill=tk.X, pady=3)
        
        self.label_siguiente = tk.Label(frame_info, text=" Siguiente: ---", 
                                       font=("Arial", 12), bg='#f0f0f0', anchor=tk.W)
        self.label_siguiente.pack(fill=tk.X, pady=3)
        
        self.label_atendidos = tk.Label(frame_info, text="Atendidos hoy: 0", 
                                       font=("Arial", 12), bg='#f0f0f0', anchor=tk.W)
        self.label_atendidos.pack(fill=tk.X, pady=3)
        
        self.label_promedio = tk.Label(frame_info, text=" Tiempo promedio: 0.0 min", 
                                      font=("Arial", 12), bg='#f0f0f0', anchor=tk.W)
        self.label_promedio.pack(fill=tk.X, pady=3)
        
        # Lista de pacientes
        tk.Label(frame_info, text="Cola de pacientes:", 
                font=("Arial", 10, "bold"), bg='#f0f0f0').pack(pady=(15,5))
        
        frame_lista = tk.Frame(frame_info, bg='#f0f0f0')
        frame_lista.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = tk.Scrollbar(frame_lista)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.listbox = tk.Listbox(frame_lista, height=10, font=("Courier", 9), 
                                 yscrollcommand=scrollbar.set)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.listbox.yview)
        
        # Panel derecho: Botones de acción
        frame_acciones = tk.LabelFrame(frame_control, text=" Acciones", 
                                      font=("Arial", 11, "bold"), bg='#f0f0f0', padx=15, pady=15)
        frame_acciones.pack(side=tk.RIGHT, fill=tk.Y, padx=(5,0))
        
        btn_atender = tk.Button(frame_acciones, text=" ATENDER\nSIGUIENTE", 
                               command=self.atender, bg="#FF5722", fg="white",
                               font=("Arial", 12, "bold"), pady=20, width=15, cursor="hand2")
        btn_atender.pack(pady=10)
        
        btn_atender_dep = tk.Button(frame_acciones, text=" ATENDER POR\nDEPARTAMENTO", 
                                   command=self.atender_por_departamento, bg="#FF9800", fg="white",
                                   font=("Arial", 11, "bold"), pady=15, width=15, cursor="hand2")
        btn_atender_dep.pack(pady=10)
        
        btn_verificar_citas = tk.Button(frame_acciones, text=" VERIFICAR\nCITAS HOY", 
                                       command=self.verificar_citas_hoy, bg="#2196F3", fg="white",
                                       font=("Arial", 11, "bold"), pady=15, width=15, cursor="hand2")
        btn_verificar_citas.pack(pady=10)
        
        btn_exportar = tk.Button(frame_acciones, text=" EXPORTAR\nHISTORIAL", 
                                command=self.exportar_datos, bg="#9C27B0", fg="white",
                                font=("Arial", 11, "bold"), pady=15, width=15, cursor="hand2")
        btn_exportar.pack(pady=10)
    
    def crear_tab_estadisticas(self):
        frame_stats = tk.Frame(self.tab_estadisticas, bg='#f0f0f0')
        frame_stats.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Título
        tk.Label(frame_stats, text=" ESTADÍSTICAS DEL SISTEMA", 
                font=("Arial", 16, "bold"), bg='#f0f0f0').pack(pady=10)
        
        # Frame para estadísticas generales
        frame_general = tk.LabelFrame(frame_stats, text="Estadísticas Generales", 
                                     font=("Arial", 12, "bold"), bg='#f0f0f0', padx=20, pady=15)
        frame_general.pack(fill=tk.X, pady=10)
        
        self.text_stats_general = tk.Text(frame_general, height=6, font=("Arial", 11), 
                                         bg='#ffffff', relief=tk.FLAT, padx=10, pady=10)
        self.text_stats_general.pack(fill=tk.X)
        
        # Frame para estadísticas por departamento
        frame_departamentos = tk.LabelFrame(frame_stats, text="Estadísticas por Departamento", 
                                           font=("Arial", 12, "bold"), bg='#f0f0f0', padx=20, pady=15)
        frame_departamentos.pack(fill=tk.BOTH, expand=True, pady=10)
        
        self.text_stats_dep = tk.Text(frame_departamentos, height=12, font=("Courier", 10), 
                                     bg='#ffffff', relief=tk.FLAT, padx=10, pady=10)
        self.text_stats_dep.pack(fill=tk.BOTH, expand=True)
        
        # Botón actualizar
        btn_actualizar_stats = tk.Button(frame_stats, text=" ACTUALIZAR ESTADÍSTICAS", 
                                        command=self.actualizar_estadisticas, bg="#4CAF50", fg="white",
                                        font=("Arial", 11, "bold"), pady=10, cursor="hand2")
        btn_actualizar_stats.pack(pady=10)
    
    def crear_tab_citas(self):
        frame_citas = tk.Frame(self.tab_citas, bg='#f0f0f0')
        frame_citas.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        tk.Label(frame_citas, text="📅 CITAS RESERVADAS", 
                font=("Arial", 16, "bold"), bg='#f0f0f0').pack(pady=10)
        
        # Lista de citas
        frame_lista_citas = tk.Frame(frame_citas, bg='#f0f0f0')
        frame_lista_citas.pack(fill=tk.BOTH, expand=True, pady=10)
        
        scrollbar = tk.Scrollbar(frame_lista_citas)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.listbox_citas = tk.Listbox(frame_lista_citas, font=("Courier", 10), 
                                       yscrollcommand=scrollbar.set, height=20)
        self.listbox_citas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.listbox_citas.yview)
        
        # Botones
        frame_botones_citas = tk.Frame(frame_citas, bg='#f0f0f0')
        frame_botones_citas.pack(pady=10)
        
        btn_actualizar_citas = tk.Button(frame_botones_citas, text=" Actualizar Lista", 
                                        command=self.actualizar_lista_citas, bg="#2196F3", fg="white",
                                        font=("Arial", 10, "bold"), padx=20, pady=8, cursor="hand2")
        btn_actualizar_citas.pack(side=tk.LEFT, padx=5)
    
    def crear_tab_notificaciones(self):
        frame_notif = tk.Frame(self.tab_notificaciones, bg='#f0f0f0')
        frame_notif.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        tk.Label(frame_notif, text=" PANEL DE NOTIFICACIONES", 
                font=("Arial", 16, "bold"), bg='#f0f0f0').pack(pady=10)
        
        # Área de notificaciones
        frame_lista_notif = tk.Frame(frame_notif, bg='#f0f0f0')
        frame_lista_notif.pack(fill=tk.BOTH, expand=True, pady=10)
        
        scrollbar = tk.Scrollbar(frame_lista_notif)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.text_notificaciones = tk.Text(frame_lista_notif, font=("Arial", 10), 
                                          yscrollcommand=scrollbar.set, bg='#ffffff', 
                                          padx=15, pady=15, wrap=tk.WORD)
        self.text_notificaciones.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.text_notificaciones.yview)
        
        # Configurar tags para colores
        self.text_notificaciones.tag_config("info", foreground="#2196F3", font=("Arial", 10, "bold"))
        self.text_notificaciones.tag_config("success", foreground="#4CAF50", font=("Arial", 10, "bold"))
        self.text_notificaciones.tag_config("warning", foreground="#FF9800", font=("Arial", 10, "bold"))
        self.text_notificaciones.tag_config("critical", foreground="#F44336", font=("Arial", 10, "bold"))
        
        # Botón limpiar
        btn_limpiar = tk.Button(frame_notif, text=" Limpiar Notificaciones", 
                               command=self.limpiar_notificaciones, bg="#757575", fg="white",
                               font=("Arial", 10, "bold"), padx=20, pady=8, cursor="hand2")
        btn_limpiar.pack(pady=10)
    
    def toggle_fecha_cita(self):
        if self.es_cita_var.get():
            self.entry_fecha_cita.config(state='normal')
        else:
            self.entry_fecha_cita.config(state='disabled')
            self.entry_fecha_cita.delete(0, tk.END)
    
    def agregar_notificacion(self, mensaje, tipo="info"):
        """Agrega una notificación al panel"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        texto_completo = f"[{timestamp}] {mensaje}\n"
        
        self.text_notificaciones.insert(tk.END, texto_completo, tipo)
        self.text_notificaciones.see(tk.END)
        
        self.notificaciones_activas.append({
            'mensaje': mensaje,
            'tipo': tipo,
            'timestamp': timestamp
        })
    
    def registrar(self):
        nombre = self.entry_nombre.get().strip()
        if not nombre:
            messagebox.showerror(" Error", "Debe ingresar un nombre")
            return
        
        # Validar edad
        edad = None
        if self.entry_edad.get().strip():
            try:
                edad = int(self.entry_edad.get())
                if edad < 0 or edad > 150:
                    messagebox.showerror(" Error", "Edad inválida")
                    return
            except ValueError:
                messagebox.showerror(" Error", "La edad debe ser un número")
                return
        
        # Convertir prioridad y departamento
        prioridades = {"Crítica": 1, "Alta": 2, "Media": 3, "Normal": 4}
        prioridad = prioridades[self.prioridad_var.get()]
        departamento = self.departamento_var.get()
        sintomas = self.entry_sintomas.get().strip()
        
        # Procesar cita
        es_cita = self.es_cita_var.get()
        fecha_cita = None
        
        if es_cita:
            try:
                fecha_str = self.entry_fecha_cita.get().strip()
                fecha_cita = datetime.strptime(fecha_str, "%Y-%m-%d %H:%M")
                
                if fecha_cita <= datetime.now():
                    messagebox.showerror(" Error", "La fecha de la cita debe ser futura")
                    return
            except ValueError:
                messagebox.showerror(" Error", "Formato de fecha incorrecto. Use: YYYY-MM-DD HH:MM")
                return
        
        # Agregar paciente
        paciente = self.sistema.agregar_paciente(nombre, prioridad, departamento, edad, sintomas, es_cita, fecha_cita)
        
        # Limpiar campos
        self.entry_nombre.delete(0, tk.END)
        self.entry_edad.delete(0, tk.END)
        self.entry_sintomas.delete(0, tk.END)
        self.entry_fecha_cita.delete(0, tk.END)
        self.es_cita_var.set(False)
        self.toggle_fecha_cita()
        
        self.actualizar()
        
        # Notificación
        tipo_texto = "CITA RESERVADA" if es_cita else "REGISTRADO"
        mensaje_notif = f" Paciente {nombre} {tipo_texto} - {departamento} - Prioridad: {self.prioridad_var.get()}"
        self.agregar_notificacion(mensaje_notif, "success")
        
        # Mensaje de confirmación
        msg = f" Paciente Registrado\n\n"
        msg += f"Nombre: {nombre}\n"
        msg += f"ID: {paciente.id}\n"
        if edad:
            msg += f"Edad: {edad} años\n"
        msg += f"Departamento: {departamento}\n"
        msg += f"Prioridad: {self.prioridad_var.get()}\n"
        if sintomas:
            msg += f"Síntomas: {sintomas}\n"
        if es_cita:
            msg += f"\n Cita reservada para: {fecha_cita.strftime('%Y-%m-%d %H:%M')}"
        
        messagebox.showinfo("Éxito", msg)
    
    def atender(self):
        """Atiende al siguiente paciente de mayor prioridad"""
        dep = None if self.departamento_actual.get() == "Todos" else self.departamento_actual.get()
        resultado = self.sistema.atender_siguiente(dep)
        
        if resultado[0]:
            paciente, tiempo = resultado
            prioridad_texto = {1: "🚨 CRÍTICA", 2: "⚠️ ALTA", 3: "⚡ MEDIA", 4: "✅ NORMAL"}
            
            # Mensaje de atención
            msg = f"🩺 ATENDIENDO PACIENTE\n\n"
            msg += f"Nombre: {paciente.nombre}\n"
            msg += f"ID: {paciente.id}\n"
            if paciente.edad:
                msg += f"Edad: {paciente.edad} años\n"
            msg += f"Departamento: {paciente.departamento}\n"
            msg += f"Prioridad: {prioridad_texto[paciente.prioridad]}\n"
            if paciente.sintomas:
                msg += f"Síntomas: {paciente.sintomas}\n"
            msg += f"\n Tiempo de espera: {tiempo:.1f} minutos"
            
            messagebox.showinfo("Atención Médica", msg)
            
            # Notificación
            notif_msg = f"🩺 {paciente.nombre} ATENDIDO - {paciente.departamento} - Espera: {tiempo:.1f} min"
            self.agregar_notificacion(notif_msg, "info")
            
            self.actualizar()
        else:
            messagebox.showinfo("Sin pacientes", "No hay pacientes en espera")
            self.agregar_notificacion(" No hay pacientes en espera", "warning")
    
    def atender_por_departamento(self):
        """Atiende paciente del departamento seleccionado"""
        if self.departamento_actual.get() == "Todos":
            messagebox.showwarning(" Advertencia", "Seleccione un departamento específico")
            return
        
        dep = self.departamento_actual.get()
        resultado = self.sistema.atender_siguiente(dep)
        
        if resultado[0]:
            paciente, tiempo = resultado
            prioridad_texto = {1: "🚨 CRÍTICA", 2: "⚠️ ALTA", 3: "⚡ MEDIA", 4: "✅ NORMAL"}
            
            msg = f"🩺 ATENDIENDO PACIENTE - {dep}\n\n"
            msg += f"Nombre: {paciente.nombre}\n"
            msg += f"ID: {paciente.id}\n"
            if paciente.edad:
                msg += f"Edad: {paciente.edad} años\n"
            msg += f"Prioridad: {prioridad_texto[paciente.prioridad]}\n"
            if paciente.sintomas:
                msg += f"Síntomas: {paciente.sintomas}\n"
            msg += f"\n⏱️ Tiempo de espera: {tiempo:.1f} minutos"
            
            messagebox.showinfo("Atención Médica", msg)
            
            notif_msg = f"🩺 {paciente.nombre} ATENDIDO en {dep} - Espera: {tiempo:.1f} min"
            self.agregar_notificacion(notif_msg, "info")
            
            self.actualizar()
        else:
            messagebox.showinfo("Sin pacientes", f"No hay pacientes en espera en {dep}")
            self.agregar_notificacion(f" No hay pacientes en {dep}", "warning")
    
    def verificar_citas_hoy(self):
        """Verifica y agrega citas programadas para hoy"""
        citas_hoy = self.sistema.verificar_citas()
        
        if citas_hoy:
            msg = f"📅 Se agregaron {len(citas_hoy)} citas a la cola:\n\n"
            for cita in citas_hoy:
                msg += f"• {cita.nombre} - {cita.departamento}\n"
            
            messagebox.showinfo("Citas Verificadas", msg)
            self.agregar_notificacion(f" {len(citas_hoy)} citas agregadas a la cola", "success")
        else:
            messagebox.showinfo("Sin citas", "No hay citas programadas para hoy")
            self.agregar_notificacion(" No hay citas programadas para hoy", "info")
        
        self.actualizar()
        self.actualizar_lista_citas()
    
    def exportar_datos(self):
        """Exporta el historial a JSON"""
        if self.sistema.exportar_historial():
            messagebox.showinfo(" Éxito", "Historial exportado a 'historial_medico.json'")
            self.agregar_notificacion(" Historial exportado exitosamente", "success")
        else:
            messagebox.showerror(" Error", "No se pudo exportar el historial")
            self.agregar_notificacion(" Error al exportar historial", "warning")
    
    def actualizar(self):
        """Actualiza la información en pantalla"""
        dep = None if self.departamento_actual.get() == "Todos" else self.departamento_actual.get()
        
        # Actualizar estadísticas
        self.label_espera.config(text=f" En espera: {self.sistema.cantidad_en_espera(dep)}")
        self.label_atendidos.config(text=f" Atendidos hoy: {len(self.sistema.pacientes_atendidos)}")
        self.label_promedio.config(text=f" Tiempo promedio: {self.sistema.tiempo_promedio(dep):.1f} min")
        
        # Actualizar siguiente paciente
        siguiente = self.sistema.ver_siguiente(dep)
        if siguiente:
            prioridad = {1: "🚨 CRÍTICA", 2: "⚠️ ALTA", 3: "⚡ MEDIA", 4: "✅ NORMAL"}
            texto = f"{siguiente.nombre} - {siguiente.departamento} - {prioridad[siguiente.prioridad]}"
        else:
            texto = "---"
        self.label_siguiente.config(text=f" Siguiente: {texto}")
        
        # Actualizar lista
        self.listbox.delete(0, tk.END)
        
        if dep and dep != "Todos":
            cola = self.sistema.colas_departamento[dep]
        else:
            # Combinar todas las colas y ordenar
            cola = []
            for c in self.sistema.colas_departamento.values():
                cola.extend(c)
            cola.sort()
        
        prioridad_icono = {1: "🚨", 2: "⚠️", 3: "⚡", 4: "✅"}
        for i, paciente in enumerate(cola, 1):
            edad_txt = f", {paciente.edad} años" if paciente.edad else ""
            tiempo_espera = (datetime.now() - paciente.hora_entrada).seconds // 60
            linea = f"{i:2d}. {prioridad_icono[paciente.prioridad]} {paciente.nombre}{edad_txt} | {paciente.departamento} | Espera: {tiempo_espera} min"
            self.listbox.insert(tk.END, linea)
    
    def actualizar_estadisticas(self):
        """Actualiza el panel de estadísticas"""
        stats = self.sistema.obtener_estadisticas()
        
        # Estadísticas generales
        self.text_stats_general.delete(1.0, tk.END)
        texto_general = f" RESUMEN GENERAL\n\n"
        texto_general += f"Total de pacientes atendidos: {stats['total_atendidos']}\n"
        texto_general += f"Pacientes en espera: {stats['total_espera']}\n"
        texto_general += f"Tiempo promedio de espera: {stats['tiempo_promedio']:.2f} minutos\n"
        texto_general += f"\nDistribución por prioridad:\n"
        for prioridad, cantidad in stats['por_prioridad'].items():
            texto_general += f"  • {prioridad}: {cantidad} pacientes\n"
        
        self.text_stats_general.insert(1.0, texto_general)
        
        # Estadísticas por departamento
        self.text_stats_dep.delete(1.0, tk.END)
        texto_dep = f"{'DEPARTAMENTO':<20} | {'ATENDIDOS':>10} | {'EN ESPERA':>10} | {'T. PROMEDIO':>12}\n"
        texto_dep += "=" * 70 + "\n"
        
        for dep, info in stats['por_departamento'].items():
            texto_dep += f"{dep:<20} | {info['atendidos']:>10} | {info['en_espera']:>10} | {info['tiempo_promedio']:>11.1f} min\n"
        
        self.text_stats_dep.insert(1.0, texto_dep)
        
        self.agregar_notificacion(" Estadísticas actualizadas", "info")
    
    def actualizar_lista_citas(self):
        """Actualiza la lista de citas reservadas"""
        self.listbox_citas.delete(0, tk.END)
        
        if not self.sistema.citas_reservadas:
            self.listbox_citas.insert(tk.END, "No hay citas reservadas")
            return
        
        # Ordenar por fecha
        citas_ordenadas = sorted(self.sistema.citas_reservadas, key=lambda c: c.fecha_cita)
        
        for cita in citas_ordenadas:
            prioridad_txt = {1: "🚨 Crítica", 2: "⚠️ Alta", 3: "⚡ Media", 4: "✅ Normal"}
            fecha_str = cita.fecha_cita.strftime("%Y-%m-%d %H:%M")
            edad_txt = f", {cita.edad} años" if cita.edad else ""
            
            linea = f"ID: {cita.id:3d} | {fecha_str} | {cita.nombre}{edad_txt} | {cita.departamento} | {prioridad_txt[cita.prioridad]}"
            self.listbox_citas.insert(tk.END, linea)
    
    def limpiar_notificaciones(self):
        """Limpia el panel de notificaciones"""
        self.text_notificaciones.delete(1.0, tk.END)
        self.notificaciones_activas.clear()
        self.agregar_notificacion("🗑️ Notificaciones limpiadas", "info")
    
    def verificar_notificaciones(self):
        """Verifica y genera notificaciones automáticas"""
        # Verificar pacientes con mucho tiempo de espera
        for dep, cola in self.sistema.colas_departamento.items():
            for paciente in cola:
                tiempo_espera = (datetime.now() - paciente.hora_entrada).seconds / 60
                
                # Notificar si el tiempo de espera es largo y no ha sido notificado
                if tiempo_espera > 30 and not paciente.notificado:
                    msg = f"⚠️ ALERTA: {paciente.nombre} en {dep} lleva {tiempo_espera:.0f} min esperando"
                    self.agregar_notificacion(msg, "warning")
                    paciente.notificado = True
                
                # Alerta crítica para pacientes de alta prioridad
                if paciente.prioridad <= 2 and tiempo_espera > 15 and not paciente.notificado:
                    msg = f"🚨 CRÍTICO: Paciente prioritario {paciente.nombre} lleva {tiempo_espera:.0f} min"
                    self.agregar_notificacion(msg, "critical")
                    paciente.notificado = True
        
        # Verificar próximas citas (dentro de 1 hora)
        hora_limite = datetime.now() + timedelta(hours=1)
        for cita in self.sistema.citas_reservadas:
            if cita.fecha_cita <= hora_limite and not cita.notificado:
                tiempo_restante = (cita.fecha_cita - datetime.now()).seconds / 60
                msg = f" RECORDATORIO: Cita de {cita.nombre} en {tiempo_restante:.0f} min"
                self.agregar_notificacion(msg, "info")
                cita.notificado = True
        
        # Programar siguiente verificación en 30 segundos
        self.root.after(30000, self.verificar_notificaciones)

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()