from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from banco_dados import SessaoLocal, UtilizadorDB, TrabalhadorDB
from math import radians, sin, cos, sqrt, atan2
import os
import uuid

app = FastAPI(title="WorkGB Backend")

# Permite que o app Flutter se conecte ao backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pasta para guardar fotos
PASTA_FOTOS = "fotos"
os.makedirs(PASTA_FOTOS, exist_ok=True)

# ---------- MODELOS ----------

class DadosCadastro(BaseModel):
    nome_usuario: str
    email_usuario: str
    telefone_usuario: str
    senha_usuario: str
    lat: float
    lng: float

class DadosLogin(BaseModel):
    email_ou_telefone: str
    senha_usuario: str

# ---------- FUNÇÕES AUXILIARES ----------

def calcular_distancia(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371
    dlat = radians(lat2 - lat1)
    dlng = radians(lng2 - lng1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return round(R * c, 2)

# ---------- ROTAS ----------

@app.get("/")
def raiz():
    return {"mensagem": "Backend WorkGB a funcionar!"}

@app.get("/api/fotos/{nome_ficheiro}")
def obter_foto(nome_ficheiro: str):
    from fastapi.responses import FileResponse
    caminho = os.path.join(PASTA_FOTOS, nome_ficheiro)
    if os.path.exists(caminho):
        return FileResponse(caminho)
    raise HTTPException(status_code=404, detail="Foto não encontrada")

# ---------- CADASTRO ----------

@app.post("/api/cadastro")
def cadastrar_utilizador(dados: DadosCadastro):
    sessao = SessaoLocal()
    
    if sessao.query(UtilizadorDB).filter_by(email_usuario=dados.email_usuario).first():
        sessao.close()
        raise HTTPException(status_code=400, detail="Este email já está registado")
    
    if sessao.query(UtilizadorDB).filter_by(telefone_usuario=dados.telefone_usuario).first():
        sessao.close()
        raise HTTPException(status_code=400, detail="Este telefone já está registado")
    
    novo = UtilizadorDB(
        nome_usuario=dados.nome_usuario,
        email_usuario=dados.email_usuario,
        telefone_usuario=dados.telefone_usuario,
        senha_usuario=dados.senha_usuario,
        lat=dados.lat,
        lng=dados.lng
    )
    
    sessao.add(novo)
    sessao.commit()
    sessao.refresh(novo)
    
    resposta = {
        "usuario": {
            "id": str(novo.id),
            "nome_usuario": novo.nome_usuario,
            "email_usuario": novo.email_usuario,
            "telefone_usuario": novo.telefone_usuario,
            "foto_usuario": novo.foto_usuario,
            "tipo_usuario": novo.tipo_usuario,
            "lat": novo.lat,
            "lng": novo.lng
        }
    }
    
    sessao.close()
    return JSONResponse(status_code=201, content=resposta)

# ---------- LOGIN ----------

@app.post("/api/login")
def login_utilizador(dados: DadosLogin):
    sessao = SessaoLocal()
    
    usuario = sessao.query(UtilizadorDB).filter(
        (UtilizadorDB.email_usuario == dados.email_ou_telefone) |
        (UtilizadorDB.telefone_usuario == dados.email_ou_telefone)
    ).first()
    
    if not usuario:
        sessao.close()
        raise HTTPException(status_code=404, detail="Utilizador não encontrado")
    
    if usuario.senha_usuario != dados.senha_usuario:
        sessao.close()
        raise HTTPException(status_code=401, detail="Senha incorreta")
    
    resposta = {
        "usuario": {
            "id": str(usuario.id),
            "nome_usuario": usuario.nome_usuario,
            "email_usuario": usuario.email_usuario,
            "telefone_usuario": usuario.telefone_usuario,
            "foto_usuario": usuario.foto_usuario,
            "tipo_usuario": usuario.tipo_usuario,
            "lat": usuario.lat,
            "lng": usuario.lng
        }
    }
    
    sessao.close()
    return JSONResponse(status_code=200, content=resposta)

# ---------- LISTAR TRABALHADORES ----------

@app.get("/api/trabalhadores")
def listar_trabalhadores(lat: float = 0, lng: float = 0):
    sessao = SessaoLocal()
    trabalhadores = sessao.query(TrabalhadorDB).all()
    
    resultado = []
    for t in trabalhadores:
        distancia = calcular_distancia(lat, lng, t.lat or 0, t.lng or 0) if lat and lng else None
        resultado.append({
            "id": str(t.id),
            "nome_trabalhador": t.nome_trabalhador,
            "profissao_trabalhador": t.profissao_trabalhador,
            "foto_trabalhador": t.foto_trabalhador,
            "descricao_trabalhador": t.descricao_trabalhador,
            "lat": t.lat,
            "lng": t.lng,
            "distancia_km": distancia
        })
    
    sessao.close()
    return {"trabalhadores": resultado}

# ---------- CRIAR TRABALHADOR COM FOTO ----------

@app.post("/api/trabalhadores", status_code=201)
async def criar_trabalhador(
    nome_trabalhador: str = Form(...),
    profissao_trabalhador: str = Form(...),
    descricao_trabalhador: str = Form(""),
    lat: float = Form(0),
    lng: float = Form(0),
    foto: UploadFile = File(None)
):
    sessao = SessaoLocal()
    
    # Guarda a foto se foi enviada
    nome_foto = None
    if foto and foto.filename:
        extensao = os.path.splitext(foto.filename)[1]
        nome_foto = f"{uuid.uuid4()}{extensao}"
        caminho = os.path.join(PASTA_FOTOS, nome_foto)
        with open(caminho, "wb") as f:
            conteudo = await foto.read()
            f.write(conteudo)
    
    novo = TrabalhadorDB(
        nome_trabalhador=nome_trabalhador,
        profissao_trabalhador=profissao_trabalhador,
        foto_trabalhador=nome_foto,
        descricao_trabalhador=descricao_trabalhador,
        lat=lat,
        lng=lng
    )
    
    sessao.add(novo)
    sessao.commit()
    sessao.refresh(novo)
    sessao.close()
    
    return {"mensagem": "Trabalhador adicionado", "id": novo.id, "foto": nome_foto}
# ---------- MEUS CARDS (cards do utilizador logado) ----------

class DadosAtualizarTrabalhador(BaseModel):
    nome_trabalhador: str
    profissao_trabalhador: str
    descricao_trabalhador: str

@app.get("/api/meus-cards/{utilizador_id}")
def meus_cards(utilizador_id: int):
    """Retorna todos os cards criados por um utilizador (pelo nome)"""
    sessao = SessaoLocal()
    
    # Busca o utilizador
    utilizador = sessao.query(UtilizadorDB).filter_by(id=utilizador_id).first()
    if not utilizador:
        sessao.close()
        raise HTTPException(status_code=404, detail="Utilizador não encontrado")
    
    # Busca os trabalhadores com o mesmo nome do utilizador
    trabalhadores = sessao.query(TrabalhadorDB).filter_by(
        nome_trabalhador=utilizador.nome_usuario
    ).all()
    
    resultado = []
    for t in trabalhadores:
        resultado.append({
            "id": str(t.id),
            "nome_trabalhador": t.nome_trabalhador,
            "profissao_trabalhador": t.profissao_trabalhador,
            "foto_trabalhador": t.foto_trabalhador,
            "descricao_trabalhador": t.descricao_trabalhador,
            "lat": t.lat,
            "lng": t.lng,
        })
    
    sessao.close()
    return {"cards": resultado}


@app.put("/api/trabalhadores/{trabalhador_id}")
def atualizar_trabalhador(trabalhador_id: int, dados: DadosAtualizarTrabalhador):
    """Atualiza os dados de um card"""
    sessao = SessaoLocal()
    
    trabalhador = sessao.query(TrabalhadorDB).filter_by(id=trabalhador_id).first()
    if not trabalhador:
        sessao.close()
        raise HTTPException(status_code=404, detail="Card não encontrado")
    
    trabalhador.nome_trabalhador = dados.nome_trabalhador
    trabalhador.profissao_trabalhador = dados.profissao_trabalhador
    trabalhador.descricao_trabalhador = dados.descricao_trabalhador
    
    sessao.commit()
    sessao.close()
    
    return {"mensagem": "Card atualizado com sucesso"}


@app.delete("/api/trabalhadores/{trabalhador_id}")
def eliminar_trabalhador(trabalhador_id: int):
    """Elimina um card"""
    sessao = SessaoLocal()
    
    trabalhador = sessao.query(TrabalhadorDB).filter_by(id=trabalhador_id).first()
    if not trabalhador:
        sessao.close()
        raise HTTPException(status_code=404, detail="Card não encontrado")
    
    # Apaga a foto se existir
    if trabalhador.foto_trabalhador:
        caminho_foto = os.path.join(PASTA_FOTOS, trabalhador.foto_trabalhador)
        if os.path.exists(caminho_foto):
            os.remove(caminho_foto)
    
    sessao.delete(trabalhador)
    sessao.commit()
    sessao.close()
    
    return {"mensagem": "Card eliminado com sucesso"}
# Para compatibilidade com PythonAnywhere
import sys
import os

# Adiciona o diretório atual ao path
sys.path.append(os.path.dirname(__file__))