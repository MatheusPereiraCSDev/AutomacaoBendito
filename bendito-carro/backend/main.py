from fastapi import Depends, FastAPI, HTTPException  # type: ignore[reportMissingImports]
from sqlalchemy import select  # type: ignore[reportMissingImports]
from sqlalchemy.orm import Session  # type: ignore[reportMissingImports]


from database import Base, engine, get_db
from models import Carro
from schemas import AnuncioPedido, CarroCriar, CarroResposta, MargemAtualizar
from ia import gerar_anuncio

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Bendito Carro")


@app.get("/")
def raiz():
    return {"status": "ok"}


@app.post("/carros", response_model=CarroResposta)
def cadastrar_carro(dados: CarroCriar, db: Session = Depends(get_db)):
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


@app.get("/carros", response_model=list[CarroResposta])
def listar_carros(db: Session = Depends(get_db)):
    return db.scalars(select(Carro).order_by(Carro.criado_em.desc())).all()


@app.patch("/carros/{carro_id}/margem", response_model=CarroResposta)
def alterar_margem(carro_id: int, dados: MargemAtualizar, db: Session = Depends(get_db)):
    carro = db.get(Carro, carro_id)
    if carro is None:
        raise HTTPException(status_code=404, detail="Carro não encontrado")

    carro.margem = dados.margem
    carro.preco_final = carro.preco_custo + dados.margem
    db.commit()
    db.refresh(carro)
    return carro

@app.post("/carros/{carro_id}/anuncio", response_model=CarroResposta)
def gerar_anuncio_do_carro(carro_id: int, dados: AnuncioPedido, db: Session = Depends(get_db)):
    carro = db.get(Carro, carro_id)
    if carro is None:
        raise HTTPException(status_code=404, detail="Carro não encontrado")

    try:
        carro.texto_anuncio = gerar_anuncio(dados.texto_carro, carro.preco_final)
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Não foi possível gerar o anúncio agora. Tente de novo.",
        )

    db.commit()
    db.refresh(carro)
    return carro