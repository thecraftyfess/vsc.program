import customtkinter as ctk
from PIL import Image
from tkinter import messagebox, Listbox, MULTIPLE
from tkcalendar import DateEntry
import sqlite3
import os
import smtplib
import time
from email.message import EmailMessage
from datetime import date, datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors

# --- 🎨 CONFIGURACIÓN DE ESTILO ---
COLOR_BG = "#0B131A"
COLOR_FRAME = "#162129"
COLOR_ACCENT = "#3498DB"
COLOR_SUCCESS = "#27AE60"
COLOR_WARN = "#F1C40F"
COLOR_DANGER = "#E74C3C"

# --- 🏨 DATOS DEL HOTEL ---
HOTEL_NOMBRE = "HOTEL RELAX & CONFORT"
HOTEL_ID = "RIF: J-12345678-9"
HOTEL_DIR = "Av. Principal 123, Torre Ejecutiva - Venezuela"
HOTEL_TLF = "+58 212-555-5555"
HOTEL_WEB = "www.hotelrelaxconfort.com"
IVA_VALOR = 0.16 

# --- 📧 CONFIGURACIÓN SMTP ---
MI_CORREO = "sistemadereservash@gmail.com" 
MI_PASSWORD = "plon yaig hrfu lerm" 

def conectar_bd():
    return sqlite3.connect("hotel_master_final.db")

def iniciar_db():
    conn = conectar_bd(); cursor = conn.cursor()
    cursor.execute('CREATE TABLE IF NOT EXISTS precios_hab (tipo TEXT PRIMARY KEY, precio REAL)')
    cursor.execute('CREATE TABLE IF NOT EXISTS precios_extras (tipo TEXT PRIMARY KEY, precio REAL)')
    cursor.execute('CREATE TABLE IF NOT EXISTS inventario (numero TEXT PRIMARY KEY, tipo_hab TEXT, estado TEXT DEFAULT "Disponible")')
    cursor.execute('''CREATE TABLE IF NOT EXISTS reservas 
        (id INTEGER PRIMARY KEY AUTOINCREMENT, cliente TEXT, num_hab TEXT, 
         tipo_extra TEXT, monto_extra REAL, fecha_in TEXT, fecha_out TEXT, noches INTEGER, 
         total_total REAL, pagado REAL, email TEXT)''')
    conn.commit(); conn.close()

iniciar_db()

class AppHotel(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"🏨 SYSTEM PREMIER v54 - {HOTEL_NOMBRE} ✨")
        self.geometry("1500x900")
        ctk.set_appearance_mode("dark")
        self.configure(fg_color=COLOR_BG)
        
        self.noches_reserva = 0
        self.monto_reserva = 0.0 
        self.p_extra_total = 0.0
        self.extras_seleccionados = []
        
        self.tabs = ctk.CTkTabview(self, segmented_button_selected_color=COLOR_ACCENT, fg_color=COLOR_FRAME)
        self.tabs.pack(padx=20, pady=20, fill="both", expand=True)
        
        self.t1 = self.tabs.add("💰 TARIFAS"); self.t2 = self.tabs.add("🏗️ INVENTARIO")
        self.t3 = self.tabs.add("📅 RECEPCIÓN"); self.t4 = self.tabs.add("💳 CAJA RÁPIDA")
        self.t5 = self.tabs.add("📊 HISTORIAL")

        self.setup_precios(); self.setup_inventario(); self.setup_reservas(); self.setup_historial()

    # --- 🌐 INTERFAZ EXTERNA (PASARELA) ---
    def conectar_pasarela_pagos(self, monto):
        print(f"🛰️ Conectando con servidor bancario...")
        time.sleep(1.5) 
        return True

    # --- 📧 MOTOR DE CORREO ---
    def enviar_email_factura(self, destino, cliente, archivo, es_final=True):
        try:
            msg = EmailMessage()
            tipo_doc = "Factura Final 📄" if es_final else "Comprobante de Abono 💸"
            msg['Subject'] = f"{tipo_doc} - {HOTEL_NOMBRE}"
            msg['From'] = MI_CORREO
            msg['To'] = destino
            msg.set_content(f"Estimado(a) {cliente},\n\nAdjuntamos su {tipo_doc.lower()} en formato PDF.\n\n¡Gracias por elegirnos! 😊")
            with open(archivo, 'rb') as f:
                msg.add_attachment(f.read(), maintype='application', subtype='pdf', filename=archivo)
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
                smtp.login(MI_CORREO, MI_PASSWORD)
                smtp.send_message(msg)
            return True
        except: return False

    # --- 📄 GENERADOR DE PDF ---
    def generar_pdf_platinum(self, cliente, num_h, tipo_h, p_unit, f_in, f_out, es_final=True):
        archivo = f"Factura_{cliente.replace(' ', '_')}_{'FINAL' if es_final else 'ABONO'}.pdf"
        c = canvas.Canvas(archivo, pagesize=letter); ancho, alto = letter
        subtotal = self.monto_reserva / (1 + IVA_VALOR); iva = self.monto_reserva - subtotal
        
        c.setFillColor(colors.HexColor("#1B2631")); c.rect(0, alto-120, ancho, 120, fill=1)
        c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 26); c.drawString(50, alto-60, HOTEL_NOMBRE)
        c.setFont("Helvetica", 10); c.drawString(50, alto-85, f"📍 {HOTEL_DIR} | 📞 {HOTEL_TLF}")
        c.drawRightString(ancho-50, alto-60, "DOCUMENTO FISCAL DIGITAL")
        c.setFont("Helvetica-Bold", 12); c.drawRightString(ancho-50, alto-85, f"FOLIO: #HTL-{datetime.now().strftime('%M%S')}")

        c.setFillColor(colors.black); c.setFont("Helvetica-Bold", 12); c.drawString(50, alto-150, "👤 INFORMACIÓN DEL HUÉSPED")
        c.line(50, alto-155, 250, alto-155); c.setFont("Helvetica", 11)
        c.drawString(50, alto-175, f"Huésped: {cliente}"); c.drawString(50, alto-190, f"Email: {self.ent_mail.get()}")
        
        c.setFont("Helvetica-Bold", 12); c.drawString(320, alto-150, "📅 DETALLES DE ESTANCIA")
        c.line(320, alto-155, 550, alto-155); c.setFont("Helvetica", 11)
        c.drawString(320, alto-175, f"Habitación: {num_h} ({tipo_h})")
        c.drawString(320, alto-190, f"Periodo: {f_in} al {f_out} ({self.noches_reserva} Noches)")

        y = alto - 240
        c.setFillColor(colors.HexColor("#2E4053")); c.rect(50, y, ancho-100, 25, fill=1)
        c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 10)
        c.drawString(60, y+8, "DESCRIPCIÓN DEL SERVICIO"); c.drawString(300, y+8, "P. UNIT"); c.drawString(380, y+8, "CANT"); c.drawRightString(ancho-60, y+8, "SUBTOTAL")
        
        c.setFillColor(colors.black); c.setFont("Helvetica", 11); y -= 25
        c.drawString(60, y, f"Hospedaje {tipo_h}"); c.drawString(300, y, f"${p_unit:.2f}"); c.drawString(380, y, f"{self.noches_reserva}"); c.drawRightString(ancho-60, y, f"${(p_unit*self.noches_reserva):.2f}")
        
        for ex_n, ex_p in self.extras_seleccionados:
            y -= 20; c.drawString(60, y, f"Servicio Extra: {ex_n}"); c.drawString(300, y, f"${ex_p:.2f}"); c.drawString(380, y, f"{self.noches_reserva}"); c.drawRightString(ancho-60, y, f"${(ex_p*self.noches_reserva):.2f}")

        y -= 60; c.line(320, y+10, 550, y+10)
        c.setFont("Helvetica", 11); c.drawString(320, y, "Monto Neto:"); c.drawRightString(ancho-60, y, f"${subtotal:.2f}")
        y -= 18; c.drawString(320, y, "IVA (16%):"); c.drawRightString(ancho-60, y, f"${iva:.2f}")
        y -= 25; c.setFont("Helvetica-Bold", 13); c.setFillColor(colors.HexColor("#1A5276"))
        c.drawString(320, y, "TOTAL A PAGAR:"); c.drawRightString(ancho-60, y, f"${self.monto_reserva:,.2f}")
        
        y -= 40; c.setFillColor(colors.HexColor("#F4F6F7")); c.rect(320, y-40, 230, 40, fill=1)
        c.setFillColor(colors.black); c.setFont("Helvetica-Bold", 10)
        if not es_final:
            c.drawString(330, y-15, "💸 ABONO (50%):"); c.drawRightString(540, y-15, f"${self.monto_reserva/2:.2f}")
            c.setFillColor(colors.red); c.drawString(330, y-30, "⏳ SALDO PENDIENTE:"); c.drawRightString(540, y-30, f"${self.monto_reserva/2:.2f}")
        else:
            c.setFillColor(colors.green); c.drawString(330, y-15, "✅ TOTAL PAGADO"); c.drawRightString(540, y-15, "SOLVENTE")

        c.save(); os.startfile(archivo); return archivo

    # --- 💰 MÓDULO DE TARIFAS ---
    def setup_precios(self):
        for w in self.t1.winfo_children(): w.destroy()
        f = ctk.CTkFrame(self.t1, fg_color="transparent"); f.pack(pady=40)
        ctk.CTkLabel(f, text="⚙️ CONFIGURACIÓN DE TARIFAS", font=("Helvetica", 24, "bold"), text_color=COLOR_ACCENT).pack(pady=20)
        self.ent_tipo_h = ctk.CTkEntry(f, placeholder_text="🏠 TIPO DE HABITACIÓN", width=400); self.ent_tipo_h.pack(pady=5)
        self.ent_prec_h = ctk.CTkEntry(f, placeholder_text="💵 PRECIO POR NOCHE ($)", width=400); self.ent_prec_h.pack(pady=5)
        ctk.CTkButton(f, text="💾 GUARDAR HABITACIÓN", command=self.save_p_hab, width=400, fg_color=COLOR_SUCCESS).pack(pady=10)
        self.ent_tipo_e = ctk.CTkEntry(f, placeholder_text="✨ SERVICIO EXTRA (Ej: SPA)", width=400); self.ent_tipo_e.pack(pady=5)
        self.ent_prec_e = ctk.CTkEntry(f, placeholder_text="💵 PRECIO EXTRA ($)", width=400); self.ent_prec_e.pack(pady=5)
        ctk.CTkButton(f, text="➕ AÑADIR SERVICIO", fg_color="#5D6D7E", command=self.save_p_ext, width=400).pack(pady=10)

    def save_p_hab(self):
        try:
            conn = conectar_bd(); conn.cursor().execute("INSERT OR REPLACE INTO precios_hab VALUES (?,?)", (self.ent_tipo_h.get().upper(), float(self.ent_prec_h.get())))
            conn.commit(); conn.close(); self.setup_inventario(); self.setup_reservas(); messagebox.showinfo("Éxito", "✨ Tarifa actualizada correctamente.")
        except: messagebox.showerror("Error", "⚠️ Valor numérico inválido.")

    def save_p_ext(self):
        try:
            conn = conectar_bd(); conn.cursor().execute("INSERT OR REPLACE INTO precios_extras VALUES (?,?)", (self.ent_tipo_e.get().upper(), float(self.ent_prec_e.get())))
            conn.commit(); conn.close(); self.setup_reservas(); messagebox.showinfo("Éxito", "✨ Servicio extra guardado.")
        except: messagebox.showerror("Error", "⚠️ Valor numérico inválido.")

    # --- 🏗️ MÓDULO DE INVENTARIO ---
    def setup_inventario(self):
        for w in self.t2.winfo_children(): w.destroy()
        f_top = ctk.CTkFrame(self.t2, fg_color="transparent"); f_top.pack(pady=20, fill="x", padx=40)
        self.inv_desde = ctk.CTkEntry(f_top, placeholder_text="🔢 Inicio", width=80); self.inv_desde.pack(side="left", padx=5)
        self.inv_cant = ctk.CTkEntry(f_top, placeholder_text="📦 Cant.", width=80); self.inv_cant.pack(side="left", padx=5)
        conn = conectar_bd(); tipos = [r[0] for r in conn.cursor().execute("SELECT tipo FROM precios_hab").fetchall()]; conn.close()
        self.inv_tipo = ctk.CTkOptionMenu(f_top, values=tipos if tipos else ["VACÍO"]); self.inv_tipo.pack(side="left", padx=10)
        ctk.CTkButton(f_top, text="⚡ GENERAR BLOQUE", command=self.crear_masa, fg_color=COLOR_ACCENT).pack(side="left")
        self.txt_inv = ctk.CTkTextbox(self.t2, font=("Courier New", 13), fg_color="#090F14"); self.txt_inv.pack(fill="both", expand=True, padx=40, pady=20); self.refrescar_inv()

    def refrescar_inv(self):
        self.txt_inv.configure(state="normal"); self.txt_inv.delete("1.0", "end")
        conn = conectar_bd(); data = conn.cursor().execute("SELECT * FROM inventario ORDER BY CAST(numero AS INTEGER) ASC").fetchall(); conn.close()
        for d in data:
            status = "✅ [DISPONIBLE]" if d[2] == "Disponible" else "🔴 [OCUPADA]"
            self.txt_inv.insert("end", f"🚪 HABITACIÓN {d[0]:<5} | {d[1]:<20} | {status}\n")
        self.txt_inv.configure(state="disabled")

    def crear_masa(self):
        try:
            ini, cant, tipo = int(self.inv_desde.get()), int(self.inv_cant.get()), self.inv_tipo.get()
            conn = conectar_bd(); cur = conn.cursor()
            for i in range(cant): cur.execute("INSERT OR IGNORE INTO inventario (numero, tipo_hab) VALUES (?,?)", (str(ini+i), tipo))
            conn.commit(); conn.close(); self.refrescar_inv(); self.setup_reservas()
        except: pass

    # --- 📅 RECEPCIÓN ---
    def setup_reservas(self):
        for w in self.t3.winfo_children(): w.destroy()
        main_f = ctk.CTkFrame(self.t3, fg_color="transparent"); main_f.pack(pady=20, padx=40, fill="both", expand=True)
        f_izq = ctk.CTkFrame(main_f, fg_color=COLOR_BG, border_width=1, border_color="#34495E"); f_izq.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        ctk.CTkLabel(f_izq, text="👤 REGISTRO DE HUÉSPED", font=("Helvetica", 18, "bold"), text_color=COLOR_ACCENT).pack(pady=15)
        self.cli = ctk.CTkEntry(f_izq, placeholder_text="📛 NOMBRE Y APELLIDO", width=400); self.cli.pack(pady=10)
        self.ent_mail = ctk.CTkEntry(f_izq, placeholder_text="📧 EMAIL DE CONTACTO", width=400); self.ent_mail.pack(pady=10)
        f_dates = ctk.CTkFrame(f_izq, fg_color="transparent"); f_dates.pack(pady=10)
        ctk.CTkLabel(f_dates, text="📅 Check-In:").grid(row=0, column=0); self.c_in = DateEntry(f_dates, width=12); self.c_in.grid(row=0, column=1, padx=10)
        ctk.CTkLabel(f_dates, text="📅 Check-Out:").grid(row=0, column=2); self.c_out = DateEntry(f_dates, width=12); self.c_out.grid(row=0, column=3, padx=10)
        self.c_in.bind("<<DateEntrySelected>>", lambda e: self.recalc()); self.c_out.bind("<<DateEntrySelected>>", lambda e: self.recalc())
        conn = conectar_bd(); habs = [f"{r[0]} - {r[1]} (${r[2]})" for r in conn.cursor().execute("SELECT i.numero, i.tipo_hab, p.precio FROM inventario i JOIN precios_hab p ON i.tipo_hab = p.tipo WHERE i.estado='Disponible'").fetchall()]
        self.ext_data = conn.cursor().execute("SELECT * FROM precios_extras").fetchall(); conn.close()
        self.sel_h = ctk.CTkOptionMenu(f_izq, values=habs if habs else ["❌ SIN DISPONIBILIDAD"], width=400, command=lambda x: self.recalc()); self.sel_h.pack(pady=10)
        
        f_der = ctk.CTkFrame(main_f, fg_color=COLOR_BG, border_width=1, border_color="#34495E"); f_der.pack(side="right", fill="both", expand=True, padx=10, pady=10)
        ctk.CTkLabel(f_der, text="✨ SERVICIOS ADICIONALES", font=("Helvetica", 14, "bold")).pack(pady=10)
        self.list_ext = Listbox(f_der, selectmode=MULTIPLE, bg="#0D161F", fg="white", font=("Helvetica", 11), borderwidth=0)
        self.list_ext.pack(pady=10, padx=30, fill="both", expand=True)
        for e in self.ext_data: self.list_ext.insert("end", f" 💎 {e[0]} (${e[1]})")
        self.list_ext.bind("<<ListboxSelect>>", lambda e: self.recalc())
        
        self.lbl_res = ctk.CTkLabel(f_der, text="TOTAL: $0.00", font=("Helvetica", 28, "bold"), text_color=COLOR_WARN); self.lbl_res.pack(pady=15)
        ctk.CTkButton(f_der, text="💳 PROCEDER AL PAGO (50%)", fg_color=COLOR_SUCCESS, height=50, width=300, command=self.go_pay).pack(pady=15); self.recalc()

    def recalc(self):
        try:
            self.fecha_in_val, self.fecha_out_val = self.c_in.get_date(), self.c_out.get_date()
            self.noches_reserva = (self.fecha_out_val - self.fecha_in_val).days
            if self.noches_reserva <= 0: self.lbl_res.configure(text="⚠️ FECHAS ERRÓNEAS", text_color=COLOR_DANGER); return
            p_h = float(self.sel_h.get().split("($")[1].replace(")", ""))
            self.p_extra_total = sum([self.ext_data[i][1] for i in self.list_ext.curselection()]) * self.noches_reserva
            self.extras_seleccionados = [self.ext_data[i] for i in self.list_ext.curselection()]
            subtotal = (p_h * self.noches_reserva) + self.p_extra_total
            self.monto_reserva = subtotal * (1 + IVA_VALOR)
            self.lbl_res.configure(text=f"💵 TOTAL: ${self.monto_reserva:.2f}\n💸 ABONO: ${self.monto_reserva/2:.2f}")
        except: pass

    # --- 💳 CAJA Y PASARELA ---
    def go_pay(self):
        if not self.cli.get() or "@" not in self.ent_mail.get(): 
            messagebox.showwarning("⚠️", "Faltan datos del cliente o email."); return
        self.setup_caja(); self.tabs.set("💳 CAJA RÁPIDA")

    def setup_caja(self):
        for w in self.t4.winfo_children(): w.destroy()
        f = ctk.CTkFrame(self.t4, fg_color=COLOR_BG, border_width=1, border_color=COLOR_ACCENT); f.pack(pady=100)
        ctk.CTkLabel(f, text="🌐 PASARELA EXTERNA DE PAGOS", font=("Helvetica", 14, "bold"), text_color=COLOR_ACCENT).pack(pady=10)
        self.ent_card = ctk.CTkEntry(f, placeholder_text="💳 NÚMERO DE TARJETA", width=350); self.ent_card.pack(pady=10)
        ctk.CTkLabel(f, text=f"CARGO A REALIZAR: ${self.monto_reserva/2:,.2f}", font=("Helvetica", 36, "bold"), text_color=COLOR_SUCCESS).pack(pady=30, padx=60)
        ctk.CTkButton(f, text="🚀 AUTORIZAR Y FINALIZAR", height=60, width=350, command=self.ejecutar_pago_completo, fg_color=COLOR_SUCCESS).pack(pady=20)

    def ejecutar_pago_completo(self):
        if self.conectar_pasarela_pagos(self.monto_reserva/2):
            self.finalizar_pago()
        else:
            messagebox.showerror("❌", "Transacción rechazada por el banco.")

    def finalizar_pago(self):
        cliente, num_h = self.cli.get().upper(), self.sel_h.get().split(" - ")[0]
        tipo_h = self.sel_h.get().split(" - ")[1].split(" ($")[0]; p_unit = float(self.sel_h.get().split("($")[1].replace(")", ""))
        f_in, f_out = self.fecha_in_val.strftime("%d/%m/%Y"), self.fecha_out_val.strftime("%d/%m/%Y")
        txt_extras = ", ".join([e[0] for e in self.extras_seleccionados]) if self.extras_seleccionados else "NINGUNO"
        try:
            conn = conectar_bd(); cur = conn.cursor()
            cur.execute("INSERT INTO reservas (cliente, num_hab, tipo_extra, monto_extra, fecha_in, fecha_out, noches, total_total, pagado, email) VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (cliente, num_h, txt_extras, self.p_extra_total, f_in, f_out, self.noches_reserva, self.monto_reserva, self.monto_reserva/2, self.ent_mail.get()))
            cur.execute("UPDATE inventario SET estado='Ocupada' WHERE numero=?", (num_h,))
            conn.commit(); conn.close()
            archivo = self.generar_pdf_platinum(cliente, num_h, tipo_h, p_unit, f_in, f_out, es_final=False)
            self.enviar_email_factura(self.ent_mail.get(), cliente, archivo, es_final=False)
            messagebox.showinfo("✅", "¡Reserva completada! Email enviado."); self.setup_historial(); self.setup_inventario(); self.setup_reservas(); self.tabs.set("📊 HISTORIAL")
        except: pass

    # --- 📊 HISTORIAL ---
    def setup_historial(self):
        for w in self.t5.winfo_children(): w.destroy()
        f_top = ctk.CTkFrame(self.t5, fg_color="transparent"); f_top.pack(pady=20, fill="x", padx=20)
        self.ent_bus = ctk.CTkEntry(f_top, placeholder_text="🔎 BUSCAR POR NOMBRE...", width=300); self.ent_bus.pack(side="left", padx=20)
        self.ent_bus.bind("<KeyRelease>", lambda e: self.render_historial())
        self.txt_hist = ctk.CTkTextbox(self.t5, font=("Courier New", 10), fg_color="#090F14"); self.txt_hist.pack(fill="both", expand=True, padx=20)
        f_bot = ctk.CTkFrame(self.t5); f_bot.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(f_bot, text="🆔 ID Reserva:").pack(side="left", padx=5)
        self.ent_id_del = ctk.CTkEntry(f_bot, width=100); self.ent_id_del.pack(side="left", padx=10)
        ctk.CTkButton(f_bot, text="🗝️ PROCESAR CHECK-OUT FINAL", fg_color=COLOR_DANGER, command=self.procesar_check_out).pack(side="left")
        self.render_historial()

    def render_historial(self):
        bus = self.ent_bus.get().upper(); self.txt_hist.configure(state="normal"); self.txt_hist.delete("1.0", "end")
        conn = conectar_bd(); data = conn.cursor().execute("SELECT * FROM reservas").fetchall(); conn.close()
        header = f"{'ID':<4} | {'HUÉSPED':<18} | {'🚪':<2} | {'💎 EXTRAS':<20} | {'📅 ENTRADA':<11} | {'📅 SALIDA':<11} | {'💵 DEBE':<9} | {'ESTADO'}\n"
        self.txt_hist.insert("end", header + "-"*135 + "\n")
        for r in data:
            if bus in r[1]:
                debe = r[8] - r[9]; status = "💰 DEUDA" if debe > 0 else "✅ SOLVENTE"
                self.txt_hist.insert("end", f"{r[0]:<4} | {r[1][:18]:<18} | {r[2]:<2} | {r[3][:20]:<20} | {r[5]:<11} | {r[6]:<11} | ${debe:<8.2f} | {status}\n")
        self.txt_hist.configure(state="disabled")

    def procesar_check_out(self):
        id_res = self.ent_id_del.get()
        if not id_res: return
        conn = conectar_bd(); cur = conn.cursor()
        res = cur.execute("SELECT * FROM reservas WHERE id=?", (id_res,)).fetchone()
        if res:
            debe = res[8] - res[9]
            if debe > 0:
                if messagebox.askyesno("💰 Liquidación", f"¿Cobrar saldo de ${debe:.2f} vía Pasarela?"):
                    if self.conectar_pasarela_pagos(debe):
                        self.monto_reserva = res[8]
                        archivo = self.generar_pdf_platinum(res[1], res[2], "Check-out", 0, res[5], res[6], es_final=True)
                        self.enviar_email_factura(res[10], res[1], archivo, es_final=True)
                        cur.execute("DELETE FROM reservas WHERE id=?", (id_res,))
                        cur.execute("UPDATE inventario SET estado='Disponible' WHERE numero=?", (res[2],))
            else:
                cur.execute("DELETE FROM reservas WHERE id=?", (id_res,))
                cur.execute("UPDATE inventario SET estado='Disponible' WHERE numero=?", (res[2],))
            conn.commit(); conn.close(); self.setup_historial(); self.setup_inventario(); self.setup_reservas()
        else: conn.close()

if __name__ == "__main__":
    app = AppHotel(); app.mainloop()