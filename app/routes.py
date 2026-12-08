from datetime import datetime
from decimal import Decimal
from functools import wraps
from flask import Blueprint,render_template,request,redirect,url_for,flash,abort
from flask_login import login_user,logout_user,login_required,current_user
from sqlalchemy import func
from .extensions import db
from .models import *

main=Blueprint("main",__name__)
auth=Blueprint("auth",__name__,url_prefix="/auth")

def admin_only(fn):
    @wraps(fn)
    @login_required
    def wrapped(*a,**kw):
        if current_user.rol.nombre!="Administrador": abort(403)
        return fn(*a,**kw)
    return wrapped

@auth.route("/login",methods=["GET","POST"])
def login():
    if current_user.is_authenticated: return redirect(url_for("main.dashboard"))
    if request.method=="POST":
        u=Usuario.query.filter_by(username=request.form.get("username","").strip(),activo=True).first()
        if u and u.check_password(request.form.get("password","")):
            login_user(u); return redirect(url_for("main.dashboard"))
        flash("Usuario o contraseña incorrectos.","danger")
    return render_template("login.html")

@auth.post("/logout")
@login_required
def logout():
    logout_user(); return redirect(url_for("auth.login"))

@main.route("/")
def index():
    return redirect(url_for("main.dashboard" if current_user.is_authenticated else "auth.login"))

@main.route("/dashboard")
@login_required
def dashboard():
    ventas_hoy=db.session.query(func.coalesce(func.sum(Venta.total),0)).filter(func.date(Venta.fecha)==datetime.utcnow().date().isoformat()).scalar()
    return render_template("dashboard.html",ventas_hoy=ventas_hoy,
      productos=Producto.query.filter_by(activo=True).count(),clientes=Cliente.query.count(),
      pedidos=Pedido.query.filter(Pedido.estado.in_(["Pendiente","Preparando"])).count(),
      ventas=Venta.query.order_by(Venta.fecha.desc()).limit(5).all(),
      ultimos=Pedido.query.order_by(Pedido.fecha_pedido.desc()).limit(5).all())

# CRUD de categorías, productos y clientes
@main.route("/categorias")
@login_required
def categorias(): return render_template("list.html",title="Categorías",items=Categoria.query.all(),headers=["Nombre","Descripción"],rows=lambda x:[x.nombre,x.descripcion or "—"],new_url=url_for("main.categoria_form"))
@main.route("/categorias/nueva",methods=["GET","POST"])
@main.route("/categorias/<int:id>/editar",methods=["GET","POST"])
@admin_only
def categoria_form(id=None):
    x=db.session.get(Categoria,id) if id else Categoria()
    if request.method=="POST":
        x.nombre=request.form["nombre"].strip(); x.descripcion=request.form.get("descripcion","")
        if not x.nombre: flash("Nombre obligatorio.","danger")
        else:
            db.session.add(x)
            try: db.session.commit(); flash("Categoría guardada.","success"); return redirect(url_for("main.categorias"))
            except: db.session.rollback(); flash("Nombre duplicado o datos inválidos.","danger")
    return render_template("form.html",title="Categoría",item=x,fields=[("nombre","Nombre","text"),("descripcion","Descripción","text")],choices=[])
@main.post("/categorias/<int:id>/eliminar")
@admin_only
def categoria_del(id):
    x=db.get_or_404(Categoria,id)
    if x.productos: flash("La categoría tiene productos asociados.","warning")
    else: db.session.delete(x); db.session.commit(); flash("Categoría eliminada.","success")
    return redirect(url_for("main.categorias"))

@main.route("/productos")
@login_required
def productos(): return render_template("list.html",title="Productos",items=Producto.query.all(),headers=["Producto","Categoría","Precio","Stock","Estado"],rows=lambda x:[x.nombre,x.categoria.nombre,f"Bs {x.precio:.2f}",x.stock,"Activo" if x.activo else "Inactivo"],new_url=url_for("main.producto_form"))
@main.route("/productos/nuevo",methods=["GET","POST"])
@main.route("/productos/<int:id>/editar",methods=["GET","POST"])
@admin_only
def producto_form(id=None):
    x=db.session.get(Producto,id) if id else Producto(); cats=Categoria.query.all()
    if request.method=="POST":
        try:
            x.nombre=request.form["nombre"].strip(); x.descripcion=request.form.get("descripcion","")
            x.precio=Decimal(request.form["precio"]); x.stock=int(request.form["stock"])
            x.categoria_id=int(request.form["categoria_id"]); x.activo=request.form.get("activo")=="1"
            if x.precio<0 or x.stock<0: raise ValueError()
            db.session.add(x); db.session.commit(); flash("Producto guardado.","success"); return redirect(url_for("main.productos"))
        except: db.session.rollback(); flash("Verifica los datos ingresados.","danger")
    return render_template("form.html",title="Producto",item=x,fields=[("nombre","Nombre","text"),("descripcion","Descripción","text"),("precio","Precio Bs","number"),("stock","Stock","number")],choices=[("categoria_id","Categoría",[(c.id,c.nombre) for c in cats])],active=True)
@main.post("/productos/<int:id>/eliminar")
@admin_only
def producto_del(id):
    x=db.get_or_404(Producto,id)
    if DetalleVenta.query.filter_by(producto_id=id).first() or DetallePedido.query.filter_by(producto_id=id).first():
        x.activo=False; flash("Producto utilizado: se desactivó.","warning")
    else: db.session.delete(x); flash("Producto eliminado.","success")
    db.session.commit(); return redirect(url_for("main.productos"))

@main.route("/clientes")
@login_required
def clientes(): return render_template("list.html",title="Clientes",items=Cliente.query.all(),headers=["Nombre","Teléfono","Correo","Dirección"],rows=lambda x:[x.nombre,x.telefono or "—",x.email or "—",x.direccion or "—"],new_url=url_for("main.cliente_form"))
@main.route("/clientes/nuevo",methods=["GET","POST"])
@main.route("/clientes/<int:id>/editar",methods=["GET","POST"])
@login_required
def cliente_form(id=None):
    x=db.session.get(Cliente,id) if id else Cliente()
    if request.method=="POST":
        x.nombre=request.form["nombre"].strip(); x.telefono=request.form.get("telefono",""); x.email=request.form.get("email",""); x.direccion=request.form.get("direccion","")
        if not x.nombre: flash("Nombre obligatorio.","danger")
        else: db.session.add(x); db.session.commit(); flash("Cliente guardado.","success"); return redirect(url_for("main.clientes"))
    return render_template("form.html",title="Cliente",item=x,fields=[("nombre","Nombre","text"),("telefono","Teléfono","text"),("email","Correo","email"),("direccion","Dirección","text")],choices=[])
@main.post("/clientes/<int:id>/eliminar")
@admin_only
def cliente_del(id):
    x=db.get_or_404(Cliente,id)
    if Venta.query.filter_by(cliente_id=id).first() or Pedido.query.filter_by(cliente_id=id).first(): flash("Cliente con operaciones asociadas; no se eliminó.","warning")
    else: db.session.delete(x); db.session.commit(); flash("Cliente eliminado.","success")
    return redirect(url_for("main.clientes"))

# Usuarios y roles: roles son administrados mediante dos perfiles iniciales; CRUD de usuarios.
@main.route("/usuarios")
@admin_only
def usuarios(): return render_template("list.html",title="Usuarios",items=Usuario.query.all(),headers=["Nombre","Usuario","Correo","Rol","Estado"],rows=lambda x:[x.nombre,x.username,x.email,x.rol.nombre,"Activo" if x.activo else "Inactivo"],new_url=url_for("main.usuario_form"))
@main.route("/usuarios/nuevo",methods=["GET","POST"])
@main.route("/usuarios/<int:id>/editar",methods=["GET","POST"])
@admin_only
def usuario_form(id=None):
    x=db.session.get(Usuario,id) if id else Usuario(); roles=Rol.query.all()
    if request.method=="POST":
        try:
            x.nombre=request.form["nombre"].strip(); x.username=request.form["username"].strip(); x.email=request.form["email"].strip(); x.rol_id=int(request.form["rol_id"]); x.activo=request.form.get("activo")=="1"
            pw=request.form.get("password","")
            if not id and len(pw)<8: raise ValueError("La contraseña debe tener al menos 8 caracteres.")
            if pw: x.set_password(pw)
            db.session.add(x); db.session.commit(); flash("Usuario guardado.","success"); return redirect(url_for("main.usuarios"))
        except Exception as e: db.session.rollback(); flash(str(e) or "Datos duplicados o inválidos.","danger")
    return render_template("form.html",title="Usuario",item=x,fields=[("nombre","Nombre","text"),("username","Usuario","text"),("email","Correo","email"),("password","Contraseña (8 caracteres mínimo)","password")],choices=[("rol_id","Rol",[(r.id,r.nombre) for r in roles])],active=True)
@main.post("/usuarios/<int:id>/eliminar")
@admin_only
def usuario_del(id):
    x=db.get_or_404(Usuario,id)
    if x.id==current_user.id: flash("No puedes eliminar tu propia cuenta.","warning")
    else: x.activo=False; db.session.commit(); flash("Usuario desactivado.","success")
    return redirect(url_for("main.usuarios"))

# Ventas: una línea de producto por transacción; detalle_ventas conserva el modelo relacional.
@main.route("/ventas")
@login_required
def ventas(): return render_template("sales.html",items=Venta.query.order_by(Venta.fecha.desc()).all())
@main.route("/ventas/nueva",methods=["GET","POST"])
@login_required
def venta_nueva():
    ps=Producto.query.filter_by(activo=True).all(); cs=Cliente.query.all()
    if request.method=="POST":
        try:
            p=db.get_or_404(Producto,int(request.form["producto_id"])); q=int(request.form["cantidad"])
            if q<1 or q>p.stock: raise ValueError("Cantidad inválida o stock insuficiente.")
            total=p.precio*q; v=Venta(total=total,metodo_pago=request.form.get("metodo","Efectivo"),cliente_id=int(request.form["cliente_id"]) if request.form.get("cliente_id") else None,usuario_id=current_user.id)
            db.session.add(v); db.session.flush()
            db.session.add(DetalleVenta(venta_id=v.id,producto_id=p.id,cantidad=q,precio_unitario=p.precio,subtotal=total)); p.stock-=q
            db.session.commit(); flash("Venta registrada y stock actualizado.","success"); return redirect(url_for("main.ventas"))
        except Exception as e: db.session.rollback(); flash(str(e) or "No se pudo registrar la venta.","danger")
    return render_template("sale_form.html",productos=ps,clientes=cs)

@main.route("/pedidos")
@login_required
def pedidos(): return render_template("orders.html",items=Pedido.query.order_by(Pedido.fecha_pedido.desc()).all())
@main.route("/pedidos/nuevo",methods=["GET","POST"])
@login_required
def pedido_nuevo():
    ps=Producto.query.filter_by(activo=True).all(); cs=Cliente.query.all()
    if request.method=="POST":
        try:
            p=db.get_or_404(Producto,int(request.form["producto_id"])); q=int(request.form["cantidad"])
            if q<1: raise ValueError("La cantidad debe ser positiva.")
            v=Pedido(fecha_entrega=datetime.strptime(request.form["fecha_entrega"],"%Y-%m-%d").date(),descripcion=request.form.get("descripcion",""),total=p.precio*q,cliente_id=int(request.form["cliente_id"]),usuario_id=current_user.id)
            db.session.add(v); db.session.flush()
            db.session.add(DetallePedido(pedido_id=v.id,producto_id=p.id,cantidad=q,precio_unitario=p.precio,subtotal=v.total))
            db.session.commit(); flash("Pedido registrado.","success"); return redirect(url_for("main.pedidos"))
        except Exception as e: db.session.rollback(); flash(str(e) or "No se pudo guardar.","danger")
    return render_template("order_form.html",productos=ps,clientes=cs)
@main.post("/pedidos/<int:id>/estado")
@login_required
def pedido_estado(id):
    p=db.get_or_404(Pedido,id); estado=request.form.get("estado")
    if estado not in ["Pendiente","Preparando","Listo","Entregado","Cancelado"]: abort(400)
    p.estado=estado; db.session.commit(); flash("Estado actualizado.","success"); return redirect(url_for("main.pedidos"))
@main.route("/pedidos/<int:id>/pagos",methods=["GET","POST"])
@login_required
def pagos(id):
    p=db.get_or_404(Pedido,id); pagado=sum((x.monto for x in p.pagos),Decimal("0")); saldo=p.total-pagado
    if request.method=="POST":
        try:
            monto=Decimal(request.form["monto"])
            if monto<=0 or monto>saldo: raise ValueError("Monto fuera del saldo pendiente.")
            db.session.add(Pago(pedido_id=p.id,monto=monto,metodo=request.form.get("metodo","Efectivo"),observacion=request.form.get("observacion","")))
            db.session.commit(); flash("Pago registrado.","success"); return redirect(url_for("main.pagos",id=id))
        except Exception as e: db.session.rollback(); flash(str(e) or "Pago inválido.","danger")
    return render_template("payments.html",pedido=p,pagado=pagado,saldo=saldo)

@main.route("/reportes")
@login_required
def reportes():
    total=db.session.query(func.coalesce(func.sum(Venta.total),0)).scalar()
    top=db.session.query(Producto.nombre,func.sum(DetalleVenta.cantidad)).join(DetalleVenta).group_by(Producto.id).order_by(func.sum(DetalleVenta.cantidad).desc()).limit(5).all()
    return render_template("reports.html",total=total,nventas=Venta.query.count(),npedidos=Pedido.query.count(),top=top)

@main.app_errorhandler(403)
def forbidden(e): return render_template("error.html",code=403,message="No tienes permiso para acceder a esta sección."),403
@main.app_errorhandler(404)
def missing(e): return render_template("error.html",code=404,message="La página solicitada no existe."),404
