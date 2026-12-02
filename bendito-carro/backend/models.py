from datetime import datetime, timedelta, timezone

from sqlalchemy import String, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


def agora():
    return datetime.now(timezone.utc)


def daqui_7_dias():
    return agora() + timedelta(days=7)


class Carro(Base):
    __tablename__ = "carros"

    id: Mapped[int] = mapped_column(primary_key=True)
    modelo: Mapped[str] = mapped_column(String(100))
    ano: Mapped[int]
    fornecedor: Mapped[str] = mapped_column(String(100))

    preco_custo: Mapped[float]
    margem: Mapped[float] = mapped_column(default=0)
    preco_final: Mapped[float]

    texto_anuncio: Mapped[str | None] = mapped_column(Text)
    caminho_imagem: Mapped[str | None] = mapped_column(String(255))

    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)
    expira_em: Mapped[datetime] = mapped_column(DateTime, default=daqui_7_dias)