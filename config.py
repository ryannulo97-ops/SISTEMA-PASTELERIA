import os
class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "cambia-esta-clave-antes-de-publicar")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///pasteleria.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
