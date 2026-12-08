from decimal import Decimal
from .extensions import db
from .models import Rol,Usuario,Categoria,Producto,Cliente

def seed():
    if Rol.query.first(): return
    admin=Rol(nombre="Administrador",descripcion="Control total")
    vendedor=Rol(nombre="Vendedor",descripcion="Ventas y pedidos")
    db.session.add_all([admin,vendedor]); db.session.flush()
    u=Usuario(nombre="Administrador",username="admin",email="admin@pasteleria.com",rol=admin)
    u.set_password("Admin123*")
    v=Usuario(nombre="Vendedor Demo",username="vendedor",email="vendedor@pasteleria.com",rol=vendedor)
    v.set_password("Vendedor123*")
    cat1=Categoria(nombre="Tortas",descripcion="Tortas y pasteles")
    cat2=Categoria(nombre="Postres",descripcion="Postres individuales")
    db.session.add_all([u,v,cat1,cat2]); db.session.flush()
    db.session.add_all([
      Producto(nombre="Torta de chocolate",precio=Decimal("85"),stock=10,categoria=cat1),
      Producto(nombre="Cheesecake",precio=Decimal("95"),stock=6,categoria=cat1),
      Producto(nombre="Brownies x6",precio=Decimal("30"),stock=20,categoria=cat2),
      Cliente(nombre="María López",telefono="70012345",email="maria@example.com"),
      Cliente(nombre="Juan Pérez",telefono="70123456",email="juan@example.com")
    ])
    db.session.commit()
