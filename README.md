# Linha de produção industrial

Simulação de uma linha de produção com produtores e consumidores. Na versão local, threads Python colocam e retiram peças de uma fila com capacidade limitada. O gráfico mostra como a ocupação da fila muda durante a execução.

## Simulação local

Com Python instalado, execute na raiz do repositório.

```sh
python -m pip install matplotlib
python estrutura.py
```

## Laboratório na AWS

A versão em nuvem usa o mesmo fluxo de produção e consumo. A AWS CLI envia eventos de peças para o Amazon SQS, uma função AWS Lambda em Python consome os eventos e o Amazon CloudWatch registra o resultado. O laboratório também mostra o que acontece quando uma mensagem falha várias vezes.

[Arquitetura, implantação e testes do laboratório](aws-lab/README.md)
