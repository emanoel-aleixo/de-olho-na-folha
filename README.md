# De Olho na Folha

Consulta à folha de pagamento dos servidores de Canindé de São Francisco/SE, uma iniciativa do Sindiserve-Canindé.

Site: https://emanoel-aleixo.github.io/de-olho-na-folha/

Fonte: [Portal da Transparência do município](https://agportal.agapesistemas.com.br/AgTransparencia/RH.xhtml?alias=pmcaninde) (sistema Ágape). Os CPFs, mesmo mascarados, não são guardados aqui.

- `fonte/coletar.py` busca e confere os meses novos
- `fonte/montar.py` gera o site
- `.github/workflows/atualizar.yml` faz isso todos os dias
