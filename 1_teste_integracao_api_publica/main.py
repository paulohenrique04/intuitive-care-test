from bs4 import BeautifulSoup
from urllib.parse import urljoin
import os, re, requests

BASE_URL = "https://dadosabertos.ans.gov.br/FTP/PDA/demonstracoes_contabeis/"
DOWNLOAD_DIR = "downloads"

def get_links(url: str) -> list[str]:
    response = requests.get(url)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    
    links = []
    for a in soup.select("a"):
        href = a.get("href")
        text = a.text.strip()

        if text == "Parent Directory":
            continue

        if href:
            links.append(href)
    return links

def get_directories(url: str) -> list[str]:
    return [link for link in get_links(url) if link.endswith("/")]

def get_files(url: str) -> list[str]:
    return [link for link in get_links(url) if not link.endswith("/")]

def get_years(base_url: str) -> list[str]:
    directories = get_directories(base_url)
    years = [dir_name.strip("/") for dir_name in directories if re.match(r"^\d{4}/$", dir_name)]
    return years

def extract_year_quarter(filename: str) -> tuple[int, int] | None:
    """
    Extrai (ano, trimestre) do nome do arquivo.
    Funciona para:
    - 1T2025.zip
    - 2T2024.zip
    - 2007_1_trimestre.zip
    """
    patterns = [
        r"([1-4])T(20\d{2})",          # 1T2025
        r"(20\d{2}).*?([1-4])",        # 2007_1_trimestre
    ]

    for p in patterns:
        match = re.search(p, filename)
        if match:
            groups = match.groups()
            if len(groups) == 2:
                if p.startswith("([1-4])"):
                    quarter, year = groups
                else:
                    year, quarter = groups
                return int(year), int(quarter)

    return None

def get_all_quarter_files(base_url: str) -> list[dict]:
    years = get_years(base_url)
    results = []

    for year in years:
        year_url = urljoin(base_url, f"{year}/")
        files = get_files(year_url)

        for f in files:
            yq = extract_year_quarter(f)
            if yq:
                year_num, quarter_num = yq
                results.append({
                    "year": year_num,
                    "quarter": quarter_num,
                    "filename": f,
                    "url": urljoin(year_url, f)
                })

    return results

def get_last_three_quarters(base_url: str) -> list[dict]:
    all_files = get_all_quarter_files(base_url)
    all_files.sort(key=lambda x: (x["year"], x["quarter"]), reverse=True)
    return all_files[:3]


def download_files(files: list[dict], base_dir: str):
    os.makedirs(base_dir, exist_ok=True)

    for item in files:
        file_url = item["url"]
        filename = item["filename"]

        print(f"Baixando: {file_url}")
        r = requests.get(file_url)
        r.raise_for_status()

        path = os.path.join(base_dir, filename)
        with open(path, "wb") as f:
            f.write(r.content)

def main():
    print("Buscando arquivos dos últimos 3 trimestres...")
    last_files = get_last_three_quarters(BASE_URL)

    print("\nArquivos selecionados:")
    for f in last_files:
        print(f"{f['year']}T{f['quarter']} -> {f['url']}")

    print("\nIniciando download...")
    download_files(last_files, DOWNLOAD_DIR)
    print("\nDownload finalizado!")


if __name__ == "__main__":
    main()