from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from .extensions import db, login_manager

class Rol(db.Model):
    __tablename__="roles"
    id=db.Column(db.Integer,primary_key=True)
    nombre=db.Column(db.String(40),unique=True,nullable=False)
    descripcion=db.Column(db.String(150))
    usuarios=db.relationship("Usuario",back_populates="rol")

class Usuario(UserMixin,db.Model):
    __tablename__="usuarios"
    id=db.Column(db.Integer,primary_key=True)
    nombre=db.Column(db.String(100),nullable=False)
    username=db.Column(db.String(50),unique=True,nullable=False)
    email=db.Column(db.String(120),unique=True,nullable=False)
    password_hash=db.Column(db.String(255),nullable=False)
    activo=db.Column(db.Boolean,default=True,nullable=False)
    rol_id=db.Column(db.Integer,db.ForeignKey("roles.id"),nullable=False)
    rol=db.relationship("Rol",back_populates="usuarios")
    def set_password(self,p): self.password_hash=generate_password_hash(p)
    def check_password(self,p): return check_password_hash(self.password_hash,p)

@login_manager.user_loader
def load_user(uid): return db.session.get(Usuario,int(uid))

class Categoria(db.Model):
    __tablename__="categorias"
    id=db.Column(db.Integer,primary_key=True)
    nombre=db.Column(db.String(80),unique=True,nullable=False)
    descripcion=db.Column(db.String(200))
    productos=db.relationship("Producto",back_populates="categoria")

class Producto(db.Model):
    __tablename__="productos"
    id=db.Column(db.Integer,primary_key=True)
    nombre=db.Column(db.String(120),nullable=False)
    descripcion=db.Column(db.String(250))
    precio=db.Column(db.Numeric(10,2),nullable=False)
    stock=db.Column(db.Integer,default=0,nullable=False)
    activo=db.Column(db.Boolean,default=True,nullable=False)
    categoria_id=db.Column(db.Integer,db.ForeignKey("categorias.id"),nullable=False)
    categoria=db.relationship("Categoria",back_populates="productos")

class Cliente(db.Model):
    __tablename__="clientes"
    id=db.Column(db.Integer,primary_key=True)
    nombre=db.Column(db.String(120),nullable=False)
    telefono=db.Column(db.String(30))
    email=db.Column(db.String(120))
    direccion=db.Column(db.String(200))

class Venta(db.Model):
    __tablename__="ventas"
    id=db.Column(db.Integer,primary_key=True)
    fecha=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
    total=db.Column(db.Numeric(10,2),nullable=False)
    metodo_pago=db.Column(db.String(30),default="Efectivo")
    cliente_id=db.Column(db.Integer,db.ForeignKey("clientes.id"))
    usuario_id=db.Column(db.Integer,db.ForeignKey("usuarios.id"),nullable=False)
    cliente=db.relationship("Cliente")
    usuario=db.relationship("Usuario")
    detalles=db.relationship("DetalleVenta",back_populates="venta",cascade="all,delete-orphan")

class DetalleVenta(db.Model):
    __tablename__="detalle_ventas"
    id=db.Column(db.Integer,primary_key=True)
    venta_id=db.Column(db.Integer,db.ForeignKey("ventas.id"),nullable=False)
    producto_id=db.Column(db.Integer,db.ForeignKey("productos.id"),nullable=False)
    cantidad=db.Column(db.Integer,nullable=False)
    precio_unitario=db.Column(db.Numeric(10,2),nullable=False)
    subtotal=db.Column(db.Numeric(10,2),nullable=False)
    venta=db.relationship("Venta",back_populates="detalles")
    producto=db.relationship("Producto")

class Pedido(db.Model):
    __tablename__="pedidos"
    id=db.Column(db.Integer,primary_key=True)
    fecha_pedido=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
    fecha_entrega=db.Column(db.Date,nullable=False)
    descripcion=db.Column(db.String(250))
    estado=db.Column(db.String(30),default="Pendiente",nullable=False)
    total=db.Column(db.Numeric(10,2),nullable=False)
    cliente_id=db.Column(db.Integer,db.ForeignKey("clientes.id"),nullable=False)
    usuario_id=db.Column(db.Integer,db.ForeignKey("usuarios.id"),nullable=False)
    cliente=db.relationship("Cliente")
    usuario=db.relationship("Usuario")
    detalles=db.relationship("DetallePedido",back_populates="pedido",cascade="all,delete-orphan")
    pagos=db.relationship("Pago",back_populates="pedido",cascade="all,delete-orphan")

class DetallePedido(db.Model):
    __tablename__="detalle_pedidos"
    id=db.Column(db.Integer,primary_key=True)
    pedido_id=db.Column(db.Integer,db.ForeignKey("pedidos.id"),nullable=False)
    producto_id=db.Column(db.Integer,db.ForeignKey("productos.id"),nullable=False)
    cantidad=db.Column(db.Integer,nullable=False)
    precio_unitario=db.Column(db.Numeric(10,2),nullable=False)
    subtotal=db.Column(db.Numeric(10,2),nullable=False)
    pedido=db.relationship("Pedido",back_populates="detalles")
    producto=db.relationship("Producto")

class Pago(db.Model):
    __tablename__="pagos"
    id=db.Column(db.Integer,primary_key=True)
    pedido_id=db.Column(db.Integer,db.ForeignKey("pedidos.id"),nullable=False)
    fecha=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
    monto=db.Column(db.Numeric(10,2),nullable=False)
    metodo=db.Column(db.String(30),default="Efectivo")
    observacion=db.Column(db.String(200))
    pedido=db.relationship("Pedido",back_populates="pagos")
