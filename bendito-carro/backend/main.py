
from contextlib import asynccontextmanager
import re

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.orm import Session

from armazenamento import (
    IMAGENS_DIR,
    TAMANHO_MAXIMO,
    TIPOS_PERMITIDOS,
    apagar_imagem,
    salvar_imagem,
)
from database import Base, engine, get_db
from ia import gerar_anuncio
from limpeza import limpar_expirados
from models import Carro, agora
from schemas import (
    AnuncioGerar,
    AnuncioPedido,
    CarroCriar,
    CarroResposta,
    MargemAtualizar,
)


# Cria as tabelas do banco de dados
Base.metadata.create_all(bind=engine)


# Extrai um campo do texto recebido
def extrair_campo(texto: str, campo: str) -> str:
    padrao = rf"(?im)^\s*{campo}\s*:\s*(.+?)\s*$"
    resultado = re.search(padrao, texto)

    if not resultado:
        raise HTTPException(
            status_code=422,
            detail=f"Campo obrigatório não encontrado: {campo}",
        )

    return resultado.group(1).strip()


# Extrai e converte o preço de custo
def extrair_preco(texto: str) -> float:
    valor = extrair_campo(texto, r"preço\s+de\s+custo")

    valor = re.sub(r"(?i)R\$\s*", "", valor)
    valor = valor.replace(".", "").replace(",", ".")
    valor = re.sub(r"\s", "", valor)

    try:
        preco = float(valor)
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail="Preço de custo inválido.",
        )

    if preco <= 0:
        raise HTTPException(
            status_code=422,
            detail="O preço de custo deve ser maior que zero.",
        )

    return preco


# Limpeza automática dos carros expirados
@asynccontextmanager
async def lifespan(app: FastAPI):
    limpar_expirados()

    agendador = BackgroundScheduler()
    agendador.add_job(limpar_expirados, "interval", hours=6)
    agendador.start()

    yield

    agendador.shutdown()


# Configuração da aplicação
app = FastAPI(
    title="Bendito Carro",
    lifespan=lifespan,
)

app.mount(
    "/imagens",
    StaticFiles(directory=IMAGENS_DIR),
    name="imagens",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


# Rota inicial
@app.get("/")
def raiz():
    return {"status": "ok"}


# Cadastrar um carro
@app.post("/carros", response_model=CarroResposta)
def cadastrar_carro(
    dados: CarroCriar,
    db: Session = Depends(get_db),
):
    carro = Carro(
        modelo=dados.modelo,
        ano=dados.ano,
        fornecedor=dados.fornecedor,
        preco_custo=dados.preco_custo,
        margem=dados.margem,
        preco_final=dados.preco_custo + dados.margem,
    )

    db.add(carro)
    db.commit()
    db.refresh(carro)

    return carro


# Listar histórico de carros
@app.get("/carros", response_model=list[CarroResposta])
def listar_carros(db: Session = Depends(get_db)):
    consulta = (
        select(Carro)
        .where(Carro.expira_em > agora())
        .order_by(Carro.criado_em.desc())
    )

    return db.scalars(consulta).all()


# Gerar anúncio e cadastrar o veículo
@app.post("/anuncios/gerar")
def gerar_anuncio_novo(
    dados: AnuncioGerar,
    db: Session = Depends(get_db),
):
    texto = dados.informacoes

    # Extrai os dados do veículo
    modelo = extrair_campo(texto, "modelo")
    fornecedor = extrair_campo(texto, "fornecedor")

    # Aceita ano no formato 2010 ou 2010/2011
    ano_texto = extrair_campo(texto, "ano")
    resultado_ano = re.match(r"^\s*(\d{4})", ano_texto)

    if not resultado_ano:
        raise HTTPException(
            status_code=422,
            detail="Ano do veículo inválido.",
        )

    ano = int(resultado_ano.group(1))

    if ano < 1886 or ano > agora().year + 1:
        raise HTTPException(
            status_code=422,
            detail="Ano do veículo fora do intervalo permitido.",
        )

    preco_custo = extrair_preco(texto)

    # Calcula o preço final
    preco_final = preco_custo + dados.margem

    # Gera o anúncio com a IA
    try:
        anuncio = gerar_anuncio(texto, preco_final)

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Não foi possível gerar o anúncio agora. Tente novamente.",
        )

    # Salva o veículo no PostgreSQL
    carro = Carro(
        modelo=modelo,
        ano=ano,
        fornecedor=fornecedor,
        preco_custo=preco_custo,
        margem=dados.margem,
        preco_final=preco_final,
        texto_anuncio=anuncio,
    )

    try:
        db.add(carro)
        db.commit()
        db.refresh(carro)

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Não foi possível salvar o veículo.",
        )

    return {
        "anuncio": carro.texto_anuncio,
        "preco_final": carro.preco_final,
    }


# Alterar a margem de um carro
@app.patch(
    "/carros/{carro_id}/margem",
    response_model=CarroResposta,
)
def alterar_margem(
    carro_id: int,
    dados: MargemAtualizar,
    db: Session = Depends(get_db),
):
    carro = db.get(Carro, carro_id)

    if carro is None:
        raise HTTPException(
            status_code=404,
            detail="Carro não encontrado.",
        )

    carro.margem = dados.margem
    carro.preco_final = carro.preco_custo + dados.margem

    db.commit()
    db.refresh(carro)

    return carro


# Gerar novamente o anúncio de um carro existente
@app.post(
    "/carros/{carro_id}/anuncio",
    response_model=CarroResposta,
)
def gerar_anuncio_do_carro(
    carro_id: int,
    dados: AnuncioPedido,
    db: Session = Depends(get_db),
):
    carro = db.get(Carro, carro_id)

    if carro is None:
        raise HTTPException(
            status_code=404,
            detail="Carro não encontrado.",
        )

    try:
        carro.texto_anuncio = gerar_anuncio(
            dados.texto_carro,
            carro.preco_final,
        )

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Não foi possível gerar o anúncio agora. Tente de novo.",
        )

    db.commit()
    db.refresh(carro)

    return carro


# Enviar imagem de um carro
@app.post(
    "/carros/{carro_id}/imagem",
    response_model=CarroResposta,
)
async def enviar_imagem(
    carro_id: int,
    arquivo: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    carro = db.get(Carro, carro_id)

    if carro is None:
        raise HTTPException(
            status_code=404,
            detail="Carro não encontrado.",
        )

    if arquivo.content_type not in TIPOS_PERMITIDOS:
        raise HTTPException(
            status_code=415,
            detail="Envie uma imagem JPG, PNG ou WEBP.",
        )

    conteudo = await arquivo.read()

    if len(conteudo) > TAMANHO_MAXIMO:
        raise HTTPException(
            status_code=413,
            detail="A imagem passa de 5 MB.",
        )

    apagar_imagem(carro.caminho_imagem)

    carro.caminho_imagem = salvar_imagem(
        carro.id,
        conteudo,
        arquivo.content_type,
    )

    db.commit()
    db.refresh(carro)

    return carro
