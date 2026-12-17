"""Objetos de apoio dos testes de correção."""
from PIL import Image, ImageDraw, ImageFont


class Provedor:
    nome = "falso"

    def __init__(self, resposta=lambda t: "PT " + t):
        self.resposta, self.pedidos = resposta, []

    def traduzir(self, texto, *_):
        self.pedidos.append(texto)
        return self.resposta(texto)


def desenhar(itens, tamanho=(900, 500), tam=20, fundo=(25, 30, 45)):
    """itens: [(x, y, texto)]"""
    try:
        fonte = ImageFont.truetype("DejaVuSans.ttf", tam)
    except OSError:
        fonte = ImageFont.truetype("arial.ttf", tam)
    img = Image.new("RGB", tamanho, fundo)
    d = ImageDraw.Draw(img)
    for x, y, texto in itens:
        d.text((x, y), texto, font=fonte, fill="white")
    return img
