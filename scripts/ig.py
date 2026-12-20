#!/usr/bin/env python3
"""Cliente mínimo da API Graph da Meta para a conta de Instagram da Ludicora Press.

O token NÃO vive aqui: na sessão cloud do Claude, o proxy de rede injeta-o
no cabeçalho Authorization de cada pedido a graph.facebook.com. Localmente,
pode definir IG_TOKEN.

Uso (exemplos):
  python3 scripts/ig.py conta
  python3 scripts/ig.py limite
  python3 scripts/ig.py posts --n 10
  python3 scripts/ig.py comentarios --dias 3
  python3 scripts/ig.py responder-comentario <comment_id> "Obrigado!"
  python3 scripts/ig.py esconder-comentario <comment_id>
  python3 scripts/ig.py conversas --n 20
  python3 scripts/ig.py enviar-dm <igsid> "Olá!"
  python3 scripts/ig.py publicar-imagem media/2026-12-22-citacao.jpg "Legenda..."
  python3 scripts/ig.py publicar-carrossel "Legenda..." media/a.jpg media/b.jpg
  python3 scripts/ig.py publicar-story media/2026-12-22-story.jpg      (imagem ou .mp4, sem legenda)
  python3 scripts/ig.py publicar-reel media/2026-12-22-reel.mp4 "Legenda..." [--capa media/x.jpg]
  python3 scripts/ig.py metricas <media_id>
Acrescente --dry-run antes do subcomando para ver os pedidos sem os enviar.
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = json.load(open(os.path.join(RAIZ, "config.json"), encoding="utf-8"))
BASE = f"https://graph.facebook.com/{CONFIG['api_version']}"
REGISTO = os.path.join(RAIZ, "registo", "publicacoes.jsonl")
DRY = False


def pedido(metodo, caminho, params=None):
    params = {k: v for k, v in (params or {}).items() if v is not None}
    url = f"{BASE}/{caminho.lstrip('/')}"
    dados = None
    if metodo == "GET" and params:
        url += "?" + urllib.parse.urlencode(params)
    elif params:
        dados = urllib.parse.urlencode(
            {k: json.dumps(v) if isinstance(v, (dict, list)) else v for k, v in params.items()}
        ).encode()
    if DRY:
        print(json.dumps({"dry_run": True, "metodo": metodo, "url": url,
                          "corpo": dados.decode() if dados else None}, ensure_ascii=False))
        return {"id": "DRY_RUN", "status_code": "FINISHED", "data": []}
    # O proxy substitui este valor pelo token verdadeiro.
    token = os.environ.get("IG_TOKEN", "token-injetado-pelo-proxy")
    req = urllib.request.Request(url, data=dados, method=metodo,
                                 headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        corpo = e.read().decode(errors="replace")
        sys.exit(f"ERRO {e.code} em {metodo} {caminho}: {corpo}")


def url_publico(caminho_local):
    """media/x.jpg -> URL raw do GitHub (o repositório tem de ser público e o ficheiro já enviado)."""
    rel = os.path.relpath(os.path.abspath(caminho_local), RAIZ).replace(os.sep, "/")
    return f"{CONFIG['media_base_url'].rstrip('/')}/{rel}"


def esperar_contentor(cid, tentativas=60):
    for _ in range(tentativas):
        st = pedido("GET", cid, {"fields": "status_code,status"})
        if st.get("status_code") in ("FINISHED", "PUBLISHED"):
            return
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            sys.exit(f"Contentor {cid} falhou: {st}")
        time.sleep(5)
    sys.exit(f"Contentor {cid} não ficou pronto a tempo.")


def registar(tipo, media_id, legenda, ficheiros):
    if DRY:
        return
    with open(REGISTO, "a", encoding="utf-8") as f:
        f.write(json.dumps({
            "data": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "tipo": tipo, "media_id": media_id, "ficheiros": ficheiros,
            "legenda": legenda,
        }, ensure_ascii=False) + "\n")


def publicar(creation_id):
    esperar_contentor(creation_id)
    return pedido("POST", f"{CONFIG['ig_user_id']}/media_publish", {"creation_id": creation_id})


def main():
    global DRY
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("conta")
    s.add_parser("limite")
    a = s.add_parser("posts"); a.add_argument("--n", type=int, default=10)
    a = s.add_parser("comentarios"); a.add_argument("--dias", type=int, default=3); a.add_argument("--posts", type=int, default=15)
    a = s.add_parser("responder-comentario"); a.add_argument("comment_id"); a.add_argument("texto")
    a = s.add_parser("esconder-comentario"); a.add_argument("comment_id")
    a = s.add_parser("conversas"); a.add_argument("--n", type=int, default=20)
    a = s.add_parser("enviar-dm"); a.add_argument("igsid"); a.add_argument("texto")
    a = s.add_parser("publicar-imagem"); a.add_argument("ficheiro"); a.add_argument("legenda")
    a = s.add_parser("publicar-carrossel"); a.add_argument("legenda"); a.add_argument("ficheiros", nargs="+")
    a = s.add_parser("publicar-story"); a.add_argument("ficheiro")
    a = s.add_parser("publicar-reel"); a.add_argument("ficheiro"); a.add_argument("legenda")
    a.add_argument("--capa", help="imagem de capa do reel (opcional)")
    a.add_argument("--so-reels", action="store_true", help="não mostrar também no feed")
    a = s.add_parser("metricas"); a.add_argument("media_id")
    a = p.parse_args()
    DRY = a.dry_run
    ig, page = CONFIG["ig_user_id"], CONFIG["page_id"]

    if a.cmd == "conta":
        out = pedido("GET", ig, {"fields": "username,name,followers_count,media_count"})
    elif a.cmd == "limite":
        out = pedido("GET", f"{ig}/content_publishing_limit", {"fields": "quota_usage,config"})
    elif a.cmd == "posts":
        out = pedido("GET", f"{ig}/media", {"limit": a.n, "fields":
                     "id,caption,media_type,timestamp,permalink,like_count,comments_count"})
    elif a.cmd == "comentarios":
        limite = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=a.dias)
        media = pedido("GET", f"{ig}/media", {"limit": a.posts, "fields": "id,caption,timestamp,permalink"})
        out = []
        for m in media.get("data", []):
            c = pedido("GET", f"{m['id']}/comments", {"limit": 50, "fields":
                       "id,text,username,timestamp,replies{id,text,username,timestamp}"})
            recentes = [x for x in c.get("data", [])
                        if dt.datetime.fromisoformat(x["timestamp"].replace("+0000", "+00:00")) >= limite]
            if recentes:
                out.append({"post": m.get("permalink"), "media_id": m["id"],
                            "legenda": (m.get("caption") or "")[:120], "comentarios": recentes})
    elif a.cmd == "responder-comentario":
        out = pedido("POST", f"{a.comment_id}/replies", {"message": a.texto})
    elif a.cmd == "esconder-comentario":
        out = pedido("POST", a.comment_id, {"hide": "true"})
    elif a.cmd == "conversas":
        out = pedido("GET", f"{page}/conversations", {"platform": "instagram", "limit": a.n,
                     "fields": "id,updated_time,participants,messages.limit(10){id,message,from,created_time}"})
    elif a.cmd == "enviar-dm":
        out = pedido("POST", f"{page}/messages", {"recipient": {"id": a.igsid},
                     "message": {"text": a.texto}, "messaging_type": "RESPONSE"})
    elif a.cmd == "publicar-imagem":
        c = pedido("POST", f"{ig}/media", {"image_url": url_publico(a.ficheiro), "caption": a.legenda})
        out = publicar(c["id"])
        registar("imagem", out.get("id"), a.legenda, [a.ficheiro])
    elif a.cmd == "publicar-carrossel":
        if not 2 <= len(a.ficheiros) <= 10:
            sys.exit("Um carrossel tem entre 2 e 10 imagens.")
        filhos = [pedido("POST", f"{ig}/media", {"image_url": url_publico(f), "is_carousel_item": "true"})["id"]
                  for f in a.ficheiros]
        for f in filhos:
            esperar_contentor(f)
        c = pedido("POST", f"{ig}/media", {"media_type": "CAROUSEL", "children": ",".join(filhos),
                                           "caption": a.legenda})
        out = publicar(c["id"])
        registar("carrossel", out.get("id"), a.legenda, a.ficheiros)
    elif a.cmd == "publicar-story":
        video = a.ficheiro.lower().endswith((".mp4", ".mov"))
        chave = "video_url" if video else "image_url"
        c = pedido("POST", f"{ig}/media", {"media_type": "STORIES", chave: url_publico(a.ficheiro)})
        out = publicar(c["id"])
        registar("story", out.get("id"), "", [a.ficheiro])
    elif a.cmd == "publicar-reel":
        if not a.ficheiro.lower().endswith((".mp4", ".mov")):
            sys.exit("Um reel tem de ser um vídeo .mp4 (gera-o com scripts/video.py).")
        c = pedido("POST", f"{ig}/media", {
            "media_type": "REELS", "video_url": url_publico(a.ficheiro), "caption": a.legenda,
            "share_to_feed": "false" if a.so_reels else "true",
            "cover_url": url_publico(a.capa) if a.capa else None})
        out = publicar(c["id"])
        registar("reel", out.get("id"), a.legenda, [a.ficheiro] + ([a.capa] if a.capa else []))
    elif a.cmd == "metricas":
        out = pedido("GET", f"{a.media_id}/insights", {"metric": "reach,likes,comments,saved,shares"})
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
