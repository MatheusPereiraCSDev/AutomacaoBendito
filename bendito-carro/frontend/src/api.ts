const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export type Carro = {
  id: number;
  modelo: string;
  ano: number;
  fornecedor: string;
  preco_custo: number;
  margem: number;
  preco_final: number;
  texto_anuncio: string | null;
  caminho_imagem: string | null;
  criado_em: string;
  expira_em: string;
};

export type AnuncioGerado = {
  id: number;
  anuncio: string;
  preco_final: number;
};

// Faz a requisição e transforma erros do back-end em mensagens legíveis
async function pedir<T>(caminho: string, opcoes?: RequestInit): Promise<T> {
  let resposta: Response;

  try {
    resposta = await fetch(`${API_URL}${caminho}`, {
      headers: { "Content-Type": "application/json" },
      ...opcoes,
    });
  } catch {
    throw new Error("Não foi possível conectar ao servidor. Ele está ligado?");
  }

  if (!resposta.ok) {
    let mensagem = "Algo deu errado. Tente novamente.";

    try {
      const corpo = await resposta.json();
      if (typeof corpo.detail === "string") {
        mensagem = corpo.detail;
      }
    } catch {
      // resposta sem JSON: mantém a mensagem padrão
    }

    throw new Error(mensagem);
  }

  return resposta.json() as Promise<T>;
}

export function gerarAnuncio(informacoes: string, margem: number) {
  return pedir<AnuncioGerado>("/anuncios/gerar", {
    method: "POST",
    body: JSON.stringify({ informacoes, margem }),
  });
}

export function gerarNovamente(carroId: number, textoCarro: string) {
  return pedir<Carro>(`/carros/${carroId}/anuncio`, {
    method: "POST",
    body: JSON.stringify({ texto_carro: textoCarro }),
  });
}

export function listarCarros() {
  return pedir<Carro[]>("/carros");
}

export async function enviarImagem(id: number, arquivo: File): Promise<void> {
  const formulario = new FormData();
  formulario.append("arquivo", arquivo); // o nome do campo precisa ser "arquivo"

  // Não defina Content-Type: o navegador coloca sozinho
  const resposta = await fetch(`${API_URL}/carros/${id}/imagem`, {
    method: "POST",
    body: formulario,
  });

  if (!resposta.ok) {
    const dados = await resposta.json().catch(() => ({}));
    throw new Error(
      typeof dados.detail === "string"
        ? dados.detail
        : "Não foi possível enviar a imagem."
    );
  }
}