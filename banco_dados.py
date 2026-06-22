from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker

# Cria o motor do banco de dados SQLite
# O ficheiro workgb.db será criado automaticamente na mesma pasta
engine = create_engine('sqlite:///./workgb.db', connect_args={'check_same_thread': False})

# Base para os modelos
Base = declarative_base()

# Sessão para interagir com o banco
SessaoLocal = sessionmaker(bind=engine)

# ---------- MODELO UTILIZADOR ----------
class UtilizadorDB(Base):
    __tablename__ = 'utilizadores'

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome_usuario = Column(String, nullable=False)
    email_usuario = Column(String, unique=True, nullable=False)
    telefone_usuario = Column(String, unique=True, nullable=False)
    senha_usuario = Column(String, nullable=False)
    foto_usuario = Column(String, nullable=True)
    tipo_usuario = Column(String, nullable=True)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)

# ---------- MODELO TRABALHADOR ----------
class TrabalhadorDB(Base):
    __tablename__ = 'trabalhadores'

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome_trabalhador = Column(String, nullable=False)
    profissao_trabalhador = Column(String, nullable=False)
    foto_trabalhador = Column(String, nullable=True)
    descricao_trabalhador = Column(String, nullable=True)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)

# Cria as tabelas no banco de dados
Base.metadata.create_all(bind=engine)

