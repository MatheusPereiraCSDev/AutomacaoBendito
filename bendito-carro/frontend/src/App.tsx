
import { useEffect, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";

type Carro = {
  id: number;
  modelo: string;
  ano: number;
  fornecedor: string;
  preco_final: number;
  expira_em: string;
};

type ResultadoAnuncio = {
  anuncio: string;
  preco_final: number;
};

function formatarPreco(valor: number) {
  return valor.toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
  });
}

function diasRestantes(expiraEm: string) {
  const data = expiraEm.endsWith("Z")
    ? expiraEm
    : `${expiraEm}Z`;

  const fim = new Date(data).getTime();

  if (Number.isNaN(fim)) return 0;

  const dias = Math.ceil(
    (fim - Date.now()) / (1000 * 60 * 60 * 24)
  );

  return Math.max(dias, 0);
}

export default function App() {
  const [carros, setCarros] = useState<Carro[]>([]);
  const [erro, setErro] = useState("");

  const [historicoAberto, setHistoricoAberto] = useState(false);

  const [informacoes, setInformacoes] = useState("");
  const [margem, setMargem] = useState("");

  const [resultado, setResultado] =
    useState<ResultadoAnuncio | null>(null);

  const [carregando, setCarregando] = useState(false);
  const [erroAnuncio, setErroAnuncio] = useState("");
  const [copiado, setCopiado] = useState(false);

  async function carregarCarros() {
    try {
      const resposta = await fetch(`${API}/carros`);

      if (!resposta.ok) {
        throw new Error("Erro ao buscar carros.");
      }

      const dados: Carro[] = await resposta.json();

      setCarros(dados);
      setErro("");
    } catch {
      setErro("Não consegui falar com o servidor. Ele está ligado?");
    }
  }

  useEffect(() => {
    carregarCarros();
  }, []);

  async function gerarAnuncio() {
    if (!informacoes.trim()) {
      setErroAnuncio("Cole as informações do veículo.");
      return;
    }

    if (
      margem.trim() === "" ||
      !Number.isFinite(Number(margem)) ||
      Number(margem) < 0
    ) {
      setErroAnuncio("Informe uma margem válida em reais.");
      return;
    }

    try {
      setCarregando(true);
      setErroAnuncio("");
      setResultado(null);
      setCopiado(false);

      const resposta = await fetch(`${API}/anuncios/gerar`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          informacoes: informacoes,
          margem: Number(margem),
        }),
      });

      if (!resposta.ok) {
        throw new Error("Não foi possível gerar o anúncio.");
      }

      const dados: ResultadoAnuncio = await resposta.json();

      setResultado(dados);

      // Atualiza o histórico após a geração,
      // caso o backend também cadastre o veículo.
      await carregarCarros();

    } catch {
      setErroAnuncio(
        "Erro ao gerar anúncio. Verifique a conexão com o servidor."
      );
    } finally {
      setCarregando(false);
    }
  }

  async function copiarAnuncio() {
    if (!resultado) return;

    const texto = `${resultado.anuncio}\n\n${formatarPreco(
      resultado.preco_final
    )}`;

    try {
      await navigator.clipboard.writeText(texto);
      setCopiado(true);
    } catch {
      setErroAnuncio("Não foi possível copiar o anúncio.");
    }
  }

  return (
    <>
      <header className="topo">
        <h1>Bendito Carro</h1>

        <button
          className="botao-historico"
          onClick={() => {
            setHistoricoAberto(true);
            carregarCarros();
          }}
        >
          Histórico de carros
        </button>
      </header>

      <main className="conteudo">

        <section className="gerador">
          <h2>Gerador de anúncios</h2>

          <p className="descricao">
            Cole as informações do veículo e informe a margem
            desejada para gerar seu anúncio.
          </p>

          <div className="campo">
            <label htmlFor="informacoes">
              Informações do carro
            </label>

            <textarea
              id="informacoes"
              placeholder="Cole aqui as informações do veículo: modelo, ano, quilometragem, opcionais, preço de custo..."
              value={informacoes}
              onChange={(e) => setInformacoes(e.target.value)}
            />
          </div>

          <div className="campo">
            <label htmlFor="margem">
              Margem desejada (R$)
            </label>

            <input
              id="margem"
              type="number"
              min="0"
              step="0.01"
              placeholder="Ex.: 3000"
              value={margem}
              onChange={(e) => setMargem(e.target.value)}
            />
          </div>

          <button
            className="botao-gerar"
            onClick={gerarAnuncio}
            disabled={carregando}
          >
            {carregando
              ? "Gerando anúncio..."
              : "Gerar anúncio com IA"}
          </button>

          {erroAnuncio && (
            <p className="erro">{erroAnuncio}</p>
          )}
        </section>

        {resultado && (
          <section className="resultado">
            <h2>Anúncio gerado</h2>

            <div className="texto-anuncio">
              {resultado.anuncio}
            </div>

            <div className="preco-resultado">
              <span>Preço final</span>

              <strong>
                {formatarPreco(resultado.preco_final)}
              </strong>
            </div>

            <button
              className="botao-copiar"
              onClick={copiarAnuncio}
            >
              {copiado ? "Copiado!" : "Copiar anúncio"}
            </button>
          </section>
        )}

      </main>

      {historicoAberto && (
        <div
          className="modal-fundo"
          onClick={() => setHistoricoAberto(false)}
        >
          <section
            className="modal"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-topo">
              <h2>Histórico de carros</h2>

              <button
                className="botao-fechar"
                onClick={() => setHistoricoAberto(false)}
                aria-label="Fechar histórico"
              >
                ×
              </button>
            </div>

            {erro && <p className="erro">{erro}</p>}

            {!erro && carros.length === 0 && (
              <p className="vazio">
                Nenhum carro no histórico ainda.
              </p>
            )}

            <ul className="lista">
              {carros.map((carro) => (
                <li key={carro.id} className="cartao">
                  <h3>
                    {carro.modelo} {carro.ano}
                  </h3>

                  <p>Fornecedor: {carro.fornecedor}</p>

                  <p className="preco">
                    {formatarPreco(carro.preco_final)}
                  </p>

                  <p>
                    {diasRestantes(carro.expira_em) === 0
                      ? "Expirado"
                      : `Some em ${diasRestantes(
                          carro.expira_em
                        )} dia(s)`}
                  </p>
                </li>
              ))}
            </ul>

            <button
              className="botao-atualizar"
              onClick={carregarCarros}
            >
              Atualizar histórico
            </button>
          </section>
        </div>
      )}
    </>
  );
}
