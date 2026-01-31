import os
import re
import sys
from dataclasses import dataclass
from html.parser import HTMLParser
from urllib.parse import urljoin
import requests

BASE_URL = "https://dadosabertos.ans.gov.br/FTP/PDA/"
OUT_DIR = "data/raw/ans"

class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        for k, v in attrs:
            if k.lower() == "href" and v:
                self.hrefs.append(v)


def list_dir(url: str) -> list[str]:
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    parser = LinkParser()
    parser.feed(resp.text)
    return parser.hrefs


def find_demonstracoes_base() -> str:
    hrefs = list_dir(BASE_URL)
    candidates = []
    for h in hrefs:
        name = h.strip("/").lower()
        if "demonstr" in name:
            candidates.append(h)
    if not candidates:
        raise RuntimeError("Nao foi possivel localizar diretorio de demonstracoes contabeis.")
    candidates.sort(key=lambda x: (not x.endswith("/"), x))
    return urljoin(BASE_URL, candidates[0])


def parse_year_dir(name: str) -> int | None:
    m = re.match(r"(\d{4})/?$", name)
    if not m:
        return None
    return int(m.group(1))


def parse_quarter_token(name: str) -> int | None:
    s = name.strip("/").upper()
    m = re.search(r"([1-4])T", s)
    if m:
        return int(m.group(1))
    m = re.match(r"^(?:Q)?([1-4])$", s)
    if m:
        return int(m.group(1))
    return None


@dataclass
class QuarterRef:
    year: int
    quarter: int
    url: str


def list_quarters(base_url: str) -> list[QuarterRef]:
    years = []
    for h in list_dir(base_url):
        y = parse_year_dir(h)
        if y:
            years.append((y, urljoin(base_url, h)))

    quarters: list[QuarterRef] = []
    for year, yurl in years:
        hrefs = list_dir(yurl)

        # Case A: zip files directly in year folder
        for h in hrefs:
            if not h.lower().endswith(".zip"):
                continue
            q = parse_quarter_token(h)
            if q:
                quarters.append(QuarterRef(year=year, quarter=q, url=urljoin(yurl, h)))

        # Case B: quarter subfolders
        for h in hrefs:
            q = parse_quarter_token(h)
            if q and h.endswith("/"):
                quarters.append(QuarterRef(year=year, quarter=q, url=urljoin(yurl, h)))

    return quarters


def select_last_n_quarters(quarters: list[QuarterRef], n: int = 3) -> list[QuarterRef]:
    quarters = sorted(quarters, key=lambda x: (x.year, x.quarter))
    return quarters[-n:]


def download_file(url: str, dest: str) -> None:
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)


def main() -> int:
    base = find_demonstracoes_base()
    quarters = list_quarters(base)
    if not quarters:
        print("Nenhum trimestre encontrado.")
        return 1
    selected = select_last_n_quarters(quarters, 3)

    print("Trimestres selecionados:")
    for q in selected:
        print(f"- {q.year}-Q{q.quarter}: {q.url}")

    for q in selected:
        # If url is a zip, download directly
        if q.url.lower().endswith(".zip"):
            out_dir = os.path.join(OUT_DIR, f"{q.year}-Q{q.quarter}")
            dest = os.path.join(out_dir, os.path.basename(q.url))
            if not os.path.exists(dest):
                print(f"Baixando {q.url}")
                download_file(q.url, dest)
            else:
                print(f"Skip (ja existe): {dest}")
            continue

        # Otherwise, list subdir and download all zips
        hrefs = list_dir(q.url)
        zips = [h for h in hrefs if h.lower().endswith(".zip")]
        if not zips:
            print(f"Aviso: nenhum ZIP encontrado em {q.url}")
            continue
        for z in zips:
            file_url = urljoin(q.url, z)
            out_dir = os.path.join(OUT_DIR, f"{q.year}-Q{q.quarter}")
            dest = os.path.join(out_dir, os.path.basename(z))
            if os.path.exists(dest):
                print(f"Skip (ja existe): {dest}")
                continue
            print(f"Baixando {file_url}")
            download_file(file_url, dest)

    return 0


if __name__ == "__main__":
    sys.exit(main())
