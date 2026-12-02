# Contrato de integração — Sistema de Monitoramento de Objetos — v1.0

Codificação: UTF-8. Uma regra, um dono: a validação abaixo é executada **no receptor**
de cada interface e repete as regras do domínio (Fase 2). Descartar não é ignorar:
toda ocorrência descartada é registrada em `monitoramento.log` (logger `monitoramento`).

## I1. integracao -> dominio : Deteccao (em memória, a cada quadro)
Campos : centro_x (decimal), centro_y (decimal), instante (data e hora)
Origem : caixa do YOLO (x1,y1,x2,y2) em pixels -> centro dividido pela largura/altura do quadro
Regras : 1. centro_x e centro_y finitos e entre 0 e 1 (inclusive).
         2. instante não pode ser futuro.
         3. largura e altura do quadro maiores que zero.
         4. Violação = detecção descartada + log; os demais quadros seguem.
Código : integracao/conversor.py, dominio/deteccao.py

## I2. persistencia : cadastro de objetos (arquivo JSON)
Formato: lista de {"id": texto, "nome": texto, "x": 0..1, "y": 0..1}
Exemplo: [{"id": "mon-01", "nome": "Monitor", "x": 0.20, "y": 0.30}]
Regras : 1. Raiz deve ser lista e o JSON deve ser válido; senão erro claro e o programa não inicia.
         2. Item sem id, nome, x ou y, ou com x/y fora de 0..1 = item descartado + log.
         3. id repetido ou 5º objeto (limite RF03) = item descartado + log.
Código : persistencia/cadastro_json.py

## I3. persistencia : eventos (arquivo CSV, somente anexação)
Cabeçalho: id_objeto,instante,tipo
Exemplo  : mouse-01,2026-11-25T19:16:55.881876,remocao
Campos   : id_objeto texto não vazio | instante ISO 8601, não futuro | tipo remocao ou retorno
Regras   : 1. Cada evento é gravado no ato em que ocorre; nunca é reescrito ou removido.
           2. Na leitura, linha incompleta ou inválida (ex.: queda de energia) = descartada + log.
           3. Arquivo da versão anterior, sem a coluna tipo, é lido com tipo remocao.
Código   : persistencia/registro_eventos.py

## I4. validacao : anotação do vídeo de validação (arquivo JSON)
Formato: {"total_oclusoes": inteiro > 0, "remocoes": [{"id": texto, "t_s": segundos}]}
Uso    : python -m validacao.executar_validacao (CA-04 e CA-06)

## I5. integracao : fonte de vídeo
Fonte  : índice inteiro (câmera ao vivo) ou caminho de arquivo (vídeo gravado).
Regras : 1. Câmera que para de entregar quadros = aviso na tela + até 5 tentativas de reconexão
            a cada 2 s; esgotadas, erro final exibido ao usuário.
         2. Fim de arquivo de vídeo não é falha: encerra a sessão normalmente.
Código : integracao/capturador.py, integracao/processador_assincrono.py

## Histórico de versões
| Versão | Mudança |
|---|---|
| 0.x (Fases 2 a 4) | CSV com id_objeto,instante; sem validação de faixa; sem reconexão |
| 1.0 (Fase 5) | Coluna tipo no CSV (compatível com o formato anterior); validação de faixa 0..1 (DF-003); descarte com log no cadastro e no CSV (DF-002, DF-004); reconexão da câmera (DF-001) |
