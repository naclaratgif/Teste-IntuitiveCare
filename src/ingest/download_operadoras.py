import os
import sys
from html.parser import HTMLParser
from urllib.parse import urljoin

import requests

BASE_URL = "https://dadosabertos.ans.gov.br/FTP/PDA/operadoras_de_plano_de_saude_ativas/"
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


def download_file(url: str, dest: str) -> None:
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)


def main() -> int:
    hrefs = list_dir(BASE_URL)
    csvs = [h for h in hrefs if h.lower().endswith(".csv")]
    if not csvs:
        print("Nenhum CSV encontrado em operadoras_ativas.")
        return 1
    # only one file currently
    csv_name = csvs[0]
    url = urljoin(BASE_URL, csv_name)
    dest = os.path.join(OUT_DIR, csv_name)
    if os.path.exists(dest):
        print(f"Skip (ja existe): {dest}")
        return 0
    print(f"Baixando {url}")
    download_file(url, dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
