import io
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from tkinter import (
    Tk, filedialog, BooleanVar, StringVar, IntVar, DoubleVar,
    Checkbutton, Radiobutton, Entry, Label, Button, Frame,
    LabelFrame, Scale, Spinbox, Canvas, Scrollbar
)
from PIL import Image, ImageOps, ImageSequence

# ===== CONFIGURACOES =====
METHOD = 6
PASTA_DOWNLOADS = Path.home() / "Downloads"
TOLERANCIA_KB = 2.0

EXT_IMAGEM = {
    ".webp", ".jpg", ".jpeg", ".png", ".bmp",
    ".tif", ".tiff", ".gif", ".avif", ".heic", ".heif",
}
EXT_SVG = {".svg"}
EXT_VIDEO = {
    ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv",
    ".webm", ".m4v", ".mpg", ".mpeg", ".3gp", ".ts",
}

EXT_SAIDA = {
    "webp": ".webp", "jpg": ".jpg", "png": ".png",
    "bmp": ".bmp", "tiff": ".tiff", "gif": ".gif",
}

TAGS_META_SVG = {"metadata", "title", "desc", "namedview", "RDF", "Work"}
NS_META_SVG = (
    "http://purl.org/dc/",
    "http://creativecommons.org/ns#",
    "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd",
    "http://www.inkscape.org/namespaces/inkscape",
    "http://ns.adobe.com/",
)


# =====================================================================
#  UTILITARIOS
# =====================================================================

def ffmpeg_disponivel() -> bool:
    return shutil.which("ffmpeg") is not None


def selecionar_pasta(titulo: str) -> Path | None:
    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        pasta = filedialog.askdirectory(title=titulo, mustexist=True, parent=root)
        return Path(pasta).resolve() if pasta else None
    finally:
        root.destroy()


def fmt_tamanho(n: int) -> str:
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    if n < 1024 ** 3:
        return f"{n / (1024 * 1024):.2f} MB"
    return f"{n / (1024 ** 3):.2f} GB"


def fmt_diff(antes: int, depois: int) -> str:
    return f"{(depois - antes) / 1024:+.1f} KB"


def fmt_pct(antes: int, depois: int) -> str:
    if antes <= 0:
        return "0.0%"
    return f"{((depois - antes) / antes) * 100:+.1f}%"


def log_arquivo(prefixo: str, origem: Path, destino: Path, antes: int, depois: int):
    print(f"{prefixo} {origem.name:<28} -> {destino.name:<28} | "
          f"{fmt_tamanho(antes):>10} -> {fmt_tamanho(depois):>10} "
          f"({fmt_diff(antes, depois):>9}, {fmt_pct(antes, depois):>7})")


# =====================================================================
#  IMAGENS
# =====================================================================

def limpar_imagem(img: Image.Image) -> Image.Image:
    img = ImageOps.exif_transpose(img)
    if getattr(img, "is_animated", False):
        img.seek(0)

    if img.mode in ("RGBA", "LA"):
        modo = "RGBA"
    elif img.mode == "P":
        modo = "RGBA" if "transparency" in img.info else "RGB"
    elif img.mode == "RGB":
        modo = "RGB"
    else:
        modo = "RGBA" if "A" in img.getbands() else "RGB"

    convertida = img.convert(modo)
    limpa = Image.new(modo, convertida.size)
    limpa.putdata(list(convertida.getdata()))
    return limpa


def redimensionar(img: Image.Image, largura: int, altura: int, manter: bool) -> Image.Image:
    if manter:
        ratio = min(largura / img.width, altura / img.height)
        tam = (max(1, int(img.width * ratio)), max(1, int(img.height * ratio)))
    else:
        tam = (largura, altura)
    return img.resize(tam, Image.LANCZOS)


def codificar_webp(img: Image.Image, qualidade: int, lossless: bool = False) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="WEBP", quality=qualidade, method=METHOD, lossless=lossless)
    return buf.getvalue()


def comprimir_alvo_kb(img: Image.Image, destino: Path, alvo_kb: float) -> None:
    alvo = alvo_kb * 1024.0
    tol = TOLERANCIA_KB * 1024.0

    dados_min = codificar_webp(img, 1)
    if len(dados_min) >= alvo:
        destino.write_bytes(dados_min)
        return

    dados_max = codificar_webp(img, 100)
    if len(dados_max) <= alvo:
        destino.write_bytes(dados_max)
        return

    baixo, alto = 1, 100
    melhores = dados_min
    while baixo <= alto:
        meio = (baixo + alto) // 2
        dados = codificar_webp(img, meio)
        if len(dados) <= alvo:
            melhores = dados
            if alvo - len(dados) <= tol:
                break
            baixo = meio + 1
        else:
            alto = meio - 1
    destino.write_bytes(melhores)


def _salvar_sem_perda(img: Image.Image, destino: Path, formato: str):
    if formato == "webp":
        img.save(destino, format="WEBP", lossless=True, quality=100, method=METHOD)
    elif formato in ("jpg", "jpeg"):
        img.save(destino, format="JPEG", quality=100, subsampling=0, optimize=False)
    elif formato == "png":
        img.save(destino, format="PNG", compress_level=0)
    elif formato == "bmp":
        img.save(destino, format="BMP")
    elif formato == "tiff":
        img.save(destino, format="TIFF")
    elif formato == "gif":
        img.save(destino, format="GIF")


def salvar_imagem(img: Image.Image, destino: Path, formato: str, cfg: dict):
    if cfg["modo_compressao"] == "sem_compressao":
        _salvar_sem_perda(img, destino, formato)
        return

    if cfg["modo_compressao"] == "alvo_kb" and formato == "webp":
        comprimir_alvo_kb(img, destino, cfg["alvo_kb"])
        return

    q = cfg["qualidade"]
    if formato == "webp":
        img.save(destino, format="WEBP", quality=q, method=METHOD, lossless=False)
    elif formato in ("jpg", "jpeg"):
        img.save(destino, format="JPEG", quality=q, optimize=True)
    elif formato == "png":
        nivel = max(0, min(9, int((100 - q) / 100 * 9)))
        img.save(destino, format="PNG", compress_level=nivel)
    elif formato == "bmp":
        img.save(destino, format="BMP")
    elif formato == "tiff":
        img.save(destino, format="TIFF", compression="tiff_deflate")
    elif formato == "gif":
        img.save(destino, format="GIF")


def _processar_gif_animado(img: Image.Image, origem: Path, destino_base: Path, cfg: dict) -> Path:
    frames, durations, disposals = [], [], []
    loop = img.info.get("loop", 0)
    transparency = img.info.get("transparency")

    for frame in ImageSequence.Iterator(img):
        copia = frame.copy()
        if cfg["redimensionar"]:
            copia = redimensionar(copia, cfg["largura"], cfg["altura"], cfg["manter_proporcao"])
        copia = limpar_imagem(copia)
        frames.append(copia)
        durations.append(frame.info.get("duration", 100))
        disposals.append(frame.info.get("disposal", 2))

    destino = destino_base.with_suffix(".gif")
    kwargs = {
        "save_all": True, "append_images": frames[1:], "loop": loop,
        "duration": durations, "disposal": disposals, "optimize": False,
    }
    if transparency is not None:
        kwargs["transparency"] = transparency

    temp = destino.with_suffix(".tmp.gif")
    frames[0].save(temp, format="GIF", **kwargs)
    temp.replace(destino)
    return destino


def processar_imagem(origem: Path, destino_base: Path, cfg: dict) -> Path:
    with Image.open(origem) as img:
        animada = getattr(img, "is_animated", False)
        preservar = cfg["preservar_animacao"] and animada

        if preservar and cfg["formato_saida"] == "gif":
            return _processar_gif_animado(img, origem, destino_base, cfg)

        limpa = limpar_imagem(img)
        if cfg["remover_fundo_transparente"] and limpa.mode == "RGBA":
            fundo = Image.new("RGB", limpa.size, (255, 255, 255))
            fundo.paste(limpa, mask=limpa.split()[3])
            limpa = fundo
        if cfg["redimensionar"]:
            limpa = redimensionar(limpa, cfg["largura"], cfg["altura"], cfg["manter_proporcao"])

        formato = cfg["formato_saida"]
        if formato == "original":
            formato = origem.suffix.lstrip(".").lower()
            if formato == "jpeg":
                formato = "jpg"

        destino = destino_base.with_suffix(EXT_SAIDA.get(formato, origem.suffix))
        salvar_imagem(limpa, destino, formato, cfg)
        return destino


# =====================================================================
#  SVG
# =====================================================================

def _split_tag(tag: str) -> tuple[str, str]:
    if tag.startswith("{") and "}" in tag:
        ns, nome = tag[1:].split("}", 1)
        return ns, nome
    return "", tag


def _eh_meta_tag(tag: str) -> bool:
    ns, nome = _split_tag(tag)
    return nome in TAGS_META_SVG or any(ns.startswith(p) for p in NS_META_SVG)


def _eh_meta_attr(attr: str) -> bool:
    ns, nome = _split_tag(attr)
    return nome.startswith("data-name") or any(ns.startswith(p) for p in NS_META_SVG)


def _limpar_no(elemento: ET.Element):
    for k in [k for k in elemento.attrib if _eh_meta_attr(k)]:
        del elemento.attrib[k]
    for filho in [f for f in list(elemento) if _eh_meta_tag(f.tag)]:
        elemento.remove(filho)
    for filho in list(elemento):
        _limpar_no(filho)


def processar_svg(origem: Path, destino: Path):
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=False))
    tree = ET.parse(origem, parser=parser)
    _limpar_no(tree.getroot())
    ET.indent(tree, space="  ")
    tree.write(destino, encoding="utf-8", xml_declaration=True)


# =====================================================================
#  VIDEO
# =====================================================================

def processar_video(origem: Path, destino_base: Path) -> Path:
    if not ffmpeg_disponivel():
        raise RuntimeError("FFmpeg was not found on PATH.")

    destino = destino_base.with_suffix(origem.suffix)
    cmd = [
        "ffmpeg", "-y", "-i", str(origem),
        "-map_metadata", "-1", "-c", "copy",
        str(destino),
    ]
    resultado = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if resultado.returncode != 0:
        linhas = resultado.stderr.strip().splitlines()
        msg = linhas[-1] if linhas else "unknown error"
        raise RuntimeError(f"ffmpeg: {msg}")
    if not destino.exists():
        raise RuntimeError("FFmpeg did not create the output file.")
    return destino


# =====================================================================
#  FORMULARIO (TKINTER NATIVO)
# =====================================================================

class FormularioConfig:
    def __init__(self):
        self.root = Tk()
        self.root.title("Output Settings")
        self.root.attributes("-topmost", True)
        self.root.geometry("600x620")
        self.root.minsize(460, 360)
        self.root.resizable(True, True)

        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - 600) // 2
        y = (self.root.winfo_screenheight() - 620) // 2
        self.root.geometry(f"600x620+{x}+{y}")

        self.modo_compressao = StringVar(value="qualidade")
        self.qualidade = IntVar(value=85)
        self.alvo_kb = DoubleVar(value=150.0)
        self.formato_saida = StringVar(value="webp")
        self.redimensionar = BooleanVar(value=False)
        self.largura = IntVar(value=800)
        self.altura = IntVar(value=600)
        self.manter_proporcao = BooleanVar(value=True)
        self.remover_alfa = BooleanVar(value=False)
        self.preservar_animacao = BooleanVar(value=True)

        self._montar()

    def _montar(self):
        self._criar_scroll()
        self._criar_secoes()
        self._criar_botoes()
        self._atualizar_estado()

    def _criar_scroll(self):
        container = Frame(self.root)
        container.pack(fill="both", expand=True)

        self.canvas = Canvas(container, highlightthickness=0)
        scroll = Scrollbar(container, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)

        scroll.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.conteudo = Frame(self.canvas)
        win = self.canvas.create_window((0, 0), window=self.conteudo, anchor="nw")

        self.conteudo.bind("<Configure>",
                           lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>",
                         lambda e: self.canvas.itemconfig(win, width=e.width))
        self.canvas.bind_all("<MouseWheel>", self._scroll)
        self.canvas.bind_all("<Button-4>", self._scroll)
        self.canvas.bind_all("<Button-5>", self._scroll)

    def _scroll(self, event):
        if event.num == 4:
            delta = -1
        elif event.num == 5:
            delta = 1
        else:
            delta = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(delta, "units")

    def _secao(self, texto: str) -> LabelFrame:
        f = LabelFrame(self.conteudo, text=texto, padx=10, pady=8)
        f.pack(fill="x", padx=8, pady=4)
        return f

    def _criar_secoes(self):
        # --- Compressao ---
        f = self._secao("Images - Compression")

        Radiobutton(
            f, text="No compression (preserve original quality / lossless)",
            variable=self.modo_compressao, value="sem_compressao",
            command=self._atualizar_estado,
        ).pack(anchor="w")

        Radiobutton(
            f, text="Fixed quality (1-100)",
            variable=self.modo_compressao, value="qualidade",
            command=self._atualizar_estado,
        ).pack(anchor="w")

        frame_q = Frame(f)
        frame_q.pack(fill="x", padx=20)
        Label(frame_q, text="Quality:").pack(side="left")
        self.scale_q = Scale(frame_q, from_=1, to=100, orient="horizontal",
                             variable=self.qualidade, length=250,
                             command=lambda _: self._atualizar_estado())
        self.scale_q.pack(side="left", padx=6, fill="x", expand=True)
        self.lbl_q = Label(frame_q, textvariable=self.qualidade, width=3)
        self.lbl_q.pack(side="left")

        Radiobutton(
            f, text="Target size in KB (binary search, WebP only)",
            variable=self.modo_compressao, value="alvo_kb",
            command=self._atualizar_estado,
        ).pack(anchor="w")

        frame_alvo = Frame(f)
        frame_alvo.pack(fill="x", padx=20)
        Label(frame_alvo, text="Target:").pack(side="left")
        self.entry_alvo = Entry(frame_alvo, textvariable=self.alvo_kb, width=8)
        self.entry_alvo.pack(side="left", padx=4)
        Label(frame_alvo, text="KB").pack(side="left")
        self.lbl_alvo_info = Label(frame_alvo, text="")
        self.lbl_alvo_info.pack(side="left", padx=8)

        # --- Formato ---
        f = self._secao("Images - Output Format")
        formatos = [
            ("WEBP (recommended)", "webp"), ("JPEG", "jpg"), ("PNG", "png"),
            ("BMP", "bmp"), ("TIFF", "tiff"), ("GIF (if animated)", "gif"),
            ("Keep original", "original"),
        ]
        for texto, valor in formatos:
            Radiobutton(
                f, text=texto, variable=self.formato_saida, value=valor,
                command=self._atualizar_estado,
            ).pack(anchor="w")

        # --- Redimensionamento ---
        f = self._secao("Images - Resize")
        Checkbutton(f, text="Resize images",
                    variable=self.redimensionar,
                    command=self._atualizar_estado).pack(anchor="w")

        dim = Frame(f)
        dim.pack(fill="x", padx=20)
        Label(dim, text="Width (px):").grid(row=0, column=0, sticky="w")
        self.spin_l = Spinbox(dim, from_=1, to=20000, textvariable=self.largura, width=8)
        self.spin_l.grid(row=0, column=1, padx=4, sticky="w")
        Label(dim, text="Height (px):").grid(row=1, column=0, sticky="w")
        self.spin_a = Spinbox(dim, from_=1, to=20000, textvariable=self.altura, width=8)
        self.spin_a.grid(row=1, column=1, padx=4, sticky="w")
        Checkbutton(dim, text="Keep aspect ratio",
                    variable=self.manter_proporcao).grid(
            row=2, column=0, columnspan=2, sticky="w")

        # --- Outras opcoes ---
        f = self._secao("Other options (images)")
        Checkbutton(f, text="Preserve animation (animated GIF/WebP)",
                    variable=self.preservar_animacao).pack(anchor="w")
        Checkbutton(f, text="Remove alpha channel / transparent background",
                    variable=self.remover_alfa).pack(anchor="w")

        # --- Avisos ---
        Label(self.conteudo,
              text="Metadata is automatically removed from images, SVGs and videos.",
              anchor="w").pack(fill="x", padx=12, pady=(8, 2))

        if not ffmpeg_disponivel():
            Label(self.conteudo,
                  text="FFmpeg not found on PATH. Videos will be skipped.",
                  anchor="w").pack(fill="x", padx=12, pady=(0, 4))

    def _criar_botoes(self):
        frame = Frame(self.root)
        frame.pack(fill="x", padx=8, pady=6, side="bottom")
        Button(frame, text="Start processing",
               command=self._iniciar).pack(side="left", padx=4)
        Button(frame, text="Cancel",
               command=self._cancelar).pack(side="left", padx=4)

    def _atualizar_estado(self):
        modo = self.modo_compressao.get()
        self.scale_q.config(state="normal" if modo == "qualidade" else "disabled")
        self.entry_alvo.config(state="normal" if modo == "alvo_kb" else "disabled")

        estado_dim = "normal" if self.redimensionar.get() else "disabled"
        self.spin_l.config(state=estado_dim)
        self.spin_a.config(state=estado_dim)

        if modo == "alvo_kb" and self.formato_saida.get() not in ("webp", "original"):
            self.lbl_alvo_info.config(
                text="Target KB works only with WebP; quality 85 will be used"
            )
        elif modo == "alvo_kb":
            self.lbl_alvo_info.config(text="(WebP output only)")
        else:
            self.lbl_alvo_info.config(text="")

    def _iniciar(self):
        self.root.destroy()

    def _cancelar(self):
        self.root.destroy()
        sys.exit(0)

    def executar(self) -> dict:
        self.root.mainloop()
        return {
            "modo_compressao": self.modo_compressao.get(),
            "qualidade": self.qualidade.get(),
            "alvo_kb": self.alvo_kb.get(),
            "formato_saida": self.formato_saida.get(),
            "redimensionar": self.redimensionar.get(),
            "largura": self.largura.get(),
            "altura": self.altura.get(),
            "manter_proporcao": self.manter_proporcao.get(),
            "remover_fundo_transparente": self.remover_alfa.get(),
            "preservar_animacao": self.preservar_animacao.get(),
        }


# =====================================================================
#  ORQUESTRACAO
# =====================================================================

def listar_arquivos(pasta: Path) -> tuple[list[Path], list[Path], list[Path]]:
    imgs, svgs, vids = [], [], []
    for a in sorted(pasta.iterdir()):
        if not a.is_file():
            continue
        ext = a.suffix.lower()
        if ext in EXT_IMAGEM:
            imgs.append(a)
        elif ext in EXT_SVG:
            svgs.append(a)
        elif ext in EXT_VIDEO:
            vids.append(a)
    return imgs, svgs, vids


def montar_sufixo(cfg: dict, tem_img: bool, tem_vid: bool) -> str:
    partes = []
    if tem_img:
        modo = cfg["modo_compressao"]
        if modo == "alvo_kb":
            partes.append(f"ate_{cfg['alvo_kb']:g}kb")
        elif modo == "qualidade":
            partes.append(f"q{cfg['qualidade']}")
        else:
            partes.append("sem_compressao")
        if cfg["formato_saida"] != "original":
            partes.append(cfg["formato_saida"])
        if cfg["redimensionar"]:
            partes.append(f"{cfg['largura']}x{cfg['altura']}")
    if tem_vid:
        partes.append("vid_limpo")
    partes.append("limpo")
    return "_".join(partes)


def processar(pasta: Path, cfg: dict):
    if not pasta.is_dir():
        print(f"Pasta invalida: {pasta}")
        sys.exit(1)

    imgs, svgs, vids = listar_arquivos(pasta)
    if not (imgs or svgs or vids):
        print(f"Nenhum arquivo suportado encontrado em: {pasta}")
        sys.exit(0)

    sufixo = montar_sufixo(cfg, bool(imgs or svgs), bool(vids))
    destino_dir = PASTA_DOWNLOADS / f"{pasta.name}_{sufixo}"
    destino_dir.mkdir(parents=True, exist_ok=True)

    print(f"\nOrigem : {pasta}")
    print(f"Destino: {destino_dir}")
    print(f"Encontrados: {len(imgs)} imagem(ns), {len(svgs)} SVG(s), {len(vids)} video(s)")
    print(f"Modo de compressao: {cfg['modo_compressao']}")
    print("Metadata cleanup: automatic for all files")
    print("-" * 88)

    total_antes = total_depois = ok = erros = 0

    for arq in imgs:
        try:
            tam_antes = arq.stat().st_size
            destino = processar_imagem(arq, destino_dir / arq.stem, cfg)
            tam_depois = destino.stat().st_size
            total_antes += tam_antes
            total_depois += tam_depois
            ok += 1
            log_arquivo("[IMG]", arq, destino, tam_antes, tam_depois)
        except Exception as e:
            erros += 1
            print(f"[ERRO] {arq.name}: {e}")

    for arq in svgs:
        try:
            tam_antes = arq.stat().st_size
            destino = destino_dir / arq.name
            processar_svg(arq, destino)
            tam_depois = destino.stat().st_size
            total_antes += tam_antes
            total_depois += tam_depois
            ok += 1
            log_arquivo("[SVG]", arq, destino, tam_antes, tam_depois)
        except Exception as e:
            erros += 1
            print(f"[ERRO] {arq.name}: {e}")

    if vids:
        if not ffmpeg_disponivel():
            print("ffmpeg nao encontrado no PATH. Videos ignorados.")
            erros += len(vids)
        else:
            for arq in vids:
                try:
                    tam_antes = arq.stat().st_size
                    destino = processar_video(arq, destino_dir / arq.stem)
                    tam_depois = destino.stat().st_size
                    total_antes += tam_antes
                    total_depois += tam_depois
                    ok += 1
                    log_arquivo("[VID]", arq, destino, tam_antes, tam_depois)
                except Exception as e:
                    erros += 1
                    print(f"[ERRO] {arq.name}: {e}")

    print("-" * 88)
    if total_antes:
        print(f"Total: {fmt_tamanho(total_antes)} -> {fmt_tamanho(total_depois)} "
              f"| Diferenca: {fmt_diff(total_antes, total_depois)} "
              f"({fmt_pct(total_antes, total_depois)})")
    print(f"OK: {ok} | Erros: {erros}")
    print(f"Concluido. Arquivos em: {destino_dir}")


def main():
    pasta = selecionar_pasta("Select a folder containing images, SVGs and/or videos")
    if not pasta:
        print("No folder selected.")
        sys.exit(0)

    cfg = FormularioConfig().executar()
    processar(pasta, cfg)


if __name__ == "__main__":
    main()