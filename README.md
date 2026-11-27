# Pipeline de Segmentação de Placas + OCR (Tesseract x EasyOCR)

Trabalho de Processamento de Imagens: detectar e extrair placas Mercosul das imagens do dataset e comparar o reconhecimento de caracteres feito pelo **Tesseract** e pelo **EasyOCR** usando o mesmo pipeline.

## Estrutura

```
dataset/                  imagens das placas (1.JPG ... 20.JPG) + gabarito.txt
src/
  segmentacao.py          detecção, retificação, segmentação dos caracteres e pré-processamento
  utils.py                limpeza do texto, correção do formato Mercosul, salvar .txt
  extrair_placas.py       salva as imagens de cada etapa da segmentação
  pipeline_tesseract.py   pipeline completo com Tesseract
  pipeline_easyocr.py     pipeline completo com EasyOCR
  comparar.py             compara os dois pipelines com o gabarito
resultados/
  placas/                 imagens intermediárias de cada placa
  tesseract/              resultados_tesseract.txt e resultados_tesseract_variantes.txt
  easyocr/                resultados_easyocr.txt e resultados_easyocr_variantes.txt
  comparacao.txt          tabela de comparação
```

## Como rodar

### 1. Pré-requisitos

- **Python 3.10 ou mais novo** (testado no 3.14)
- **Git**
- **Tesseract OCR** — é um programa separado, não vem pelo `pip`:
  - **Windows:** baixar o instalador em https://github.com/UB-Mannheim/tesseract/wiki ou rodar
    ```
    winget install UB-Mannheim.TesseractOCR
    ```
    Pode deixar o caminho padrão (`C:\Program Files\Tesseract-OCR`), o script já procura lá.
  - **Linux (Ubuntu/Debian):** `sudo apt install tesseract-ocr`
  - **Mac:** `brew install tesseract`

  Para conferir: `tesseract --version` (no Windows, se não reconhecer o comando, tudo bem, o script usa o caminho padrão).

### 2. Baixar o projeto

```bash
git clone https://github.com/gabrieldevaraujo/Prova-Pipeline.git
cd Prova-Pipeline
```

### 3. Criar o ambiente virtual e instalar as dependências

O `.venv` não vai no repositório (tem mais de 1 GB e só funciona na máquina onde foi criado), então ele é criado na hora:

**Windows (PowerShell ou CMD):**
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**Linux / Mac:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> O EasyOCR instala o PyTorch junto, então a instalação demora alguns minutos.
> Se o PowerShell bloquear o `activate`, rode antes: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### 4. Rodar

Sempre a partir da pasta raiz do projeto, com o ambiente ativado:

```bash
python src/extrair_placas.py       # salva as imagens de cada etapa em resultados/placas/
python src/pipeline_tesseract.py   # gera resultados/tesseract/*.txt
python src/pipeline_easyocr.py     # gera resultados/easyocr/*.txt
python src/comparar.py             # gera resultados/comparacao.txt
```

- Na primeira execução o EasyOCR **baixa o modelo** (~100 MB), precisa de internet.
- O EasyOCR roda em CPU, leva uns minutos para as 20 imagens. Avisos (`Warning`) do PyTorch podem aparecer e podem ser ignorados.
- Os `.txt` de resultado já estão no repositório; rodar de novo só sobrescreve com os mesmos resultados.

## Pipeline

### 1. Detecção da placa
Todas as placas são Mercosul, com a **faixa azul** no topo, que foi usada como pista principal:

1. Conversão para HSV e máscara de azul (`H 100-125`, saturação alta). O V mínimo é baixo (40) porque em algumas fotos a faixa está escura/sombreada.
2. Fechamento morfológico horizontal para juntar os pedaços da faixa (letras "BRASIL" e bandeira quebram a máscara).
3. Contornos + `minAreaRect`: fica só o que é bem mais largo que alto (proporção 5 a 45).
4. A partir da faixa (largura e ângulo), a placa é estendida para baixo.
5. Cada candidato é **validado** procurando caracteres embaixo da faixa (passo 3). Isso descarta lataria azul, para-choque etc.

Primeiro tenta com saturação ≥ 150; se não achar, tenta com ≥ 100. Se não houver azul nenhum, tem um fallback com Canny + contornos de 4 lados (método visto em aula).

### 2. Retificação
`getPerspectiveTransform` + `warpPerspective` para deixar a placa reta em 600x195.

### 3. Segmentação dos caracteres
- Limiar adaptativo invertido (aguenta sombra na placa);
- Componentes conectados filtrados por tamanho;
- Ficam só os componentes alinhados na mesma linha (altura e centro perto da mediana).

As caixas dos caracteres definem a altura da ROI. A largura é a da placa, tirando o "BR".

### 4. Pré-processamento (variantes testadas)
| variante | o que faz |
|---|---|
| `cinza` | só tons de cinza, redimensionado para 120 px de altura |
| `otsu` | mediana 5x5 (tira a marca d'água) + Otsu |
| `adaptativo` | mediana + limiar adaptativo gaussiano |
| `clahe_otsu` | mediana + equalização CLAHE + Otsu |
| `sem_sombra` | fundo estimado por fechamento 25x25, divide a imagem pelo fundo e aplica Otsu (remove sombra) |

Nos binarizados ainda é feita uma abertura 3x3 (fecha os furinhos da marca d'água) e a remoção de componentes que encostam na borda (restos da moldura).

### 5. OCR
- **Tesseract**: `--psm 7` (uma linha), whitelist `A-Z0-9`, borda branca em volta, confiança média das palavras.
- **EasyOCR**: `Reader(["en"])` com `allowlist A-Z0-9`, junta os pedaços da esquerda pra direita.

Cada variante é lida e a escolhida é a que dá formato Mercosul válido com maior confiança (o gabarito **não** é usado nessa escolha).

### 6. Pós-processamento
Formato Mercosul = `LLLNLNN`. Nas posições de letra troca `0→O, 1→I, 8→B, 5→S...` e nas de número o contrário.

## Resultados

Saída completa em [resultados/comparacao.txt](resultados/comparacao.txt).

| imagem | gabarito | Tesseract | EasyOCR |
|---|---|---|---|
| 1 | IFA1T95 | IFA1T95 ✔ | IFA1T95 ✔ |
| 2 | NEV1C08 | NEV2C08 | NEV1C08 ✔ |
| 3 | IYZ2Z18 | LYZ2Z18 | IVZ2Z18 |
| 4 | QOW9N47 | QOW9N47 ✔ | QOW9N47 ✔ |
| 5 | USQ0T32 | USQ6O73 | USQ0T32 ✔ |
| 6 | TYL3X75 | TYL3X75 ✔ | TYL3X75 ✔ |
| 7 | GXQ2J95 | GXQ2I95 | GXQ2J95 ✔ |
| 8 | XHY6U29 | XHY6U29 ✔ | XHY6U29 ✔ |
| 9 | AOA4J16 | AQA4J16 | AOA4J16 ✔ |
| 10 | PDU7G22 | PBU7E22 | PDU7G22 ✔ |
| 11 | MNL3U98 | MNL5U98 | MNL3U98 ✔ |
| 12 | JET7G88 | JET7G88 ✔ | JET7G88 ✔ |
| 13 | ABP8Q89 | ABP5Q39 | ABP8O89 |
| 14 | PHI8H00 | PHL8H66 | PHI8H00 ✔ |
| 15 | THY7E19 | THY7E19 ✔ | THY2E19 |
| 16 | UHK5O55 | UHK5O55 ✔ | UHK5O55 ✔ |
| 17 | NZQ3M77 | NZQ3M77 ✔ | NZQ3M77 ✔ |
| 18 | XDA5E50 | XDA5E56 | XDA5E50 ✔ |
| 19 | ESI4I93 | ESI4I93 ✔ | ESI4I93 ✔ |
| 20 | TGG1D44 | TGG1D46 | TGG1D44 ✔ |

| | Tesseract | EasyOCR |
|---|---|---|
| placas detectadas | 20/20 | 20/20 |
| placas certas (texto bruto) | 6/20 | 8/20 |
| placas certas (com correção de formato) | 9/20 | **17/20** |
| caracteres certos | 122/140 (87,1%) | **137/140 (97,9%)** |

Acertos de cada pré-processamento sozinho (placas certas após correção):

| variante | Tesseract | EasyOCR |
|---|---|---|
| cinza | 4 | 15 |
| otsu | 5 | 11 |
| adaptativo | 2 | 8 |
| clahe_otsu | 7 | 14 |
| sem_sombra | 8 | 11 |

## Análise

- A **segmentação** pela cor da faixa azul achou as 20 placas. A validação pelos caracteres foi o que resolveu os falsos positivos (carros azulados, bandeira, para-choque).
- O **EasyOCR** foi bem melhor nessa fonte. Ele funciona bem até na imagem em cinza, sem binarizar, porque a rede já é treinada com variação de iluminação. O pré-processamento quase não muda o resultado dele (e binarizar às vezes até piora).
- O **Tesseract** depende muito do pré-processamento: a melhor variante (`sem_sombra`) tem o dobro de acertos da imagem em cinza. Ele confunde muito com a fonte da placa Mercosul e com a marca d'água: `D→B`, `G→6/E`, `3→5`, `8→3`, `I→L`, `J→I`.
- A **correção pelo formato** Mercosul ajudou os dois (troca de `0/O`, `1/I`, `5/S`), principalmente o EasyOCR (8 → 17). Mas ela não corrige letra trocada por letra (`Y→V`, `Q→O`) nem número por número (`7→2`).
- Em velocidade o Tesseract é bem mais rápido; o EasyOCR em CPU é mais lento e precisa baixar o modelo.
