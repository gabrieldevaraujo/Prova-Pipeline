import cv2
import numpy as np

# placa Mercosul: 400 x 130 mm
LARG, ALT = 600, 195


def ordenar_cantos(pts):
    pts = pts.reshape(4, 2).astype(np.float32)
    soma = pts.sum(axis=1)
    dif = np.diff(pts, axis=1).ravel()
    return np.float32([pts[np.argmin(soma)], pts[np.argmin(dif)],
                       pts[np.argmax(soma)], pts[np.argmax(dif)]])


def retificar(img, cantos):
    destino = np.float32([[0, 0], [LARG - 1, 0], [LARG - 1, ALT - 1], [0, ALT - 1]])
    m = cv2.getPerspectiveTransform(ordenar_cantos(cantos), destino)
    return cv2.warpPerspective(img, m, (LARG, ALT))


def mascara_azul(img, sat_min):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (100, sat_min, 40), (125, 255, 255))
    # fechamento horizontal junta os pedacos da faixa (letras "BRASIL", bandeira)
    w = img.shape[1]
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, w // 40), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return mask


def cantos_da_placa(cx, cy, w, h, ang):
    # a partir da faixa, estende pra baixo ate a altura da placa
    t = np.deg2rad(ang)
    u = np.array([np.cos(t), np.sin(t)])     # horizontal da placa
    v = np.array([-np.sin(t), np.cos(t)])    # vertical (pra baixo)
    if v[1] < 0:
        v = -v
    alt_placa = w * 130 / 400
    topo = np.array([cx, cy]) - v * h / 2
    return np.array([topo - u * w / 2, topo + u * w / 2,
                     topo + u * w / 2 + v * alt_placa,
                     topo - u * w / 2 + v * alt_placa], dtype=np.float32)


def caixas_caracteres(placa):
    """Segmenta os caracteres da placa retificada por componentes conectados."""
    cinza = cv2.cvtColor(placa, cv2.COLOR_BGR2GRAY)
    cinza = cv2.GaussianBlur(cinza, (5, 5), 0)
    # limiar adaptativo invertido: caractere escuro vira branco, aguenta sombra
    binaria = cv2.adaptiveThreshold(cinza, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                    cv2.THRESH_BINARY_INV, 51, 10)
    n, _, stats, _ = cv2.connectedComponentsWithStats(binaria)
    caixas = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        # filtro por tamanho/proporcao de caractere
        if 30 <= h <= 140 and 6 <= w <= 110 and y > 15 and area > 0.15 * w * h:
            caixas.append((x, y, w, h))
    if not caixas:
        return []
    # mantem so os que estao na mesma linha (altura parecida com a mediana)
    yc = np.median([y + h / 2 for x, y, w, h in caixas])
    hm = np.median([h for x, y, w, h in caixas])
    caixas = [c for c in caixas if abs(c[1] + c[3] / 2 - yc) < 0.3 * hm
              and abs(c[3] - hm) < 0.3 * hm]
    return sorted(caixas)


def detectar_por_faixa_azul(img):
    w_img = img.shape[1]
    # limiar rigido primeiro; o mais fraco so se nao achar nada (faixas desbotadas)
    for sat_min in (150, 100):
        candidatos = []
        mask = mascara_azul(img, sat_min)
        contornos, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for c in contornos:
            (cx, cy), (w, h), ang = cv2.minAreaRect(c)
            if w < h:
                w, h, ang = h, w, ang - 90
            # faixa azul e bem mais larga que alta
            if w < 0.08 * w_img or h == 0 or not 5 <= w / h <= 45:
                continue
            cantos = cantos_da_placa(cx, cy, w, h, ang)
            n_chars = len(caixas_caracteres(retificar(img, cantos)))
            # valida o candidato: precisa ter caracteres embaixo da faixa
            if n_chars >= 4:
                candidatos.append((min(n_chars, 7), w, cantos))
        if candidatos:
            # mais caracteres; empate -> faixa mais larga
            return max(candidatos, key=lambda c: (c[0], c[1]))[2]
    return None


def detectar_por_contorno(img):
    # metodo visto em aula: bordas + quadrilateros com proporcao de placa
    cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    bordas = cv2.Canny(cv2.GaussianBlur(cinza, (5, 5), 0), 60, 160)
    bordas = cv2.dilate(bordas, np.ones((3, 3), np.uint8))
    contornos, _ = cv2.findContours(bordas, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    area_img = img.shape[0] * img.shape[1]
    candidatos = []
    for c in contornos:
        poli = cv2.approxPolyDP(c, 0.025 * cv2.arcLength(c, True), True)
        if len(poli) != 4 or not cv2.isContourConvex(poli):
            continue
        x, y, w, h = cv2.boundingRect(poli)
        area = cv2.contourArea(poli)
        if 2.0 <= w / max(h, 1) <= 5.3 and 0.005 * area_img <= area <= 0.5 * area_img:
            candidatos.append((area, poli))
    if not candidatos:
        return None
    return max(candidatos, key=lambda c: c[0])[1].reshape(4, 2).astype(np.float32)


def detectar_placa(img):
    cantos = detectar_por_faixa_azul(img)
    metodo = "faixa_azul"
    if cantos is None:
        cantos = detectar_por_contorno(img)
        metodo = "contorno"
    return cantos, metodo


def regiao_caracteres(placa):
    caixas = caixas_caracteres(placa)
    if len(caixas) < 4:
        # sem caracteres: corte fixo tirando a faixa azul e o "BR"
        return placa[int(ALT * 0.25):int(ALT * 0.8), int(LARG * 0.07):int(LARG * 0.98)]
    # altura vem dos caracteres, largura da placa (tirando o "BR")
    y0 = min(y for x, y, w, h in caixas)
    y1 = max(y + h for x, y, w, h in caixas)
    m = (y1 - y0) // 6
    return placa[max(y0 - m, 0):min(y1 + m, ALT), int(LARG * 0.07):int(LARG * 0.99)]


def preprocessar(roi):
    """Gera variantes de pre-processamento para testar no OCR."""
    cinza = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    # padroniza a altura (placas pequenas ficam com letras maiores)
    escala = 120 / cinza.shape[0]
    cinza = cv2.resize(cinza, None, fx=escala, fy=escala, interpolation=cv2.INTER_CUBIC)
    # mediana tira a marca d'agua pontilhada que fica dentro das letras
    mediana = cv2.medianBlur(cinza, 5)
    _, otsu = cv2.threshold(mediana, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    adapt = cv2.adaptiveThreshold(mediana, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                  cv2.THRESH_BINARY, 61, 15)

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(mediana)
    _, clahe_otsu = cv2.threshold(clahe, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # remove sombra: fechamento estima o fundo (some com as letras), depois divide
    fundo = cv2.morphologyEx(mediana, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    norm = cv2.divide(mediana, fundo, scale=255)
    _, norm_otsu = cv2.threshold(norm, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    variantes = {"otsu": otsu, "adaptativo": adapt, "clahe_otsu": clahe_otsu,
                 "sem_sombra": norm_otsu}
    # abertura fecha os furinhos brancos dentro das letras
    kernel = np.ones((3, 3), np.uint8)
    variantes = {k: limpar_bordas(cv2.morphologyEx(v, cv2.MORPH_OPEN, kernel))
                 for k, v in variantes.items()}
    variantes["cinza"] = cinza
    return variantes


def limpar_bordas(binaria):
    """Apaga componentes pretos que encostam na borda (restos da moldura)."""
    inv = 255 - binaria
    n, rotulos, stats, _ = cv2.connectedComponentsWithStats(inv)
    h, w = binaria.shape
    saida = binaria.copy()
    for i in range(1, n):
        x, y, cw, ch, area = stats[i]
        toca = x == 0 or y == 0 or x + cw == w or y + ch == h
        # na borda, letra e alta e nao muito fina; o resto e moldura
        ruido_borda = toca and (ch < 0.5 * h or cw < 0.04 * w)
        if ruido_borda or cw > 0.3 * w or area < 30:
            saida[rotulos == i] = 255
    return saida


def extrair_placa(img):
    """Pipeline de segmentacao: retorna (cantos, placa retificada, roi dos caracteres)."""
    cantos, _ = detectar_placa(img)
    if cantos is None:
        return None, None, None
    placa = retificar(img, cantos)
    return cantos, placa, regiao_caracteres(placa)
