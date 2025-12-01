# NetProbe CLI

Ferramenta de diagnóstico de rede (ping, traceroute, DNS, HTTP) com exportação de relatórios (JSON/CSV).

## 📦 Instalação

### Instalar globalmente com pipx (recomendado no Windows)
```cmd
pip install pipx
pipx ensurepath
pipx install C:\caminho\para\netprobe-cli
netprobe --help
```
> Substitua `C:\caminho\para\netprobe-cli` pelo caminho onde está o projeto.  
> Após `pipx ensurepath`, feche e reabra o terminal.

### Instalar localmente (modo desenvolvedor)
```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -e .
netprobe --help
```
> No modo desenvolvedor, o comando `netprobe` só estará disponível enquanto o ambiente virtual estiver ativado.

---

## 🚀 Uso rápido

### PING
```cmd
netprobe ping google.com
netprobe ping google.com -c 10 -t 2 --out ping.json --format json
netprobe ping google.com -c 100 -t 1 --out C:\Relatorios\netprobe\ping.csv --format csv
```
- `-c` → Número de pacotes (default: 4)  
- `-t` → Timeout por pacote, em segundos (default: 3)  
- `--out` → Caminho para salvar o arquivo  
- `--format` → `json` ou `csv`  

### TRACEROUTE
```cmd
netprobe trace google.com
netprobe trace google.com -m 20 -t 2 --out trace.json --format json
```
- `-m` → Máximo de saltos (default: 30)  
- `-t` → Timeout por salto, em segundos (default: 3)  

### DNS
```cmd
netprobe dns google.com
netprobe dns google.com --family ipv4 --out dns.csv --format csv
```
- `--family` → `ipv4`, `ipv6` ou `both` (default: both)  

### HTTP
```cmd
netprobe http https://example.com
netprobe http https://example.com -X HEAD -t 10 --out http.json --format json
```
- `-X` → Método HTTP (GET, HEAD, etc.)  
- `-t` → Timeout da requisição (default: 5 segundos)  

### Rodar tudo de uma vez (RUN)
```cmd
netprobe run google.com --http https://example.com --out report.json --format json
netprobe run google.com --http https://example.com --out report.csv --format csv
```

---

## 📄 Exportação
- `--out` → Caminho do arquivo de saída.
- `--format` → `json` ou `csv`.
- JSON → Todos os resultados em um único arquivo.
- CSV → Um arquivo por tipo de teste (`*_ping.csv`, `*_traceroute.csv`, etc.).

---

## 📌 Saída detalhada
Use `--verbose` **antes** do comando para ver todos os detalhes no terminal:
```cmd
netprobe --verbose ping google.com
netprobe --verbose trace google.com
netprobe --verbose dns google.com
netprobe --verbose http https://example.com
netprobe --verbose run google.com --http https://example.com
```

---

## 📜 Licença

Licença MIT – veja o arquivo [LICENSE](./LICENSE) para mais detalhes.
