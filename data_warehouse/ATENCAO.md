# PROCESSO DE CRIAÇÃO DO DATA WAREHOUSE

- **TO DO:** Basta configurar no PostgreSQL local um banco  com nome "dw_tecnologias" na porta 5432.
Ficando dessa maneira: **postgres@127.0.0.1:5432/dw_tecnologias**
- Comandos para ativar a .venv:
**Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned**
**.\.venv\Scripts\Activate.ps1**

- Comando para rodar o ETL e criar o Data_Warehouse:
**python -m etl.main --sample**
*Nota: No repositório não existe nenhum dado bruto carregado, portanto rode com as amostras*