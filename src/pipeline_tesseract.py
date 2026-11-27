import os
import cv2
import pytesseract

from segmentacao import extrair_placa, preprocessar
from utils import listar_imagens, limpar, corrigir_formato, escolher_melhor, salvar_resultados

# caminho padrao do instalador no Windows
CAMINHO_WIN = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if os.path.exists(CAMINHO_WIN):
    pytesseract.pytesseract.tesseract_cmd = CAMINHO_WIN

# psm 7 = uma linha de texto
CONFIG = "--oem 3 --psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def ler_tesseract(img):
    dados = pytesseract.image_to_data(img, config=CONFIG, output_type=pytesseract.Output.DICT)
    texto, confs = "", []
    for palavra, conf in zip(dados["text"], dados["conf"]):
        if palavra.strip():
            texto += palavra
            confs.append(float(conf))
    conf = sum(confs) / len(confs) / 100 if confs else 0.0
    return limpar(texto), conf


def main():
    finais, todas = [], []
    for caminho in listar_imagens():
        img = cv2.imread(str(caminho))
        _, placa, roi = extrair_placa(img)
        if roi is None:
            print(caminho.name, "-> placa nao encontrada")
            finais.append((caminho.name, ("nenhuma", "", 0.0)))
            continue

        leituras = []
        for variante, imagem in preprocessar(roi).items():
            # borda branca ajuda o tesseract
            imagem = cv2.copyMakeBorder(imagem, 15, 15, 15, 15, cv2.BORDER_CONSTANT, value=255)
            texto, conf = ler_tesseract(imagem)
            leituras.append((variante, texto, conf))
            todas.append((caminho.name, variante, texto, conf))

        melhor = escolher_melhor(leituras)
        finais.append((caminho.name, melhor))
        print(f"{caminho.name:7} {melhor[1]:10} -> {corrigir_formato(melhor[1]):8} ({melhor[0]}, {melhor[2]:.2f})")

    salvar_resultados("tesseract", finais, todas)


if __name__ == "__main__":
    main()
