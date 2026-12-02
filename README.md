# Sistema de Monitoramento de Objetos

Monitora até quatro objetos cadastrados em uma cena (câmera ou vídeo) usando
YOLO pré-treinado e análise temporal: uma máquina de estados com período de
tolerância configurável separa oclusões momentâneas de remoções persistentes,
e registra eventos de remoção e de retorno. Roda 100% local (RNF01).

## Estrutura (quatro camadas)

```
apresentacao/   exibidor.py (desenho, controle de tolerância), textos.py (todos os textos)
dominio/        regras: ObjetoMonitorado, JanelaDeteccoes, GerenciadorObjetos, EstadoPresenca,
                EventoRemocao, EventoRetorno, Deteccao, DadoInvalidoException
                + contrato RepositorioEventos (a interface pertence ao domínio)
persistencia/   RegistroEventosCSV (realiza o contrato), RepositorioEventosMemoria (testes),
                cadastro_json.py (lê o cadastro de objetos)
integracao/     capturador.py (OpenCV), detector_yolo.py (ultralytics),
                processador_assincrono.py (captura + inferência em segundo plano)
dados/          objetos_exemplo.json (cadastro: id, nome, x, y normalizados de 0 a 1)
testes/         testes automatizados (aceitação, falhas, domínio, contrato), sem câmera, YOLO ou banco
CONTRATO_INTEGRACAO.md   contrato v1.0: formatos, faixas e regras de validação de cada interface
monitoramento.log        gerado ao executar: toda ocorrência descartada e toda falha
validacao/      métricas e script para CA-04 (falsos alertas) e CA-06 (FPS) sobre vídeo anotado
main.py         liga as camadas | demo.py  demonstra o domínio sem câmera nem YOLO
```

Dependências: `apresentacao`, `persistencia` e `integracao` conhecem o `dominio`;
o `dominio` não importa nenhuma delas.

## Instalar e rodar

```bash
python -m venv venv
venv\Scripts\activate          # Windows (PowerShell pode exigir liberar scripts)
pip install -r requirements.txt

python demo.py                                  # domínio, sem câmera
python -m unittest discover -s testes -v        # testes
python main.py --fonte 0 --cadastro dados/objetos_exemplo.json
python main.py --fonte videos/teste.mp4 --tolerancia 5 --classes laptop,mouse,keyboard
```

Na janela: o controle **Tolerancia (s)** ajusta o período de tolerância em
execução (CA-07); a tecla `q` encerra. Eventos são gravados em `eventos.csv`
(colunas `id_objeto, instante, tipo`).

## Validação (CA-04 e CA-06)

```bash
python -m validacao.executar_validacao --video videos/validacao.mp4 \
    --anotacoes dados/anotacoes_validacao.json --tolerancia 3 \
    --classes laptop,mouse,keyboard --fps-minimo 5
```

Formato da anotação (tempos em segundos de vídeo):

```json
{ "total_oclusoes": 20, "remocoes": [ { "id": "mouse-01", "t_s": 42.0 } ] }
```

Gera `relatorio_validacao.json` com taxa de falsos alertas, remoções perdidas e
FPS médio.

## Ajustes para a cena real

1. Em `dados/objetos_exemplo.json`, ajuste `x` e `y` (fração da tela) de cada objeto,
   conferindo o ponto azul desenhado na janela contra a caixa amarela do YOLO.
2. `--classes` filtra as classes COCO relevantes (`laptop`, `mouse`, `keyboard`...).
3. `--limiar` define a distância máxima (fração da tela) para associar detecção e objeto.

## Primeira execução (Windows) — resumo

1. Instale o Python 3.10 ou superior marcando **Add Python to PATH**.
2. No terminal do VS Code, na pasta do projeto, um comando por vez:
   `python -m venv venv`, depois `venv\Scripts\activate`, depois `pip install -r requirements.txt`.
   Se a ativação for bloqueada: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
   Em cada novo terminal, repita só a ativação.
3. Confira a instalação: `python demo.py` e `python -m unittest discover -s testes -v` (esperado: OK).
4. Rode: `python main.py --fonte 0 --cadastro dados/objetos_exemplo.json`.
   Na **primeira** execução é preciso internet: o `yolov8n.pt` é baixado automaticamente.
   Depois disso o sistema funciona offline (RNF01).

Opções: `--fonte` (0 = webcam ou caminho de vídeo), `--classes`, `--limiar` (0.12),
`--tolerancia` (3.0 s), `--log` (monitoramento.log). Saídas: `eventos.csv` e `monitoramento.log`.

Problemas comuns: câmera não abre (teste `--fonte 1` ou feche outro app que a use); nenhuma caixa
(aguarde o carregamento do modelo, confira `--classes`); objeto nunca presente (recalibre x e y).
Detalhes completos: documento *Manual de Instalação e Uso*. Formatos de dados: `CONTRATO_INTEGRACAO.md`.

Testes por assunto: `python -m unittest testes.test_aceitacao -v` (critérios de aceitação),
`testes.test_falhas` (falhas provocadas), `testes.test_dominio`, `testes.test_conversor`.
